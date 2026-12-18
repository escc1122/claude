#!/usr/bin/env bash
# 查 MR 的標題、作者、分支、diff 範圍與描述。描述放最後，Phase 2 對帳作者的取捨要用。
# 用法：GITLAB_URL=... GITLAB_PROJECT_ID=... mr_info.sh <MR 編號>
set -euo pipefail
source "$(dirname "$0")/gitlab_common.sh"

[ $# -eq 1 ] || die 2 "用法：$(basename "$0") <MR 編號>"
require_mr_id "$1"
require_config
TOKEN=$(get_token)

gitlab_request GET "merge_requests/$1"
[ "$RESP_CODE" = "200" ] || die 4 "GitLab 回 HTTP ${RESP_CODE}：${RESP_BODY}"

printf '%s' "$RESP_BODY" | python3 -c '
import json, sys
try:
    d = json.load(sys.stdin)
except ValueError:
    sys.exit("錯誤：GitLab 的回應不是 JSON，可能被 SSO 或代理擋下來了")
refs = d.get("diff_refs") or {}
if not refs.get("base_sha") or not refs.get("head_sha"):
    sys.exit("錯誤：這張 MR 還沒有 diff 範圍（diff_refs 是空的），可能還沒推 commit")
one_line = lambda v: " ".join(str(v or "").split())
for key, value in (
    ("title", d.get("title")), ("author", (d.get("author") or {}).get("name")),
    ("state", d.get("state")),
    ("source_branch", d.get("source_branch")), ("target_branch", d.get("target_branch")),
    ("base_sha", refs["base_sha"]), ("head_sha", refs["head_sha"]),
    ("web_url", d.get("web_url")),
):
    print(key + ": " + one_line(value))
print("----- description -----")
print(d.get("description") or "（作者沒寫描述）")
' || exit 6
