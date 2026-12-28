# Principle update: change the quotation principles

The only flow that writes `principle/principles.md` or the reference index (`mark`／`forget`) once initialization is done. Every other file points here instead of repeating it. Follow [quote-common.md](quote-common.md) for every draft write; its rules are not repeated here.

Goal: any change to the principles, however it starts, gets the same check (where it belongs, conflicts, similar rules to merge, linked impacts), one confirmation from the user, and one write. The user never has to remember what else must change.

Contents: [Commands](#commands) · [Rules](#rules) · Entries: [E1](#entry-e1) · [E2](#entry-e2) · [E3](#entry-e3) · [E4](#entry-e4) · Steps: [A](#step-acollect) · [B](#step-bpropose-one-message) · [C](#step-cwrite) · [D](#step-dreturn) · [E](#step-ethe-quote-in-progress)

## Commands

Run every command from the user's project folder.

- `python3 <this skill's base directory>/scripts/principle_index.py scan principle` → also returns `principles`: `null` (initializing), `{"baseline": "missing"}` (no snapshot yet), or `{"changed": [{"section", "kind", "before", "after"}]}` with `kind` `added`／`removed`／`modified`.
- `python3 <this skill's base directory>/scripts/principle_index.py mark-principles principle` → `{"marked": "principles"}`: snapshots `principles.md` so your own write is not reported as a manual edit next time.
- `mark`／`forget` for reference files: [initialization.md](initialization.md) `Commands`.

## Rules

- Never write `principles.md` or run `mark`／`forget` before the user agrees to that change, except where Entry E3 says to only inform.
- After every write to `principles.md`, run `mark-principles` before your next message.
- A rule for one client or one quote only (a discount, a surcharge, a special term, a `[假設]`) is not a principle: never propose it, even when it repeats.
- Never invent a price; compute every changed amount with a program (quote-common Rule 4). Move, merge or recompute existing rules from the user, their files or the principles.
- Draft new clause wording only when the user explicitly asks. Use their service context, label the exact wording `[AI 擬]` in the Step B proposal, and save only the wording they approve through Step C. Until then, keep it in the proposal message, outside `principles.md` and the draft. A missing category or a request to review existing terms does not authorize drafting.
- Read only `principles.md` and its section 7 index; open a reference file only when the index shows it bears on this change. The one exception: in Entry E1, read directly a new file the user explicitly hands over (by name or attachment).
- Any failed command, read or write → [initialization.md](initialization.md) `Failure recovery`.

## Entry E1
- Not quoting: the user asks, in any wording, to add, change or remove a principle, price, hour, term, template or reference file.
- Run Steps A–D. Keep the list of values written (section or file, old → new) for Step E. End without starting a quote unless the user asks for one; Step E waits until quote-common has picked a draft.

## Entry E2
- Mid-quote, the user wants something kept for future quotes (「寫入原則」「以後都這樣」「存回原則」 or any wording meaning the same).
- Only-this-time wording (「這次」「這個客戶」) is not E2: handle it in the draft only, by the current step's rules.
- Pause the current step. Run Steps A–D.
- On return, in the same turn as the write:
  - Add `[已寫入原則] <the rule>` to the draft's 待確認清單.
  - Update every draft value the new rule changes by quote-common's rules (依據 names the new rule), and run `check`.
  - Resume the paused step.

## Entry E3
- From `SKILL.md` Step 0: `scan` shows `new`／`changed`／`deleted` reference files, or `principles` is `{"baseline": "missing"}` or has a non-empty `changed`.
- Route:
  ```
  changes detected at the start of a quote
   ├─ only principles = baseline: missing → run mark-principles, say nothing, continue
   ├─ only principles.md edited, no conflict and no linked impact
   │    → one sentence naming the changed sections, run mark-principles, continue
   └─ any reference file new／changed／deleted, or a conflict or linked impact
        → one message: file summaries (initialization Step 2 shape) + section 7 rows
          + conflicts + linked changes  [gate: end the turn]
         ├─ all／some agreed → write and acknowledge only the agreed changes; keep the rest pending → continue
         ├─ change it → revise the proposal, back to the gate
         └─ declined → keep the user's own edits and write no principle or index-row change
              ├─ a required file summary is unconfirmed → no mark／forget／mark-principles; remind next time
              ├─ summaries confirmed or none required, only linked changes declined → mark confirmed files, if any, + mark-principles
              └─ index-row removal also declined → no forget; keep the deleted file pending for next time
              → continue
  ```
- New or changed reference files always need the user to confirm the file summary; put it in the gate message with any principle changes, and run `mark` on a file only after that confirmation. A corrected summary → revise it and return to the gate.
- Treat summary confirmation, principle/index-row edits, and deletion acknowledgement as separate decisions within the same gate. Confirmation of a summary alone authorizes `mark` and the snapshot, not a section 7 row or any other principle edit. A bare decline does not confirm the summary. For a declined deletion with no agreed write, leave the snapshot unchanged as well.
- The user explicitly asks to restore a manually edited line → restore only that selected line from the `before` text, keep all other edits, and show the exact change before writing. Declining a linked proposal preserves the source edit: 「模板不用改，維持 25,000」 keeps the template at 25,000 and the manually edited source price at 28,000; it does not authorize restoring the source price.
- Deleted reference files: list them with their section 7 row removal in the same proposal; run `forget` after the user agrees.
- Keep the list of values that changed (section or file, old → new) for Step E, then continue to `SKILL.md` Step 1. Do not pick or open a draft here; quote-common's normal draft selection runs first.

## Entry E4
- From [quote-output.md](quote-output.md), in the same turn the draft became 已輸出.
- Candidates, only these:
  - An amount or hour the user confirmed in this quote that the principles lack (依據 marked `AI 估`, or given by the user).
  - A term the user gave and wanted for future quotes that is not yet in the principles.
  - The whole quote as a 3.3 template, when it is complete and the principles hold no template like it.
- Never a candidate: anything in 待確認清單 marked `[已寫入原則]` or `[UF-06 不寫回]`; anything for this client only; any `[假設]`.
- No candidate → say nothing about principles; the turn ends with the output report.
- Candidates → Step B in the same message as the output report.
- Each candidate the user declines → add `[UF-06 不寫回] <內容>` to the draft's 待確認清單 (a `-R2` copy keeps it, so it is never asked again).

## Steps

### Step A｜Collect

- Use the `principles.md` you already read and its section 7 index. For E3, read only the changed or new reference files and summarize them in the [initialization.md](initialization.md) Step 2 shape.
- E1 with a new file the user handed over: read it directly and summarize it in the same Step 2 shape. The Step B proposal includes that summary, keeping a copy in `principle/references/` under its own name, and its section 7 row.

### Step B｜Propose (one message)

- Where it goes: the section of `principles.md`, or `references/` plus a section 7 row. If unsure, give your suggestion and why.
- Conflicts: both sides and what each changes, numbered; the user picks a side for each.
- Similar rules that could merge: the merged wording.
- Linked impacts: every other place that must change with it, as 「區塊：舊 → 新」.
- End with: 全部同意、部分同意、要改，還是不同意？ When the proposal has a conflict, add: 「有衝突的請一併說選哪一邊。」 End the turn. Write nothing and run no `mark` in this turn.

### Step C｜Write

- An agreement (全部同意 or 部分同意) that leaves any conflict without a chosen side is not yet an answer for that conflict: write nothing, ask only the open conflicts (「衝突 N：選 A 還是 B？」), and end the turn. Never pick a side for the user. After the user picks, write everything agreed in one write.
- Write only what the user agreed to. Keep the status line `已確認` and set 最後確認 to now (the time command in [quote-common.md](quote-common.md) `Commands`).
- Reference files: `mark` (new or changed), `forget` (deleted).
- An E1 new file whose summary the user confirmed: copy it into `principle/references/` with `python3 -c "import shutil,sys; shutil.copyfileobj(open(sys.argv[1],'rb'), open(sys.argv[2],'xb'))" <file> principle/references/<name>` (the original stays where it is; `xb` refuses to overwrite). A file with that name already there → ask for another name. An attachment with no file on disk → ask the user to put the file into `principle/references/` themselves, then `scan` and `mark` it. Then `mark` it and write its section 7 row. Reading the file alone does not finish this change.
- Always finish with `mark-principles`.
- Declined → write nothing (E3: see its route).

### Step D｜Return

Return to the entry that sent you here.

### Step E｜The quote in progress

- Entered from [quote-common.md](quote-common.md) `Find and route` Step 3, after the draft is picked, when a principle change was written or detected earlier in this session (including an E3 manual edit the user kept). Uses the changed values kept by Entry E1 or E3.
- Only when that picked draft is 第一階段討論中, 第二階段討論中 or 已確認, and some of its rows used a value that changed. Check only that one draft; never open other drafts to look for impacts. No affected row → say nothing and return.
- One message lists every affected row as 「項目：舊 → 新」 (new amounts from a program) and asks, for each row, whether to update it or keep the old value. Recalculate nothing yet; end the turn.
- On the reply: update the chosen rows by quote-common's rules and run `check`; for each row kept, add `[保留舊值] <項目>` to 待確認清單 and never raise it again.
- Never touch an 已輸出 draft; a change there goes through quote-common `Revision`.
