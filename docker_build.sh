#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="gemma4-finetuning:latest"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "========================================"
echo "  Gemma4 Finetuning — Docker Build"
echo "========================================"
echo ""

# 프로젝트 루트 확인
if [[ ! -f "${SCRIPT_DIR}/Dockerfile" ]]; then
    echo "[ERROR] Dockerfile을 찾을 수 없습니다."
    echo "[ERROR] 이 스크립트는 프로젝트 루트( ~/finetuning )에서 실행해야 합니다."
    exit 1
fi

cd "${SCRIPT_DIR}"
echo "[INFO] 작업 경로: $(pwd)"
echo "[INFO] 이미지 이름: ${IMAGE_NAME}"
echo ""
echo "[INFO] Docker 빌드를 시작합니다... (첫 빌드는 10~30분 소요될 수 있습니다)"
echo ""

docker build -t "${IMAGE_NAME}" -f Dockerfile .

echo ""
echo "========================================"
echo "  빌드 완료: ${IMAGE_NAME}"
echo "========================================"
echo ""
echo "다음 명령으로 컨테이너를 시작하세요:"
echo "  bash docker_run.sh"
