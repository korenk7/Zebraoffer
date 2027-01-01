
#!/usr/bin/env bash
set -Eeuo pipefail

token_file="/opt/zebra-offer/secrets/telegram_bot_token"
chat_id="207430439"

if [[ $# -ne 1 || -z "$1" ]]; then
    echo "Usage: notify_telegram.sh MESSAGE" >&2
    exit 1
fi

message="$1"
token=$(<"$token_file")

curl --silent --show-error --fail \
    --max-time 20 \
    --retry 2 \
    --output /dev/null \
    --request POST \
    "https://api.telegram.org/bot${token}/sendMessage" \
    --data-urlencode "chat_id=${chat_id}" \
    --data-urlencode "text=${message}"

unset token
