#!/usr/bin/env bash
set -Eeuo pipefail

EXPORT_DIR="/opt/zebra-offer/exports"
SSH_KEY="/opt/zebra-offer/ssh/id_ed25519_sviat1"

SFTP_HOST="149.33.40.177"
SFTP_USER="sviat1"

REMOTE_FILE="/files/zebra_offer.csv"
REMOTE_TEMP="/files/zebra_offer.csv.uploading"

# Выбираем последний сформированный прайс
latest_file=$(
    find "$EXPORT_DIR" -maxdepth 1 -type f \
        -name 'zebra_offer_*.csv' \
        -printf '%f\n' | sort | tail -n 1
)

if [[ -z "$latest_file" ]]; then
    echo "ERROR: No CSV files found"
    exit 1
fi

local_file="$EXPORT_DIR/$latest_file"

echo "Uploading: $latest_file"

# Проверяем, что файл не пустой
if [[ ! -s "$local_file" ]]; then
    echo "ERROR: CSV file is empty"
    exit 1
fi

sftp \
    -i "$SSH_KEY" \
    -o BatchMode=yes \
    -o IdentitiesOnly=yes \
    -o StrictHostKeyChecking=yes \
    -b - \
    "${SFTP_USER}@${SFTP_HOST}" <<EOF
put $local_file $REMOTE_TEMP
rename $REMOTE_TEMP $REMOTE_FILE
EOF

echo "SFTP upload completed successfully"
