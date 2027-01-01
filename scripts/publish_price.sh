#!/usr/bin/env bash
set -Eeuo pipefail

cd /opt/zebra-offer

today=$(TZ=Europe/Warsaw date +%F)
state_dir="data/state"

fm_date="$state_dir/last_successful_export_date"
sviat_date="$state_dir/last_successful_export_sviat1_date"

mkdir -p "$state_dir"

# Если оба клиента получили сегодняшний прайс,
# повторно ничего не делаем.
if [[ -f "$fm_date" && "$(<"$fm_date")" == "$today" ]] &&
   [[ -f "$sviat_date" && "$(<"$sviat_date")" == "$today" ]]; then
    echo "Оба клиента уже получили прайс за $today"
    exit 0
fi

# Генерируем CSV только если его ещё нет за сегодня.
# Повторно используем файл при ошибке отправки одному клиенту.
if [[ ! -f "$state_dir/export_generated_date" ]] ||
   [[ "$(<"$state_dir/export_generated_date")" != "$today" ]]; then

    echo "Генерируем клиентский CSV..."
    docker compose exec -T api python -m app.export_csv

    printf '%s\n' "$today" > "$state_dir/export_generated_date"
fi

failed=0

# Первый клиент — FM
if [[ ! -f "$fm_date" ]] ||
   [[ "$(<"$fm_date")" != "$today" ]]; then

    echo "Отправляем прайс клиенту FM..."

    if bash scripts/upload_sftp.sh; then
        printf '%s\n' "$today" > "$fm_date"
        echo "FM: успешно"
    else
        echo "FM: ошибка отправки"
        failed=1
    fi
fi

# Второй клиент — sviat1
if [[ ! -f "$sviat_date" ]] ||
   [[ "$(<"$sviat_date")" != "$today" ]]; then

    echo "Отправляем прайс клиенту sviat1..."

    if bash scripts/upload_sftp_sviat1.sh; then
        printf '%s\n' "$today" > "$sviat_date"
        echo "sviat1: успешно"
    else
        echo "sviat1: ошибка отправки"
        failed=1
    fi
fi

if [[ "$failed" -ne 0 ]]; then
    echo "Ошибка публикации одному или нескольким клиентам"
    exit 1
fi

echo "Публикация завершена успешно"
