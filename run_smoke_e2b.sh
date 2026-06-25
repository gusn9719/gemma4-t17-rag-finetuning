#!/usr/bin/env bash
set -euo pipefail

cd /workspace

if [ ! -f /.dockerenv ]; then
    echo "[ERROR] 이 스크립트는 Docker 컨테이너 내부에서만 실행해야 합니다."
    exit 1
fi

if [ ! -f .env ]; then
    echo "[ERROR] .env 파일이 없습니다."
    exit 1
fi

set -a
source .env
set +a

if [ -z "${SMOKE_MODEL_ID:-}" ]; then
    echo "[ERROR] SMOKE_MODEL_ID가 .env에 설정되어 있지 않습니다."
    exit 1
fi

echo "========================================"
echo "  Smoke Test — E2B 모델"
echo "  목적: 코드/GPU/OOM/tokenizer/adapter 확인"
echo "  max_steps: 20 | train: 32 | val: 8"
echo "========================================"

python finetune.py \
    --model_id "${SMOKE_MODEL_ID}" \
    --output_dir submission/smoke_e2b_adapter \
    --report_prefix smoke_e2b \
    --num_train_samples 32 \
    --num_val_samples 8 \
    --max_steps 20 \
    --num_train_epochs 1 \
    --per_device_train_batch_size 1 \
    --gradient_accumulation_steps 4 \
    --learning_rate 2e-4 \
    --lora_r 16 \
    --lora_alpha 32

echo ""
echo "========================================"
echo "  Smoke E2B 완료"
echo "  결과: submission/smoke_e2b_adapter/"
echo "  보고서: submission/reports/smoke_e2b_report.json"
echo "========================================"
