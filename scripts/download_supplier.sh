
#!/usr/bin/env bash
set -Eeuo pipefail
umask 027

project_dir="/opt/zebra-offer"
ftp_host="ftp.autopartner.dev"
remote_filename="VIP_PORTAL_3189470_File_1.csv"

source_dir="/opt/zebra-parts/secrets"
destination="${project_dir}/data/incoming/${remote_filename}"
temporary="${destination}.part"

cd "$project_dir"

ftp_username=$(<"${source_dir}/ap_ftp_username")
ftp_password=$(<"${source_dir}/ap_ftp_password")

trap 'unset ftp_username ftp_password; rm -f "$temporary"' EXIT

mkdir -p data/incoming

echo "Скачиваем ${remote_filename}"

curl --fail --location --retry 3 \
    --user "${ftp_username}:${ftp_password}" \
    --output "$temporary" \
    "ftp://${ftp_host}/${remote_filename}"

if [[ ! -s "$temporary" ]]; then
    echo "Ошибка: скачанный файл пустой"
    exit 1
fi

mv -f "$temporary" "$destination"

echo "Скачивание завершено"
ls -lh "$destination"
