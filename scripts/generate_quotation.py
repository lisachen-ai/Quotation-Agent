#!/usr/bin/env python3
"""Render quotations as Excel files or new versioned Google Sheets tabs.

Usage:
  python3 generate_quotation.py <quote.md|quote.json> [--out PATH]
  python3 generate_quotation.py <quote.md|quote.json> --output sheets

Both renderers share quote_layout. Normal Sheets output uses one metadata GET
and one atomic batch for the new tab and content. Only an uncertain write needs
an extra read to verify its chosen identity and values. Connection settings stay
inside sheets_connect; Google packages are imported only on the Sheets path.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quote_constants import (  # noqa: E402
    COL_WIDTHS_PX, COLORS, DEFAULT_OUTPUT_DIR, EXCEL_WRITE_ERROR, FILE_ENCODING_ERROR,
    FILE_READ_ERROR, FONT_NAME, JSON_FORMAT_ERROR, MONEY_FORMAT, QUOTE_DATA_ERROR,
    SHEET_ROW_MARGIN, SHEETS_QUOTE_NO_REQUIRED, SHEETS_PRINT_HINT, STAGE_READ, STAGE_WRITE, STYLES,
)
from quote_layout import Layout, QuoteValidationError, build_quote_layout  # noqa: E402
import quote_draft  # noqa: E402
import sheets_connect  # noqa: E402

# ─────────────────────────────────────────────────────────────────────────────
# Colors and formats: shared style names to Google Sheets formats.
# ─────────────────────────────────────────────────────────────────────────────

def _rgb(r: int, g: int, b: int) -> dict:
    return {"red": r / 255, "green": g / 255, "blue": b / 255}


C = {name: _rgb(*rgb) for name, rgb in COLORS.items()}


def _bdr(style: str = "SOLID", color: dict = None) -> dict:
    return {"style": style, "color": color or C["gray_med"]}


def _bdr_all(style: str = "SOLID", color: dict = None) -> dict:
    b = _bdr(style, color)
    return {"top": b, "bottom": b, "left": b, "right": b}


def _bdr_thick() -> dict:
    b = _bdr("SOLID_MEDIUM", C["black"])
    return {"top": b, "bottom": b, "left": b, "right": b}


def _border_spec(kind: str):
    if kind == "all":
        return _bdr_all()
    if kind == "all_dark":
        return _bdr_all("SOLID", C["dark_blue"])
    if kind == "thick":
        return _bdr_thick()
    return None


def _fmt(spec: dict) -> dict:
    f = {
        "backgroundColor": C[spec["bg"]],
        "textFormat": {
            "foregroundColor": C[spec["fg"]],
            "bold": spec["bold"], "italic": spec["italic"],
            "fontSize": spec["size"], "fontFamily": FONT_NAME,
        },
        "horizontalAlignment": spec["h"].upper(),
        "verticalAlignment": spec["v"].upper(),
        "wrapStrategy": "WRAP" if spec["wrap"] else "OVERFLOW_CELL",
    }
    borders = _border_spec(spec["border"])
    if borders:
        f["borders"] = borders
    return f


FMT = {name: _fmt(spec) for name, spec in STYLES.items()}


def _sheet_cell(cell) -> dict:
    fmt = FMT[cell.style]
    if isinstance(cell.value, int) and not isinstance(cell.value, bool):
        return {
            "userEnteredValue": {"numberValue": cell.value},
            "userEnteredFormat": dict(fmt, numberFormat={"type": "NUMBER", "pattern": MONEY_FORMAT}),
        }
    return {"userEnteredValue": {"stringValue": str(cell.value)}, "userEnteredFormat": fmt}


def _dimension_request(gid: int, dimension: str, index: int, pixels: int) -> dict:
    return {
        "updateDimensionProperties": {
            "range": {"sheetId": gid, "dimension": dimension, "startIndex": index, "endIndex": index + 1},
            "properties": {"pixelSize": pixels},
            "fields": "pixelSize",
        }
    }


def layout_to_sheet_requests(gid: int, layout: Layout) -> list:
    """Layout → Sheets batchUpdate requests (local only, no API call)."""
    reqs = [{
        "updateCells": {
            "rows": [{"values": [_sheet_cell(c) for c in row]} for row in layout.rows],
            "fields": "userEnteredValue,userEnteredFormat",
            "start": {"sheetId": gid, "rowIndex": 0, "columnIndex": 0},
        }
    }]
    for r1, c1, r2, c2 in layout.merges:
        reqs.append({
            "mergeCells": {
                "range": {
                    "sheetId": gid,
                    "startRowIndex": r1, "endRowIndex": r2 + 1,
                    "startColumnIndex": c1, "endColumnIndex": c2 + 1,
                },
                "mergeType": "MERGE_ALL",
            }
        })
    for col, width in enumerate(COL_WIDTHS_PX):
        reqs.append(_dimension_request(gid, "COLUMNS", col, width))
    for row, height in layout.row_heights.items():
        reqs.append(_dimension_request(gid, "ROWS", row, height))
    return reqs


# ─────────────────────────────────────────────────────────────────────────────
# Quotation loading, rendering and CLI entry point.
# ─────────────────────────────────────────────────────────────────────────────

def _fail(message: str, output: str = "excel") -> None:
    """Emit a safe local failure in the selected renderer's existing format."""
    if output == "sheets":
        payload = sheets_connect.error_payload(sheets_connect.SheetsError("unknown"))
        payload["message"] = message
        sys.exit(sheets_connect.emit(payload))
    print(message, file=sys.stderr)
    sys.exit(1)


def load_quote(path: Path, output: str = "excel") -> Tuple[dict, Optional[str]]:
    """Load a quote dict plus its default Excel path (None = legacy default). Exits via _fail on problems."""
    if path.suffix.lower() != ".md":
        try:
            return json.loads(path.read_text(encoding="utf-8")), None
        except json.JSONDecodeError as e:
            _fail(JSON_FORMAT_ERROR.format(line=e.lineno), output)
        except UnicodeDecodeError:
            _fail(FILE_ENCODING_ERROR, output)
        except OSError:
            _fail(FILE_READ_ERROR, output)
    report = quote_draft.check(path)
    if report["errors"]:
        _fail("建議單有錯誤，請先修正：\n" + "\n".join(report["errors"]), output)
    if report["stage"] not in ("已確認", "已輸出"):
        _fail(f"建議單狀態是「{report['stage']}」，請先與使用者確認建議單（狀態改為「已確認」）再產出報價單", output)
    try:
        d = quote_draft.parse(path)
    except quote_draft.DraftError as e:
        _fail(f"建議單有誤：\n{e}", output)
    except UnicodeDecodeError:
        _fail(FILE_ENCODING_ERROR, output)
    except OSError:
        _fail(FILE_READ_ERROR, output)
    stem = path.stem[:-len("_draft")] if path.stem.endswith("_draft") else path.stem
    return d["quote"], d["out_path"] or str(DEFAULT_OUTPUT_DIR / (stem + ".xlsx"))


def _run_excel(layout: Layout, quote_path: str, out: str, default_out: Optional[str] = None) -> None:
    from openpyxl.utils.exceptions import IllegalCharacterError
    from render_xlsx import write_xlsx
    target = Path(out or default_out or DEFAULT_OUTPUT_DIR / (Path(quote_path).stem + ".xlsx"))
    try:
        saved = write_xlsx(layout, target)
    except (OSError, ValueError, IllegalCharacterError):
        _fail(EXCEL_WRITE_ERROR)
    print(f"已產生 Excel：{saved}")


def _grid_values(rows: list) -> list:
    """Normalize omitted empty API cells while preserving every nonempty value."""
    values = []
    for row in rows:
        cells = [cell.get("userEnteredValue", {}) for cell in row.get("values", [])]
        cells = [{} if value == {"stringValue": ""} else value for value in cells]
        while cells and cells[-1] in ({}, {"stringValue": ""}):
            cells.pop()
        values.append(cells)
    while values and not values[-1]:
        values.pop()
    return values


def _verify_sheet_write(service, sheet_id: str, gid: int, title: str, rows: list) -> bool:
    """Reconcile an uncertain atomic batch by its chosen ID, title and cell values."""
    try:
        quoted_title = "'" + title.replace("'", "''") + "'"
        meta = sheets_connect.api_call("verify quotation", service.spreadsheets().get(
            spreadsheetId=sheet_id, ranges=[quoted_title], includeGridData=True,
            fields="sheets(properties(sheetId,title),data(rowData(values(userEnteredValue))))",
        ).execute)
        for sheet in meta.get("sheets", []):
            props = sheet.get("properties", {})
            if props.get("sheetId") == gid and props.get("title") == title:
                data = sheet.get("data", [])
                return (len(data) == 1
                        and _grid_values(data[0].get("rowData", [])) == _grid_values(rows))
    except Exception:
        return False  # Report the original fixed failure; never guess success.
    return False


def _run_sheets(quote: dict, layout: Layout) -> int:
    """Create a new versioned tab and its complete layout in one atomic batch."""
    title = quote.get("quote_no")
    if not isinstance(title, str) or not title.strip():
        payload = sheets_connect.error_payload(sheets_connect.SheetsError("unknown"))
        payload["message"] = SHEETS_QUOTE_NO_REQUIRED
        return sheets_connect.emit(payload)
    stage = STAGE_READ
    email = None
    try:
        service, sheet_id, email = sheets_connect.connect()
        api_call = sheets_connect.api_call
        meta_resp = api_call("GET spreadsheet", service.spreadsheets().get(
            spreadsheetId=sheet_id, fields="sheets.properties(sheetId,title)").execute)
        existing = {s["properties"]["title"]: s["properties"]["sheetId"] for s in meta_resp["sheets"]}
        base = title
        version = 2
        while title in existing:
            title = f"{base}_v{version}"
            version += 1
        used_ids = set(existing.values())
        gid = 0
        while gid in used_ids:
            gid += 1
        requests = [{"addSheet": {"properties": {
            "sheetId": gid, "title": title,
            "gridProperties": {"rowCount": len(layout.rows) + SHEET_ROW_MARGIN,
                               "columnCount": len(COL_WIDTHS_PX) + 2}}}}]
        content = layout_to_sheet_requests(gid, layout)
        requests.extend(content)
        stage = STAGE_WRITE
        try:
            api_call("batchUpdate", service.spreadsheets().batchUpdate(
                spreadsheetId=sheet_id, body={"requests": requests}).execute)
        except Exception as exc:
            err = sheets_connect.classify(exc, stage, email)
            # A replay can report duplicate ID/title after the first atomic batch committed.
            # Only verified ID + values count as success, never a matching title alone.
            if (err.code not in ("network", "unknown")
                    or not _verify_sheet_write(service, sheet_id, gid, title,
                                               content[0]["updateCells"]["rows"])):
                raise
    except Exception as exc:
        return sheets_connect.emit(sheets_connect.error_payload(sheets_connect.classify(exc, stage, email)))
    payload = {"ok": True, "tab": title}
    if SHEETS_PRINT_HINT:
        payload["message"] = SHEETS_PRINT_HINT
    return sheets_connect.emit(payload)


def main() -> None:
    """Parse renderer options and produce an Excel file or a Sheets result."""
    parser = argparse.ArgumentParser(description="報價單渲染器（Excel／Google Sheets）")
    parser.add_argument("quote_path", help="報價建議單 .md 或報價單 JSON 檔案路徑")
    parser.add_argument("--output", choices=("excel", "sheets"), default="excel", help="輸出格式（預設 excel）")
    parser.add_argument("--out", metavar="PATH", default=None, help="Excel 存檔路徑（預設 output/quotations/<檔名>.xlsx；.md 預設取建議單的「報價單檔名」）")
    args = parser.parse_args()

    p = Path(args.quote_path)
    quote, default_out = load_quote(p, args.output)
    try:
        layout = build_quote_layout(quote)
    except QuoteValidationError as e:
        _fail("報價資料有誤：\n" + str(e), args.output)
    except (ValueError, KeyError, TypeError, AttributeError):
        _fail(QUOTE_DATA_ERROR, args.output)

    if args.output == "excel":
        _run_excel(layout, args.quote_path, args.out, default_out)
    else:
        sys.exit(_run_sheets(quote, layout))


if __name__ == "__main__":
    main()
