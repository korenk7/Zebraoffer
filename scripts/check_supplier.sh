
#!/usr/bin/env bash
set -Eeuo pipefail

cd /opt/zebra-offer

csv="data/incoming/VIP_PORTAL_3189470_File_1.csv"
state="data/state/last_successful_sha256"

if [[ ! -s "$state" ]]; then
    echo "ERROR: Previous successful SHA-256 not found"
    exit 1
fi

echo "Проверяем прайс на FTP..."

bash scripts/download_supplier.sh

new_hash=$(sha256sum "$csv" | awk '{print $1}')
old_hash=$(cat "$state")

if [[ "$new_hash" == "$old_hash" ]]; then
    echo "UNCHANGED: Прайс не изменился"
    exit 0
fi

echo "NEW: Обнаружен новый прайс"
exit 10
