import json
import os
import sys
import shutil
from collections import Counter
from datetime import datetime

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

DATASET_DIR = "/workspace/PDF_GEMMA4_DATASET_FINAL"
SUBMISSION_DIR = "/workspace/submission"
REPORTS_DIR = "/workspace/submission/reports"

os.makedirs(REPORTS_DIR, exist_ok=True)

print("=" * 60)
print("  데이터셋 제출 기준 검증")
print("=" * 60)

results = {}
warnings = []
errors = []


def load_jsonl(path):
    data = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                data.append(json.loads(line))
    return data


def get_type_field(obj):
    for field in ("sample_type", "question_type", "type", "task_type"):
        if field in obj and obj[field]:
            return field, obj[field]
    return None, None


def get_source_ids(obj):
    ids = set()
    for field in ("source_id", "source_unit_id"):
        val = obj.get(field)
        if val:
            ids.add(str(val))
    for field in ("source_unit_ids", "gold_source_unit_ids"):
        val = obj.get(field)
        if isinstance(val, list):
            for v in val:
                if v:
                    ids.add(str(v))
    return ids


def find_image_file(rel_path, dataset_dir):
    candidates = [
        os.path.join(dataset_dir, rel_path),
        os.path.join(dataset_dir, "images", "pdf_image_blocks", os.path.basename(rel_path)),
        os.path.join(dataset_dir, rel_path.replace("images/", "images/pdf_image_blocks/")),
    ]
    for c in candidates:
        if os.path.exists(c):
            return True
    return False


# --- 1. 필수 파일 존재 확인 ---
print("\n[1] 필수 파일 존재 확인")
required_files = [
    "train_dataset.jsonl",
    "eval_dataset.jsonl",
    "retrieval_corpus.jsonl",
    "source_units.json",
    "image_manifest.json",
]
missing_files = []
for fname in required_files:
    fpath = os.path.join(DATASET_DIR, fname)
    exists = os.path.exists(fpath)
    print(f"  {'OK' if exists else 'MISSING'} {fname}")
    if not exists:
        missing_files.append(fname)
        errors.append(f"필수 파일 없음: {fname}")

results["missing_required_files"] = missing_files

if missing_files:
    print(f"\n[ERROR] 필수 파일 {len(missing_files)}개 누락. 검증 중단.")
    sys.exit(1)

# --- 2. 데이터 로딩 ---
print("\n[2] 데이터셋 로딩")
train_data = load_jsonl(os.path.join(DATASET_DIR, "train_dataset.jsonl"))
eval_data = load_jsonl(os.path.join(DATASET_DIR, "eval_dataset.jsonl"))
retrieval_data = load_jsonl(os.path.join(DATASET_DIR, "retrieval_corpus.jsonl"))

with open(os.path.join(DATASET_DIR, "source_units.json"), encoding="utf-8") as f:
    source_units = json.load(f)

with open(os.path.join(DATASET_DIR, "image_manifest.json"), encoding="utf-8") as f:
    image_manifest = json.load(f)

train_count = len(train_data)
eval_count = len(eval_data)
retrieval_corpus_count = len(retrieval_data)
source_units_count = len(source_units)
image_manifest_count = len(image_manifest)

print(f"  train_dataset:    {train_count} 행")
print(f"  eval_dataset:     {eval_count} 행")
print(f"  retrieval_corpus: {retrieval_corpus_count} 행")
print(f"  source_units:     {source_units_count} 개")
print(f"  image_manifest:   {image_manifest_count} 개")

results["train_count"] = train_count
results["eval_count"] = eval_count
results["retrieval_corpus_count"] = retrieval_corpus_count
results["source_units_count"] = source_units_count
results["image_manifest_count"] = image_manifest_count

# --- 3. 행 수 기준 확인 ---
print("\n[3] 행 수 기준 확인")
if train_count < 300:
    errors.append(f"train_count {train_count} < 300")
    print(f"  FAIL train: {train_count} (기준: 300 이상)")
else:
    print(f"  OK   train: {train_count} >= 300")

if eval_count < 60:
    errors.append(f"eval_count {eval_count} < 60")
    print(f"  FAIL eval: {eval_count} (기준: 60 이상)")
else:
    print(f"  OK   eval: {eval_count} >= 60")

# --- 4. 이미지/페이지 파일 수 ---
print("\n[4] 이미지/페이지 파일 수")
images_dir = os.path.join(DATASET_DIR, "images")
page_renders_dir = os.path.join(DATASET_DIR, "page_renders")

image_file_count = 0
for root, _, files in os.walk(images_dir):
    image_file_count += len(files)

page_render_count = 0
for root, _, files in os.walk(page_renders_dir):
    page_render_count += len(files)

print(f"  images/ 파일 수:       {image_file_count}")
print(f"  page_renders/ 파일 수:  {page_render_count}")
results["image_file_count"] = image_file_count
results["page_render_count"] = page_render_count

# --- 5. 질문 유형 수 ---
print("\n[5] 질문 유형 확인")
train_type_field = None
type_counter = Counter()
for obj in train_data:
    field, val = get_type_field(obj)
    if val:
        train_type_field = field
        type_counter[str(val)] += 1

question_type_count = len(type_counter)
print(f"  사용 필드: {train_type_field}")
print(f"  유형 수: {question_type_count}")
for t, c in sorted(type_counter.items(), key=lambda x: -x[1]):
    print(f"    {t}: {c}")

results["question_type_field_used"] = train_type_field
results["question_type_count"] = question_type_count
results["question_type_distribution"] = dict(type_counter)

if question_type_count < 4:
    errors.append(f"질문 유형 {question_type_count}종 < 4종")
    print(f"  FAIL: 유형 수 {question_type_count} < 4")
else:
    print(f"  OK: 유형 수 {question_type_count} >= 4")

# --- 6. train/eval 중복 확인 ---
print("\n[6] train/eval 중복 확인")
train_questions = {obj.get("question", "") for obj in train_data}
eval_questions = {obj.get("question", "") for obj in eval_data}
train_answers = {obj.get("answer", obj.get("ground_truth", "")) for obj in train_data}
eval_answers = {obj.get("answer", obj.get("ground_truth", "")) for obj in eval_data}
train_pairs = {(obj.get("question", ""), obj.get("answer", obj.get("ground_truth", ""))) for obj in train_data}
eval_pairs = {(obj.get("question", ""), obj.get("answer", obj.get("ground_truth", ""))) for obj in eval_data}

q_overlap = len(train_questions & eval_questions)
a_overlap = len(train_answers & eval_answers)
pair_overlap = len(train_pairs & eval_pairs)

print(f"  question 중복: {q_overlap}")
print(f"  answer 중복:   {a_overlap}")
print(f"  pair 중복:     {pair_overlap}")

results["train_eval_question_overlap_count"] = q_overlap
results["train_eval_answer_overlap_count"] = a_overlap
results["train_eval_pair_overlap_count"] = pair_overlap

if q_overlap > 0:
    warnings.append(f"train/eval question 중복 {q_overlap}건")
if pair_overlap > 0:
    warnings.append(f"train/eval pair 중복 {pair_overlap}건")

# --- 7. source id overlap 확인 ---
print("\n[7] source id overlap 확인")
train_sources = set()
for obj in train_data:
    train_sources.update(get_source_ids(obj))

eval_sources = set()
for obj in eval_data:
    eval_sources.update(get_source_ids(obj))

source_overlap = train_sources & eval_sources
source_overlap_count = len(source_overlap)
print(f"  source overlap 수: {source_overlap_count}")
if source_overlap_count > 0:
    sample_overlap = list(source_overlap)[:5]
    print(f"  예시: {sample_overlap}")
    warnings.append(f"source id overlap {source_overlap_count}건 (RAG 평가 참고용)")

results["source_overlap_count"] = source_overlap_count
results["source_overlap_samples"] = list(source_overlap)[:10]

# --- 8. 이미지 경로 존재 확인 ---
print("\n[8] 이미지 경로 존재 확인")
missing_images = []
checked = 0
for obj in train_data + eval_data:
    image_paths = []
    if obj.get("image_path"):
        image_paths.append(obj["image_path"])
    if isinstance(obj.get("images"), list):
        image_paths.extend(obj["images"])

    for ipath in image_paths:
        if ipath:
            checked += 1
            if not find_image_file(ipath, DATASET_DIR):
                missing_images.append(ipath)

missing_image_count = len(missing_images)
print(f"  확인한 이미지 경로: {checked}")
print(f"  누락 이미지 수:     {missing_image_count}")
if missing_image_count > 0 and missing_image_count <= 5:
    for m in missing_images:
        print(f"    MISSING: {m}")
elif missing_image_count > 5:
    for m in missing_images[:5]:
        print(f"    MISSING: {m}")
    print(f"    ... 외 {missing_image_count - 5}개")

results["missing_image_count"] = missing_image_count
results["missing_image_samples"] = missing_images[:10]

if missing_image_count > 0:
    warnings.append(f"누락 이미지 {missing_image_count}개")

# --- 9. 최종 결과 ---
print("\n" + "=" * 60)
validation_passed = len(errors) == 0
results["validation_passed"] = validation_passed
results["errors"] = errors
results["warnings"] = warnings
results["validated_at"] = datetime.now().isoformat()

if validation_passed:
    print("  결과: PASS")
else:
    print("  결과: FAIL")
    for e in errors:
        print(f"    ERROR: {e}")

for w in warnings:
    print(f"    WARNING: {w}")

# --- 보고서 저장 ---
report_json_path = os.path.join(REPORTS_DIR, "dataset_validation_report.json")
with open(report_json_path, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

report_md_path = os.path.join(REPORTS_DIR, "dataset_validation_report.md")
with open(report_md_path, "w", encoding="utf-8") as f:
    f.write("# 데이터셋 제출 기준 검증 보고서\n\n")
    f.write(f"검증 일시: {results['validated_at']}\n\n")
    f.write(f"**결과: {'PASS' if validation_passed else 'FAIL'}**\n\n")
    f.write("## 데이터셋 수량\n\n")
    f.write(f"| 항목 | 값 |\n|---|---|\n")
    f.write(f"| train_count | {train_count} |\n")
    f.write(f"| eval_count | {eval_count} |\n")
    f.write(f"| retrieval_corpus_count | {retrieval_corpus_count} |\n")
    f.write(f"| source_units_count | {source_units_count} |\n")
    f.write(f"| image_manifest_count | {image_manifest_count} |\n")
    f.write(f"| image_file_count | {image_file_count} |\n")
    f.write(f"| page_render_count | {page_render_count} |\n")
    f.write(f"| question_type_count | {question_type_count} |\n")
    f.write(f"| train_eval_question_overlap_count | {q_overlap} |\n")
    f.write(f"| train_eval_answer_overlap_count | {a_overlap} |\n")
    f.write(f"| train_eval_pair_overlap_count | {pair_overlap} |\n")
    f.write(f"| source_overlap_count | {source_overlap_count} |\n")
    f.write(f"| missing_image_count | {missing_image_count} |\n")
    f.write(f"| validation_passed | {validation_passed} |\n\n")
    if errors:
        f.write("## 오류\n\n")
        for e in errors:
            f.write(f"- {e}\n")
        f.write("\n")
    if warnings:
        f.write("## 경고\n\n")
        for w in warnings:
            f.write(f"- {w}\n")
        f.write("\n")

print(f"\n보고서 저장:")
print(f"  {report_json_path}")
print(f"  {report_md_path}")

# --- submission 복사 ---
if validation_passed:
    print("\n[제출용 원본 복사]")
    shutil.copy2(
        os.path.join(DATASET_DIR, "train_dataset.jsonl"),
        os.path.join(SUBMISSION_DIR, "train_dataset.jsonl"),
    )
    shutil.copy2(
        os.path.join(DATASET_DIR, "eval_dataset.jsonl"),
        os.path.join(SUBMISSION_DIR, "eval_dataset.jsonl"),
    )
    print("  OK submission/train_dataset.jsonl")
    print("  OK submission/eval_dataset.jsonl")

if not validation_passed:
    sys.exit(1)

print("\n완료.")
