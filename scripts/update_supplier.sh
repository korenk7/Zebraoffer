
#!/usr/bin/env bash
set -Eeuo pipefail

cd /opt/zebra-offer

echo "=== Zebra Offer: начало обновления ==="

echo "[1/3] Скачивание CSV"
bash scripts/download_supplier.sh

echo "[2/3] Импорт в staging"
sudo docker compose exec -T api \
    python -m app.import_supplier

echo "[3/3] Обновление рабочего каталога"
sudo docker exec -i zebra-parts-db-1 \
    psql -v ON_ERROR_STOP=1 \
    -U zebra_offer_user \
    -d zebra_offer \
    < sql/update_catalog.sql

echo "=== Zebra Offer: обновление завершено ==="
