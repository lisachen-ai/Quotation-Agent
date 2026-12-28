"""Quotation calculation core: totals, tax, percent split, validation. Stdlib only."""

import json
import sys
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quote_constants import (  # noqa: E402
    FILE_ENCODING_ERROR,
    FILE_READ_ERROR,
    JSON_FORMAT_ERROR,
    NHI_REMINDER_THRESHOLD,
    PRICE_BASES,
    QUOTE_TYPES,
    SPLIT_INPUT_ERROR,
    TAX_RATE,
)


@dataclass(frozen=True)
class Totals:
    untaxed: Optional[int]
    tax: Optional[int]
    total: int


def _half_up(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _validate(amounts: list, quote_type: str, price_basis: Optional[str]) -> None:
    if quote_type not in QUOTE_TYPES:
        raise ValueError("quote_type 必須是 %s" % "／".join(QUOTE_TYPES))
    if quote_type == "company" and price_basis not in PRICE_BASES:
        raise ValueError("公司報價必須指定 price_basis（%s）" % "／".join(PRICE_BASES))
    if not isinstance(amounts, (list, tuple)) or len(amounts) == 0:
        raise ValueError("items 至少要有一筆金額")
    for a in amounts:
        if isinstance(a, bool) or not isinstance(a, int) or a < 0:
            raise ValueError("金額必須是大於等於 0 的整數")


def compute_totals(amounts: list, quote_type: str, price_basis: Optional[str] = None) -> Totals:
    """Calculate individual or company totals using the configured tax policy."""
    _validate(amounts, quote_type, price_basis)
    s = sum(amounts)
    if quote_type == "individual":
        return Totals(None, None, s)
    if price_basis == "untaxed":
        tax = _half_up(Decimal(s) * TAX_RATE)
        return Totals(s, tax, s + tax)
    untaxed = _half_up(Decimal(s) / (Decimal(1) + TAX_RATE))
    return Totals(untaxed, s - untaxed, s)


def split_by_percent(total: int, percents: list) -> list:
    """Split the total into integer installments with the remainder in the last."""
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise ValueError("total 必須是大於等於 0 的整數")
    if not percents or sum(Decimal(str(p)) for p in percents) != Decimal(100):
        raise ValueError("百分比加總必須等於 100")
    if any(Decimal(str(p)) < 0 for p in percents):
        raise ValueError("百分比不可為負數")
    parts = [_half_up(Decimal(total) * Decimal(str(p)) / Decimal(100)) for p in percents[:-1]]
    parts.append(total - sum(parts))
    if parts[-1] < 0:
        raise ValueError("百分比分配後最後一期為負數，請調整百分比或總額")
    return parts


def display_amounts(amounts: list, quote_type: str, price_basis: Optional[str] = None) -> list:
    """Return client-facing item amounts for the quotation tax basis."""
    totals = compute_totals(amounts, quote_type, price_basis)
    if quote_type == "individual" or price_basis == "untaxed":
        return list(amounts)
    gross = totals.total
    if gross == 0:
        return list(amounts)
    # Remainder goes on the last priced (amount > 0) item; free items stay 0.
    idx = max((i for i, a in enumerate(amounts) if a > 0), default=len(amounts) - 1)
    shown = [
        0 if i == idx else _half_up(Decimal(a) * Decimal(totals.untaxed) / Decimal(gross))
        for i, a in enumerate(amounts)
    ]
    shown[idx] = totals.untaxed - sum(shown)
    if any(x < 0 for x in shown):
        raise ValueError("含稅換算後出現負數金額，請檢查各項金額")
    return shown


def _fmt(n: int) -> str:
    return "{:,}".format(n)


def check_quote(quote: dict) -> dict:
    """Validate quotation data and return totals, errors and NHI reminders."""
    errors: List[str] = []
    result = {"totals": {"untaxed": None, "tax": None, "total": None}, "errors": errors, "nhi_reminder": []}
    if not isinstance(quote, dict):
        errors.append("報價資料必須是物件")
        return result
    for field in ("items", "payments"):
        values = quote.get(field)
        if values is None:
            continue  # Missing optional payments retain their existing empty meaning.
        if not isinstance(values, list):
            errors.append(field + " 必須是陣列")
        elif any(not isinstance(value, dict) for value in values):
            errors.append(field + " 每一筆必須是物件")
    if errors:
        return result
    quote_type = quote.get("quote_type")
    items = quote.get("items") or []
    try:
        amounts = [i.get("amount") for i in items]
        t = compute_totals(amounts, quote_type, quote.get("price_basis"))
    except ValueError as e:
        errors.append(str(e))
        return result
    result["totals"] = {"untaxed": t.untaxed, "tax": t.tax, "total": t.total}
    if t.untaxed is not None and t.untaxed + t.tax != t.total:
        errors.append("未稅 %s 加稅額 %s 不等於含稅總價 %s" % (_fmt(t.untaxed), _fmt(t.tax), _fmt(t.total)))
    payments = quote.get("payments") or []
    pay_amounts = [p.get("amount") for p in payments]
    if any(isinstance(a, bool) or not isinstance(a, int) or a < 0 for a in pay_amounts):
        errors.append("分期金額必須是大於等於 0 的整數")
    elif pay_amounts and sum(pay_amounts) != t.total:
        errors.append("分期加總 %s 不等於應付總價 %s" % (_fmt(sum(pay_amounts)), _fmt(t.total)))
    if quote_type == "individual":
        result["nhi_reminder"] = [
            str(p.get("no")) for p in payments
            if isinstance(p.get("amount"), int) and not isinstance(p.get("amount"), bool)
            and p["amount"] >= NHI_REMINDER_THRESHOLD
        ]
    return result


def main(argv: list) -> int:
    """Dispatch quotation checks or installment calculations from CLI arguments."""
    if len(argv) >= 3 and argv[1] == "check":
        try:
            with open(argv[2], encoding="utf-8") as f:
                r = check_quote(json.load(f))
        except json.JSONDecodeError as exc:
            r = check_quote({})
            r["errors"] = [JSON_FORMAT_ERROR.format(line=exc.lineno)]
        except (OSError, UnicodeDecodeError) as exc:
            r = check_quote({})
            r["errors"] = [FILE_ENCODING_ERROR if isinstance(exc, UnicodeDecodeError) else FILE_READ_ERROR]
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 1 if r["errors"] else 0
    if len(argv) >= 4 and argv[1] == "split":
        try:
            total = int(argv[2])
            percents = [Decimal(p) for p in argv[3:]]
            if any(not p.is_finite() for p in percents):
                raise ValueError
        except (ValueError, ArithmeticError):
            print(SPLIT_INPUT_ERROR, file=sys.stderr)
            return 1
        try:
            parts = split_by_percent(total, percents)
        except ValueError as e:
            print(str(e), file=sys.stderr)
            return 1
        print(json.dumps(parts))
        return 0
    print("usage: quote_calc.py check <quote.json> | split <total> <p1> <p2> ...", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
