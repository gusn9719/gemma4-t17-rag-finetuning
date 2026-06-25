#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="gemma4-t17-finetune"

echo "========================================"
echo "  Gemma4 Finetuning — Docker Stop"
echo "========================================"
echo ""

if ! docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$" 2>/dev/null; then
    echo "[INFO] 컨테이너 '${CONTAINER_NAME}'이 존재하지 않습니다. 건너뜁니다."
    exit 0
fi

if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$" 2>/dev/null; then
    echo "[INFO] 컨테이너 '${CONTAINER_NAME}'을 중지합니다..."
    docker stop "${CONTAINER_NAME}"
    echo "[INFO] 컨테이너가 중지되었습니다."
else
    echo "[INFO] 컨테이너 '${CONTAINER_NAME}'은 이미 중지 상태입니다."
fi
