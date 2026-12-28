# Output: produce the quotation

Turns an 已確認 draft into the client's quotation file, and handles a change of output method. Follow [quote-common.md](quote-common.md) throughout; its rules are not repeated here.

Goal: no new questions at the end. The user already confirmed the whole draft, so output runs straight from it; only Google Sheets setup may need the user.

## Command

- `python3 <this skill's base directory>/scripts/generate_quotation.py <draft>` renders the draft itself; write no JSON file.
  - Excel: no flag. It saves to the draft's 報價單檔名 and prints `已產生 Excel：<path>`; the path gets `_v2` when the name is taken.
  - Google Sheets: add `--output sheets`. It prints one JSON line: `{"ok": true, "tab": <tab name>, "message"?}` or `{"ok": false, "code", "message", "step"}`. This command tests the actual write; reserve `sheets_connect.py check` for first setup or an explicitly requested diagnosis/repair ([sheets-setup.md](sheets-setup.md)).
  - It refuses a draft whose status is not 已確認 or 已輸出, or whose `check` has errors, and exits 1 with the reason.

## Flow

### Step 1｜Excel

- Run when 基本資料 輸出方式 is Excel.
- Send one sentence, not a question: 「會產出 Excel，存在 `<報價單檔名>`。」 Then run the command in the same turn.
- Success → set the status to 已輸出, write the path the command printed into 報價單檔名, run `check` (Rule 3), and report that path. Then [principle-update.md](principle-update.md) Entry E4 in the same turn.
- Failure → show its error line in plain zh-TW and keep the status 已確認.

### Step 2｜Google Sheets

- Run when 基本資料 輸出方式 is Google Sheets.
- Run the command with `--output sheets` directly, with no connection probe or setup question first. If the user explicitly asks to diagnose the connection before this output, follow [sheets-setup.md](sheets-setup.md) instead and return here after diagnosis/setup succeeds. A request that asks only about the connection never reaches this step: `SKILL.md` Step 1 sends it to sheets-setup `Diagnosis only`.
- Success → set the status to 已輸出, run `check` (Rule 3), and report the tab name it printed plus its `message` if present. Show no sheet URL or ID; the user knows their own spreadsheet. Then [principle-update.md](principle-update.md) Entry E4 in the same turn.
- Failure → say what went wrong from its fixed `message` in plain zh-TW, keep the status 已確認, and ask 「再試一次、修設定，還是改產 Excel？」 End the turn; act only on the chosen option.
  - 再試 → rerun the renderer directly, without a probe or automatic setup. Another failure returns to the same three choices.
  - 修設定 → follow [sheets-setup.md](sheets-setup.md) using the returned error and `step`; first setup and this explicit diagnosis/repair may run `check`. Return here after success, without another preflight probe.
  - 改產 Excel → set this draft's 輸出方式 to Excel, run `check` (Rule 3), and go to Step 1. Do not ask about changing the default; `principles.md` stays as it is.
- The user gives up during setup → ask 「改產 Excel 嗎？」; yes → the same Excel branch.

## Phase 0｜Google Sheets setup

- [sheets-setup.md](sheets-setup.md), entered from Step 2 only.

## The user asks for another output method

- Applies at any stage, whenever the user asks on their own for Google Sheets instead of Excel, or the reverse.
- The draft has 基本資料 → set its 輸出方式 to the requested method and run `check`.
- The draft has no 基本資料 yet (stage 1) → add `輸出方式：這次用 <方式>` to 待確認清單 and run `check`; [quote-finalize.md](quote-finalize.md) Step 1 takes it from there.
- Ask: 「之後都要這樣嗎？要改掉預設值嗎？」
  - Yes → show the user the exact line change in `principle/principles.md` section 2 (輸出方式); after they agree, write it by [principle-update.md](principle-update.md) Step C only, then continue here.
  - No → leave `principles.md` unchanged.
- Run Google Sheets setup only from Step 2, when the draft reaches 已確認, not when the method changes.
