# Quotation Agent｜個人化 AI 報價助理

從模糊的客戶需求到可交付的正式報價單，由 AI Agent 依照你自己的報價原則完成規劃，關鍵決策由你確認。

採用 [Agent Skills](https://agentskills.io) 開放標準，支援 Agent Skills 的 AI 工具都能安裝，例如 Claude Code；使用雲端或地端模型皆可。工具需要能讀寫本機檔案，並執行 Python 3 程式。

依所用工具的方式安裝整個資料夾，以 Claude Code 為例，放入 `~/.claude/skills/quotation-agent/`：

```bash
git clone https://github.com/lisachen-ai/Quotation-Agent.git ~/.claude/skills/quotation-agent
cd ~/.claude/skills/quotation-agent
```

接著在專案資料夾內安裝 Excel 輸出套件：

```bash
python3 -m pip install -r requirements.txt
```

輸入「幫我報價」即可開始。Google Sheets 輸出為選用。

> **非官方聲明**：獨立專案，與 Anthropic、OpenAI、Google、Microsoft 無隸屬或背書關係；產品名稱屬各自權利人所有。本專案採 [MIT 授權](#授權)。

## 為什麼需要它

讓 LLM 寫出一份看似完整的報價並不難，難的是每次都可靠到能對外交付。Quotation Agent 以實際執行為前提，處理四個問題：

- **穩定性**：LLM 可能替缺少的項目補上看似合理的價格。這裡的每筆金額都必須有依據，未經確認或未通過檢核的草稿無法產出報價單。
- **成本控制**：規則依階段載入，參考資料只重讀有異動的檔案；計算與排版交給程式，不消耗模型推理。
- **執行時間**：Agent 先提出完整方案，再針對缺口提問，範圍階段每輪最多 3 題、最多兩輪；報價原則已有的資訊不重複詢問。
- **知識延續**：決策與進度保存在草稿中，更換對話也能接續；新規則經同意後納入知識庫，供下次使用。

## 功能總覽

| 功能 | 說明 |
|---|---|
| **個人化報價知識庫** | 從舊報價單、價目表、合約或口述經驗萃取定價規則，標示來源與衝突 |
| **智慧需求收斂與報價規劃** | 拆解客戶需求，提出範圍、交付項目、驗收標準與報價策略，逐項定價並附依據 |
| **自動化報價單生成** | 計算稅額與分期，通過檢核後產出 Excel 或 Google Sheets 正式報價單 |
| **持續學習循環** | 辨識報價中值得保留的新規則，檢查衝突與連動影響，經確認後更新知識庫 |

## 使用方式

### 首次使用：建立報價原則

提供舊報價單、價目表或合約，也可以直接口述計價方式。Agent 會整理成一份報價原則，指出資料之間的衝突，只追問缺少的部分，由你確認後啟用。

### 每次報價：以影像製作為例

以下為虛構的示範案例。

```text
幫我報價。客戶是宜蘭的農場，2 月開放體驗園區，需要官網形象片和 IG 短影音，
也想要限時動態版本和開幕直播。要拍日出和空拍，預算約 16–17 萬，1/20 前交片。
```

| 階段 | Agent 的處理 | 你的決定 |
|---|---|---|
| 收斂範圍 | 列出交付項目與驗收標準；依服務限制，將開幕直播列為不做；建議以組合方案取代分開計價 | 確認範圍與策略 |
| 逐項定價 | 依報價原則列出金額與依據；IG 限時動態查無價格，停下來詢問 | 提供每支 2,000 元，確認金額 |
| 整理報價單 | 帶入付款條件與條款，由程式計算稅額與總價 | 確認整份內容 |
| 交付與累積 | 通過檢核後產出 Excel，並提議保留限時動態的價格 | 同意納入報價原則 |

成果是一份含稅 167,370 元的正式報價單，以及一份保留所有依據的內部草稿。計價依據與議價底線只留在草稿，不會出現在客戶的報價單上。

中途離開時，回來輸入「繼續」，Agent 會依草稿狀態接續。

## 運作流程

```mermaid
flowchart TD
    START(["開始"])
    IN[/"客戶需求、會議紀錄"/]
    CHK["檢查報價知識庫狀態"]
    D1{"首次使用或<br>資料異動？"}
    EX["萃取規則、比對衝突"]
    H0{"人工確認<br>報價原則"}
    KB[("報價知識庫")]
    SC["收斂範圍、選擇報價策略"]
    H1{"人工確認<br>範圍"}
    PR["逐項定價並標示依據<br>缺價即詢問"]
    H2{"人工確認<br>金額"}
    FN["整理付款與條款"]
    H3{"人工確認<br>整份報價"}
    GEN["計算、檢核"]
    V{"檢核通過？"}
    OUT[/"正式報價單<br>Excel／Google Sheets"/]
    L{"有值得保留的<br>新規則？"}
    H4{"人工確認<br>知識更新"}
    END(["結束"])

    START --> IN --> CHK --> D1
    D1 -->|是| EX --> H0
    H0 -->|修訂| EX
    H0 -->|同意| KB
    KB --> SC
    D1 -->|否| SC
    SC --> H1
    H1 -->|修訂| SC
    H1 -->|同意| PR
    KB -.->|定價依據| PR
    PR --> H2
    H2 -->|修訂| PR
    H2 -->|同意| FN
    FN --> H3
    H3 -->|修訂| FN
    H3 -->|同意| GEN
    GEN --> V
    V -->|否，退回修正| FN
    V -->|是| OUT
    OUT --> L
    L -->|否| END
    L -->|是| H4
    H4 -->|不保留| END
    H4 -.->|同意，供下次報價使用| KB

    classDef ai fill:#E3EDFD,stroke:#2F7DE1,color:#14205A
    classDef human fill:#FEE9E5,stroke:#C8692B,color:#14205A
    classDef tool fill:#EFF6EA,stroke:#2E9E3F,color:#14205A
    classDef data fill:#FEF5C8,stroke:#B7791F,color:#14205A
    classDef io fill:#FFFFFF,stroke:#6B7280,color:#14205A
    class D1,EX,SC,PR,FN,L ai
    class H0,H1,H2,H3,H4 human
    class CHK,GEN,V tool
    class KB data
    class START,IN,OUT,END io
```

藍色為 AI 自主判斷與規劃，橘色為人工決策，綠色為程式執行，黃色為知識資料。菱形代表判斷或確認點。

## AI、人與程式的分工

| 角色 | 負責 | 為什麼這樣安排 |
|---|---|---|
| **AI** | 理解需求、規劃方案、辨識缺口與衝突 | 每個需求都不同，需要理解與推理，無法以固定規則涵蓋 |
| **人** | 確認範圍、金額、整份報價與知識更新 | 報價是對客戶的承諾，商業判斷與責任由人承擔 |
| **程式** | 計算、檢核、產生文件 | 相同輸入必須得到相同結果，不依賴模型每次的表現 |

**AI 的自主性**在於依情境決定下一步，而不是執行固定腳本：

- 依使用者意圖與草稿狀態，選擇建立知識庫、開始新報價、接續草稿或修訂舊報價。
- 判斷適合沿用既有方案組合，或逐項計價。
- 依需求的模糊程度與金額風險，決定要問什麼、問幾題，其餘先提出建議並標示為假設。
- 主動指出需求與報價原則的衝突、規則異動的連動影響，以及值得保留的新規則。

**人工確認（Human-in-the-loop）**只放在錯誤會往後擴散的位置：

| 確認點 | 避免的風險 |
|---|---|
| 範圍 | 範圍有誤，後續定價全部重來 |
| 金額 | 不合理的價格進入正式報價 |
| 整份報價 | 付款、條款或客戶資料有誤就對外送出 |
| 知識更新 | 單一案件的例外，變成之後每份報價的規則 |

## 設計取捨

| 選擇 | 取捨 | 換來的結果 |
|---|---|---|
| 缺價時詢問；工時由 AI 估算時會標示，並請你確認 | 多一次往返 | **穩定**：每筆金額都可追溯，抑制定價幻覺 |
| 規則依階段載入，不一次讀完 | 規則需拆分維護 | **成本與時間**：每個階段只處理當下需要的內容 |
| 知識經同意才更新，不自動學習 | 多一次確認 | **持續學習**：知識庫會成長，但不受單次例外影響 |

## 專案結構

```text
quotation-agent/
├── SKILL.md                     入口：檢查報價原則，判斷該走哪一條流程
├── references/                  AI 的工作規則，依階段載入
│   ├── initialization.md        首次使用，建立報價原則
│   ├── quote-common.md          報價共用規則、草稿的建立與接續
│   ├── quote-scope.md           第一階段：範圍與金額
│   ├── quote-finalize.md        第二階段：付款、條款與整份確認
│   ├── quote-output.md          產出報價單
│   ├── principle-update.md      更新報價原則，檢查衝突與連動影響
│   └── sheets-setup.md          引導設定 Google Sheets
├── scripts/                     結果必須固定的工作
│   ├── principle_index.py       偵測報價原則與參考資料的異動
│   ├── quote_draft.py           讀取並檢核草稿
│   ├── quote_calc.py            計算總價、稅額與分期
│   ├── quote_constants.py       集中管理稅率、門檻與版面數值
│   ├── quote_layout.py          Excel 與 Google Sheets 共用的版面
│   ├── generate_quotation.py    產檔入口，含 Google Sheets 輸出
│   ├── render_xlsx.py           產生 Excel
│   └── sheets_connect.py        管理與檢查 Google Sheets 連線
├── templates/                   報價原則與草稿的起始範本
├── requirements.txt             Excel 輸出所需套件
└── requirements-sheets.txt      Google Sheets 輸出所需套件
```

需要理解與判斷的工作寫成 AI 規則，結果必須每次一致的工作交給程式。輸入「幫我報價」後，會依序經過：

1. `SKILL.md` 呼叫 `principle_index.py`，確認報價原則是否為最新。
2. `quote-common.md` 建立草稿，或接續未完成的草稿。
3. `quote-scope.md` 收斂範圍並逐項定價；每次寫入草稿後，由 `quote_draft.py` 檢核。
4. `quote-finalize.md` 補齊付款與條款，由 `quote_calc.py` 計算分期與總價。
5. `quote-output.md` 呼叫 `generate_quotation.py`，產出正式報價單。
6. `principle-update.md` 整理值得保留的新規則，經同意後寫回。

## 資料、安全與適用範圍

- **資料位置**：報價原則存放於你專案目錄的 `principle/`，草稿與報價單存放於 `output/`，與本專案分開。使用時，相關內容會由你所使用的 AI 服務處理。
- **連線金鑰**：Google Sheets 的金鑰由本機程式讀取，工作規則禁止 AI 開啟金鑰檔，也不會要求你貼到對話中。
- **適用範圍**：台灣的專案型服務，支援個人勞務報酬與公司行號報價。
- **稅務資訊**：稅額與扣繳提醒僅供參考，正式送出前請自行核對報價內容。

## 授權
本專案採用 [MIT License](LICENSE)。

## 作者
陳心怡 Lisa Chen｜[作品集](https://www.chylisa.com)｜[English Portfolio](https://www.chylisa.com/en)

