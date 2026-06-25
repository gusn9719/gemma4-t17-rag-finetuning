import json
import os
import random
import sys
from datetime import datetime

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

DATASET_DIR = "/workspace/PDF_GEMMA4_DATASET_FINAL"
WORKING_DIR = "/workspace/working"
REPORTS_DIR = "/workspace/submission/reports"

os.makedirs(WORKING_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

SEED = 42
TRAIN_RATIO = 0.8
SOURCE_FILE = os.path.join(DATASET_DIR, "train_dataset.jsonl")

print("=" * 60)
print("  파인튜닝용 train/validation split 생성")
print("=" * 60)
print(f"  소스: {SOURCE_FILE}")
print(f"  seed: {SEED}, 비율: {TRAIN_RATIO:.0%} / {1-TRAIN_RATIO:.0%}")
print()

# 로딩
data = []
with open(SOURCE_FILE, encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            data.append(json.loads(line))

total_count = len(data)
print(f"  로딩 완료: {total_count}개")

# shuffle
rng = random.Random(SEED)
indices = list(range(total_count))
rng.shuffle(indices)

train_size = int(total_count * TRAIN_RATIO)
val_size = total_count - train_size

train_indices = indices[:train_size]
val_indices = indices[train_size:]

train_data = [data[i] for i in train_indices]
val_data = [data[i] for i in val_indices]

print(f"  train_ft: {len(train_data)}개")
print(f"  val_ft:   {len(val_data)}개")

# 저장
train_out = os.path.join(WORKING_DIR, "train_ft.jsonl")
val_out = os.path.join(WORKING_DIR, "val_ft.jsonl")

with open(train_out, "w", encoding="utf-8") as f:
    for obj in train_data:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

with open(val_out, "w", encoding="utf-8") as f:
    for obj in val_data:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

print(f"\n  저장: {train_out}")
print(f"  저장: {val_out}")

# 보고서
report = {
    "source_file": SOURCE_FILE,
    "total_count": total_count,
    "train_count": len(train_data),
    "val_count": len(val_data),
    "seed": SEED,
    "split_ratio": f"{TRAIN_RATIO:.0%}/{1-TRAIN_RATIO:.0%}",
    "eval_dataset_used_for_validation": False,
    "train_output": train_out,
    "val_output": val_out,
    "created_at": datetime.now().isoformat(),
}

report_json = os.path.join(REPORTS_DIR, "ft_split_report.json")
report_md = os.path.join(REPORTS_DIR, "ft_split_report.md")

with open(report_json, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

with open(report_md, "w", encoding="utf-8") as f:
    f.write("# 파인튜닝 Train/Validation Split 보고서\n\n")
    f.write(f"생성 일시: {report['created_at']}\n\n")
    f.write("## Split 결과\n\n")
    f.write(f"| 항목 | 값 |\n|---|---|\n")
    f.write(f"| source_file | {SOURCE_FILE} |\n")
    f.write(f"| total_count | {total_count} |\n")
    f.write(f"| train_count | {len(train_data)} |\n")
    f.write(f"| val_count | {len(val_data)} |\n")
    f.write(f"| seed | {SEED} |\n")
    f.write(f"| split_ratio | {report['split_ratio']} |\n")
    f.write(f"| eval_dataset_used_for_validation | false |\n\n")
    f.write("## 정책\n\n")
    f.write("- `train_dataset.jsonl`만 사용하여 8:2 split을 수행했다.\n")
    f.write("- `eval_dataset.jsonl`은 파인튜닝 validation에 사용하지 않았다.\n")
    f.write("- `eval_dataset.jsonl`은 RAG 평가 전용으로 보존된다.\n")

print(f"\n보고서 저장:")
print(f"  {report_json}")
print(f"  {report_md}")
print("\n완료.")
