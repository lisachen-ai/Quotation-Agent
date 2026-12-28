# Stage 1: scope and amounts

Turns the user's brief into the 第一階段 part of the draft: what is delivered, how it is priced, and every amount with its source. Follow [quote-common.md](quote-common.md) throughout; its rules are not repeated here.

Goal: draft first, ask second. You propose the whole scope from the brief and the principles, ask only what you cannot infer, and the user confirms scope, then amounts. One quotation per brief: no multiple plans.

## Flow

### Step 1｜Read

- Read the brief and `principle/principles.md` (Rule 1).
- If a section 3.3 template fits or the user names one, use it as the base and note only the differences.

### Step 2｜Draft the scope

- From the brief and the principles, draft all of these before asking anything:
  - 需求摘要.
  - 交付項目 rows in delivery order: 階段, 服務項目說明, 預計產出 (`① …<br>② …`), 驗收標準, 備註. Leave 金額 and 依據 blank.
  - 這次做／不做.
  - 報價策略: existing product set or itemized, by phase or one total, split or bundled; follow section 3.4 when it applies.
- Add each choice you inferred rather than read to 待確認清單 as `[AI 建議] …`.

### Step 3｜Pick the questions

- Ask now about anything you cannot infer and any conflict with the principles (two sides plus impact).
- Choose how many by how unclear the brief is and how much money is at risk: at most 3 questions per round, at most two rounds in stage 1. Give your suggested answer with each question.
- Still unknown after the second round, or the user says to assume → write the assumption to 待確認清單 as `[假設] …`. If the client should see it, also put a caveat without the marker in 備註 (Rule 5).

### Step 4｜Write and confirm scope

- Create the draft (section `Draft file` in [quote-common.md](quote-common.md)), or update the existing one, with status 第一階段討論中, then run `check` (Rule 3).
- Send one message (zh-TW) with:
  - The draft path.
  - The phases, each with its 產出 and 驗收標準.
  - 做／不做 and 報價策略.
  - The `[AI 建議]` and `[假設]` items.
  - This round's questions, numbered, if any.
  - 「範圍和報價策略確認後，我再依報價原則算每項金額。」
- End the turn. Write no amount before the user confirms scope.
- On the reply: update the draft and run `check`. Scope confirmed → Step 5. Otherwise send the next round (Step 3) or the revised scope, and ask again.

### Step 5｜Price each item

- Match each row to the principles by the confirmed strategy. Write 金額 and a 依據 naming the source row, for example `3.1 視覺設計 25,000（產品價）`.
- Apply principles 3.5 最低金額, 3.6 加價與折扣 and section 6 其他原則 whenever they apply, naming them in 依據.
- Hourly items: hours from section 3.2 × rate (Rule 4). No hours reference → estimate the hours, write `AI 估` in 依據, and ask the user to confirm each item's hours.
- A recommended product set includes work outside the confirmed scope → list that work and let the user choose: swap the product, accept it, or change the scope.
- A row with no price in the principles or references → Step 6 for that row; price the other rows now.

### Step 6｜Item with no price (UF-07)

- Never give a number of your own for it, not even 「大約」, a range, or hours × rate. Leave its 金額 blank.
- In one message: name the item, give your suggestion on how to price it (which route fits and why), and ask: 「你要自己提供價格，還是我上網搜尋行情？」
- User chooses search → state the search scope (default: 台灣、最近兩年; plus the keywords) and wait. Do not search before the user agrees to that scope.
- User agrees → search. List each figure with its source and ask which to use; 依據 = that source. No result or the search fails → say so and ask the user for the price.
- User gives a price → 依據 `使用者提供`.

### Step 7｜Write and confirm amounts

- Write all known amounts and 依據, then run `check` (Rule 3).
- Send one message: each phase with 金額 and 依據, any open Step 6 item, and 「每項金額都確認後，我接著整理第二階段（報價單資料）。」 End the turn.
- On the reply: re-read the draft (Rule 2). Raise any conflict and wait for the user's decision.
- All amounts confirmed → go straight to [quote-finalize.md](quote-finalize.md) Step 1 in the same turn.
  - Leave the status as it is: quote-finalize Step 1 sets 第二階段討論中 in the write that adds the stage-2 blocks.
