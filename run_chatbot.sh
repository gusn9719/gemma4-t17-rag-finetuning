#!/usr/bin/env bash
set -euo pipefail

cd /workspace

if [ ! -f /.dockerenv ]; then
    echo "[ERROR] Docker 컨테이너 내부에서만 실행하세요."
    exit 1
fi

if [ ! -f .env ]; then
    echo "[ERROR] .env 파일이 없습니다."
    exit 1
fi

set -a
source .env
set +a

echo "========================================"
echo "  RAG Chatbot 시작"
echo "  종료: quit 또는 exit"
echo "========================================"

python rag_pipeline.py --chat
