# alma

我自己寫程式和 code review 用的 Claude Code plugin。寫和審用同一套原則：review 時抓的問題，寫的時候就先避開。

## 安裝

```
/plugin marketplace add escc1122/claude
/plugin install alma@escc1122
```

安裝時選 user scope，所有專案都能用。裝完開一個新 session 才會生效。

如果專案裡還有舊的 `.claude/commands/alma/review-mr.md`，請移走。它跟 plugin 的 `/alma:review-mr` 同名，會分不清叫到哪一份。

## 更新

第三方 marketplace 預設不自動更新，要手動跑：

```bash
claude plugin update alma@escc1122
```

plugin 沒寫死版號，每次更新都會拿到最新的 commit。也可以在 `/plugin` 的 marketplaces 分頁替 `escc1122` 開啟自動更新。

## 內容

- `/alma:pm [主題]`：以專案管理者的立場釐清需求。猜得出方向就先給草稿（你提的和它建議補充的分兩段），再一起討論、指出衝突與風險，不改程式；需求確認後寫進專案的 `docs/requirements.md`，再問你要直接交給工程師，還是先找 `/alma:sa` 談設計。只能手動叫用。
- `/alma:sa [功能]`：以系統分析師的立場談系統設計：讓程式簡單、不過度設計、符合需求與專案既有架構。設計圖預設發成網頁版（Artifact）方便討論。確認後寫進 `docs/design.md`，交給工程師。可以接在 pm 後面，也可以直接叫。只能手動叫用。
- `alma:handoff`：pm 和 sa 共用的交辦與 review 步驟：交給工程師子代理實作、review 人員審查，程式問題最多來回 2 輪，需求或設計的質疑和談不攏的攤給你拍板。不出現在 `/` 選單。
- `/alma:code <任務>`：以接到需求的資深工程師身分寫程式。先判斷是新功能、修 bug 還是重構，再照對應流程做（`skills/code/feature.md`、`bugfix.md`、`refactor.md`），交付前給 review 人員審一次。可以手動叫用；對話中要開始寫或改程式時，模型也會自己載入。直接叫它，代表你直接跟工程師合作。
- `alma:engineer`（子代理，Sonnet）：只由 pm 或 sa 交辦的工程師，預先載入 code 與 principles。不能跟你對話，要你確認的設計或對需求的質疑會停下來交回，由交辦方轉給你。
- `alma:reviewer`（子代理，Fable，沒有修改檔案的工具）：review 人員，做 QA 加 code review，對照需求（與設計檔）驗收，用 principles 與 testing 的「審」檢查 diff。
- `/alma:review-mr <MR 編號>`：review 一張 GitLab MR，從需求推、先討論設計再看 bug。
- `/alma:reflect [主題]`：回頭整理累積的教訓。讀專案 memory 的教訓與 feedback（本機有 `~/.alma-feedback/` 時也讀裡面的事件紀錄），對照 plugin 文件，提出新增、合併、刪除的建議；plugin 文件只提案不改。建議每月或每 10 張 MR 跑一次。只能手動叫用。
- `alma:principles`：code、sa、review-mr 和兩個子代理共用的工程原則，review-mr 只放 review 專屬的部分。
- `alma:testing`：寫測試與審測試的規則（測什麼、單元測試與外層測試怎麼分、註解怎麼寫）。code 的新功能與修 bug 流程在實作前載入（重構動到測試檔時才載入），review-mr 在 diff 有測試檔或改了行為卻沒附測試時載入，review 人員子代理預先載入。
- 溝通規則（`rules/communication.md`）：每個 session 開始時由 hook 自動載入，新 session、`/clear`、壓縮後都會。電腦上已經有 `~/.alma-feedback/` 資料夾時，照著 alma 的 skill 做卻被糾正、違反溝通規則被糾正，或使用者要求留給 alma 參考，會把事件經過寫進去給 `/alma:reflect` 整理；沒有這個資料夾就不會寫，也不會建立。
- `backup/`：大改前的舊版 review-mr，plugin 不會載入。

## 成本

- 每個 session 固定多佔約 1k token（依 `claude plugin details` 的 Always-on 估算，指令、skill 與子代理的說明；溝通規則由 hook 載入，details 標為不計，另約 800 字）。
- 叫用時才載入的部分（依 `claude plugin details` 的 on-invoke 估算）：review-mr 約 3.8k token（入口檔；各階段檔進到該階段才讀，另計）；principles 約 3.3k；testing 約 1.3k；reflect 約 2.1k；code 約 1.8k；pm 約 0.9k、sa 約 1.1k，兩者交辦時再載入 handoff 約 1.1k；兩個子代理本身約 0.5k（reviewer）與 0.1k（engineer），engineer 預先載入 code、principles；reviewer 預先載入 principles、testing。reflect 另外會讀 memory，建議交給子代理跑。

## 設定

### GitLab（review-mr 用）

建議寫在專案的 `.claude/settings.local.json`，不會進 git：

```json
{
  "env": {
    "GITLAB_URL": "https://gitlab.example.com",
    "GITLAB_PROJECT_ID": "123"
  }
}
```

也可以用 shell 的 `export`。查 MR 和發 comment 都用 `skills/review-mr/scripts/` 的腳本，token 從 `git credential fill` 取，取不到再讀 `GITLAB_TOKEN`。兩個環境變數都沒設時，它會去查 Claude Code 替這個專案記的 auto-memory（`MEMORY.md`），再沒有就直接問你。

### 溝通規則

裝好就生效，不用另外設定。hook 沒辦法單獨關掉，不想要就在 `/plugin` 停用整個 plugin。想改內容的話，fork 這個 repo 改 `rules/communication.md`，不要改安裝後的快取，下次更新會被蓋掉。

## 適用範圍

- 全部用繁體中文。
- `review-mr` 綁 GitLab；讀需求那步預設有 Jira，沒有也能跑，只是目標會標成推測。

## 維護

給改這個 repo 的人：

- 在 repo 裡開 Claude Code 會自動載入 `.claude/CLAUDE.md`，裡面有 push 前要檢查什麼、什麼時候要做多模型對抗分析。
- `scripts/check.sh` 檢查 plugin 格式和元件載入，加 `--live` 會另外確認溝通規則真的被載入。
- 啟用 push 前自動檢查：`git config core.hooksPath scripts/git-hooks`。

## License

MIT
