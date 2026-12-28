# Stage 2: quotation data

Fills the 第二階段 part of the draft (基本資料, 付款計畫, 金額合計, 條款) after the user confirmed every amount, and takes the draft to 已確認. Follow [quote-common.md](quote-common.md) throughout; its rules are not repeated here.

Goal: one question round, then one full confirmation. Everything the principles already hold is filled in and stated, not asked.

## Flow

### Step 1｜Fill from the principles

- Insert the 第二階段 section from `templates/draft-template.md` before 待確認清單.
- A revision already has the section: keep 報價單編號, 報價日期, 有效期限 and 報價單檔名 as quote-common `Revision` set them, and fill only blank rows.
- Fill 基本資料:
  - 報價類型 from section 2 報價名義; 價格基準 from section 2 only for 公司行號.
  - 專案名稱 from the brief. 開發時程 from the brief; leave it blank if the brief has none and ask in Step 3.
  - New quote only: 報價單編號 by the section 2 rule (next free number for today among `output/drafts/`); 報價日期 and 有效期限 from the date command (quote-common `Commands`).
  - 報價人 rows from section 2 報價人資料. 客戶 rows blank until the user gives them.
  - 輸出方式: from a `輸出方式：這次用 <方式>` line in 待確認清單 if present ([quote-output.md](quote-output.md)), then delete that line; otherwise from section 2. 報價單檔名 `output/quotations/<slug>_<YYYYMMDD>.xlsx`, same slug and date as the draft.
- 付款計畫: write the table header only, with no data rows; Step 3 fills it.
- 條款: Step 2.
- Set the status line to 第二階段討論中 in this same write.

### Step 2｜Terms

- Copy the terms in principles section 5 (or the chosen 3.3 template) into 條款, one `#### 類別` per filled category. Adjust them to this brief only when needed, and add each adjustment to 待確認清單 as `[調整過的條款] …`.
- Leave every blank category out. In the Step 3 message, say for each: 「報價原則沒有<類別>，有的話可以給我。」 Draft no wording.
- The user explicitly asks you to draft one → show service-specific wording labeled `[AI 擬]` in the confirmation message; keep unapproved wording outside the draft and principles. On approval, write only the agreed wording to 條款 and add `[AI 擬] <類別>` to 待確認清單, then run `check`. Clause approval alone does not confirm the whole quote. If they want it kept for future quotes, follow Entry E2; otherwise keep it in this draft only.
- The user gives a term → use it, and ask whether to save it to the principles or use it this time only. Save → [principle-update.md](principle-update.md) Entry E2 now; this time only → record that in 待確認清單.

### Step 3｜Split and ask (one round)

- Resuming a 第二階段討論中 draft:
  - 付款計畫 has rows → keep it and skip to the message below, filling only the slots still missing in the draft.
  - 付款計畫 has no rows → do the split below first.
- Get the payable total:
  - Save the Step 1–2 write first; `totals` needs its 基本資料 block. Immediately run `check` (Rule 3), before `totals` or `split`.
  - A new empty 付款計畫 reports that it needs at least one installment. Complete that correction below in the same turn; do not show an invalid draft. Fix any other reported errors and re-run `check` after each corrective write.
  - Run `quote_draft.py totals` (quote-common `Commands`) and take `total`. `errors` → fix them, immediately run `check` after the write, and run `totals` again.
- Split the total with `quote_calc.py split` by the section 4 percentages and conditions. Section 4 has none → suggest percentages by the phase milestones. Add `[AI 建議] 分期…` to 待確認清單.
- Write the split rows into 付款計畫, then run `check` (Rule 3).
- Send one message (zh-TW) with:
  - Stated, not asked: 報價類型 and 報價人 taken from the principles, with 「要改再跟我說」.
  - The client data request: name, address, phone, email; any of them may stay blank for the user to fill.
  - The suggested installments: 期數, 金額, 付款條件.
  - 開發時程, only if blank.
  - Blank term categories (Step 2).
  - The 二代健保 reminder (Step 4), if `nhi_reminder` is non-empty.
- End the turn.

### Step 4｜二代健保 reminder

- After any `check` whose `nhi_reminder` is non-empty, the next message includes:
  - The installments it lists, by name.
  - That for a single 個人勞務報酬 payment of 20,000 or more, the payer may withhold 2.11％ supplementary NHI premium and 10％ income tax.
  - That this is for reference only (僅供參考) and the user may keep the split as it is.
- Example: 「第一期 20,000、第二期 30,000 單次達 2 萬：付款方可能扣二代健保補充保費 2.11％，並預扣所得稅 10％。僅供參考，分期要不要調整由你決定。」
- Do not change any amount because of the reminder, and keep its text out of the draft's printed columns.

### Step 5｜Write and confirm the whole draft

- Write the user's answers and immediately run `check`. Copy its `totals` into 金額合計 in the template's format (`- 總價：67,000`: thousands separators, no `NT$`): 個人 → 總價; 公司 → 未稅, 稅額, 含稅. Immediately run `check` after that write as well.
- Send one message: the stage-2 values, 金額合計, the 待確認清單, any warnings, and 「整份確認後，我就產出報價單。」 End the turn.
- On the reply: re-read the draft (Rule 2), then route:
  - Quote type changed → update 報價類型 (and 價格基準), immediately run `check`, rewrite 金額合計 and the split, immediately run `check` again, and ask for confirmation again.
  - Scope or amounts change → set the status to 第一階段討論中 and continue in [quote-scope.md](quote-scope.md) (Step 2 for scope, Step 5 for amounts).
  - Payments, client data or terms change → update, run `check`, and ask again.
  - Confirmed → set the status to 已確認, run `check`, then follow [quote-output.md](quote-output.md).
