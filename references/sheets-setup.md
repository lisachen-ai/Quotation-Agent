# Google Sheets setup

Walks a non-programmer through first Google Sheets setup or an explicitly requested connection diagnosis/repair, one step per turn. Route by the JSON from `sheets_connect.py check` or the renderer's actual failure. [quote-output.md](quote-output.md) Step 2 sends you here after the user chooses repair, or explicitly asks for diagnosis before output; return there when setup/diagnosis succeeds. `SKILL.md` Step 1 sends you to [Diagnosis only](#diagnosis-only) when the user asks only about the connection; that path never returns to quote-output. Normal output uses no preflight `check`.

Contents: [Commands](#commands) · [Rules](#rules-apply-in-every-step) · [Diagnosis only](#diagnosis-only) · [Routing](#routing) · Steps: [install](#step-installinstall-the-google-connection-package) · [cloud_project](#step-cloud_projectcreate-a-google-cloud-project-and-turn-on-sheets) · [key](#step-keycreate-the-service-account-and-its-key-file) · [sheet](#step-sheetcreate-the-spreadsheet) · [config](#step-configfill-in-the-config-file) · [share](#step-shareshare-the-spreadsheet-with-the-service-account) · [protect](#step-protect) · [Where the config file is](#where-the-config-file-is)

## Commands

- `python3 <this skill's base directory>/scripts/sheets_connect.py check` → one JSON line; exit 0 on success, 1 on failure.
  - Success: `{"ok": true, "service_account_email": <string>}`.
  - Failure: `{"ok": false, "code", "message", "step"}`, plus `service_account_email` (string) only when the key could be read; its absence is not an error.
  - `code` → `step`: `missing_package` → `install`; `no_config`, `config_incomplete`, `key_not_found`, `sheet_not_found`, `cannot_open` → `config`; `key_in_cloud`, `bad_key` → `key`; `api_disabled` → `cloud_project`; `not_shared`, `no_write_access` → `share`; `network`, `unknown` → `retry`. `message` is a fixed zh-TW sentence for that code.
- `python3 <this skill's base directory>/scripts/sheets_connect.py open-config` → the script opens the config file in the user's text editor (creating a two-line blank form if missing) and prints `{"ok": true, "opened": true}`, or `cannot_open`.

## Rules (apply in every step)

- **Secrets stay out of the conversation.** The config file and the key file are read only by the scripts.
  - Never read, print, search for or open any file under `.config/quotation-agent`, any `.env`, or any key `.json`, with any tool or command.
  - Never run `open-config --print`, and never teach it.
  - Never ask for, accept or repeat a sheet URL, sheet ID, key path or key content. The user types them into the editor the script opened, not into the chat.
  - The user pastes a key or its content into the chat → do not store, repeat or use it; say keys must never be pasted into a chat; tell them to treat that key as leaked: delete it (服務帳戶 → 金鑰 tab → 刪除) and redo Step key.
  - The user asks where the config file is → answer with the [location rule](#where-the-config-file-is); run nothing.
- **Plain words.** The user does not write code.
  - Say only where to click, what they will see, and what to do. Never ask them to open Terminal／命令提示字元／PowerShell or type a command.
  - Explain each term in one sentence the first time it appears: 服務帳戶＝給程式用的 Google 機器人帳號；金鑰檔＝證明「這個程式就是那個機器人」的檔案，像鑰匙一樣不能給別人；Google Cloud＝Google 給開發者管理服務的網站。
  - Describe file locations by clicking in Finder／檔案總管, never by path syntax.
- **One step per turn.** Send only the step the current `check` points to (or one group of actions on the same web page), and end it with 「做完回覆：好了」.
- **Ask before acting on the user's computer.** Before installing anything, opening a file, or changing any settings, ask permission in plain words. Declined → guide them in words to do it themselves. `check` needs no permission: it only tests the connection.
- **Leaving is always allowed.** The user says they do not want to set this up now → ask 「改產 Excel 嗎？」 and follow [quote-output.md](quote-output.md) Step 2's Excel branch on yes.

## Diagnosis only

- Entry: `SKILL.md` Step 1, when the user asks only whether the connection works and does not ask to produce a quotation.
- Run `check` once and report its result in plain zh-TW:
  - `"ok": true` → say the connection works. Then end with: 「要產出報價單時跟我說一聲。」
  - A `step` of `retry` → say it is a temporary connection problem, not a settings problem, and they can ask you to check again later. End the turn.
  - Any other code → say what is wrong from its `message`, then ask 「要我一步一步帶你修好嗎？」 and end the turn. Yes → route by [Routing](#routing) with that JSON, with these replacements on this path:
    - A route that returns to quote-output after `"ok": true` (directly or after Step protect) → the `"ok": true` reply above.
    - A later `retry` step → the `retry` reply above, never the quote-output failure choices.
    - The user leaves, or a step offers 「改產 Excel 嗎？」 → do not offer or produce Excel; end with 「要產出報價單時跟我說一聲。」
- On this path, run no renderer, change no draft file or status, and propose no principle change of your own. The user's later request to produce a quotation starts a normal quote request.

## Routing

- On arrival with a renderer error and a setup `step`, use that JSON to route below without repeating a probe. On an explicit diagnosis with no setup step (including `retry`), run `check` once. After every 「好了」 during this setup/repair, run `check` to verify the step and route by its JSON:
  - `"ok": true` → if you walked the user through any step below in this conversation, go to [Step protect](#step-protect); otherwise return to quote-output Step 2.
  - `code` is `no_config`, and you have sent no setup step yet in this conversation → this is the first setup (the packages are already installed, since `check` tests them first): start at Step cloud_project and go in order: cloud_project → key → sheet → config.
  - `code` is `no_config` during a setup you are already guiding → the config file is simply not filled yet: send the next step of that order (Step config once cloud_project, key and sheet are done). Never resend a step the user already finished.
  - Any other code → go straight to the step named by `step`. Open with the `message` from the JSON in your own plain words.
- A `step` of `retry` (`network`, `unknown`) after diagnosis is not a setup problem → return to quote-output Step 2's failure choices (再試一次／修設定／改產 Excel); wait for the answer.

## Steps

### Step install｜Install the Google connection package

- Say the computer is missing a small add-on the skill needs to talk to Google Sheets. Ask: 「要我幫你安裝嗎？只會裝在你自己的帳號底下，不影響其他程式。」 End the turn.
- Yes → run `python3 -m pip install --user -r <this skill's base directory>/requirements-sheets.txt`, then `check`.
  - Refused with `externally-managed-environment` → explain in one sentence that the system protects its own Python, and ask permission to retry with `--user --break-system-packages` added (still installs only into the user's own folder). Run it only on yes.
- No → guide in words: open Terminal (Mac: 啟動台搜尋「終端機」; Windows: 開始選單搜尋「命令提示字元」), paste the install line you give them, press Enter, wait until it stops scrolling, then 「做完回覆：好了」. This is the only step where the user may run a command, and only because they declined your help.

### Step cloud_project｜Create a Google Cloud project and turn on Sheets

- On first setup, open by asking 「你已經有 Google Cloud 專案和服務帳戶的金鑰檔了嗎？」 and end the turn.
  - Both → still send the Sheets API bullet below (it may be off in that project), then go to Step sheet.
  - Only the project → the Sheets API bullet, then Step key.
  - Neither, or unsure → the whole step.
- Open https://console.cloud.google.com/ and sign in with the Google account that owns the sheet.
- Top left, click the project picker → 新增專案 → any name (例：quotation) → 建立. Wait until the top bar shows the new project's name.
- Turn on the one API this skill needs, **Google Sheets API** (Google Drive API is not needed):
  - Open https://console.cloud.google.com/apis/library/sheets.googleapis.com, or click ☰ (top left) → API 和服務 → 程式庫 → search 「Google Sheets API」 → click it.
  - Check the top bar shows the right project, then click 啟用.
  - Done when the page shows 「管理」 or 「API 已啟用」. If it already shows 「管理」, it was on before; nothing to click.
- `api_disabled` sends the user here too: only the Google Sheets API bullet applies.

### Step key｜Create the service account and its key file

- Open https://console.cloud.google.com/iam-admin/serviceaccounts (same project) → 建立服務帳戶 → any name → 建立並繼續 → skip the role → 完成.
- Click the new account → 金鑰 tab → 新增金鑰 → 建立新的金鑰 → JSON → 建立. The browser downloads a `.json` file: that is the key file.
- Move it out of 下載項目 into a folder that does not sync to the cloud: not Google Drive, iCloud Drive, Dropbox or OneDrive (例：在家目錄建一個「金鑰」資料夾). Do not open it or send it to anyone.
- Google refuses to create the key (a company or school account whose organization blocks key creation) → say the account's administrator must allow it, or the user can redo Step cloud_project with a personal Gmail account; then ask 「改產 Excel 嗎？」 for this quote.
- `key_in_cloud` → only the move bullet applies. `bad_key` → delete the old key on the 金鑰 tab, then create a new one as above.

### Step sheet｜Create the spreadsheet

- Open https://sheets.google.com → 空白試算表 → give it a name. Keep the tab open; its address is needed next.
- Share it with the robot now: in Google Cloud open the 服務帳戶 page (https://console.cloud.google.com/iam-admin/serviceaccounts), copy the address in the 電子郵件 column (it ends in `.iam.gserviceaccount.com`; it is an account name, not a secret). In the spreadsheet: top right 共用 → paste it → 編輯者 → untick 通知 → 傳送. Step share catches it later if this is skipped.

### Step config｜Fill in the config file

- Ask 「接下來要填設定檔，我可以幫你把它打開嗎？」 End the turn.
- Yes → run `open-config`. `"opened": true` → say a text window opened with two lines, and the user pastes each value right after its `=`, exactly as copied, with nothing else on the line (quotes or spaces that came with the copy are fine):
  - `SHEET_URL=` → click the spreadsheet tab's address bar, copy the whole address, paste it here.
  - `SERVICE_ACCOUNT_PATH=` → the key file's full location. Mac: select the key file in Finder and press Option+Command+C. Windows: hold Shift, right-click the file, choose「複製為路徑」. Paste it here.
  - Save (Command+S／Ctrl+S) and close the window.
- No, or `cannot_open` → walk them to the file with [the location rule](#where-the-config-file-is), open it with 文字編輯 (Mac) or 記事本 (Windows), then fill it as above.
- `config_incomplete`, `key_not_found` or `sheet_not_found` → name which line the `message` points to, open the file again the same way, and ask them to fix only that line.

### Step share｜Share the spreadsheet with the service account

- Give the `service_account_email` from the JSON verbatim; say it is the robot's account name, not a secret.
- In the spreadsheet, top right 共用 → paste the email → set the permission to 編輯者 → untick 通知 → 傳送.
- `no_write_access` → the email is there but as 檢視者: open 共用 and change it to 編輯者.

<a id="step-protect"></a>

### Step protect｜Offer an extra lock (optional)

- Ask once, in one message with these three parts in order:
  - The question: 「設定完成了。要我幫你多加一層保護，讓 AI 的讀檔工具不能讀設定檔所在的資料夾嗎？」
  - Why, in one sentence: it keeps the sheet address and key location away from AI file-reading tools.
  - The limit, in one sentence: 「這層保護擋得住讀檔工具和 cat 這類指令，擋不住程式自己去開檔；要完全擋住需要沙箱，這個技能不會幫你設定。」
- Never insist; a no, or no answer, goes back to quote-output Step 2.
- Yes → work out which AI tool you are running in from your own environment (your tool names, your settings files). Not sure → ask the user; do not guess.
- Show the exact lines to add, then ask permission to edit. Rules (format verified against official docs on 2026-12-08; check the current docs if the file looks different):
  - Claude Code: in the user settings file `settings.json` in Claude Code's config folder (the folder named by `CLAUDE_CONFIG_DIR` when set, otherwise `.claude` in the home folder), add `"Read(~/.config/quotation-agent/**)"` to the `permissions.deny` list.
  - Codex: in `~/.codex/config.toml`, under the active permission profile (`[permissions.<name>.filesystem]`, where `<name>` is `default_permissions`), add `"~/.config/quotation-agent" = "deny"`. Say this only works while Codex runs sandboxed. No active profile → text guidance only.
  - Any other tool → text guidance only: 「在你的 AI 工具設定裡，禁止讀取家目錄下的 .config/quotation-agent 資料夾」.
- Permission given → copy the settings file to `<file>.bak` first; add only the new line, keep everything else, and skip it if the same rule is already there; then read the file back to confirm it still parses. It does not parse → restore the `.bak` and tell the user.
- Declined → guide them in words to add the same lines themselves.
- Never describe the lock as keeping the files from every AI or program; the limit sentence above is its honest scope.
- Then return to quote-output Step 2.

## Where the config file is

- One per computer, in a hidden folder under the home folder: home → `.config` → `quotation-agent` → `.env`.
- Mac: Finder → 前往 → 個人專屬 (the house icon) → press Command+Shift+. to show hidden folders → `.config` → `quotation-agent` → `.env` → right-click → 打開檔案的應用程式 → 文字編輯.
- Windows: 檔案總管 → 本機 → C: → 使用者 → your name → 檢視 → 顯示 → 隱藏的項目 → `.config` → `quotation-agent` → `.env` → right-click → 開啟檔案 → 記事本.
