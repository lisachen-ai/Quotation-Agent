"""Excel (openpyxl) renderer for the shared quotation Layout.

Imports only stdlib, openpyxl, quote_constants and quote_layout, so it works
without any Google package installed.
"""

import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.pagebreak import Break
from openpyxl.worksheet.page import PageMargins
from openpyxl.worksheet.properties import PageSetupProperties

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quote_constants import (  # noqa: E402
    A4_LANDSCAPE_PT, COL_WIDTHS_PX, COLORS, DEFAULT_ROW_PX, EXCEL_SHEET_NAME, FONT_NAME,
    MONEY_FORMAT, PAGE_HEIGHT_SAFETY, PRINT_MARGINS_IN, PRINT_ORIENTATION, PRINT_PAPER_SIZE,
    PT_PER_INCH, PT_PER_PX, PX_PER_CHAR, STYLES,
)
from quote_layout import Layout  # noqa: E402

_VALIGN = {"top": "top", "middle": "center", "bottom": "bottom"}


def _hex(name: str) -> str:
    r, g, b = COLORS[name]
    return "%02X%02X%02X" % (r, g, b)


def _side(kind: str) -> Side:
    if kind == "thick":
        return Side(style="medium", color=_hex("black"))
    color = _hex("dark_blue") if kind == "all_dark" else _hex("gray_med")
    return Side(style="thin", color=color)


def _build_styles() -> dict:
    out = {}
    for name, s in STYLES.items():
        border = Border() if s["border"] == "none" else Border(
            *(_side(s["border"]),) * 4)
        out[name] = {
            "font": Font(name=FONT_NAME, size=s["size"], bold=s["bold"], italic=s["italic"], color=_hex(s["fg"])),
            "fill": PatternFill("solid", start_color=_hex(s["bg"]), end_color=_hex(s["bg"])),
            "alignment": Alignment(horizontal=s["h"], vertical=_VALIGN[s["v"]], wrap_text=s["wrap"]),
            "border": border,
        }
    return out


def page_metrics() -> tuple:
    """Return (page_height_pt, fit_scale): usable page height with safety buffer, and the fit-to-width scale."""
    width_pt = A4_LANDSCAPE_PT[0] - (PRINT_MARGINS_IN["left"] + PRINT_MARGINS_IN["right"]) * PT_PER_INCH
    height_pt = A4_LANDSCAPE_PT[1] - (PRINT_MARGINS_IN["top"] + PRINT_MARGINS_IN["bottom"]) * PT_PER_INCH
    scale = min(1.0, width_pt / (sum(COL_WIDTHS_PX) * PT_PER_PX))
    return height_pt * PAGE_HEIGHT_SAFETY, scale


def row_span_pt(layout: Layout, first: int, last: int) -> float:
    """Scaled printed height in points of 0-based rows first..last inclusive."""
    _, scale = page_metrics()
    return sum(layout.row_heights.get(r, DEFAULT_ROW_PX) for r in range(first, last + 1)) * PT_PER_PX * scale


def _units(layout: Layout, page_h: float) -> list:
    """Keep-together units in order: blocks, with the price block split hierarchically if it exceeds a page.

    Price block too tall -> (totals part, payment part); totals part still too tall -> header+first item,
    each middle item, then last item+totals rows (breaks only between item rows).
    """
    units = []
    for i, (first, last) in enumerate(layout.blocks):
        sp = layout.price_split
        if i == 0 and sp and row_span_pt(layout, first, last) > page_h:
            parts = [(first, sp["totals_last"])]
            if sp["payment"]:
                parts.append(sp["payment"])
            for pf, pl in parts:
                if pf == first and row_span_pt(layout, pf, pl) > page_h:
                    i1, i2 = sp["items"]
                    units.append((pf, i1))
                    units.extend((r, r) for r in range(i1 + 1, i2))
                    if i2 > i1:
                        units.append((i2, pl))
                else:
                    units.append((pf, pl))
        else:
            units.append((first, last))
    return units


def page_break_rows(layout: Layout) -> list:
    """Return 1-based row indexes after which a manual page break goes.

    Greedy over keep-together units: a unit that would cross the page bottom moves to a fresh
    page when the current page is not empty. A unit taller than a page starts on a fresh page and
    splits naturally (position on its last page is approximate). Pure function (no openpyxl).
    """
    page_h, _ = page_metrics()
    breaks = []
    y = 0.0
    prev_end = -1
    for first, last in _units(layout, page_h):
        gap = row_span_pt(layout, prev_end + 1, first - 1) if first > prev_end + 1 else 0.0
        bh = row_span_pt(layout, first, last)
        if y > 0 and (y + gap + bh > page_h):
            breaks.append(first)  # 1-based index of the row just before the unit
            y = 0.0
            gap = 0.0
        y += gap + bh
        if y > page_h:  # oversized unit: continues onto following pages
            y = y % page_h
        prev_end = last
    return breaks


def _versioned(path: Path) -> Path:
    if not path.exists():
        return path
    n = 2
    while path.with_name(f"{path.stem}_v{n}{path.suffix}").exists():
        n += 1
    return path.with_name(f"{path.stem}_v{n}{path.suffix}")


def write_xlsx(layout: Layout, path: Path) -> Path:
    """Write the layout to an .xlsx file; never overwrite (existing -> _v2, _v3...). Returns the saved path."""
    path = Path(path)
    if path.suffix.lower() != ".xlsx":
        path = path.with_suffix(".xlsx")
    path = _versioned(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    styles = _build_styles()

    wb = Workbook()
    ws = wb.active
    ws.title = EXCEL_SHEET_NAME
    for r, row in enumerate(layout.rows, start=1):
        for c, cell in enumerate(row, start=1):
            xc = ws.cell(row=r, column=c, value=cell.value if cell.value != "" else None)
            if isinstance(cell.value, str):
                xc.data_type = "s"  # never let openpyxl treat "=..." text as a formula
            st = styles[cell.style]
            xc.font, xc.fill, xc.alignment, xc.border = st["font"], st["fill"], st["alignment"], st["border"]
            if isinstance(cell.value, int) and not isinstance(cell.value, bool):
                xc.number_format = MONEY_FORMAT
    for r1, c1, r2, c2 in layout.merges:
        ws.merge_cells(start_row=r1 + 1, start_column=c1 + 1, end_row=r2 + 1, end_column=c2 + 1)
    for i, px in enumerate(COL_WIDTHS_PX, start=1):
        ws.column_dimensions[get_column_letter(i)].width = px / PX_PER_CHAR
    for r, px in layout.row_heights.items():
        ws.row_dimensions[r + 1].height = px * PT_PER_PX
    ws.sheet_view.showGridLines = False
    ws.page_setup.paperSize = PRINT_PAPER_SIZE
    ws.page_setup.orientation = PRINT_ORIENTATION
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_margins = PageMargins(**PRINT_MARGINS_IN)
    ws.print_options.horizontalCentered = True
    for r in page_break_rows(layout):
        ws.row_breaks.append(Break(id=r))
    wb.save(path)
    return path
