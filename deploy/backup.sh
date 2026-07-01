#!/usr/bin/env bash
# ===================================================================
# eRSManual 備份腳本：備份 PostgreSQL + 本地媒體目錄
#
# 用法：
#   ./deploy/backup.sh                       # 預設備份到 ./backups，保留 7 份
#   BACKUP_DIR=/data/bk KEEP=14 ./deploy/backup.sh
#
# 建議搭配 cron每日執行：
#   0 2 * * *  cd /root/eRSManual && ./deploy/backup.sh >> ./backups/backup.log 2>&1
# ===================================================================
set -euo pipefail

cd "$(dirname "$0")/.."

BACKUP_DIR="${BACKUP_DIR:-./backups}"
KEEP="${KEEP:-7}"
TS="$(date +%Y%m%d_%H%M%S)"
DEST="${BACKUP_DIR}/${TS}"
mkdir -p "${DEST}"

# 從 .env / .env.prod 讀取設定
ENV_FILE="${ENV_FILE:-.env}"
[ -f .env.prod ] && ENV_FILE=".env.prod"
# shellcheck disable=SC1090
set -a; [ -f "${ENV_FILE}" ] && source "${ENV_FILE}"; set +a

DB_NAME="${POSTGRES_DB:-ersmanual}"
DB_USER="${POSTGRES_USER:-ers}"
MEDIA_DIR="${MEDIA_DIR:-./backend/media}"

echo "[$(date)] 開始備份 → ${DEST}"

# 1) PostgreSQL
echo " → 備份 PostgreSQL (${DB_NAME}) ..."
docker exec ers-db pg_dump -U "${DB_USER}" -d "${DB_NAME}" --no-owner --clean --if-exists \
  | gzip > "${DEST}/db.sql.gz"

# 2) 本地媒體目錄
echo " → 備份媒體 (${MEDIA_DIR}) ..."
if [ -d "${MEDIA_DIR}" ]; then
  mkdir -p "${DEST}/media"
  cp -a "${MEDIA_DIR}/." "${DEST}/media/"
else
  echo "   ! 媒體目錄不存在：${MEDIA_DIR}"
fi

# 標記完成
date > "${DEST}/DONE.txt"
echo "[$(date)] 備份完成：${DEST}"

# 3) 清理過舊備份
ls -1dt "${BACKUP_DIR}"/*/ 2>/dev/null | tail -n +$((KEEP + 1)) | xargs -r rm -rf
echo "[$(date)] 已保留最近 ${KEEP} 份"
