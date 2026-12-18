#!/usr/bin/env bash
# 把檔案內容原樣發成 MR comment。本文從檔案讀，不經過 shell 展開，反引號、$、引號、換行都原樣送出。
# 用法：GITLAB_URL=... GITLAB_PROJECT_ID=... post_note.sh <MR 編號> <本文檔案>
set -euo pipefail
source "$(dirname "$0")/gitlab_common.sh"

[ $# -eq 2 ] || die 2 "用法：$(basename "$0") <MR 編號> <本文檔案>"
MR=$1 BODY_FILE=$2
require_mr_id "$MR"
[ -s "$BODY_FILE" ] || die 2 "本文檔案 ${BODY_FILE} 不存在或是空的"
require_config
TOKEN=$(get_token 2>/dev/null) || die 3 "拿不到 GitLab token（credential helper 沒存 ${GITLAB_URL}，也沒設 GITLAB_TOKEN）。請手動把 ${BODY_FILE} 的內容貼到 MR !${MR}。"

# 先把 JSON 做好再送：本文讀不了時不會對 GitLab 送出空的請求。
PAYLOAD=$(mktemp)
trap 'rm -f "$PAYLOAD"' EXIT
python3 -c '
import json, sys
try:
    body = open(sys.argv[1], encoding="utf-8", newline="").read()
except (OSError, UnicodeDecodeError) as e:
    sys.exit(f"錯誤：讀不了本文檔案（要是 UTF-8 文字檔）：{e}")
json.dump({"body": body}, open(sys.argv[2], "w", encoding="utf-8"))
' "$BODY_FILE" "$PAYLOAD" || exit 2

gitlab_request POST "merge_requests/$MR/notes" "$PAYLOAD"
[ "$RESP_CODE" = "201" ] || die 4 "發布失敗，GitLab 回 HTTP ${RESP_CODE}：${RESP_BODY}"

# 已經發出去了：就算看不懂回應也不能回失敗，否則 Claude 會重發一則。
printf '%s' "$RESP_BODY" | python3 -c '
import json, sys
try:
    print("已發布 comment（note id " + str(json.load(sys.stdin)["id"]) + "）")
except (ValueError, KeyError, TypeError):
    print("已發布 comment（GitLab 回 201），但看不懂回應內容。不要重發，請到 MR 頁面確認。")
'
