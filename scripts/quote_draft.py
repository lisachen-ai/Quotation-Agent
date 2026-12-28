"""Parse and check a quotation draft (報價建議單, output/drafts/*.md). Stdlib only.

Usage:
  python3 quote_draft.py check <draft.md>    # JSON to stdout; exit 1 on errors, 2 on bad arguments
  python3 quote_draft.py totals <draft.md>   # payable totals only (ignores 付款計畫); exit 1 on errors
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quote_calc import check_quote, compute_totals  # noqa: E402
from quote_constants import (  # noqa: E402
    DRAFT_BASIC_FIELDS,
    DRAFT_BASICS_COLUMNS,
    DRAFT_BASIS_COL,
    DRAFT_PARTY_PREFIXES,
    DRAFT_SECTION_SUFFIX,
    DRAFT_SECTIONS,
    DRAFT_STATUSES,
    DRAFT_UNPRINTED_BASICS,
    FILE_ENCODING_ERROR,
    FILE_READ_ERROR,
    INTERNAL_MARKERS,
    ITEM_FIELDS,
    LABELS,
    OUTPUT_LABELS,
    PARTY_FIELDS,
    PLACEHOLDER_CELL,
    PLACEHOLDER_DATE,
    PRICE_BASIS_LABELS,
    QUOTE_TYPE_LABELS,
    STATUS_LINE_PREFIX,
)

STAGE1 = DRAFT_STATUSES[0]
FINAL_STATUSES = DRAFT_STATUSES[2:]
_HEADING = re.compile(r"^(#{1,3}) (.*)$")
_BR = re.compile(r"<br\s*/?>", re.I)
_SEPARATOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
_PIPE_SPLIT = re.compile(r"(?<!\\)\|")
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_STATUS = re.compile(r"^>\s*狀態\s*[:：]\s*(.*)$")
_STATUS_SEP = re.compile(r"[｜|]")
_BRACKETS = str.maketrans({"［": "[", "］": "]", "【": "[", "】": "]"})
_TERM_BULLET = re.compile(r"^[-*+] ")
_BASIC_LABEL = {key: label for label, key in DRAFT_BASIC_FIELDS.items()}


def _at_line(line: Optional[int], reason: str) -> str:
    return "第 %d 行：%s" % (line, reason) if line else reason


class DraftError(ValueError):
    def __init__(self, reason: str, line: Optional[int] = None):
        super().__init__(_at_line(line, reason))


def _norm(label: str) -> str:
    return re.sub(r"[ 　]", "", label.replace("／", "/"))


def _marker_norm(text: str) -> str:
    return _norm(text).translate(_BRACKETS).casefold()


def _norm_title(title: str) -> str:
    return _norm(title).replace("(", "（").replace(")", "）")


def _strip_comments(text: str) -> str:
    """Blank out HTML comments, keeping line numbers."""
    return _COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def _cell(text: str) -> str:
    return _BR.sub("\n", text.strip().replace("\\|", "|"))


def parse_amount(text: str, line: Optional[int] = None) -> Optional[int]:
    """Parse an optional integer amount and retain line-aware diagnostics."""
    s = re.sub(r"\s", "", text or "")
    if s.upper().startswith("NT$"):
        s = s[3:]
    if s.endswith("元"):
        s = s[:-1]
    s = s.replace(",", "")
    if s == "":
        return None
    if not re.fullmatch(r"-?\d+", s):
        raise DraftError("金額看不懂：%r（請寫整數，例 30,000）" % text.strip(), line)
    return int(s)


def _item_columns() -> Dict[str, str]:
    cols = {_norm(LABELS["col_" + k]): k for k in ITEM_FIELDS}
    cols[_norm(LABELS["col_amount"])] = "amount"
    cols[_norm(DRAFT_BASIS_COL)] = "basis"
    return cols


def _basic_rows() -> Dict[str, Tuple[str, Optional[str]]]:
    """Normalized row label -> (quote key or party, party field)."""
    rows = {_norm(label): (key, None) for label, key in DRAFT_BASIC_FIELDS.items()}
    for party, prefix in DRAFT_PARTY_PREFIXES.items():
        for field, label in PARTY_FIELDS:
            rows[_norm(prefix + label)] = (party, field)
    return rows


def _split_row(line: str) -> List[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [_cell(c) for c in _PIPE_SPLIT.split(s)]


def _table(lines: List[Tuple[int, str]], block: str, columns: Dict[str, str]) -> List[Tuple[int, dict]]:
    """Return rows as (line no, {key: text}); columns are matched by header name, every column is required.

    `columns` maps normalized header label -> key.
    """
    rows = [(n, t) for n, t in lines if t.strip()]
    if not rows:
        return []
    head_no, head = rows[0]
    if not head.strip().startswith("|"):
        raise DraftError("「%s」區塊應該是表格，第一行要是表頭" % block, head_no)
    names = _split_row(head)
    labels = {key: label for label, key in columns.items()}
    keys = []
    for name in names:
        key = columns.get(_norm(name))
        if key is None or key in keys:
            raise DraftError("「%s」表頭有不認得或重複的欄位「%s」" % (block, name), head_no)
        keys.append(key)
    missing = [labels[key] for key in columns.values() if key not in keys]
    if missing:
        raise DraftError("「%s」表頭缺少欄位：%s" % (block, "、".join(missing)), head_no)
    if len(rows) < 2 or not _SEPARATOR.match(rows[1][1].strip()):
        raise DraftError("「%s」表頭下一行要是分隔線 |---|" % block, rows[1][0] if len(rows) > 1 else head_no)
    out = []
    for n, t in rows[2:]:
        if not t.strip().startswith("|"):
            raise DraftError("「%s」表格中出現非表格內容" % block, n)
        cells = _split_row(t)
        if len(cells) != len(keys):
            raise DraftError("「%s」這一列有 %d 欄，表頭是 %d 欄（儲存格內的直線請寫 \\|）"
                             % (block, len(cells), len(keys)), n)
        if any(cells):
            out.append((n, dict(zip(keys, cells))))
    return out


_PAY_COLUMNS = {_norm(LABELS["pay_no"]): "no", _norm(LABELS["pay_amount"]): "amount",
                _norm(LABELS["pay_condition"]): "condition"}
_BASICS_COLUMNS = {_norm(DRAFT_BASICS_COLUMNS[0]): "field", _norm(DRAFT_BASICS_COLUMNS[1]): "value"}


def _blocks(lines: List[str]) -> Dict[str, List[Tuple[int, str]]]:
    names = {_norm_title(name + DRAFT_SECTION_SUFFIX): key for key, name in DRAFT_SECTIONS.items()}
    blocks: Dict[str, List[Tuple[int, str]]] = {}
    current = None
    for n, line in enumerate(lines, 1):
        m = _HEADING.match(line)
        if m:
            current = None
            title = m.group(2).strip()
            if len(m.group(1)) == 3 and _norm_title(title) in names:
                current = names[_norm_title(title)]
                if current in blocks:
                    raise DraftError("「%s」區塊重複" % title, n)
                blocks[current] = []
            continue
        if current:
            blocks[current].append((n, line))
    return blocks


def _status(lines: List[str]) -> str:
    for line in lines:
        m = _STATUS.match(line.strip())
        if m:
            return _STATUS_SEP.split(m.group(1))[0].strip()
    raise DraftError("找不到狀態行（%s…）" % STATUS_LINE_PREFIX)


def _terms(lines: List[Tuple[int, str]], printed: List[Tuple[int, str]]) -> List[dict]:
    terms: List[dict] = []
    group = None
    for n, line in lines:
        s = line.strip()
        if not s:
            continue
        if s.startswith("#### "):
            group = {"title": s[5:].strip(), "lines": []}
            terms.append(group)
            printed.append((n, group["title"]))
        elif _TERM_BULLET.match(s) and group is not None:
            text = _cell(s[2:])
            group["lines"].append(text)
            printed.append((n, text))
        else:
            raise DraftError("條款只能是「#### 標題」或標題底下的「- 」項目", n)
    return [t for t in terms if t["lines"]]


def _load(path: Path) -> dict:
    """Full parse, keeping line numbers and which blocks exist (check needs them)."""
    text = _strip_comments(Path(path).read_text(encoding="utf-8-sig"))
    lines = text.splitlines()
    status = _status(lines)
    blocks = _blocks(lines)
    printed: List[Tuple[int, str]] = []

    if "items" not in blocks:
        raise DraftError("找不到「### %s%s」區塊" % (DRAFT_SECTIONS["items"], DRAFT_SECTION_SUFFIX))
    item_rows = _table(blocks["items"], DRAFT_SECTIONS["items"], _item_columns())
    items, item_lines, basis = [], [], []
    for n, row in item_rows:
        item = {k: row[k] for k in ITEM_FIELDS}
        item["amount"] = parse_amount(row["amount"], n)
        items.append(item)
        item_lines.append((n, row["basis"]))
        basis.append(row["basis"])
        printed.extend((n, row[k]) for k in ITEM_FIELDS)

    quote = {"quote_type": None, "price_basis": None, "project": "", "quote_no": "", "date": "",
             "valid_until": "", "duration": "",
             "issuer": {f: "" for f, _ in PARTY_FIELDS}, "client": {f: "" for f, _ in PARTY_FIELDS},
             "items": items, "payments": [], "terms": []}
    extra = {"output": None, "out_path": None}
    basic_lines: Dict[str, int] = {}
    if "basics" in blocks:
        known = _basic_rows()
        seen: Dict[Tuple[str, Optional[str]], int] = {}
        rows = _table(blocks["basics"], DRAFT_SECTIONS["basics"], _BASICS_COLUMNS)
        for n, row in rows:
            target = known.get(_norm(row["field"]))
            if target is None:
                raise DraftError("基本資料有不認得的欄位「%s」" % row["field"], n)
            if target in seen:
                raise DraftError("基本資料「%s」重複（第 %d 行已經寫過）" % (row["field"], seen[target]), n)
            seen[target] = n
            key, field = target
            value = row["value"]
            if field:
                quote[key][field] = value
            elif key == "quote_type":
                quote[key] = _lookup(QUOTE_TYPE_LABELS, value, _BASIC_LABEL[key], n)
            elif key == "price_basis":
                quote[key] = _lookup(PRICE_BASIS_LABELS, value, _BASIC_LABEL[key], n)
            elif key == "output":
                extra[key] = _lookup(OUTPUT_LABELS, value, _BASIC_LABEL[key], n)
            elif key == "out_path":
                extra[key] = value or None
            else:
                quote[key] = value
            basic_lines[key] = n
            if key not in DRAFT_UNPRINTED_BASICS:
                printed.append((n, value))

    payment_lines: List[int] = []
    blank_pay_no: List[int] = []
    if "payments" in blocks:
        rows = _table(blocks["payments"], DRAFT_SECTIONS["payments"], _PAY_COLUMNS)
        for n, row in rows:
            quote["payments"].append({"no": row["no"], "amount": parse_amount(row["amount"], n),
                                      "condition": row["condition"]})
            payment_lines.append(n)
            if not row["no"]:
                blank_pay_no.append(n)
            printed.extend([(n, row["no"]), (n, row["condition"])])

    if "terms" in blocks:
        quote["terms"] = _terms(blocks["terms"], printed)

    return {"status": status, "quote": quote, "basis": basis, "output": extra["output"],
            "out_path": extra["out_path"], "printed": printed,
            "_blocks": set(blocks), "_item_lines": item_lines, "_payment_lines": payment_lines,
            "_basic_lines": basic_lines, "_blank_pay_no": blank_pay_no}


def _lookup(table: Dict[str, str], value: str, label: str, line: int) -> Optional[str]:
    if value == "":
        return None
    for k, v in table.items():
        if _norm(k).lower() == _norm(value).lower():
            return v
    raise DraftError("%s只能是 %s，收到「%s」" % (label, "／".join(table), value), line)


def parse(path: Path) -> dict:
    """Read the draft and expose quotation data without parser internals."""
    d = _load(path)
    return {k: v for k, v in d.items() if not k.startswith("_")}


def _stage1_errors(d: dict) -> List[str]:
    errors = []
    if not d["quote"]["items"]:
        errors.append("「%s」至少要有一列" % DRAFT_SECTIONS["items"])
    required = (("stage", LABELS["col_stage"]), ("output", LABELS["col_output"]), ("kpi", LABELS["col_kpi"]))
    for item, (n, basis) in zip(d["quote"]["items"], d["_item_lines"]):
        for key, label in required:
            if not item[key]:
                errors.append(_at_line(n, "「%s」不能空白" % label))
        amount = item["amount"]
        if amount is not None and amount < 0:
            errors.append(_at_line(n, "金額不能是負數"))
        if amount is not None and not basis:
            errors.append(_at_line(n, "有填金額就要寫「%s」" % DRAFT_BASIS_COL))
    return errors


def _missing_block(key: str) -> str:
    return "第二階段起必須有「### %s%s」區塊" % (DRAFT_SECTIONS[key], DRAFT_SECTION_SUFFIX)


def _amount_errors(d: dict) -> List[str]:
    return [_at_line(n, "第二階段起每一項都要有金額")
            for item, (n, _) in zip(d["quote"]["items"], d["_item_lines"]) if item["amount"] is None]


def _type_errors(d: dict) -> List[str]:
    """報價類型/價格基準 checks; call only when the 基本資料 block exists."""
    q = d["quote"]
    if q["quote_type"] is None:
        return [_at(d, "quote_type", "%s必填（%s）" % (_BASIC_LABEL["quote_type"], "／".join(QUOTE_TYPE_LABELS)))]
    if q["quote_type"] == "company" and q["price_basis"] is None:
        return [_at(d, "price_basis", "公司行號報價必須填%s（%s）" % (_BASIC_LABEL["price_basis"], "／".join(PRICE_BASIS_LABELS)))]
    return []


def _stage2_errors(d: dict) -> List[str]:
    q = d["quote"]
    errors = [_missing_block(key) for key in ("basics", "payments") if key not in d["_blocks"]]
    errors.extend(_amount_errors(d))
    if "payments" in d["_blocks"] and not q["payments"]:
        errors.append("「%s」至少要有一期" % DRAFT_SECTIONS["payments"])
    for p, n in zip(q["payments"], d["_payment_lines"]):
        if p["amount"] is None:
            errors.append(_at_line(n, "分期金額不能空白"))
    if "basics" in d["_blocks"]:
        errors.extend(_type_errors(d))
    for n, text in d["printed"]:
        squeezed = _marker_norm(text)
        found = [m for m in INTERNAL_MARKERS if _marker_norm(m) in squeezed]
        if found:
            errors.append(_at_line(n, "會印上報價單的欄位含內部標記 %s，請移到「%s」欄或待確認清單"
                                   % ("、".join(found), DRAFT_BASIS_COL)))
    return errors


def _at(d: dict, key: str, reason: str) -> str:
    return _at_line(d["_basic_lines"].get(key), reason)


def _placeholder_issues(d: dict) -> List[str]:
    """Template placeholders left in printed cells, and unnamed installments."""
    issues = []
    for n, text in d["printed"]:
        if text.strip() == PLACEHOLDER_CELL:
            issues.append(_at_line(n, "會印上報價單的欄位還是範本預留字「%s」，請填上內容或留白" % PLACEHOLDER_CELL))
        elif PLACEHOLDER_DATE in text:
            issues.append(_at_line(n, "會印上報價單的欄位還有範本預留字「%s」：%s" % (PLACEHOLDER_DATE, text.strip())))
    issues.extend(_at_line(n, "「%s」不能空白" % LABELS["pay_no"]) for n in d["_blank_pay_no"])
    return issues


def _warnings(d: dict) -> List[str]:
    q = d["quote"]
    warnings = []
    for party, prefix in DRAFT_PARTY_PREFIXES.items():
        blank = [label for field, label in PARTY_FIELDS if not q[party][field]]
        who = prefix.strip()
        if len(blank) == len(PARTY_FIELDS):
            warnings.append("%s資料全部留白，報價單上這幾格會是空白" % who)
        elif blank:
            warnings.append("%s的 %s 留白，報價單上這幾格會是空白" % (who, "、".join(blank)))
    if not q["terms"]:
        warnings.append("沒有任何條款，報價單上不會有條款區塊")
    return warnings


def check(path: Path) -> dict:
    """Validate the draft for its lifecycle stage and return diagnostics."""
    result = {"stage": "", "errors": [], "warnings": [],
              "totals": {"untaxed": None, "tax": None, "total": None}, "nhi_reminder": []}
    try:
        d = _load(path)
    except DraftError as e:
        result["errors"].append(str(e))
        return result
    except (OSError, UnicodeDecodeError) as e:
        result["errors"].append(FILE_ENCODING_ERROR if isinstance(e, UnicodeDecodeError) else FILE_READ_ERROR)
        return result
    result["stage"] = d["status"]
    if d["status"] not in DRAFT_STATUSES:
        result["errors"].append("狀態「%s」看不懂，只能是：%s" % (d["status"], "、".join(DRAFT_STATUSES)))
        return result
    errors = _stage1_errors(d)
    placeholders = _placeholder_issues(d)
    if d["status"] == STAGE1:
        result["warnings"] = placeholders
    else:
        stage2 = _stage2_errors(d)
        errors.extend(stage2)
        if not errors:
            checked = check_quote(d["quote"])
            errors.extend(checked["errors"])
            result["totals"] = checked["totals"]
            result["nhi_reminder"] = checked["nhi_reminder"]
        if d["status"] in FINAL_STATUSES:
            errors.extend(placeholders)
            result["warnings"] = _warnings(d)
        else:
            result["warnings"] = placeholders + _warnings(d)
    result["errors"] = errors
    return result


def totals(path: Path) -> dict:
    """Totals from item amounts and 報價類型/價格基準 only; the payment table is ignored."""
    try:
        d = _load(path)
    except DraftError as e:
        return {"errors": [str(e)]}
    except (OSError, UnicodeDecodeError) as e:
        return {"errors": [FILE_ENCODING_ERROR if isinstance(e, UnicodeDecodeError) else FILE_READ_ERROR]}
    q = d["quote"]
    if "basics" not in d["_blocks"]:
        return {"errors": [_missing_block("basics")]}
    errors = _amount_errors(d) + _type_errors(d)
    if errors:
        return {"errors": errors}
    try:
        t = compute_totals([i["amount"] for i in q["items"]], q["quote_type"], q["price_basis"])
    except ValueError as e:
        return {"errors": [str(e)]}
    return {"untaxed": t.untaxed, "tax": t.tax, "total": t.total}


def main(argv: list) -> int:
    """Run draft validation or totals and return the matching exit code."""
    if len(argv) != 3 or argv[1] not in ("check", "totals"):
        print("usage: quote_draft.py check|totals <draft.md>", file=sys.stderr)
        return 2
    if argv[1] == "totals":
        r = totals(Path(argv[2]))
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 1 if "errors" in r else 0
    r = check(Path(argv[2]))
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 1 if r["errors"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
