# 維護這個 plugin

這份只在這個 repo 裡改 plugin 時載入，不是 plugin 內容。

## push 前

- 一律跑 `scripts/check.sh`（pre-push hook 會自動跑；新 clone 要先 `git config core.hooksPath scripts/git-hooks`）。改到 hook 或 `rules/` 時加 `--live`。
- 改到 `.claude/rules/` 的規範時，跑 `python3 evals/skill-authoring/run.py`（見 `evals/README.md`）。
- Claude 讀過這次要推的 diff 與 commit 作者／訊息，確認兩件事再推：
  1. 沒有公司資訊：公司網域、內部帳號、單號、同事名、MR 編號。
  2. 例子只用一般程式術語：可以舉例，但不能出現公司系統真實的方法名、欄位名、模組名或內部自創詞。用通用名稱改寫過的例子（例如 `sync_batch_status`、`rowcount`）可以留。

## 什麼時候加做對抗分析

做：

- 改結構：搬移或合併原則、改流程的步驟順序、新增指令或 skill。
- 新增或改寫原則內容。最容易混進「Claude 覺得對、但使用者沒說過」的東西。
- 一次改很多檔案，怕前後對不上。

不用做：改錯字、調措辭、改 README，跑完 `scripts/check.sh` 就可以推。

## 對抗分析怎麼做

1. 並行開兩個子代理：Fable 和 Sonnet，給一樣的中立材料（diff 範圍、需求目標、要對照的原始素材）。
2. 不給它們我的結論、討論過程或 memory，prompt 裡寫明「不要讀 memory 目錄或舊 session 紀錄」、「只讀不改」。
3. 要它們每點附證據（`檔案:行號`、指令輸出、文件網址＋原文），沒證據的標「推測」。
4. 回來三方對帳：兩邊都提的、只一邊提的、我不同意的分開列。每條新主張我都回檔案驗證後才採計，並明講哪些推翻了我原本的判斷。

## 結構

- `skills/principles`：寫與審共用的工程原則。其他檔案用條目標題引用，不用編號，也不重複抄內容。
- `skills/review-mr`：review 流程與 review 專屬姿態。`SKILL.md` 是入口（核心原則、回應格式、Phase 4），`requirements.md`／`design.md`／`code-review.md`／`publish.md` 是各階段，`scripts/` 放打 GitLab API 的腳本。
- 改任何 skill 的原則或流程前，過 `skills/reflect/SKILL.md` 的「評估六問」。
- `skills/code`：寫程式流程，可手動叫用，要寫或改程式時模型也會自己觸發。`SKILL.md` 是入口（需求、判斷類型、共用收尾），`feature.md`／`bugfix.md`／`refactor.md` 是各類型的流程，共用內容只放入口。
- `skills/pm`：專案管理者，釐清需求、寫需求檔、安排工程師與 review 人員，只能手動叫用，跑在主對話（子代理不能跟使用者對話）。
- `agents/engineer.md`、`agents/reviewer.md`：pm 交辦的工程師（sonnet）與 review 人員（fable）。角色分開模型，質疑才獨立。skill 用 `skills` 欄位預先載入；設了 `disable-model-invocation` 的 skill（例如 review-mr）不能預先載入，所以 reviewer 只載入 principles。子代理不能再開子代理，pm 流程的 review 由主對話安排。`skills` 欄位要寫帶 plugin 名的 `alma:code`。實測預先載入要用真的子代理叫用（例如叫一個 haiku 主對話用 Agent 工具叫 `alma:engineer`），`claude --agent alma:engineer` 把它當主對話跑時不會預先載入。
- `skills/reflect`：回頭整理教訓，plugin 文件只提案不改，只能手動叫用。
- `rules/communication.md` + `hooks/hooks.json`：溝通規則，每個 session 自動載入。
- `backup/`：大改前的舊版，plugin 不載入。

## plugin 與專案 memory 的分工

- plugin（各專案共用）放 review 流程、review 專屬姿態、寫與審共用的工程原則；principles 和 review-mr 不重複寫，用條目標題引用。兩邊都可以放任何專案都認得的通用例子（例如「已統一用驗證框架，卻手寫型別檢查」）。
- 各專案 memory 放該 repo 的具體案例（實際 MR、檔案、欄位），每條標注它校準哪條原則。通用原則不在 memory 複製。
- 判斷例子放哪：別的專案看得懂嗎？看得懂放 plugin，只有這個 repo 懂放 memory。
- 改名原則時只同步當前專案的 memory，其他專案的標籤可能失聯，這是已知取捨。所以 memory 的案例要能自己讀懂，原則名標籤只當參考。

## 待辦

- 系統分析師角色（使用者 2027-01-01 提出，排在 pm／engineer／reviewer 這一輪之後談）：在主對話跟使用者談系統設計，產出設計檔，工程師照需求檔加設計檔實作。要先劃清它跟 `alma:code` 設計步驟的界線，並確認主對話 skill 能不能換模型。
