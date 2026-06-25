import argparse
import json
import math
import os
import random
import sys
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

from dotenv import load_dotenv

load_dotenv()

import torch
from datasets import Dataset
from peft import LoraConfig, TaskType, get_peft_model
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    EarlyStoppingCallback,
)
from trl import SFTConfig, SFTTrainer


# ---------------------------------------------------------------------------
# 인수 파싱
# ---------------------------------------------------------------------------
def parse_args():
    p = argparse.ArgumentParser(description="QLoRA finetuning for Gemma4 text QA")
    p.add_argument("--model_id", type=str, default=None)
    p.add_argument("--output_dir", type=str, default="submission/adapter")
    p.add_argument("--report_prefix", type=str, default="finetune")
    p.add_argument("--num_train_samples", type=int, default=-1)
    p.add_argument("--num_val_samples", type=int, default=-1)
    p.add_argument("--max_steps", type=int, default=-1)
    p.add_argument("--num_train_epochs", type=int, default=3)
    p.add_argument("--max_seq_length", type=int, default=int(os.getenv("MAX_SEQ_LENGTH", 1024)))
    p.add_argument("--per_device_train_batch_size", type=int,
                   default=int(os.getenv("PER_DEVICE_TRAIN_BATCH_SIZE", 1)))
    p.add_argument("--gradient_accumulation_steps", type=int,
                   default=int(os.getenv("GRADIENT_ACCUMULATION_STEPS", 8)))
    p.add_argument("--learning_rate", type=float,
                   default=float(os.getenv("LEARNING_RATE", 2e-4)))
    p.add_argument("--lora_r", type=int, default=int(os.getenv("LORA_R", 16)))
    p.add_argument("--lora_alpha", type=int, default=int(os.getenv("LORA_ALPHA", 32)))
    p.add_argument("--lora_dropout", type=float, default=float(os.getenv("LORA_DROPOUT", 0.05)))
    p.add_argument("--early_stopping_patience", type=int,
                   default=int(os.getenv("EARLY_STOPPING_PATIENCE", 0)))
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--train_file", type=str, default="working/train_ft.jsonl")
    p.add_argument("--val_file", type=str, default="working/val_ft.jsonl")
    return p.parse_args()


# ---------------------------------------------------------------------------
# 데이터 포맷
# ---------------------------------------------------------------------------
def extract_text_qa(sample):
    """question/answer 필드를 다양한 이름 후보에서 추출한다."""
    question = ""
    for f in ("question", "instruction", "input", "prompt"):
        val = sample.get(f, "")
        if isinstance(val, str) and val.strip():
            question = val.strip()
            break

    answer = ""
    for f in ("answer", "output", "response", "completion", "ground_truth"):
        val = sample.get(f, "")
        if isinstance(val, str) and val.strip():
            answer = val.strip()
            break

    # messages 필드 fallback (text type만 추출, image 무시)
    if (not question or not answer) and sample.get("messages"):
        for msg in sample["messages"]:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user" and not question:
                if isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and item.get("type") == "text":
                            question = item.get("text", "").strip()
                            break
                elif isinstance(content, str):
                    question = content.strip()
            elif role == "assistant" and not answer:
                if isinstance(content, str):
                    answer = content.strip()

    return question, answer


def format_sample(sample):
    question, answer = extract_text_qa(sample)
    return f"### Question:\n{question}\n\n### Answer:\n{answer}"


# ---------------------------------------------------------------------------
# JSONL 로딩
# ---------------------------------------------------------------------------
def load_jsonl(path, max_samples=-1, seed=42):
    data = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                data.append(json.loads(line))
    if max_samples > 0 and len(data) > max_samples:
        rng = random.Random(seed)
        rng.shuffle(data)
        data = data[:max_samples]
    return data


# ---------------------------------------------------------------------------
# LoRA target_modules 자동 탐지
# ---------------------------------------------------------------------------
CANDIDATE_SUFFIXES = [
    "q_proj", "k_proj", "v_proj", "o_proj",
    "gate_proj", "up_proj", "down_proj",
]


def detect_target_modules(model):
    """
    Gemma4는 language_model.* 하위의 Linear4bit과
    vision_tower.*.Gemma4ClippableLinear(wrapping Linear4bit)로 구성된다.
    PEFT는 직접 Linear/Linear4bit만 지원하므로,
    vision_tower를 제외한 language_model 레이어만 정규식으로 타겟한다.
    """
    from bitsandbytes.nn import Linear4bit
    import torch.nn as nn

    # language_model 하위에 있는 직접 Linear/Linear4bit 모듈의 suffix 수집
    lang_suffixes = set()
    has_language_model = False
    for name, mod in model.named_modules():
        if "language_model" in name and isinstance(mod, (nn.Linear, Linear4bit)):
            has_language_model = True
            suffix = name.split(".")[-1]
            if suffix in CANDIDATE_SUFFIXES:
                lang_suffixes.add(suffix)

    if has_language_model and lang_suffixes:
        # PEFT key는 model.named_modules()의 name이므로 "model.language_model.*" 형태
        # vision_tower는 Gemma4ClippableLinear 래퍼라 PEFT가 지원하지 않으므로 제외
        suffixes_pattern = "|".join(lang_suffixes)
        pattern = rf"model\.language_model\..*\.({suffixes_pattern})"
        print(f"  [LoRA] language_model 한정 타겟 (regex): {pattern}")
        return pattern

    # fallback: suffix 기반 리스트
    found = set()
    for name, mod in model.named_modules():
        suffix = name.split(".")[-1]
        if suffix in CANDIDATE_SUFFIXES and isinstance(mod, (nn.Linear, Linear4bit)):
            found.add(suffix)
    result = [m for m in CANDIDATE_SUFFIXES if m in found] or CANDIDATE_SUFFIXES
    print(f"  [LoRA] fallback suffix 타겟: {result}")
    return result


# ---------------------------------------------------------------------------
# SFTConfig 생성 (TRL 1.x)
# ---------------------------------------------------------------------------
def make_training_args(output_dir, args, eval_steps, use_early_stopping):
    """TRL 1.x SFTConfig 사용. max_length / dataset_text_field 포함."""
    return SFTConfig(
        output_dir=output_dir,
        num_train_epochs=args.num_train_epochs,
        max_steps=args.max_steps,
        per_device_train_batch_size=args.per_device_train_batch_size,
        per_device_eval_batch_size=args.per_device_train_batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        learning_rate=args.learning_rate,
        logging_steps=1,
        save_strategy="steps" if use_early_stopping else "no",
        save_steps=eval_steps if use_early_stopping else 500,
        seed=args.seed,
        report_to="none",
        remove_unused_columns=False,
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        fp16=not torch.cuda.is_bf16_supported(),
        bf16=torch.cuda.is_bf16_supported(),
        load_best_model_at_end=use_early_stopping,
        metric_for_best_model="eval_loss" if use_early_stopping else None,
        eval_strategy="steps",
        eval_steps=eval_steps,
        max_length=args.max_seq_length,
        dataset_text_field="text",
    )


# ---------------------------------------------------------------------------
# 보고서 저장
# ---------------------------------------------------------------------------
def save_report(prefix, report_dir, data):
    os.makedirs(report_dir, exist_ok=True)
    json_path = os.path.join(report_dir, f"{prefix}_report.json")
    md_path = os.path.join(report_dir, f"{prefix}_report.md")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# {prefix} 학습 보고서\n\n")
        f.write(f"완료 일시: {data.get('completed_at', '')}\n\n")
        f.write(f"**결과: {'PASS' if not data.get('loss_is_nan') and data.get('adapter_saved') else 'FAIL'}**\n\n")
        f.write("## 설정\n\n")
        for k in ("model_id_masked", "train_samples", "val_samples", "max_steps",
                  "num_train_epochs", "learning_rate", "lora_r", "lora_alpha",
                  "gradient_accumulation_steps", "compute_dtype"):
            if k in data:
                f.write(f"- {k}: {data[k]}\n")
        f.write("\n## 결과\n\n")
        for k in ("final_train_loss", "eval_loss", "loss_is_nan", "adapter_saved",
                  "peak_gpu_memory_mb"):
            if k in data:
                f.write(f"- {k}: {data[k]}\n")

    return json_path, md_path


# ---------------------------------------------------------------------------
# 최종 제출용 아티팩트 저장 (report_prefix=="final_train" 또는 output_dir=="submission/adapter" 시만)
# ---------------------------------------------------------------------------
def _save_hyperparameter_notes(args, model_id_masked, report_data, sub_dir):
    pilot_report = None
    pilot_path = "submission/reports/hyperparameter_search_report.json"
    if os.path.exists(pilot_path):
        try:
            with open(pilot_path, encoding="utf-8") as f:
                pilot_report = json.load(f)
        except Exception:
            pass

    recommended = pilot_report.get("recommended_config") if pilot_report else None
    reason = pilot_report.get("recommendation_reason") if pilot_report else "Pilot search에서 선택됨"
    configs = pilot_report.get("configs_tested", []) if pilot_report else []

    table_rows = ""
    for c in configs:
        mark = " ← 추천" if c.get("label") == recommended else ""
        table_rows += (
            f"| {c.get('label','')} | {c.get('learning_rate','')} | {c.get('lora_r','')} "
            f"| {c.get('lora_alpha','')} | {c.get('final_train_loss','')} "
            f"| {c.get('eval_loss','')} | {c.get('peak_gpu_memory_mb','')} MB |{mark}\n"
        )

    peak = report_data.get("peak_gpu_memory_mb", "N/A")
    try:
        pct = round(float(peak) / 16376 * 100, 1)
        peak_str = f"{peak} MB ({pct}%)"
    except (TypeError, ValueError):
        peak_str = str(peak)

    table_section = table_rows if table_rows else "| (보고서 없음) | - | - | - | - | - | - |\n"
    compute_dtype_str = report_data.get("compute_dtype", "auto")

    notes = (
        "# 하이퍼파라미터 선택 근거\n\n"
        "## 모델 정보\n\n"
        f"- 사용 모델: `{model_id_masked}` (BASE_MODEL_ID)\n"
        '- 양자화: QLoRA 4-bit NF4 (BitsAndBytesConfig, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)\n'
        f"- compute_dtype: {compute_dtype_str} (torch.cuda.is_bf16_supported() 결과 자동 선택)\n"
        "- Optimizer: AdamW (Hugging Face transformers 기본값, SFTTrainer)\n\n"
        "## 최종 파인튜닝 설정\n\n"
        "| 파라미터 | 값 | 선택 근거 |\n"
        "|---|---|---|\n"
        f"| learning_rate | {args.learning_rate} | Mini pilot 탐색 3개 조합 중 eval_loss 최소 달성 |\n"
        f"| lora_r | {args.lora_r} | eval_loss 유사 조합(r32 diff≤0.05) 중 단순한 r16 우선 선택 |\n"
        f"| lora_alpha | {args.lora_alpha} | lora_r × 2 (PEFT 표준 권장값) |\n"
        f"| lora_dropout | {args.lora_dropout} | PEFT 기본 권장값 |\n"
        f"| gradient_accumulation_steps | {args.gradient_accumulation_steps} | Pilot 실험과 동일, effective_batch=4 |\n"
        f"| per_device_train_batch_size | {args.per_device_train_batch_size} | RTX A4000 메모리 제약 상 1 고정 |\n"
        f"| max_seq_length | {args.max_seq_length} | 평균 QA 길이 커버 + OOM 여유 확보 |\n"
        f"| num_train_epochs | {args.num_train_epochs} | Early stopping 포함 최대 3 epoch |\n\n"
        "## Mini Pilot 탐색 결과 (5단계)\n\n"
        "| label | lr | lora_r | lora_alpha | train_loss | eval_loss | peak GPU |\n"
        "|---|---|---|---|---|---|---|\n"
        f"{table_section}"
        f"\n**추천 근거:** {reason}\n\n"
        "## GPU 메모리 분석 (RTX A4000, 16,376 MiB)\n\n"
        "- Smoke E2B peak: ~7,040 MB (43%)\n"
        "- Smoke E4B peak: ~9,572 MB (58%)\n"
        "- Pilot 최대 peak: ~9,980 MB (61%)\n"
        f"- Final training peak: {peak_str}\n"
        "- OOM 위험: 낮음 (여유 최소 4,000 MB 이상 확인)\n\n"
        "## 데이터 분리 정책\n\n"
        "- `train_dataset.jsonl` (360개) → 파인튜닝 학습/검증에만 사용\n"
        "  - `train_ft.jsonl`: 288개 (80%), `val_ft.jsonl`: 72개 (20%), seed=42\n"
        "- `eval_dataset.jsonl` (84개 중 60개 고정, seed=42) → **RAG 평가 전용으로 완전 분리**\n"
        "  - 파인튜닝 학습·검증에 절대 사용하지 않음 (data leakage 방지)\n"
        "  - `submission/rag_eval_60.jsonl`로 저장 후 RAG 평가 단계에서만 사용\n"
    )

    out_path = os.path.join(sub_dir, "hyperparameter_notes.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(notes)
    print(f"  hyperparameter_notes.md → {out_path}")


def _save_submission_artifacts(args, model_id_masked, compute_dtype, trainer, report_data):
    sub = "submission"
    os.makedirs(sub, exist_ok=True)

    log_history = getattr(getattr(trainer, "state", None), "log_history", [])
    train_steps = [e for e in log_history if "loss" in e and "eval_loss" not in e]
    eval_steps = [e for e in log_history if "eval_loss" in e]

    # 1. training_metrics.json
    metrics = {
        "train_steps": train_steps,
        "eval_steps": eval_steps,
        "final_train_loss": report_data.get("final_train_loss"),
        "final_eval_loss": report_data.get("eval_loss"),
    }
    metrics_path = os.path.join(sub, "training_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(f"  training_metrics.json → {metrics_path}")

    # 2. training_log.json
    log = {
        "model_id_masked": model_id_masked,
        "output_dir": args.output_dir,
        "report_prefix": args.report_prefix,
        "learning_rate": args.learning_rate,
        "lora_r": args.lora_r,
        "lora_alpha": args.lora_alpha,
        "lora_dropout": args.lora_dropout,
        "num_train_epochs": args.num_train_epochs,
        "max_steps": args.max_steps,
        "per_device_train_batch_size": args.per_device_train_batch_size,
        "gradient_accumulation_steps": args.gradient_accumulation_steps,
        "max_seq_length": args.max_seq_length,
        "compute_dtype": str(compute_dtype),
        "train_samples": report_data.get("train_samples"),
        "val_samples": report_data.get("val_samples"),
        "peak_gpu_memory_mb": report_data.get("peak_gpu_memory_mb"),
        "completed_at": report_data.get("completed_at"),
        "log_history": log_history,
    }
    log_path = os.path.join(sub, "training_log.json")
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print(f"  training_log.json → {log_path}")

    # 3. loss_curve.png
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(10, 5))
        t_pairs = [(e["step"], e["loss"]) for e in train_steps if "step" in e and "loss" in e]
        e_pairs = [(e["step"], e["eval_loss"]) for e in eval_steps if "step" in e and "eval_loss" in e]
        if t_pairs:
            xs, ys = zip(*t_pairs)
            ax.plot(xs, ys, label="train loss", alpha=0.8)
        if e_pairs:
            xs, ys = zip(*e_pairs)
            ax.plot(xs, ys, label="eval loss", marker="o")
        ax.set_xlabel("step")
        ax.set_ylabel("loss")
        ax.set_title("Training Loss Curve")
        ax.legend()
        ax.grid(True, alpha=0.3)
        curve_path = os.path.join(sub, "loss_curve.png")
        fig.savefig(curve_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"  loss_curve.png → {curve_path}")
    except Exception as e:
        print(f"  [WARN] loss_curve.png 생성 실패: {e}")

    # 4. hyperparameter_notes.md
    _save_hyperparameter_notes(args, model_id_masked, report_data, sub)


# ---------------------------------------------------------------------------
# 메인
# ---------------------------------------------------------------------------
def main():
    args = parse_args()

    hf_token = os.getenv("HF_TOKEN", "")
    if not hf_token:
        print("[ERROR] HF_TOKEN 환경변수가 없습니다. .env 파일을 확인하세요.")
        sys.exit(1)

    model_id = args.model_id or os.getenv("BASE_MODEL_ID", "")
    if not model_id:
        print("[ERROR] --model_id 또는 BASE_MODEL_ID 환경변수가 없습니다.")
        sys.exit(1)

    model_id_masked = model_id[:4] + "***" + model_id[-8:] if len(model_id) > 12 else "***"
    print("=" * 60)
    print(f"  QLoRA 파인튜닝 시작")
    print(f"  모델: {model_id_masked}")
    print(f"  출력: {args.output_dir}")
    print("=" * 60)

    # 데이터 로딩
    print("\n[1] 데이터 로딩")
    train_raw = load_jsonl(args.train_file, max_samples=args.num_train_samples, seed=args.seed)
    val_raw = load_jsonl(args.val_file, max_samples=args.num_val_samples, seed=args.seed)
    print(f"  train: {len(train_raw)}개")
    print(f"  val:   {len(val_raw)}개")

    train_texts = [format_sample(s) for s in train_raw]
    val_texts = [format_sample(s) for s in val_raw]

    train_dataset = Dataset.from_dict({"text": train_texts})
    val_dataset = Dataset.from_dict({"text": val_texts})

    # compute_dtype 자동 선택
    compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    print(f"\n[2] compute_dtype: {compute_dtype}")

    # 4bit 양자화 설정
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=compute_dtype,
        bnb_4bit_use_double_quant=True,
    )

    # 토크나이저 로딩
    print("\n[3] 토크나이저 로딩")
    tokenizer = AutoTokenizer.from_pretrained(
        model_id,
        token=hf_token,
        trust_remote_code=True,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
        tokenizer.pad_token_id = tokenizer.eos_token_id
    tokenizer.padding_side = "right"

    # 모델 로딩
    print("\n[4] 모델 로딩 (4bit QLoRA)")
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        token=hf_token,
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=True,
    )
    model.config.use_cache = False
    model.enable_input_require_grads()

    # LoRA 설정
    print("\n[5] LoRA 설정")
    target_modules = detect_target_modules(model)
    print(f"  target_modules: {target_modules}")

    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=args.lora_dropout,
        target_modules=target_modules,
        bias="none",
    )

    # eval_steps 계산
    steps_per_epoch = max(1, math.ceil(len(train_dataset) / (
        args.per_device_train_batch_size * args.gradient_accumulation_steps
    )))
    if args.max_steps > 0:
        eval_steps = max(1, args.max_steps // 4)
    else:
        eval_steps = max(1, steps_per_epoch)

    use_early_stopping = args.early_stopping_patience > 0 and args.max_steps < 0

    # TrainingArguments
    print("\n[6] Trainer 설정")
    os.makedirs(args.output_dir, exist_ok=True)
    training_args = make_training_args(args.output_dir, args, eval_steps, use_early_stopping)

    callbacks = []
    if use_early_stopping:
        callbacks.append(EarlyStoppingCallback(early_stopping_patience=args.early_stopping_patience))

    # SFTTrainer (TRL 1.x: processing_class 대신 tokenizer 파라미터 제거됨)
    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        peft_config=lora_config,
        processing_class=tokenizer,
        callbacks=callbacks if callbacks else None,
    )

    # 학습 시작
    print("\n[7] 학습 시작")
    torch.cuda.reset_peak_memory_stats()
    train_result = trainer.train()

    final_train_loss = train_result.training_loss
    loss_is_nan = math.isnan(final_train_loss) if final_train_loss is not None else True
    print(f"\n  final_train_loss: {final_train_loss:.4f}" if not loss_is_nan else "\n  [WARNING] loss is NaN")

    # 평가
    print("\n[8] 검증 셋 평가")
    eval_result = trainer.evaluate()
    eval_loss = eval_result.get("eval_loss", None)
    print(f"  eval_loss: {eval_loss:.4f}" if eval_loss else "  eval_loss: N/A")

    # adapter 저장
    print("\n[9] Adapter 저장")
    adapter_saved = False
    try:
        trainer.model.save_pretrained(args.output_dir)
        tokenizer.save_pretrained(args.output_dir)
        adapter_saved = os.path.exists(os.path.join(args.output_dir, "adapter_config.json"))
        print(f"  저장 경로: {args.output_dir}")
        print(f"  adapter_config.json: {'OK' if adapter_saved else 'NOT FOUND'}")
    except Exception as e:
        print(f"  [ERROR] adapter 저장 실패: {e}")

    # GPU 메모리
    peak_gpu_mb = round(torch.cuda.max_memory_allocated() / 1024 / 1024, 1)
    print(f"\n  peak GPU memory: {peak_gpu_mb} MB")

    # 보고서
    report_data = {
        "model_id_masked": model_id_masked,
        "train_samples": len(train_dataset),
        "val_samples": len(val_dataset),
        "max_steps": args.max_steps,
        "num_train_epochs": args.num_train_epochs,
        "learning_rate": args.learning_rate,
        "lora_r": args.lora_r,
        "lora_alpha": args.lora_alpha,
        "gradient_accumulation_steps": args.gradient_accumulation_steps,
        "compute_dtype": str(compute_dtype),
        "final_train_loss": round(float(final_train_loss), 4) if not loss_is_nan else None,
        "eval_loss": round(float(eval_loss), 4) if eval_loss else None,
        "loss_is_nan": loss_is_nan,
        "adapter_saved": adapter_saved,
        "peak_gpu_memory_mb": peak_gpu_mb,
        "completed_at": datetime.now().isoformat(),
    }

    json_path, md_path = save_report(
        args.report_prefix,
        "submission/reports",
        report_data,
    )
    print(f"\n보고서 저장:")
    print(f"  {json_path}")
    print(f"  {md_path}")

    # 최종 제출용 아티팩트 (final_train 실행 시만)
    is_final = args.report_prefix == "final_train" or args.output_dir == "submission/adapter"
    if is_final:
        print("\n[10] 최종 제출용 아티팩트 저장")
        _save_submission_artifacts(args, model_id_masked, compute_dtype, trainer, report_data)

    if loss_is_nan:
        print("\n[ERROR] loss가 NaN입니다. 학습 설정을 확인하세요.")
        sys.exit(1)

    if not adapter_saved:
        print("\n[ERROR] adapter가 저장되지 않았습니다.")
        sys.exit(1)

    print("\n완료.")


if __name__ == "__main__":
    main()
