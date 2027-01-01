# 考題（evals）

改了 plugin 的規範或流程之後，用來確認舊的效果沒有被改壞。做法參考 Anthropic〈Skill authoring best practices〉的「Build evaluations first」。

每次考試開兩個全新的 Claude：一個照題目作答，另一個拿及格條件逐條評分。兩個都不載入已安裝的 alma、不載入 MCP，考試的那個只有唯讀工具。

## 有哪些考題

| 考題 | 考什麼 | 放哪裡 |
|---|---|---|
| `skill-authoring` | `.claude/rules/skill-authoring.md` 這份規範，能不能抓出 skill 檔案裡已知的問題 | 這個 repo 的 `evals/skill-authoring/` |
| review-mr | review 流程能不能抓到過去真的漏過的 bug | 使用它的專案本機（例如 `.claude/evals/review-mr/`），不進這個 repo |

review-mr 的考題輸入是公司程式碼，所以不能放在這個公開 repo。

## 什麼時候跑

- 改了 `.claude/rules/` 底下的規範：跑 `skill-authoring`。
- 改了 review-mr 的流程：在有考題的專案跑 review-mr 的考題。
- 新增或改寫規範後覺得哪裡怪，也可以先跑一次看結果。

## 怎麼跑

```bash
python3 evals/skill-authoring/run.py                 # 預設 sonnet 考、opus 評
python3 evals/skill-authoring/run.py --model haiku   # 換考試模型
```

終端機會印出每題及不及格，不及格時列出漏講哪條、錯判哪條。完整的回答和評分寫在 `results/<時間>-<模型>/`，這個目錄不進 git。實測一輪約 1 分鐘。

## 題目長什麼樣

`skill-authoring/cases/*.json`，每題一個檔：

- `fixture_commit`：考卷用哪個 commit 的 skills。固定在舊版本，之後把 skill 改好了，考卷也不會跟著變。考試時會把目前工作區的 `.claude/rules/` 蓋上去，所以考的永遠是「現在的規範」。
- `fixture_dir`：repo 歷史裡找不到合適的 commit 時，改用自製考卷，路徑相對於 `evals/skill-authoring/`（此時 `fixture_commit` 填 `null`）。兩個都填時用 `fixture_dir`，`fixture_commit` 被忽略；兩個都沒填會直接報錯。
- `expected_behavior`：一定要講到的問題，全部講到才及格。
- `should_not`：不能出現的錯判，出現一條就不及格。
- `nice_to_have`：加分，不影響及不及格。

## 出題原則

- 及格條件只放「照規範一定推得出來」的問題。要靠主觀判斷的（例如名稱算不算籠統）放 `nice_to_have`，不然考出來的是運氣。
- 規範裡的例子不要直接寫成考卷的答案，例如規範寫「不要 subagent 跟子代理混用」，這一條就等於送分。
- 每題都要有 `should_not`，抓規範造成的過度反應，不只抓漏掉的。
- 一題不及格時先看回答：是規範沒寫清楚就改規範，是題目要求超出規範就改題目。
