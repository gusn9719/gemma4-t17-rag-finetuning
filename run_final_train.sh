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

if [ -z "${BASE_MODEL_ID:-}" ]; then
    echo "[ERROR] BASE_MODEL_ID가 .env에 설정되어 있지 않습니다."
    exit 1
fi

echo "========================================"
echo "  Final Training — 최종 제출용 학습"
echo "  모델: BASE_MODEL_ID"
echo "  데이터: working/train_ft.jsonl (288개)"
echo "  val: working/val_ft.jsonl (72개)"
echo "  출력: submission/adapter/"
echo "  하이퍼파라미터: pilot_b_lr3e4_r16 기반"
echo "  주의: 사용자가 직접 실행하는 스크립트입니다."
echo "========================================"

python finetune.py \
    --model_id "${BASE_MODEL_ID}" \
    --output_dir submission/adapter \
    --report_prefix final_train \
    --num_train_samples -1 \
    --num_val_samples -1 \
    --max_steps -1 \
    --num_train_epochs "${FINAL_EPOCHS:-3}" \
    --per_device_train_batch_size 1 \
    --gradient_accumulation_steps 4 \
    --learning_rate 3e-4 \
    --lora_r 16 \
    --lora_alpha 32 \
    --lora_dropout 0.05 \
    --max_seq_length 1024 \
    --seed 42 \
    --early_stopping_patience "${EARLY_STOPPING_PATIENCE:-2}"

echo ""
echo "========================================"
echo "  Final Training 완료"
echo "  adapter: submission/adapter/"
echo "  보고서: submission/reports/final_train_report.json"
echo "  메트릭: submission/training_metrics.json"
echo "  로그: submission/training_log.json"
echo "  곡선: submission/loss_curve.png"
echo "  노트: submission/hyperparameter_notes.md"
echo "========================================"
