#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-$HOME/devops-3tier-lab/backups}"
CONTAINER_NAME="${REDIS_CONTAINER:-maks-redis}"
RETENTION_DAYS=7
TIMESTAMP=$(date +"%Y-%m-%d_%H-%M-%S")
BACKUP_FILE="${BACKUP_DIR}/redis_dump_${TIMESTAMP}.rdb"

mkdir -p "$BACKUP_DIR"

echo "[$(date)] Triggering Redis BGSAVE in '${CONTAINER_NAME}'..."
docker exec "$CONTAINER_NAME" redis-cli BGSAVE >/dev/null
sleep 2
docker cp "${CONTAINER_NAME}:/data/dump.rdb" "$BACKUP_FILE"

echo "[$(date)] Backup saved to: ${BACKUP_FILE} ($(du -h "$BACKUP_FILE" | cut -f1))"

find "$BACKUP_DIR" -type f -name "*.rdb" -mtime +${RETENTION_DAYS} -delete
echo "[$(date)] Cleaned up backups older than ${RETENTION_DAYS} days."
