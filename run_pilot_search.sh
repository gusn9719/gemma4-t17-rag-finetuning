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
echo "  Mini Pilot — 하이퍼파라미터 탐색"
echo "  조합: 3개 (lr x lora_r)"
echo "  각 조합: max_steps=60, train=120, val=24"
echo "========================================"

mkdir -p submission/pilot_runs submission/reports

run_pilot() {
    local LABEL=$1
    local LR=$2
    local LORA_R=$3
    local LORA_ALPHA=$4
    local SEQ_LEN=${5:-1024}

    echo ""
    echo "----------------------------------------"
    echo "[pilot] ${LABEL} | lr=${LR} lora_r=${LORA_R} lora_alpha=${LORA_ALPHA} max_seq_length=${SEQ_LEN}"
    echo "----------------------------------------"

    python finetune.py \
        --model_id "${BASE_MODEL_ID}" \
        --output_dir "submission/pilot_runs/${LABEL}_adapter" \
        --report_prefix "${LABEL}" \
        --num_train_samples 120 \
        --num_val_samples 24 \
        --num_train_epochs 1 \
        --max_steps 60 \
        --per_device_train_batch_size 1 \
        --gradient_accumulation_steps 4 \
        --learning_rate "${LR}" \
        --lora_r "${LORA_R}" \
        --lora_alpha "${LORA_ALPHA}" \
        --lora_dropout 0.05 \
        --max_seq_length "${SEQ_LEN}"
}

run_pilot_with_oom_fallback() {
    local LABEL=$1
    local LR=$2
    local LORA_R=$3
    local LORA_ALPHA=$4

    if run_pilot "${LABEL}" "${LR}" "${LORA_R}" "${LORA_ALPHA}" 1024; then
        return 0
    fi

    echo "[OOM fallback] max_seq_length=1024 → 768 재시도"
    if run_pilot "${LABEL}" "${LR}" "${LORA_R}" "${LORA_ALPHA}" 768; then
        return 0
    fi

    echo "[OOM fallback] max_seq_length=768 → 512 재시도"
    if run_pilot "${LABEL}" "${LR}" "${LORA_R}" "${LORA_ALPHA}" 512; then
        return 0
    fi

    echo "[FAIL] ${LABEL}: 모든 seq_len에서 OOM 발생. 건너뜀."
    return 1
}

# ── 3개 조합 실행 ────────────────────────────────────────────────────────────
run_pilot_with_oom_fallback "pilot_a_lr2e4_r16" "2e-4" 16 32
run_pilot_with_oom_fallback "pilot_b_lr3e4_r16" "3e-4" 16 32
run_pilot_with_oom_fallback "pilot_c_lr2e4_r32" "2e-4" 32 64

# ── 결과 집계 ────────────────────────────────────────────────────────────────
echo ""
echo "[aggregate] 결과 집계 중..."
python scripts/aggregate_pilot_results.py

echo ""
echo "========================================"
echo "  Mini Pilot 완료"
echo "  보고서: submission/reports/hyperparameter_search_report.json"
echo "          submission/reports/hyperparameter_search_report.md"
echo "========================================"
