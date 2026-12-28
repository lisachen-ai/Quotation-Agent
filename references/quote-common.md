# Quote common rules and draft lifecycle

Read this after Step 0 of `SKILL.md` on every quote request or 「繼續」. It holds the rules every quote flow shares and the draft lifecycle; [quote-scope.md](quote-scope.md), [quote-finalize.md](quote-finalize.md) and [quote-output.md](quote-output.md) rely on it and do not repeat it.

Goal: turn the user's brief into one quotation draft (報價建議單) in `output/drafts/`, built in two stages and confirmed by the user. The draft file is the single source of truth: every decision lives there, so any session can pick it up.

Contents: [Commands](#commands) · [Rules for every turn](#rules-for-every-turn) (Rules 1–7) · [Draft file](#draft-file) · [Find and route](#find-and-route) · [Revision](#revision-client-asks-to-change-an-已輸出-quote)

## Commands

Run every command from the user's project folder.

- `python3 <this skill's base directory>/scripts/quote_draft.py check <draft>` → one JSON object, always with all five keys; exit 1 when `errors` is non-empty:
  - `stage`: string, the raw status line value: normally 第一階段討論中／第二階段討論中／已確認／已輸出; any other text comes with an error naming the allowed values; `""` when the file cannot be read.
  - `errors`, `warnings`: lists of zh-TW strings, possibly empty.
  - `totals`: always an object with `untaxed`／`tax`／`total`; each is an integer, or `null` in stage 1 or while the amounts cannot be computed.
  - `nhi_reminder`: list of installment numbers as strings (for example `["1", "2"]`) that reach the NHI threshold; empty unless 個人勞務報酬.
- `python3 <this skill's base directory>/scripts/quote_draft.py totals <draft>` → `{"untaxed", "tax", "total"}` integers (`total` is the payable total), ignoring 付款計畫; needs the 基本資料 block. Failure → exit 1 with only `{"errors": [...]}`.
- `python3 <this skill's base directory>/scripts/quote_calc.py split <total> <p1> <p2>…` → JSON list of integer installments for the given percentages.
- `python3 -c "import datetime as d; t=d.date.today(); print(t.strftime('%Y/%m/%d'), (t+d.timedelta(days=<n>)).strftime('%Y/%m/%d'))"` → 報價日期 and 有效期限, with `<n>` = 報價有效天數 from the principles. Never count dates in your head.
- `python3 -c "import datetime as d; print(d.datetime.now().strftime('%Y-%m-%d %H:%M'))"` → the current time `YYYY-MM-DD HH:MM`, for every 最後更新／最後確認 stamp. Do not use the `date` command.
- If a command exits 2 or prints no JSON, show its error line in plain zh-TW and stop that step.

## Rules for every turn

### Rule 1｜Principles

- Read `principle/principles.md` in full once per quote. Treat every filled field as answered: never ask for it again.
- Open a file under `principle/references/` only through the section 7 index, and only when you need a detail the principles do not hold.

### Rule 2｜Re-read the draft first

- At the start of every turn, before acting, re-read the draft.
- If it differs from the version you last wrote or read in this session, list each change as 「項目：舊 → 新」, run `check`, and compare the changed values with the principles.
- For each conflict, state both sides and the impact, then let the user decide. Keep the user's value until they answer. Example: 「視覺設計：原則 3.1 是 25,000，檔案現在是 22,000，依據欄還寫 25,000。影響：總價少 3,000。要保留 22,000 嗎？」
- `check` errors caused by the user's edit → report each with its line number and your proposed fix; change nothing until the user agrees.
- On the first read of a session, take the file as it is.

### Rule 3｜`check` after every write

- Immediately after every write to the draft, run `check` before the next calculation, draft write or message to the user. Present the draft only after errors are cleared.
- `errors` non-empty after your own write → fix the draft, run `check` again, and tell the user in one line what you fixed.
- `warnings` → pass them on in plain zh-TW.
- On each write, set 最後更新 in the status line to the current time (the time command in `Commands`).

### Rule 4｜Money comes from programs and sources

- Do every sum, product, percentage and split with a program: `quote_calc.py split` for installments, `quote_draft.py totals` for totals once the draft has 基本資料 (in stage 1, `python3 -c`), `python3 -c` for anything else (for example 2 × 4,000 for extra pages). Never do money math in your head.
- Never write or say a price, rate, price range or price estimate of your own. Every amount comes from the principles, a reference file, the user, or a web search the user approved, and its 依據 cell names that source (R-11).
- Draft a term the principles lack only on an explicit request; label the proposal AI 擬 and save only approved wording (R-14). [quote-finalize.md](quote-finalize.md) Step 2 handles the quotation branch; initialization and principle-update keep their own existing confirmation steps.

### Rule 5｜Internal markers

- Write `[AI 建議]`, `[假設]`, `AI 估` and `AI 擬` only in 依據 cells and under 待確認清單.
- 備註 is printed for the client: put only a client-facing caveat there, without a marker (for example `※ 以 5 頁為限`).

### Rule 6｜Output method

- Never ask the user how to output. [quote-finalize.md](quote-finalize.md) Step 1 fills 輸出方式 (default: principles section 2). When the user asks for a different output on their own, follow [quote-output.md](quote-output.md).

### Rule 7｜Keep it for future quotes

- The user wants something kept for future quotes, in any wording (「寫入原則」「以後都這樣」) → [principle-update.md](principle-update.md) Entry E2. A concession for this client or this quote only is not.

## Draft file

- Path: `output/drafts/<slug>_<YYYYMMDD>_draft.md`. `<slug>` is the project name in English, lowercase, hyphenated (for example `cafe-website`); the date is today. If that file exists, put the version before `_draft`: `<slug>_<YYYYMMDD>_v2_draft.md` (then `_v3_draft.md`).
- Start every new draft from `templates/draft-template.md` in this skill's directory: keep its headings, order and table headers; drop the 修改自 comment unless this is a revision.
- In stage 1, write the title, status line, 第一階段 section and 待確認清單 only. [quote-finalize.md](quote-finalize.md) inserts the 第二階段 section before 待確認清單.

## Find and route

### Step 1｜Find unfinished drafts

- List `output/drafts/*_draft.md` and read each status line. Unfinished means any status other than 已輸出.

### Step 2｜Pick the draft

- The user gave a new brief and an unfinished draft exists → list the unfinished drafts (file name and status) and ask whether to continue one or start a new quote. Never overwrite an old draft.
- The user gave a new brief and none exists → start a new draft with [quote-scope.md](quote-scope.md) Step 1.
- The user said 「繼續」 or gave no brief:
  - One unfinished draft → say 「接續 `<檔名>`（<狀態>）」 and continue it in the same turn.
  - Several → list them and ask which one.
  - None → ask for the brief.
- The client wants changes to an 已輸出 quote → section `Revision`.

### Step 3｜Continue by status

- A principle change was written or detected earlier in this session (principle-update Entry E1 or E3, including a kept manual edit) → first run [principle-update.md](principle-update.md) Step E on this picked draft only; it returns here.
- Run `check` on the draft once, then route by its status line:
  - 第一階段討論中 → [quote-scope.md](quote-scope.md), at the first missing part: no amounts yet → Step 4 (confirm scope); amounts written → Step 7 (confirm amounts).
  - 第二階段討論中 → [quote-finalize.md](quote-finalize.md) Step 3, asking only for what stage 2 still lacks.
  - 已確認, and the user's message asks for a change → set the status to 第二階段討論中, run `check`, and route the change by [quote-finalize.md](quote-finalize.md) Step 5 (`On the reply`). Produce no output.
  - 已確認 otherwise → [quote-output.md](quote-output.md).
  - 已輸出 → the quote is done; offer a revision only if the client wants changes.
- Treat everything already in the draft as agreed. Do not redo earlier steps or re-ask filled fields.

## Revision (client asks to change an 已輸出 quote)

### Step 1｜Pick the source draft

- List the 已輸出 drafts in `output/drafts/` whose name is this project's `<slug>_<YYYYMMDD>` (8 digits) followed by `_draft.md` or `_v<n>_draft.md`, latest `-Rn` first.
- More than one → show the list (file name and 報價單編號) and ask which one the client is answering.

### Step 2｜Copy

- Copy it to a new file named by section `Draft file`, with today's date (a same-day revision gets `_v2_draft.md`).
- Under the status line add the line `> 修改自：<原建議單檔名>`. Keep the old draft and the old quotation.

### Step 3｜Basics

- 報價單編號 = original number + `-R2` (an existing `-Rn` becomes `-R(n+1)`).
- 報價日期 and 有效期限 from the date command (section `Commands`).
- 報價單檔名 with today's date.

### Step 4｜Apply the change

- Apply only the change the client asked for. Keep every other row, amount and term as agreed; do not redraft or re-ask them.

### Step 5｜Set the status and route by change type

- Scope changes → 第一階段討論中; continue at [quote-scope.md](quote-scope.md) Step 2.
- Only amounts change → 第一階段討論中; continue at [quote-scope.md](quote-scope.md) Step 5.
- In both cases above, also delete the 付款計畫 rows (keep the header), so [quote-finalize.md](quote-finalize.md) Step 3 splits the new total.
- Only payments or terms change → 第二階段討論中; continue at [quote-finalize.md](quote-finalize.md) Step 3.
