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
- `skills/pm`：專案管理者，釐清需求、寫需求檔，只能手動叫用，跑在主對話（子代理不能跟使用者對話）。
- `skills/sa`：系統分析師，談系統設計、寫設計檔，只能手動叫用，跑在主對話，跟 pm 一樣用主對話的模型（使用者要兩者都用強模型；skill 的 `model` 欄位在多輪對話中不保證持續有效，所以不設）。
- `skills/handoff`：pm 與 sa 共用的交辦與 review 步驟。pm、sa 設了 `disable-model-invocation`，彼此無法載入對方，共用段落才拆成這個 `user-invocable: false` 的 skill。
- `agents/engineer.md`、`agents/reviewer.md`：pm 或 sa 經 handoff 交辦的工程師（sonnet）與 review 人員（fable）。角色分開模型，質疑才獨立。skill 用 `skills` 欄位預先載入；設了 `disable-model-invocation` 的 skill（例如 review-mr）不能預先載入，所以 reviewer 只載入 principles 與 testing。子代理不能再開子代理，review 由主對話照 handoff 安排。handoff 沒辦法鎖模型叫用（鎖了 pm、sa 就載入不了），只靠 description 和開頭的檢查擋一般對話誤用。有設計檔時，`alma:code` 流程檔的設計段不重做，界線寫在 `skills/code/SKILL.md` 第 1 步。`skills` 欄位要寫帶 plugin 名的 `alma:code`。實測預先載入要用真的子代理叫用（例如叫一個 haiku 主對話用 Agent 工具叫 `alma:engineer`），`claude --agent alma:engineer` 把它當主對話跑時不會預先載入。
- `skills/testing`：寫測試與審測試的規則（原本在 principles 的〈好的測試〉），只在寫程式或審測試時載入（「不為測試改結構」要在實作前遵守）：`alma:code` 的 feature／bugfix 流程在實作前載入，refactor 要動測試檔時載入，review-mr 在 diff 有測試檔或改了行為卻沒附測試時載入，`agents/reviewer.md` 預先載入。principles 不重複它的內容。
- `skills/reflect`：回頭整理教訓，plugin 文件只提案不改，只能手動叫用。
- `rules/communication.md` + `hooks/hooks.json`：溝通規則，每個 session 自動載入。
- `backup/`：大改前的舊版，plugin 不載入。

## plugin 與專案 memory 的分工

- plugin（各專案共用）放 review 流程、review 專屬姿態、寫與審共用的工程原則；principles 和 review-mr 不重複寫，用條目標題引用。兩邊都可以放任何專案都認得的通用例子（例如「已統一用驗證框架，卻手寫型別檢查」）。
- 各專案 memory 放該 repo 的具體案例（實際 MR、檔案、欄位），每條標注它校準哪條原則。通用原則不在 memory 複製。
- 判斷例子放哪：別的專案看得懂嗎？看得懂放 plugin，只有這個 repo 懂放 memory。
- 本機事件紀錄 `~/.alma-feedback/`：只有維護者的電腦有這個資料夾。各專案 session 依溝通規則「留事件紀錄給 alma」在裡面寫事件經過（只有事實，不含分析），`skills/reflect` 讀它當素材。要改 plugin 時可以先看裡面有沒有相關的事件。裡面是真實專案的經過，內容不可直接貼進 repo，照 reflect〈提案文字的規則〉改寫。
- 改名原則時只同步當前專案的 memory，其他專案的標籤可能失聯，這是已知取捨。所以 memory 的案例要能自己讀懂，原則名標籤只當參考。

## 術語出處

skill 裡用英文術語當錨點時，照 `.claude/rules/skill-authoring.md`「寫法」段，出處記在這裡。

- Behavioral、Structure-insensitive：Test Desiderata，https://testdesiderata.com/（`skills/testing` 這條規則的來源）
- Test via Public APIs、Test State, Not Interactions（另有 brittle test 的說法）：Software Engineering at Google 第 12 章，https://abseil.io/resources/swe-book/html/ch12.html
- Requirements traceability：https://en.wikipedia.org/wiki/Requirements_traceability
- Code coverage：Fowler〈Test Coverage〉，https://martinfowler.com/bliki/TestCoverage.html
- 核心方法才寫單元測試、其他從外層涵蓋（沒有掛錨點，只記背景）：Khorikov〈How to do painless TDD〉，https://enterprisecraftsmanship.com/posts/painless-tdd/
- Test double：Fowler〈Test Double〉，https://martinfowler.com/bliki/TestDouble.html；managed／unmanaged dependency：Khorikov〈When to Mock〉，https://enterprisecraftsmanship.com/posts/when-to-mock/
- Non-deterministic test、Wrap the system clock：Fowler〈Eradicating Non-Determinism in Tests〉，https://martinfowler.com/articles/nonDeterminism.html
