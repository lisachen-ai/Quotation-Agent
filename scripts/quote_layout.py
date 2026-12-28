"""Output-neutral quotation layout shared by the Google Sheets and Excel renderers.

Only stdlib + quote_constants + quote_calc are imported, so the layout can be
built (and an Excel file written) without any Google package installed.
Cells hold a value and a style name; renderers map style names to formats.
"""

import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quote_calc import check_quote, compute_totals, display_amounts  # noqa: E402
from quote_constants import (  # noqa: E402
    CELL_PAD_X_PX, CJK_CHAR_PX, COL_WIDTHS_PX, ITEM_FIELDS, LABELS, LATIN_CHAR_PX, LINE_PX,
    INFO_ROW_PX, MAX_ROW_PX, MIN_ITEM_ROW_PX, MIN_PAY_ROW_PX, MIN_TERM_ROW_PX, PARTY_FIELDS,
    PAY_HDR_ROW_PX, PAY_TOTAL_ROW_PX, PROJECT_ROW_PX, ROW_PAD_PX, SECTION_ROW_PX, SIGN_BLANK_ROW_PX,
    SIGN_HDR_ROW_PX, SPACER_ROW_PX, TBL_HDR_ROW_PX, TITLE_ROW_PX, TOTAL_ROW_PX,
)

NCOLS = len(COL_WIDTHS_PX)  # stage | service | output | kpi | notes | amount
_MID = NCOLS // 2


class QuoteValidationError(ValueError):
    """Carry safe quotation validation reasons across the renderer boundary."""


@dataclass
class Cell:
    value: Union[str, int] = ""
    style: str = "blank"


@dataclass
class Layout:
    rows: List[List[Cell]] = field(default_factory=list)
    merges: List[Tuple[int, int, int, int]] = field(default_factory=list)  # (r1, c1, r2, c2) inclusive
    row_heights: Dict[int, int] = field(default_factory=dict)
    # (first_row, last_row) 0-based inclusive ranges that must stay on one printed page.
    blocks: List[Tuple[int, int]] = field(default_factory=list)
    # Fallback split plan for blocks[0] (the price block) when it exceeds one page:
    # {"items": (first_item_row, last_item_row), "totals_last": row, "payment": (first, last) or None}.
    price_split: Optional[dict] = None


class _Builder:
    def __init__(self) -> None:
        self.layout = Layout()

    def add(self, cells: list, height: Optional[int] = None) -> int:
        """Append a padded row and return its zero-based index."""
        idx = len(self.layout.rows)
        row = (list(cells) + [Cell()] * NCOLS)[:NCOLS]
        self.layout.rows.append(row)
        if height:
            self.layout.row_heights[idx] = height
        return idx

    def merge(self, r: int, c1: int, c2: int) -> None:
        """Record a horizontal merge when its columns span multiple cells."""
        if c1 < c2:
            self.layout.merges.append((r, c1, r, c2))

    def block(self, first: int) -> None:
        """Record rows first..(last row added so far) as one keep-together block."""
        self.layout.blocks.append((first, len(self.layout.rows) - 1))

    def spacer(self) -> None:
        """Append a blank row using the shared spacer height."""
        self.add([], SPACER_ROW_PX)

    def banner(self, text: str, style: str, height: int) -> None:
        """Append a full-width styled banner row."""
        r = self.add([Cell(text, style)] + [Cell("", style)] * (NCOLS - 1), height)
        self.merge(r, 0, NCOLS - 1)

    def split_row(self, left: Cell, right: Cell, style: str, height: int) -> None:
        """Left text over the left half, right text over the right half."""
        r = self.add(
            [left] + [Cell("", style)] * (_MID - 1) + [right] + [Cell("", style)] * (NCOLS - _MID - 1),
            height,
        )
        self.merge(r, 0, _MID - 1)
        self.merge(r, _MID, NCOLS - 1)

    def pair_row(self, lbl_l: str, val_l: str, lbl_r: str, val_r: str) -> None:
        """Label | value (cols 1-2) | label | value (cols 4-5); grows with the longer wrapped value."""
        height = estimate_row_px(
            [(val_l, sum(COL_WIDTHS_PX[1:_MID])), (val_r, sum(COL_WIDTHS_PX[_MID + 1:]))], INFO_ROW_PX)
        r = self.add([
            Cell(lbl_l, "label"), Cell(val_l, "value"), Cell("", "value"),
            Cell(lbl_r, "label"), Cell(val_r, "value"), Cell("", "value"),
        ], height)
        self.merge(r, 1, _MID - 1)
        self.merge(r, _MID + 1, NCOLS - 1)

    def total_row(self, label: str, amount: int) -> None:
        """Append a formatted total label and amount row."""
        r = self.add(
            [Cell(label, "total_lbl")] + [Cell("", "total_lbl")] * (NCOLS - 2) + [Cell(amount, "total_amt")], TOTAL_ROW_PX
        )
        self.merge(r, 0, NCOLS - 2)


def _char_px(ch: str) -> int:
    return CJK_CHAR_PX if unicodedata.east_asian_width(ch) in ("W", "F") else LATIN_CHAR_PX


def estimate_lines(text: str, width_px: int) -> int:
    """Estimated wrapped line count of text in a cell of width_px (newlines honored)."""
    usable = max(width_px - CELL_PAD_X_PX, CJK_CHAR_PX)
    total = 0
    for part in str(text).split("\n"):
        lines, used = 1, 0
        for ch in part:
            w = _char_px(ch)
            if used + w > usable:
                lines, used = lines + 1, 0
            used += w
        total += lines
    return total


def estimate_row_px(texts_and_widths: list, minimum: int) -> int:
    """Row height from the tallest (text, width_px) cell: lines x LINE_PX + padding, at least minimum."""
    lines = max((estimate_lines(t, w) for t, w in texts_and_widths), default=1)
    return min(MAX_ROW_PX, max(minimum, lines * LINE_PX + ROW_PAD_PX))


def _clean_lines(lines: object) -> List[str]:
    if isinstance(lines, str):
        lines = [lines]
    return [str(x).strip() for x in (lines or []) if str(x).strip()]


def build_quote_layout(quote: dict) -> Layout:
    """Validate quotation data and build the shared renderer layout."""
    checked = check_quote(quote)
    if checked["errors"]:
        raise QuoteValidationError("\n".join(checked["errors"]))

    quote_type = quote["quote_type"]
    price_basis = quote.get("price_basis")
    items = quote["items"]
    amounts = [i["amount"] for i in items]
    totals = compute_totals(amounts, quote_type, price_basis)
    shown = display_amounts(amounts, quote_type, price_basis)
    is_company = quote_type == "company"

    b = _Builder()
    b.banner(LABELS["title"], "title", TITLE_ROW_PX)
    b.banner(LABELS["project"].format(project=quote.get("project") or ""), "project", PROJECT_ROW_PX)
    b.spacer()

    b.pair_row(LABELS["quote_no"], quote.get("quote_no", ""), LABELS["duration"], quote.get("duration", ""))
    b.pair_row(LABELS["date"], quote.get("date", ""), LABELS["valid_until"], quote.get("valid_until", ""))
    b.spacer()

    issuer, client = quote.get("issuer") or {}, quote.get("client") or {}
    b.split_row(Cell(LABELS["issuer_hdr"], "section"), Cell(LABELS["client_hdr"], "section"), "section", SECTION_ROW_PX)
    for key, label in PARTY_FIELDS:
        b.pair_row(label, str(issuer.get(key) or ""), label, str(client.get(key) or ""))
    b.spacer()

    items_start = b.add([Cell(LABELS["items_section"], "section")] + [Cell("", "section")] * (NCOLS - 1), SECTION_ROW_PX)
    b.merge(items_start, 0, NCOLS - 1)
    amount_hdr = LABELS["col_amount_untaxed"] if is_company else LABELS["col_amount"]
    heads = [LABELS["col_" + k] for k in ITEM_FIELDS] + [amount_hdr]
    b.add([Cell(h, "tbl_hdr") for h in heads], TBL_HDR_ROW_PX)
    items_first = len(b.layout.rows)
    for n, item in enumerate(items):
        alt = n % 2 == 1
        d_style = "data_alt" if alt else "data"
        cells = [
            Cell(str(item.get("stage", "")), "stage_alt" if alt else "stage"),
            Cell(str(item.get("service", "")), d_style),
            Cell(str(item.get("output", "")), d_style),
            Cell(str(item.get("kpi", "")), d_style),
            Cell(str(item.get("notes") or LABELS["notes_default"]), "note"),
            Cell(shown[n], "money_alt" if alt else "money"),
        ]
        b.add(cells, estimate_row_px(
            [(str(c.value), COL_WIDTHS_PX[i]) for i, c in enumerate(cells[:5])], MIN_ITEM_ROW_PX))
    items_last = len(b.layout.rows) - 1
    if is_company:
        b.total_row(LABELS["untaxed_total"], totals.untaxed)
        b.total_row(LABELS["tax"], totals.tax)
        b.total_row(LABELS["taxed_total"], totals.total)
    else:
        b.total_row(LABELS["grand_total"], totals.total)
    totals_last = len(b.layout.rows) - 1
    payments = quote.get("payments") or []
    pay_range = None
    if not payments:
        b.block(0)  # header + parties + items + totals stay together
    b.spacer()

    if payments:
        pay_first = len(b.layout.rows)
        b.banner(LABELS["payment_section"], "section", SECTION_ROW_PX)
        r = b.add([Cell(LABELS["pay_no"], "tbl_hdr"), Cell(LABELS["pay_amount"], "tbl_hdr"),
                   Cell(LABELS["pay_condition"], "tbl_hdr")] + [Cell("", "tbl_hdr")] * (NCOLS - 3), PAY_HDR_ROW_PX)
        b.merge(r, 2, NCOLS - 1)
        for n, p in enumerate(payments):
            sfx = "_alt" if n % 2 == 1 else ""
            r = b.add([
                Cell(str(p.get("no", "")), "pay_no" + sfx),
                Cell(p["amount"], "pay_amt" + sfx),
                Cell(str(p.get("condition", "")), "pay_cond" + sfx),
            ] + [Cell("", "pay_cond" + sfx)] * (NCOLS - 3),
                estimate_row_px([(str(p.get("condition", "")), sum(COL_WIDTHS_PX[2:]))], MIN_PAY_ROW_PX))
            b.merge(r, 2, NCOLS - 1)
        b.add([Cell(LABELS["pay_total"], "total_lbl"), Cell(totals.total, "total_amt")], PAY_TOTAL_ROW_PX)
        pay_range = (pay_first, len(b.layout.rows) - 1)
        b.block(0)  # prices and payment plan share one block, title through payment total
        b.spacer()

    b.layout.price_split = {"items": (items_first, items_last), "totals_last": totals_last, "payment": pay_range}
    has_terms = False
    for term in quote.get("terms") or []:
        lines = _clean_lines(term.get("lines"))
        if not lines:
            continue
        has_terms = True
        term_start = len(b.layout.rows)
        b.banner(LABELS["term_heading"].format(title=term.get("title", "")), "section", SECTION_ROW_PX)
        for line in lines:
            b.banner(line, "terms", estimate_row_px([(line, sum(COL_WIDTHS_PX))], MIN_TERM_ROW_PX))
        b.block(term_start)
        b.spacer()
    if has_terms:
        b.spacer()

    sign_start = len(b.layout.rows)
    b.split_row(Cell(LABELS["sign_issuer"], "sign_hdr"), Cell(LABELS["sign_client"], "sign_hdr"), "sign_hdr", SIGN_HDR_ROW_PX)
    for label, height in ((LABELS["sign_name"], INFO_ROW_PX), (LABELS["sign_date"], INFO_ROW_PX), ("", SIGN_BLANK_ROW_PX)):
        r = b.add([Cell(label, "sign"), Cell("", "sign"), Cell("", "sign"),
                   Cell(label, "sign"), Cell("", "sign"), Cell("", "sign")], height)
        b.merge(r, 0, _MID - 1)
        b.merge(r, _MID, NCOLS - 1)
    sign_end = len(b.layout.rows) - 1
    if has_terms:
        # The signer must see what they sign: merge the signature with the last terms block.
        prev = b.layout.blocks.pop()
        b.layout.blocks.append((prev[0], sign_end))
    else:
        b.layout.blocks.append((sign_start, sign_end))
    return b.layout
