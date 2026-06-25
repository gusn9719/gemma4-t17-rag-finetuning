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
echo "  RAG 평가 Full (60개 샘플)"
echo "  주의: 사용자가 직접 실행하는 스크립트입니다."
echo "========================================"

python rag_eval.py

echo ""
echo "========================================"
echo "  Full 평가 완료"
echo "  결과: submission/rag_results.json"
echo "  보고서: submission/rag_eval_report.md"
echo "========================================"
