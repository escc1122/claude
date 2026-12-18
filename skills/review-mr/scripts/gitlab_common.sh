# mr_info.sh 與 post_note.sh 共用：檢查設定、取得 token、打 GitLab API。由呼叫端 source。
#
# 退出碼（兩支腳本一致，讓 Claude 看碼就知道下一步）：
#   2 用法或設定錯誤：補參數或環境變數再跑
#   3 拿不到 token：請使用者設定 credential helper 或 GITLAB_TOKEN
#   4 GitLab 回了錯誤（HTTP 碼不對）：看印出的訊息
#   5 連不上 GitLab：網路、VPN 或 GITLAB_URL 有問題
#   6 GitLab 的回應看不懂（例如被 SSO 擋成登入頁）

die() { echo "錯誤：$2" >&2; exit "$1"; }

require_config() {
  local missing=()
  [ -n "${GITLAB_URL:-}" ] || missing+=(GITLAB_URL)
  [ -n "${GITLAB_PROJECT_ID:-}" ] || missing+=(GITLAB_PROJECT_ID)
  [ ${#missing[@]} -eq 0 ] || die 2 "缺少環境變數 ${missing[*]}。請在指令前帶上，例如 GITLAB_URL=https://gitlab.example.com GITLAB_PROJECT_ID=123 $(basename "$0") ..."
  GITLAB_URL="${GITLAB_URL%/}"
}

require_mr_id() {
  [[ "$1" =~ ^[0-9]+$ ]] || die 2 "MR 編號要是數字，收到：$1"
}

# 先試 git credential helper，再退回 GITLAB_TOKEN。
# GIT_TERMINAL_PROMPT=0：helper 沒存這個網域時直接失敗，不要停下來等人輸入帳密。
# 結尾的 || true：helper 查不到時 git 回非零，這是正常情況，要繼續試 GITLAB_TOKEN。
get_token() {
  local token
  token=$(printf 'url=%s\n\n' "$GITLAB_URL" | GIT_TERMINAL_PROMPT=0 git credential fill 2>/dev/null | sed -n 's/^password=//p' || true)
  [ -n "$token" ] || token="${GITLAB_TOKEN:-}"
  [ -n "$token" ] || die 3 "拿不到 GitLab token（credential helper 沒存 ${GITLAB_URL}，也沒設 GITLAB_TOKEN）"
  printf '%s' "$token"
}

# gitlab_request <方法> <API 路徑> [JSON 檔]
# 結果放在 RESP_CODE、RESP_BODY。
# 連線 10 秒、整體 60 秒逾時：GitLab API 正常都在幾秒內回，卡更久多半是網路斷了，不要讓 Claude 一直等。
# token 用 -H @檔案 傳，不出現在指令列，ps 看不到。
gitlab_request() {
  local method=$1 path=$2 data=${3:-} out
  local args=(-sS --connect-timeout 10 --max-time 60 -X "$method" -w '\n%{http_code}'
              -H @<(printf 'PRIVATE-TOKEN: %s\n' "$TOKEN"))
  [ -z "$data" ] || args+=(-H 'Content-Type: application/json' --data-binary "@$data")
  out=$(curl "${args[@]}" "$GITLAB_URL/api/v4/projects/$GITLAB_PROJECT_ID/$path" 2>&1) \
    || die 5 "連不上 GitLab（${GITLAB_URL}）：${out%$'\n'*}"
  RESP_CODE=${out##*$'\n'}
  RESP_BODY=${out%$'\n'*}
}
