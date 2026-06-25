import json
import os
import sys

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

PILOT_LABELS = [
    "pilot_a_lr2e4_r16",
    "pilot_b_lr3e4_r16",
    "pilot_c_lr2e4_r32",
]

REPORT_DIR = "submission/reports"
OUTPUT_JSON = os.path.join(REPORT_DIR, "hyperparameter_search_report.json")
OUTPUT_MD = os.path.join(REPORT_DIR, "hyperparameter_search_report.md")

os.makedirs(REPORT_DIR, exist_ok=True)


def load_pilot_report(label):
    path = os.path.join(REPORT_DIR, f"{label}_report.json")
    if not os.path.exists(path):
        print(f"[WARN] 보고서 없음: {path}")
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def summarize(report, label):
    if report is None:
        return {
            "label": label,
            "status": "missing",
            "final_train_loss": None,
            "eval_loss": None,
            "loss_is_nan": True,
            "adapter_saved": False,
            "peak_gpu_memory_mb": None,
            "learning_rate": None,
            "lora_r": None,
            "lora_alpha": None,
            "gradient_accumulation_steps": None,
        }
    return {
        "label": label,
        "status": "ok" if not report.get("loss_is_nan") and report.get("adapter_saved") else "fail",
        "final_train_loss": report.get("final_train_loss"),
        "eval_loss": report.get("eval_loss"),
        "loss_is_nan": report.get("loss_is_nan", True),
        "adapter_saved": report.get("adapter_saved", False),
        "peak_gpu_memory_mb": report.get("peak_gpu_memory_mb"),
        "learning_rate": report.get("learning_rate"),
        "lora_r": report.get("lora_r"),
        "lora_alpha": report.get("lora_alpha"),
        "gradient_accumulation_steps": report.get("gradient_accumulation_steps"),
    }


def pick_best(configs):
    valid = [c for c in configs if c["status"] == "ok" and c["eval_loss"] is not None]
    if not valid:
        return None, "유효한 조합 없음 (NaN / adapter 저장 실패)"

    valid.sort(key=lambda c: c["eval_loss"])
    best = valid[0]

    # eval_loss 차이 ≤ 0.05이면 r16 우선
    if len(valid) > 1:
        second = valid[1]
        if abs(best["eval_loss"] - second["eval_loss"]) <= 0.05:
            # 둘 중 lora_r이 더 작은 쪽 우선
            candidates = [best, second]
            candidates.sort(key=lambda c: (c["lora_r"], c["eval_loss"]))
            if candidates[0] != best:
                reason = (
                    f"eval_loss 차이 {abs(best['eval_loss'] - second['eval_loss']):.4f} ≤ 0.05 "
                    f"→ 단순한 lora_r={candidates[0]['lora_r']} 우선 선택"
                )
                return candidates[0], reason

    reason = f"eval_loss 최소: {best['eval_loss']:.4f} (lora_r={best['lora_r']}, lr={best['learning_rate']})"
    return best, reason


def gpu_warning(configs):
    warnings = [
        f"{c['label']}: {c['peak_gpu_memory_mb']:.0f}MB"
        for c in configs
        if c.get("peak_gpu_memory_mb") and c["peak_gpu_memory_mb"] >= 14000
    ]
    if warnings:
        return "peak GPU ≥ 14GB 경고 — final training 시 OOM 위험: " + ", ".join(warnings)
    return None


def main():
    configs = [summarize(load_pilot_report(label), label) for label in PILOT_LABELS]

    best, reason = pick_best(configs)

    if best:
        final_suggestion = {
            "learning_rate": best["learning_rate"],
            "lora_r": best["lora_r"],
            "lora_alpha": best["lora_alpha"],
            "lora_dropout": 0.05,
            "gradient_accumulation_steps": best["gradient_accumulation_steps"],
        }
        recommended_label = best["label"]
    else:
        final_suggestion = {
            "learning_rate": 2e-4,
            "lora_r": 16,
            "lora_alpha": 32,
            "lora_dropout": 0.05,
            "gradient_accumulation_steps": 8,
        }
        recommended_label = None

    warn = gpu_warning(configs)

    report = {
        "configs_tested": configs,
        "recommended_config": recommended_label,
        "recommendation_reason": reason,
        "final_training_suggestion": final_suggestion,
        "gpu_warning": warn,
    }

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write("# 하이퍼파라미터 탐색 보고서\n\n")
        f.write("## 조합별 결과\n\n")
        f.write("| label | lr | lora_r | lora_alpha | ga | train_loss | eval_loss | nan | adapter | peak_gpu(MB) |\n")
        f.write("|---|---|---|---|---|---|---|---|---|---|\n")
        for c in configs:
            f.write(
                f"| {c['label']} | {c['learning_rate']} | {c['lora_r']} | {c['lora_alpha']} "
                f"| {c['gradient_accumulation_steps']} | {c['final_train_loss']} | {c['eval_loss']} "
                f"| {c['loss_is_nan']} | {c['adapter_saved']} | {c['peak_gpu_memory_mb']} |\n"
            )
        f.write("\n## 추천 설정\n\n")
        f.write(f"**추천 조합:** `{recommended_label}`\n\n")
        f.write(f"**선택 이유:** {reason}\n\n")
        f.write("## Final Training 권장 파라미터\n\n")
        f.write("```json\n")
        f.write(json.dumps(final_suggestion, indent=2))
        f.write("\n```\n")
        if warn:
            f.write(f"\n> **GPU 경고:** {warn}\n")

    print(f"[aggregate] 저장 완료: {OUTPUT_JSON}")
    print(f"[aggregate] 저장 완료: {OUTPUT_MD}")
    if recommended_label:
        print(f"[aggregate] 추천 조합: {recommended_label} — {reason}")
    else:
        print(f"[aggregate] 추천 없음: {reason}")
    if warn:
        print(f"[aggregate] GPU 경고: {warn}")


if __name__ == "__main__":
    main()
