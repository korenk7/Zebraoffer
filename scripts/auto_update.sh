
#!/usr/bin/env bash
set -Eeuo pipefail

cd /opt/zebra-offer

state="data/state/last_successful_sha256"
csv="data/incoming/VIP_PORTAL_3189470_File_1.csv"
success_date="data/state/last_successful_date"
alert_date="data/state/last_missing_price_alert_date"

today=$(date +%F)
hour=$(date +%H)

notify() {
    bash scripts/notify_telegram.sh "$1"
}

# Итоговое предупреждение не более одного раза в день.
final_alert() {
    if (( 10#$hour >= 9 )); then
        if [[ ! -f "$alert_date" ]] ||
           [[ "$(<"$alert_date")" != "$today" ]]; then
            notify "Zebra Offer: ОШИБКА. К 09:00 прайс за $today не был успешно обновлён."
            printf '%s\n' "$today" > "$alert_date"
        fi
    fi
}

# Если сегодня уже обновились, повторять не нужно.
# Повторно импортировать прайс не нужно.
if [[ -f "$success_date" ]] &&
   [[ "$(<"$success_date")" == "$today" ]]; then
    echo "Сегодня прайс уже импортирован"

    if ! bash scripts/publish_price.sh; then
        notify "Zebra Offer: ОШИБКА публикации клиентского прайса на SFTP ($today)."
        exit 1
    fi

    exit 0
fi

echo "Проверяем наличие нового прайса..."

result=0
bash scripts/check_supplier.sh || result=$?

if [[ "$result" -eq 0 ]]; then
    echo "Нового прайса пока нет"
    final_alert
    exit 0
fi

if [[ "$result" -ne 10 ]]; then
    notify "Zebra Offer: ошибка проверки FTP (код $result)."
    final_alert
    exit 1
fi

echo "Обнаружен новый прайс. Начинаем импорт."

if ! sudo docker compose exec -T api \
    python -m app.import_supplier; then
    notify "Zebra Offer: ошибка импорта CSV."
    final_alert
    exit 1
fi

if ! sudo docker exec -i zebra-parts-db-1 \
    psql -v ON_ERROR_STOP=1 \
    -U zebra_offer_user \
    -d zebra_offer \
    < sql/update_catalog.sql; then
    notify "Zebra Offer: ошибка обновления каталога."
    final_alert
    exit 1
fi

# Только после успешного обновления PostgreSQL.
new_hash=$(sha256sum "$csv" | awk '{print $1}')
printf '%s\n' "$new_hash" > "$state"
printf '%s\n' "$today" > "$success_date"

notify "Zebra Offer: прайс успешно обновлён ($today)."
if ! bash scripts/publish_price.sh; then
    notify "Zebra Offer: база обновлена, но ОШИБКА публикации CSV на SFTP ($today)."
    exit 1
fi

notify "Zebra Offer: клиентский прайс опубликован на SFTP ($today)."
echo "Обновление и публикация завершены  успешно"

