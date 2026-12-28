---
name: quotation-agent
description: >
  Drafts and produces quotations for Traditional Chinese (Taiwan) freelance and
  consulting work from the user's own pricing principles, as Excel by default or
  Google Sheets on request. Use when the user runs /quotation, asks to "generate a
  quotation", "create a quote", "生成報價單", "報價單生成", "幫我報價", gives a
  project brief to price, says 「繼續」 on an unfinished quote, or says a client
  wants to change an issued quote. Also use whenever the user, in any wording,
  wants to add, change or remove their own quoting principles, prices, rates,
  hours, terms, templates or reference material (e.g. 「時薪要調整」「這份新價目表
  收進參考資料」「以後條款都加這一條」), including a market-rate change or a new
  contract or price list to keep for future quotes.
---

# Quotation Agent

Builds one quotation per brief as a draft file (報價建議單) the user confirms in two stages, then renders it for the client. All user-facing text is Traditional Chinese (Taiwan). No emoji (use ※ ◎ ✕ ①②③ •).

Python command: every command in this skill and its references is written with `python3`. On Windows, run `py` in its place with the same arguments; never add a Windows variant elsewhere.

## Step 0｜Principle check

Run this first on every request, from the user's current working directory.

- Run `python3 <this skill's base directory>/scripts/principle_index.py scan principle`.
- If the command exits non-zero, follow [references/initialization.md](references/initialization.md) `Failure recovery`; on 「重試」 or 「好了」, run only this `scan` again and continue Step 0.
- If `unreadable` is non-empty, name those files to the user and say they were skipped.
- Route by `status`:
  - `missing` or `in_progress` → read [references/initialization.md](references/initialization.md) and follow it. Do not start a quote until initialization is complete.
  - `done` with any of `new`, `changed`, `deleted` non-empty, or `principles` is `{"baseline": "missing"}` or has a non-empty `changed` → read [references/principle-update.md](references/principle-update.md) and follow Entry E3; it returns to Step 1.
  - `done` otherwise → go to Step 1.

## Step 1｜Quote

- The user wants to change their principles, not to quote → read [references/principle-update.md](references/principle-update.md) and follow Entry E1.
- The user asks only to check or diagnose the Google Sheets connection, and the message does not ask to produce a quotation → read [references/sheets-setup.md](references/sheets-setup.md) and follow `Diagnosis only`. Do not open quote-common or any draft. Step 0 has already run; its initialization or E3 routes still come first.
- Otherwise, read [references/quote-common.md](references/quote-common.md) and follow it. It finds or creates the draft, routes by its status, and defines source-bound pricing and program calculations in Rule 4 and immediate write validation in Rule 3.
- It sends you on to [quote-scope.md](references/quote-scope.md) (stage 1), [quote-finalize.md](references/quote-finalize.md) (stage 2) or [quote-output.md](references/quote-output.md) (output). Run every script as `python3 <this skill's base directory>/scripts/…`.
