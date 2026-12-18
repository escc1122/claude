# Phase 1：取得 MR 資訊與需求

進到這一步時，把清單複製進回覆，做完一項勾一項。

```
- [ ] 執行 mr_info.sh 取得 source branch、diff 範圍與 MR 描述
- [ ] git fetch，確認工作區沒有會被覆蓋的修改，切到 source branch
- [ ] 用 base_sha..head_sha 看 log 與 diff --stat（完整 diff 留到 Phase 2）
- [ ] 讀 Jira 本單、父單、前後子單，分出人做的決定與 AI 寫的推論
- [ ] 寫出目標與來源；沒有需求來源就標「推測」
```

1. 執行本 skill 目錄下的 `scripts/mr_info.sh <MR 編號>`，取得 source branch、`diff_refs`（`base_sha`、`head_sha`），最後一段是 MR 描述（後面對帳作者的取捨要用，留著別丟）。腳本失敗時照它印的訊息處理：退出碼 2 補參數或設定、3 請使用者設定 token、4 看 GitLab 回的錯誤、5 網路連不上、6 回應看不懂。腳本讀環境變數 `GITLAB_URL`、`GITLAB_PROJECT_ID`；沒設就查 Claude Code 的專案 auto-memory `MEMORY.md`，在指令前帶上（`GITLAB_URL=… GITLAB_PROJECT_ID=… <本 skill 目錄>/scripts/mr_info.sh …`）；都沒有就問使用者，別猜。
2. `git fetch origin` 確保最新。
3. **切換到 MR 的 source branch**（`git checkout`／`git switch <source_branch>`）：讓後續 `Read`／`grep -n` 直接對到真實檔案與**真實行號**，不必逐檔 `git show origin/<branch>:<file>`。
   - **防呆**：切換前先看 `git status`，只有**已追蹤檔的未提交修改**（會被 checkout 覆蓋／衝突的那種）才**先提醒使用者、別硬切**；純 untracked 檔（如 `??` 新目錄）不擋 checkout，放行即可。
   - checkout 後仍用 `base_sha..head_sha` 界定 diff 範圍（分支 HEAD 不影響 diff 範圍的正確性）；review 完不必主動切回原分支，除非使用者要求。
4. 用 `base_sha..head_sha` 界定範圍（**不要用 `origin/main...origin/<branch>`，main 可能已前進、會混入不屬於此 MR 的變更**）：這一步只看 `git log --oneline`、`git diff --stat`，完整 `git diff` 留到讀完需求之後（Phase 2）。
5. **先讀需求，寫出目標**：review 要從需求推，不能從實作反推——拿程式碼跟它自己比，只查得出內部矛盾，查不出「有沒有做到該做的事」，跟照實作寫測試是同一個毛病。
   - 用可用的 Jira MCP 工具（例如 `mcp__atlassian__jira_get_issue`）讀**本單、父單、前置／後續子單**，只抽「要做什麼」：目標、人做的決定、驗收條件、已接受的風險。目標常不只一個，漏一個，後面的判斷會整組偏掉。
   - **分辨來源**：人做的決定（標「user 決定」、會議紀錄、需求方原話）才是需求。AI 寫的推論、理由、架構屬於「怎麼做」：看到了也先不採信，跟作者的 Decisions & Tradeoffs 一樣，等 Phase 2 建完模型再回頭當假設對帳。訊號：單的建立時間晚於分支第一個 commit＝回頭補的單；段落結構像 MR 描述＝多半從程式碼產生。判斷不了就標信心，不硬判。
   - **MR 描述**：「程式碼做了什麼」的段落不當量尺，但可拿來對帳——它宣稱的行為跟程式碼不一致處就是 finding 線索。「為什麼、否決過什麼、接受了哪些風險」才有參考價值。
   - **沒有單、單很空、或 Jira 連不上**：從觸發事件（事故、前置單、review 討論）、commit message、MR 標題推目標，並明講「沒有需求來源，目標是推測」。
   - **目標本身也可以質疑**：可能在修症狀不是根因、目標之間互斥、或漏了顯然該顧的面向（如資安）。質疑目標也是 Phase 2 的產出。
