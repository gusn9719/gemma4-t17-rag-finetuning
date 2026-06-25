import json
import math
import os
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

DATASET_DIR = "/workspace/PDF_GEMMA4_DATASET_FINAL"
SUBMISSION_DIR = "/workspace/submission"
REPORTS_DIR = "/workspace/submission/reports"

os.makedirs(SUBMISSION_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

SEED = 42
TARGET_COUNT = 60
SOURCE_FILE = os.path.join(DATASET_DIR, "eval_dataset.jsonl")

print("=" * 60)
print("  RAG 평가용 eval 60개 고정 선택")
print("=" * 60)
print(f"  소스: {SOURCE_FILE}")
print(f"  seed: {SEED}, 목표: {TARGET_COUNT}개")
print()


def get_type_value(obj):
    for field in ("sample_type", "question_type", "type", "task_type"):
        val = obj.get(field)
        if val:
            return str(val)
    return "unknown"


# 로딩
data = []
with open(SOURCE_FILE, encoding="utf-8") as f:
    for i, line in enumerate(f):
        line = line.strip()
        if line:
            obj = json.loads(line)
            if "id" not in obj or not obj["id"]:
                obj["id"] = f"eval_{i:06d}"
            data.append(obj)

source_eval_count = len(data)
print(f"  로딩 완료: {source_eval_count}개")

if source_eval_count < TARGET_COUNT:
    print(f"[ERROR] eval 샘플 수 {source_eval_count} < {TARGET_COUNT}")
    sys.exit(1)

# 유형 분포 파악
type_groups = defaultdict(list)
for obj in data:
    t = get_type_value(obj)
    type_groups[t].append(obj)

type_counts = {t: len(v) for t, v in type_groups.items()}
print(f"\n  eval 유형 분포:")
for t, c in sorted(type_counts.items(), key=lambda x: -x[1]):
    print(f"    {t}: {c}")

# stratified sampling
selected = []
total = source_eval_count
rng = random.Random(SEED)

# 각 유형별 할당 수 계산 (비례 배분, 합 = TARGET_COUNT)
allocations = {}
for t, cnt in type_counts.items():
    allocations[t] = max(1, round(cnt / total * TARGET_COUNT))

# 합 조정 (반올림 오차 보정)
alloc_sum = sum(allocations.values())
diff = TARGET_COUNT - alloc_sum

if diff != 0:
    # 가장 큰 그룹에서 조정
    sorted_types = sorted(allocations.keys(), key=lambda t: type_counts[t], reverse=True)
    for i in range(abs(diff)):
        t = sorted_types[i % len(sorted_types)]
        if diff > 0:
            allocations[t] += 1
        else:
            if allocations[t] > 1:
                allocations[t] -= 1

# 각 그룹에서 shuffle 후 할당 수만큼 선택
for t, alloc in allocations.items():
    group = list(type_groups[t])
    rng.shuffle(group)
    take = min(alloc, len(group))
    selected.extend(group[:take])

# 수 맞추기: 부족하면 미선택 샘플에서 추가, 초과하면 trim
if len(selected) < TARGET_COUNT:
    selected_ids_set = {obj["id"] for obj in selected}
    remaining = [obj for obj in data if obj["id"] not in selected_ids_set]
    rng.shuffle(remaining)
    needed = TARGET_COUNT - len(selected)
    selected.extend(remaining[:needed])

# 초과 trim
if len(selected) > TARGET_COUNT:
    rng.shuffle(selected)
    selected = selected[:TARGET_COUNT]

# ID 고정 재현을 위해 ID 기준 정렬
selected.sort(key=lambda x: x["id"])

selected_ids = [obj["id"] for obj in selected]
print(f"\n  선택된 샘플 수: {len(selected)}")

# 선택된 샘플 유형 분포
selected_type_dist = Counter(get_type_value(obj) for obj in selected)
print("  선택 유형 분포:")
for t, c in sorted(selected_type_dist.items(), key=lambda x: -x[1]):
    print(f"    {t}: {c}")

# 저장
rag_eval_out = os.path.join(SUBMISSION_DIR, "rag_eval_60.jsonl")
with open(rag_eval_out, "w", encoding="utf-8") as f:
    for obj in selected:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

selected_ids_out = os.path.join(SUBMISSION_DIR, "rag_eval_selected_ids.json")
with open(selected_ids_out, "w", encoding="utf-8") as f:
    json.dump(
        {
            "selected_ids": selected_ids,
            "count": len(selected_ids),
            "seed": SEED,
            "source_file": SOURCE_FILE,
        },
        f,
        ensure_ascii=False,
        indent=2,
    )

print(f"\n  저장: {rag_eval_out}")
print(f"  저장: {selected_ids_out}")

# 보고서
report = {
    "source_file": SOURCE_FILE,
    "source_eval_count": source_eval_count,
    "selected_count": len(selected),
    "seed": SEED,
    "selected_ids": selected_ids,
    "question_type_distribution": dict(selected_type_dist),
    "selection_passed": len(selected) == TARGET_COUNT,
    "created_at": datetime.now().isoformat(),
}

report_json = os.path.join(REPORTS_DIR, "rag_eval_selection_report.json")
report_md = os.path.join(REPORTS_DIR, "rag_eval_selection_report.md")

with open(report_json, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

with open(report_md, "w", encoding="utf-8") as f:
    f.write("# RAG 평가용 60개 고정 선택 보고서\n\n")
    f.write(f"생성 일시: {report['created_at']}\n\n")
    f.write(f"**결과: {'PASS' if report['selection_passed'] else 'FAIL'}**\n\n")
    f.write("## 선택 결과\n\n")
    f.write(f"| 항목 | 값 |\n|---|---|\n")
    f.write(f"| source_file | {SOURCE_FILE} |\n")
    f.write(f"| source_eval_count | {source_eval_count} |\n")
    f.write(f"| selected_count | {len(selected)} |\n")
    f.write(f"| seed | {SEED} |\n")
    f.write(f"| selection_passed | {report['selection_passed']} |\n\n")
    f.write("## 선택 유형 분포\n\n")
    f.write(f"| sample_type | count |\n|---|---|\n")
    for t, c in sorted(selected_type_dist.items(), key=lambda x: -x[1]):
        f.write(f"| {t} | {c} |\n")
    f.write("\n## 정책\n\n")
    f.write("- seed=42 고정으로 재실행 시 동일한 60개 선택\n")
    f.write("- stratified sampling으로 유형 비율 유지\n")
    f.write("- 원본 eval_dataset.jsonl 수정 없음\n")

print(f"\n보고서 저장:")
print(f"  {report_json}")
print(f"  {report_md}")
print("\n완료.")
