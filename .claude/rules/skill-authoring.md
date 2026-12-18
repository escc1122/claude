---
paths:
  - "skills/**"
---

# 寫 skill 的規範

依據 Anthropic 官方〈Skill authoring best practices〉（platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices），只挑這個 plugin 用得到的。

## 只寫執行時用得到的

- 每段都問：執行這個 skill 的 Claude 本來就知道嗎？不知道、而且這次任務用得到，才寫。
- 寫給維護者的內容（理由、歷史、怎麼維護這份文件）放 `.claude/CLAUDE.md`，不放進 skill。執行時真的會用到的檢查（例如 reflect 提案時要過的評估六問）例外，放在用它的 skill 裡。
- 不寫會過時的條件（某日期以前、某版模型）。舊做法真的要留，放在「舊做法」段。

## 一個 skill 不要裝太多

- `SKILL.md` 是入口：一段話講這個 skill 做什麼，列出流程有哪幾段、每段讀哪個檔。官方硬上限是 500 行，但不要等到快滿才拆。
- 只在某個階段或某種情況才用到的內容，拆成同目錄的附屬檔（例如 `code/` 底下的 `feature.md`／`bugfix.md`／`refactor.md`）。
- 附屬檔一律從 `SKILL.md` 直接指過去，只往下一層。附屬檔不再指向別的附屬檔，否則 Claude 可能只讀一部分。
- 檔名要看得出內容，例如 `publish.md`，不要用 `part2.md`。超過 100 行的附屬檔，開頭放目錄。
- skill 之間只用 skill 名稱或條目標題互相引用，不指到另一個 skill 裡的第幾步或第幾段。被引用的 skill 這次不一定有載入，Claude 會找不到。

## 每個流程附一份短清單

- 多步驟的流程，每個階段檔開頭放一份清單，只列步驟和關卡，五到七項，細節寫在清單下面的步驟裡。
- 清單上方寫：「進到這一步時，把清單複製進回覆，做完一項勾一項。」不要靠 todo 工具，新模型預設沒有。
- 不要把整份規則塞成一張大清單。清單太長就代表這個階段該拆了。
- 清單印在回覆裡是刻意的，回應格式要明寫這是例外，不算版面雜訊。

## 容易出錯的操作寫成腳本

- 每次都要做得一模一樣的操作（打 API、組 JSON、發布），寫成 skill 目錄下 `scripts/` 的腳本，指示寫「執行 `scripts/xxx.sh`」，不要在 markdown 裡放範本讓 Claude 每次照抄。
- 腳本自己處理錯誤，失敗時印出讀得懂的訊息，不丟給 Claude 收拾。寫死的數字要附理由。
- 要靠判斷的事才用文字指示。一件事給一個預設做法，例外再另外講，不要列一串選項讓 Claude 挑。

## description 與名稱

- description 寫「做什麼」加「什麼時候用」，把使用者會說的關鍵字寫進去。Claude 靠這段決定要不要載入。
- 只該由使用者叫用的（會發布、會寫外部系統），加 `disable-model-invocation: true`。
- name 只用小寫英文、數字、連字號，看得出在做什麼。避免 `helper`、`utils`、`tools` 這種籠統、看不出做什麼的字。

## 寫法

- 同一個東西整個 plugin 只用一個詞，中英文說法也不要混用。
- 範例用具體的情境，不寫抽象描述。範例不能有公司資訊（見 `.claude/CLAUDE.md`）。
- 依賴特定 MCP 工具時寫完整工具名稱。

## 改完之後

- 跑 `scripts/check.sh`。
- 改了 review 流程，而且本機有考題的話（例如某專案的 `.claude/evals/review-mr/run.py`），跑一次，比對改之前的結果。
- 實際用的時候注意 Claude 怎麼讀這個 skill：該讀的檔沒讀，代表指向不夠明顯；每次都讀同一個附屬檔，代表它該併回 `SKILL.md`；從沒讀過的檔，可能根本不需要。
