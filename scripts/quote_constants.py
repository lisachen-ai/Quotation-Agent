"""Single source of truth for quotation constants (tax, thresholds, colors, layout)."""

from decimal import Decimal
from pathlib import Path
from typing import Dict, Optional, Tuple

# Taiwan business tax (營業稅) rate.
TAX_RATE = Decimal("0.05")

# Individual quotes: per-installment amount at or above this triggers the
# 二代健保 (supplementary NHI premium) reminder.
NHI_REMINDER_THRESHOLD = 20000

QUOTE_TYPES = ("individual", "company")
PRICE_BASES = ("untaxed", "taxed")

# Local failures expose a fixed reason instead of system paths or exception text.
FILE_READ_ERROR = "無法讀取資料檔，請確認檔案存在且可讀取"
FILE_ENCODING_ERROR = "資料檔必須使用 UTF-8 編碼"
JSON_FORMAT_ERROR = "第 {line} 行：JSON 格式有誤，請修正後再試"
QUOTE_DATA_ERROR = "報價資料格式有誤，請檢查欄位與資料型別"
EXCEL_WRITE_ERROR = "無法寫入 Excel，請確認目的資料夾可寫入且檔案未被占用"
INDEX_OPERATION_ERROR = "無法更新或讀取原則索引，請確認輸入與檔案權限後再試"
PRINCIPLE_CREATE_ERROR = "無法建立 principle 資料夾或原則檔，請確認資料夾可寫入，且沒有同名的檔案擋住"
SPLIT_INPUT_ERROR = "總額與百分比必須是有效數字，總額須為整數"

ITEM_FIELDS = ("stage", "service", "output", "kpi", "notes")
PARTY_FIELDS = (
    ("name", "姓名 / 公司"),
    ("address", "地址"),
    ("phone", "電話"),
    ("email", "Email"),
)

# Fixed strings printed on the quotation (shared by every renderer).
LABELS: dict = {
    "title": "報  價  單",
    "project": "專案名稱：{project}",
    "quote_no": "報價單編號",
    "duration": "開發時程",
    "date": "報價日期",
    "valid_until": "有效期限",
    "issuer_hdr": "報價方（乙方）",
    "client_hdr": "客戶方（甲方）",
    "items_section": "【 服務項目明細 】",
    "col_stage": "階段",
    "col_service": "服務項目說明",
    "col_output": "預計產出",
    "col_kpi": "驗收標準",
    "col_notes": "備註",
    "col_amount": "金額",
    "col_amount_untaxed": "金額（未稅）",
    "notes_default": "—",
    "grand_total": "專案總價",
    "untaxed_total": "未稅金額",
    "tax": "稅額（5%）",
    "taxed_total": "含稅總價",
    "payment_section": "【 付款計畫 】",
    "pay_no": "期數",
    "pay_amount": "金額",
    "pay_condition": "付款條件",
    "pay_total": "合計",
    "term_heading": "【 {title} 】",
    "sign_issuer": "乙方簽名確認",
    "sign_client": "甲方簽章確認",
    "sign_name": "姓名：",
    "sign_date": "日期：",
}

# RGB integer tuples (same palette as generate_quotation.py).
COLORS = {
    "dark_blue": (31, 55, 100),
    "med_blue": (46, 117, 182),
    "light_blue": (218, 234, 248),
    "yellow": (255, 242, 204),
    "note_yellow": (255, 249, 219),
    "white": (255, 255, 255),
    "gray": (242, 242, 242),
    "gray_med": (200, 200, 200),
    "black": (0, 0, 0),
}

# Six columns: stage, service, output, kpi, notes, amount.
# The service column is widest: it must hold at least SERVICE_MIN_CJK_CHARS per line.
COL_WIDTHS_PX = (130, 290, 180, 150, 115, 165)
PX_PER_CHAR = 7  # Excel column width: pixels per character unit.
SERVICE_MIN_CJK_CHARS = 16

# Money-cell fit estimate: widest amount shown is NT$99,999,999 in the largest money font.
MONEY_MAX_TEXT = "NT$99,999,999"
MONEY_MAX_FONT_PT = 14
MONEY_CHAR_PX = 11     # conservative width of one bold digit/symbol at 14pt
MONEY_PAD_PX = 16      # horizontal padding kept free inside a money cell

# Row-height estimation for wrapped text (pixels, minimum font size 12).
CJK_CHAR_PX = 17       # full-width / CJK character
LATIN_CHAR_PX = 9      # other characters
CELL_PAD_X_PX = 14     # horizontal cell padding subtracted from the column width
LINE_PX = 20           # height of one text line (12pt text)
ROW_PAD_PX = 4         # vertical padding added to the text height
MIN_ITEM_ROW_PX = 28   # minimum item row height
MIN_TERM_ROW_PX = 28   # minimum terms-line row height
MIN_PAY_ROW_PX = 26    # minimum payment-condition row height
SIGN_BLANK_ROW_PX = 28  # blank signing row in the signature block
SPACER_ROW_PX = 6      # thin spacer row
TITLE_ROW_PX = 44      # title banner
PROJECT_ROW_PX = 28    # project-name banner
INFO_ROW_PX = 24       # info / party / signature name+date rows
SECTION_ROW_PX = 28    # section banners (parties header, items, payment, terms heading)
TBL_HDR_ROW_PX = 26    # table header row
PAY_HDR_ROW_PX = 28    # payment table header row
TOTAL_ROW_PX = 34      # total rows (14pt bold)
PAY_TOTAL_ROW_PX = 32  # payment plan 合計 row
SIGN_HDR_ROW_PX = 26   # signature header row
MAX_ROW_PX = 545       # Excel's row height limit is 409pt (~545px)

MONEY_FORMAT = '"NT$"#,##0'
FONT_NAME = "Arial"
DEFAULT_OUTPUT_DIR = Path("output/quotations")

# Empty quote numbers cannot be used as new Google Sheets tab names.
SHEETS_QUOTE_NO_REQUIRED = "報價單編號不能空白，請補上後再試。"
EXCEL_SHEET_NAME = "報價單"
SHEET_ROW_MARGIN = 10  # spare rows added below the layout when creating a Sheets tab


def _style(bg="white", fg="black", bold=False, italic=False, size=12,
           h="left", v="top", wrap=True, border="none") -> dict:
    return {"bg": bg, "fg": fg, "bold": bold, "italic": italic, "size": size,
            "h": h, "v": v, "wrap": wrap, "border": border}


# Output-neutral style spec shared by both renderers (color names key into COLORS).
# border: none | all (thin gray) | all_dark (thin dark blue) | thick (medium black)
STYLES = {
    "title":       _style("dark_blue", "white", True, size=22, h="center", v="middle", border="thick"),
    "project":     _style("light_blue", "dark_blue", True, size=12, h="center", v="middle", border="all"),
    "section":     _style("med_blue", "white", True, size=12, v="middle", border="all_dark"),
    "tbl_hdr":     _style("dark_blue", "white", True, h="center", v="middle", border="all"),
    "label":       _style("light_blue", "dark_blue", True, h="right", v="middle", wrap=False, border="all"),
    "value":       _style(v="middle", border="all"),
    "data":        _style(border="all"),
    "data_alt":    _style("gray", border="all"),
    "stage":       _style("light_blue", "dark_blue", True, h="center", border="all"),
    "stage_alt":   _style("gray", "dark_blue", True, h="center", border="all"),
    "note":        _style("note_yellow", italic=True, size=12, border="all"),
    "money":       _style(bold=True, size=12, h="center", v="middle", border="all"),
    "money_alt":   _style("gray", bold=True, size=12, h="center", v="middle", border="all"),
    "total_lbl":   _style("yellow", bold=True, size=12, h="center", v="middle", border="thick"),
    "total_amt":   _style("yellow", bold=True, size=14, h="center", v="middle", border="thick"),
    "pay_no":      _style("light_blue", "dark_blue", True, h="center", v="middle", border="all"),
    "pay_no_alt":  _style("gray", "dark_blue", True, h="center", v="middle", border="all"),
    "pay_amt":     _style(bold=True, size=12, h="center", v="middle", border="all"),
    "pay_amt_alt": _style("gray", bold=True, size=12, h="center", v="middle", border="all"),
    "pay_cond":    _style(v="middle", border="all"),
    "pay_cond_alt": _style("gray", v="middle", border="all"),
    "sign_hdr":    _style("dark_blue", "white", True, h="center", v="middle", border="thick"),
    "sign":        _style(v="bottom", border="all"),
    "terms":       _style(border="all"),
    "blank":       _style(),
}

# Print setup: A4 landscape, one page wide (margins in inches).
PRINT_PAPER_SIZE = 9  # openpyxl/Excel paperSize code for A4
PRINT_MARGINS_IN = {"left": 0.4, "right": 0.4, "top": 0.4, "bottom": 0.4}
PRINT_ORIENTATION = "landscape"
A4_LANDSCAPE_PT = (841.89, 595.28)  # (width, height) in points
PT_PER_INCH = 72
PT_PER_PX = 0.75           # pixels -> points
DEFAULT_ROW_PX = 20        # row height assumed when the layout sets none
PAGE_HEIGHT_SAFETY = 0.97  # keep a small buffer so rendering differences do not push a block over

# Initialization (principle/ folder in the user's project).
PRINCIPLE_DIRNAME = "principle"
PRINCIPLES_FILENAME = "principles.md"
REFERENCES_DIRNAME = "references"
INDEX_FILENAME = ".index.json"
STATUS_LINE_PREFIX = "> 狀態："
STATUS_CONFIRMED = "已確認"
STATUS_DRAFT = "草稿（初始化進行中）"
INIT_ROUNDS = ("0", "1", "2", "confirm", "done")
# principles.md section snapshot (stage 6): .index.json key and section heading prefixes.
PRINCIPLES_INDEX_KEY = "principles"
SECTION_HEADING_PREFIXES = ("## ", "### ")
TIME_FORMAT = "%Y-%m-%d %H:%M"

# Quotation draft (報價建議單, output/drafts/*.md) parsed by quote_draft.py.
DRAFT_DIR = Path("output/drafts")
DRAFT_STATUSES = ("第一階段討論中", "第二階段討論中", "已確認", "已輸出")
PLACEHOLDER_CELL = "…"
PLACEHOLDER_DATE = "YYYY"
DRAFT_SECTION_SUFFIX = "（程式讀）"
DRAFT_SECTIONS = {"items": "交付項目", "basics": "基本資料", "payments": "付款計畫", "terms": "條款"}
DRAFT_BASIS_COL = "依據"
QUOTE_TYPE_LABELS = {"個人勞務報酬": "individual", "公司行號": "company"}
PRICE_BASIS_LABELS = {"未稅": "untaxed", "含稅": "taxed"}
OUTPUT_LABELS = {"Excel": "excel", "Google Sheets": "sheets"}
# Internal markers allowed only in the 依據 column and the 待確認清單 (never printed).
INTERNAL_MARKERS = ("[AI 建議]", "[假設]", "AI 估", "AI 擬")
# 基本資料 row label -> quote key. Party rows ("報價人 …" / "客戶 …") come from PARTY_FIELDS.
DRAFT_BASIC_FIELDS = {
    "報價類型": "quote_type",
    "價格基準": "price_basis",
    "專案名稱": "project",
    LABELS["quote_no"]: "quote_no",
    LABELS["date"]: "date",
    LABELS["valid_until"]: "valid_until",
    LABELS["duration"]: "duration",
    "輸出方式": "output",
    "報價單檔名": "out_path",
}
DRAFT_BASICS_COLUMNS = ("欄位", "內容")  # 基本資料 table header (label column, value column)
DRAFT_PARTY_PREFIXES = {"issuer": "報價人 ", "client": "客戶 "}
# Basics rows that are not printed on the quotation.
DRAFT_UNPRINTED_BASICS = ("output", "out_path")

# ---------------------------------------------------------------------------
# Google Sheets connection (stage 5)
# ---------------------------------------------------------------------------
# Config file location, joined onto the home folder (never hard-coded).
SHEETS_CONFIG_PARTS = (".config", "quotation-agent", ".env")
# Environment variable that moves the config folder (isolated tests); the file name stays the same.
SHEETS_HOME_ENV = "QUOTATION_AGENT_HOME"
SHEET_URL_KEY = "SHEET_URL"
SERVICE_ACCOUNT_KEY = "SERVICE_ACCOUNT_PATH"
SHEETS_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
# Modules that must import before the Sheets path can run.
SHEETS_MODULES = ("googleapiclient", "google.oauth2")
# code -> (plain zh-TW message, guide step). Messages never contain paths, IDs or raw errors.
SHEETS_ERRORS: Dict[str, Tuple[str, str]] = {
    "missing_package": ("電腦還沒裝連接 Google 試算表需要的套件，請先安裝。", "install"),
    "no_config": ("還沒有設定檔，請先填寫試算表網址和金鑰檔位置。", "config"),
    "config_incomplete": ("設定檔還沒填完整，或試算表網址、金鑰位置的格式不對，請重新檢查。", "config"),
    "key_not_found": ("找不到金鑰檔，請確認設定檔裡的金鑰位置是否正確。", "config"),
    "key_in_cloud": ("金鑰檔放在雲端同步的資料夾，不安全，請搬到不會同步的資料夾。", "key"),
    "bad_key": ("金鑰檔的內容不對，請重新下載服務帳戶的金鑰檔。", "key"),
    "api_disabled": ("Google 專案還沒啟用試算表功能，請到專案裡把它開啟。", "cloud_project"),
    "sheet_not_found": ("找不到這份試算表，請確認設定檔裡的網址是否正確。", "config"),
    "not_shared": ("這個服務帳戶看不到試算表，請把試算表分享給它。", "share"),
    "no_write_access": ("服務帳戶只有檢視權限，請把分享權限改成「編輯者」。", "share"),
    "network": ("目前連不上 Google，請稍後再試，或先改產 Excel。", "retry"),
    "cannot_open": ("無法自動開啟設定檔，請依指引自己找到檔案，用文字編輯器打開。", "config"),
    "unknown": ("發生了預期之外的問題，請稍後再試，或先改產 Excel。", "retry"),
}
# Verified 2026-12-08 against the official Sheets API v4 docs: SheetProperties/GridProperties
# have no print settings (paper size, orientation, scaling), so the renderer cannot set them
# and the user is told how to print instead. Set to None if the API ever gains them.
SHEETS_PRINT_HINT: Optional[str] = "要印或存 PDF 時，在列印畫面選 A4、橫向、符合寬度。"

# Cloud-folder prefixes used by the local credential path guard.
CLOUD_FOLDER_PREFIXES = (
    "cloudstorage", "google drive", "googledrive", "my drive", "我的雲端硬碟",
    "dropbox", "onedrive", "icloud", "mobile documents",
)

# API protection: minimum gap between calls, and retry with exponential backoff.
API_CALL_INTERVAL = 0.5    # seconds between two API calls
RETRY_MAX = 4              # attempts per call
RETRY_BASE_DELAY = 2.0     # first wait in seconds (then 4, 8, ...)
RETRY_STATUS = {429, 500, 502, 503, 504}
RETRY_NOTICE = "「{description} 暫時失敗，{delay} 秒後重試」"
# 403 response content that means the Sheets API is switched off in the Google project.
API_DISABLED_MARKERS = ("SERVICE_DISABLED", "accessNotConfigured")
HTTP_NOT_FOUND = 404
HTTP_FORBIDDEN = 403
HTTP_TOO_MANY = 429
HTTP_SERVER_ERROR_MIN = 500
STAGE_READ = "read"
STAGE_WRITE = "write"
