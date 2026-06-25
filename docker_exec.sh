#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="gemma4-t17-finetune"

echo "========================================"
echo "  Gemma4 Finetuning — Docker Exec"
echo "========================================"
echo ""

# 컨테이너 실행 여부 확인
if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "[ERROR] 컨테이너 '${CONTAINER_NAME}'이 실행 중이지 않습니다."
    echo ""
    echo "먼저 컨테이너를 시작하세요:"
    echo "  bash docker_run.sh"
    exit 1
fi

echo "[INFO] 컨테이너 '${CONTAINER_NAME}'에 접속합니다..."
echo "[INFO] 접속 경로: /workspace"
echo ""
echo "접속 후 다음 명령으로 환경을 확인하세요:"
echo "  pwd"
echo "  test -f /.dockerenv && echo \"IN_DOCKER=YES\""
echo "  nvidia-smi"
echo "  python -c \"import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0))\""
echo ""

docker exec -it "${CONTAINER_NAME}" bash -c "cd /workspace && exec bash"
