#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="gemma4-finetuning:latest"
CONTAINER_NAME="gemma4-t17-finetune"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/.env"
HF_CACHE="${HOME}/.cache/huggingface"

echo "========================================"
echo "  Gemma4 Finetuning — Docker Run"
echo "========================================"
echo ""

# .env 존재 확인
if [[ ! -f "${ENV_FILE}" ]]; then
    echo "[ERROR] .env 파일이 없습니다."
    echo ""
    echo "아래 명령으로 .env 파일을 생성한 뒤 값을 입력하세요:"
    echo ""
    echo "  cp .env.example .env"
    echo "  nano .env"
    echo ""
    echo "입력해야 할 항목:"
    echo "  HF_TOKEN        — Hugging Face 토큰"
    echo "  BASE_MODEL_ID   — Final training용 Gemma4 모델 ID"
    echo "  SMOKE_MODEL_ID  — Smoke test용 Gemma4 모델 ID"
    echo "  GEMINI_API_KEY  — Google AI Studio API 키"
    echo ""
    exit 1
fi

# HF 캐시 디렉터리 생성
mkdir -p "${HF_CACHE}"

# 기존 컨테이너 처리
if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "[INFO] 기존 컨테이너 '${CONTAINER_NAME}'이 감지되었습니다."
    if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        echo "[INFO] 실행 중인 컨테이너를 중지합니다..."
        docker stop "${CONTAINER_NAME}"
    fi
    echo "[INFO] 기존 컨테이너를 삭제합니다..."
    docker rm "${CONTAINER_NAME}"
fi

echo "[INFO] 컨테이너를 시작합니다..."
echo "[INFO] 이미지: ${IMAGE_NAME}"
echo "[INFO] 컨테이너 이름: ${CONTAINER_NAME}"
echo ""

docker run -d \
    --gpus all \
    --shm-size=16g \
    -v "${SCRIPT_DIR}:/workspace" \
    -v "${HF_CACHE}:/root/.cache/huggingface" \
    --env-file "${ENV_FILE}" \
    --name "${CONTAINER_NAME}" \
    "${IMAGE_NAME}" \
    tail -f /dev/null

echo ""
echo "========================================"
echo "  컨테이너 시작 완료: ${CONTAINER_NAME}"
echo "========================================"
echo ""
echo "컨테이너 내부에 접속하려면:"
echo "  bash docker_exec.sh"
echo ""
echo "[중요] 파인튜닝, RAG, 평가, 제출물 생성은 반드시 컨테이너 내부에서만 수행하세요."
