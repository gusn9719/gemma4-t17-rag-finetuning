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
echo "  RAG 평가 Dry-run (JUDGE_DRY_RUN개)"
echo "========================================"

python rag_eval.py --dry-run

echo ""
echo "========================================"
echo "  Dry-run 완료"
echo "  결과: submission/rag_results_dryrun.json"
echo "  보고서: submission/rag_eval_dryrun_report.md"
echo "========================================"
