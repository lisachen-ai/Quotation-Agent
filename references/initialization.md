# Initialization: build the user's quotation principles

Builds `principle/` in the user's current working directory: `principles.md` (the quotation rules every later quote must follow) and `references/` (any material the user drops in). Never create it inside this skill's directory.

Goal: end with a `principles.md` the user has confirmed, built from their files and answers, plus any clause they explicitly asked you to draft and then approved. Ask only for what is missing; leave other gaps open.

Contents: [Commands](#commands) · [Failure recovery](#failure-recovery) · [Prohibitions](#prohibitions-apply-in-every-step) · [Route by scan](#route-by-scan) · Flow: [Step 1](#step-1create-principle) · [Step 2](#step-2read-references-confirmation-point-1) · [Step 2a](#step-2aon-the-users-confirmation) · [Step 3](#step-3draft-and-find-gaps) · [Step 4](#step-4round-1-confirmation-point-2) · [Step 5](#step-5round-2-confirmation-point-3) · [Step S](#step-sstop-with-gaps) · [Step 6](#step-6confirm-the-draft-confirmation-point-4) · [Step R](#step-rresume)

## Commands

- Run every command from the user's current working directory. `principle` below is that directory's `principle/` folder.
  - `python3 <this skill's base directory>/scripts/principle_index.py scan principle` → one JSON object, always with every key:
    - `status`: `missing`／`in_progress`／`done`.
    - `round`: `0`／`1`／`2`／`confirm`／`done`, a string; `0` whenever `status` is `missing`.
    - `new`, `changed`, `deleted`, `unchanged`, `unreadable`: sorted lists of paths relative to `principle/references/` (`unreadable` may also hold `principles.md`).
    - `principles`: `null` unless `status` is `done`, and also `null` when `principles.md` is unreadable (then listed in `unreadable`); otherwise `{"baseline": "missing"}` or `{"changed": [...]}` ([principle-update.md](principle-update.md) `Commands`).
  - `python3 <this skill's base directory>/scripts/principle_index.py create principle` → `{"created": [...], "kept": [...]}`, each listing `references` and／or `principles.md`. Makes `principle/references/` and copies this skill's `templates/principles-template.md` to `principle/principles.md`; never overwrites an existing file.
  - `python3 <this skill's base directory>/scripts/principle_index.py mark principle <file>...` → `{"marked": N}`. Pass paths exactly as `scan` lists them.
  - `python3 <this skill's base directory>/scripts/principle_index.py forget principle <file>...` → `{"forgotten": N}`.
  - `python3 <this skill's base directory>/scripts/principle_index.py init-step principle <round>` → `{"round": ...}`. `<round>` is `0`, `1`, `2`, `confirm` or `done`.
- Do not edit `.index.json` by hand.

## Failure recovery

- Applies to every command above (including the `scan` in `SKILL.md` Step 0), `mark-principles`, and every read or write of `principles.md` or a reference file, here and in [principle-update.md](principle-update.md).
- On a failure (non-zero exit, an `error:` line, or a file tool error):
  - Stop at that step. Run none of its later actions (for example no `init-step` after a failed `create`, no `mark` after a failed copy).
  - Do not delete, overwrite, rename or hand-edit any existing file to get around it. Keep everything already written.
  - Send this message, filling the brackets, and end the turn: 「這一步沒有完成：<失敗的動作，用白話說，不寫指令名稱>（<error 行的白話說明>）。已完成的部分都保留，其他檔案沒有動，進度停在這一步。你可以回「重試」，或自己處理好後回「好了」，我就從這一步接著做。」
- 「重試」 or 「好了」 → redo only the failed action and then the rest of that step. Do not repeat earlier actions that succeeded, earlier questions, or the step's opening explanation. Example: `principles.md` was written but `mark-principles` failed → run only `mark-principles`.
- A repeated failure → the same message.

## Prohibitions (apply in every step)

- Do not start Google Sheets setup or ask any Google Sheets setting, or start per-quote questions (client, project, items) while `scan` status is `missing` or `in_progress`.
- Do not propose, estimate or suggest any price, rate or range of your own. Prices come only from the user, their reference files, or a web search they approved.
- Do not search the web unless the user agrees first. Cite the source of every searched figure in the 來源 column.
- Do not propose clause wording or add default clauses without an explicit request to draft. You may ask whether the user wants after-sales terms; a yes alone does not request wording.
- The user explicitly asks you to draft a clause → use their service context, label the proposal `[AI 擬]`, and show its exact wording for confirmation. Keep unapproved wording in the proposal message, outside `principles.md`. Save only wording they approve, in section 5; approval of one clause does not confirm the whole principles file or complete initialization. With no request or approval, keep the category blank and continue the existing initialization step.
- Ask at most two question rounds per session; never ask required items one by one. A session resumed after Step S asks only the still-missing required items, once, with no optional items.
- Do not write `已確認` to the status line before confirmation point 4.

## Route by `scan`

### Step 0｜Scan

- Use the `scan` JSON from `SKILL.md` Step 0; run `scan` again only when files may have changed since (for example after the user adds files). Route by `status`:
  - `missing` → Step 1.
  - `in_progress` → Step R.
  - `done` → [principle-update.md](principle-update.md) Entry E3.

## Flow

### Step 1｜Create principle/

- Run `create`. It keeps any files already in `references/`.
- Run `init-step principle 0`.
- Explain in plain zh-TW, in one message:
  - `principles.md` is their quotation rulebook; every quote follows it; they may edit it directly.
  - `references/` takes any format: old quotations, price lists, rate sheets, contracts, service descriptions, notes. Unreadable files are fine; you will ask what they are.
  - They can drop files in now, or just tell you how they price.
- If `scan` listed files in `new`, go to Step 2 in the same turn. Otherwise wait for the user.
  - User adds files → re-run `scan`, Step 2.
  - User says they have none, or describes their pricing → Step 3.
  - User leaves to add files later → end the turn.

### Step 2｜Read references (confirmation point 1)

- Read every file in `new` and `changed`. Report each file in this fixed shape; fill every label:
  - 用途：
  - 核心內容：
  - 使用對象：
  - 價格：every price, per service or product (「無」 if none).
  - 完整方案：only for a reusable quotation template (phases, deliverables, acceptance criteria, payment, clauses as written in the file); omit this label for any other file.
- For a file you cannot read (image, encrypted, unknown format): ask the user what it is for; do not guess.
- Ask the user to confirm purposes and prices, then end the turn. Do not run `mark` in this turn.
- On corrections, revise the report and ask again.

### Step 2a｜On the user's confirmation

- Run `mark` on exactly the confirmed files.
- Update the draft (status stays `草稿`):
  - Add or update their section 7 rows (最後讀取時間 = today).
  - Write or replace their prices in 3.1 (來源 = file name) and any 完整方案 in 3.3.
- Route by the `round` from `scan`:
  - `0` → Step 3.
  - `1`, `2` or `confirm` → continue by `round` in Step R (`confirm` → redo Step 6 with the updated draft).

### Step 3｜Draft and find gaps

- Fill the seven sections from confirmed references and the user's words. Put each price in 3.1 with 來源 = file name, 使用者口述, or the approved search source.
- Save the draft to `principles.md`; keep the status line `草稿`.
- List missing required items:
  - Section 1 background: 產業, 提供的服務, 我的角色, 目標客群.
  - Section 2 報價名義 (this is also the default quotation type; do not ask again); 價格含稅或未稅 only if 公司行號.
  - Section 3.1: at least one pricing method and price per service or product.
- Do not ask for anything already in the draft or the confirmed references.

### Step 4｜Round 1 (confirmation point 2)

- Send one message:
  - Ask all missing required items. Word them for the user's field (e.g. 每道菜／每小時／每案), not as a form.
  - Always include the output notice (not a question): output defaults to Excel; if they want Google Sheets, tell you; the Google connection is set up later, when quoting. Do not start Google Sheets setup now.
  - If no required item is missing, send only the output notice.
- End the turn. When the user replies: save the answers to the draft (set section 2 輸出方式 to Google Sheets only if the user asked; otherwise keep Excel), then run `init-step principle 1`. Never run it before the reply.

### Step 5｜Round 2 (confirmation point 3)

- In one message:
  - Re-ask any required item still missing.
  - List recommended and optional items once; the user picks any or says 略過.
    - 3.2 工時參考: only if they price by hours.
    - 5 售後服務或保固: ask yes/no only.
  - If prices are still missing and market data might help, offer a web search and wait for consent.
- End the turn. When the user replies: save the answers to the draft, then run `init-step principle 2`. Never run it before the reply.
- If the user consented to a web search:
  - Search, then list each figure with its source (URL or site name) and ask which to keep. This reply is not a question round.
  - Write kept figures to 3.1 with 來源 = that source; discard the rest.
- Required items complete → Step 6. Still missing → Step S.

### Step S｜Stop with gaps

- Ask nothing more. Send one message (zh-TW) that states:
  - Which required items are missing.
  - Why you cannot fill them: you do not invent prices or facts about their business.
  - The risk: no formal quotation can be issued until they are filled; any estimate would have to be a provisional figure they give themselves.
  - A reminder to fill them in before a formal quotation; next time you will ask only these items. They may also edit `principles.md` directly.
- Keep the status `草稿`; end initialization for this session.
- If the user still supplies the missing items in this session, save them to the draft; once complete → Step 6.

### Step 6｜Confirm the draft (confirmation point 4)

- Run `init-step principle confirm`. Show the full draft, marking empty sections 空白, and ask the user to confirm.
- On changes, update the draft and ask again; this is not a question round.
- After the user confirms: set the status line to `> 狀態：已確認｜最後確認：<YYYY-MM-DD>` (the date part of the time command in [quote-common.md](quote-common.md) `Commands`), run `init-step principle done`, tell the user initialization is complete, and ask whether to start a quotation now.

### Step R｜Resume

- Read `principles.md`. Treat filled fields as answered; never re-ask them or recreate the template.
- If `new` or `changed` is non-empty, run Step 2 for those files first; Step 2a returns here.
- If `round` is `1` or later, do not repeat the round-1 output notice.
- Continue by `round`:
  - `0` → Step 3.
  - `1` → Step 5 (round 2), asking only what is still missing.
  - `2` → if required items are complete, Step 6. Otherwise ask only the still-missing required items, once, with no optional items; when the user replies, save the answers, then Step 6 if complete or Step S.
  - `confirm` → Step 6.
