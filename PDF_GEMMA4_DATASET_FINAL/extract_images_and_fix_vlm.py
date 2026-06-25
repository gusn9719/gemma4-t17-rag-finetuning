#!/usr/bin/env python3
"""Extract image assets from S T17 PDF and build VLM-ready JSONL variants.

This script intentionally preserves the original text/RAG train/eval files and adds:
- images/pdf_image_blocks/*.png : every raster image block detected by PyMuPDF
- image_manifest.json           : rendered crops + raster blocks + full page renders
- train_dataset_vlm.jsonl       : VLM SFT variant with page/crop image attached
- eval_dataset_vlm.jsonl        : VLM/RAG-check variant with page/crop image attached where answerable
- image_extraction_report.json  : extraction/validation counts
"""
import io
import json
import re
import shutil
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image

ROOT = Path('/mnt/data/PDF_GEMMA4_DATASET_FINAL')
PDF = Path('/mnt/data/S T17 영문 서비스 매뉴얼.pdf')
OUT_BLOCK_DIR = ROOT / 'images' / 'pdf_image_blocks'
OUT_BLOCK_DIR.mkdir(parents=True, exist_ok=True)

page_map_path = ROOT / 'page_map.json'
page_map = json.loads(page_map_path.read_text(encoding='utf-8')) if page_map_path.exists() else []
page_by_index = {int(p['pdf_index_zero_based']): p for p in page_map}


def safe_slug(s: str, max_len=48) -> str:
    s = re.sub(r'[^A-Za-z0-9]+', '_', str(s or '').strip()).strip('_').lower()
    return (s[:max_len] or 'unknown')


def read_jsonl(path: Path):
    rows = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows):
    with path.open('w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def infer_visual_type(block, width, height, page_info):
    section = (page_info or {}).get('detected_section', '') or ''
    ku = (page_info or {}).get('knowledge_unit', '') or ''
    area = width * height
    # Very small image blocks are usually icons/symbols.
    if area <= 2500:
        return 'icon_or_symbol'
    s = f'{section} {ku}'.lower()
    if 'schematic' in s:
        return 'electrical_schematic_visual'
    if 'jacking' in s:
        return 'jacking_point_photo_or_diagram'
    if 'fault' in s or 'troubleshoot' in s or 'diagnostic' in s:
        return 'troubleshooting_photo_or_diagram'
    if 'maintenance' in s or 'battery' in s or 'brush' in s or 'squeegee' in s:
        return 'maintenance_photo_or_diagram'
    if 'component' in s or 'control' in s or 'panel' in s:
        return 'labeled_component_or_control_visual'
    return 'manual_photo_or_diagram'


def extraction_method_for(block, page):
    # PyMuPDF text dict image blocks are PDF image XObject/raster blocks as displayed on the page.
    return 'pdf_raster_image_block_from_page_text_dict'


def point_bbox_to_render_pixels(bbox, dpi=200):
    scale = dpi / 72.0
    return [int(round(v * scale)) for v in bbox]

# -------------------------------------------------------------------
# 1) Extract every PDF image block with its page bbox.
# -------------------------------------------------------------------
doc = fitz.open(PDF)
block_manifest = []
per_page_block_count = Counter()
for page_idx in range(doc.page_count):
    page = doc[page_idx]
    page_info = page_by_index.get(page_idx, {})
    pnum = page_idx + 1
    printed = page_info.get('printed_page')
    printed_token = f'p{int(printed):03d}' if printed is not None else 'pnull'
    blocks = [b for b in page.get_text('dict').get('blocks', []) if b.get('type') == 1 and b.get('image')]
    for local_idx, b in enumerate(blocks, start=1):
        data = b['image']
        try:
            im = Image.open(io.BytesIO(data)).convert('RGB')
        except Exception:
            continue
        width, height = im.size
        image_id = f'pdfblk_phys_p{pnum:03d}_printed_{printed_token}_img_{local_idx:03d}_{width}x{height}'
        rel_path = Path('images') / 'pdf_image_blocks' / f'{image_id}.png'
        out_path = ROOT / rel_path
        if not out_path.exists():
            im.save(out_path, 'PNG', compress_level=1)
        bbox = [round(float(x), 3) for x in b.get('bbox', [0, 0, 0, 0])]
        block_manifest.append({
            'image_id': image_id,
            'file_path': str(rel_path).replace('\\', '/'),
            'printed_page': printed,
            'physical_page': pnum,
            'pdf_index_zero_based': page_idx,
            'bbox': bbox,
            'bbox_coordinate_system': 'pdf_points',
            'bbox_rendered_page_pixels_200dpi': point_bbox_to_render_pixels(bbox, dpi=200),
            'render_dpi': None,
            'crop_source': 'pdf_image_block',
            'crop_margin_px': 0,
            'extraction_method': extraction_method_for(b, page),
            'visual_type': infer_visual_type(b, width, height, page_info),
            'knowledge_unit': page_info.get('knowledge_unit'),
            'source_group_id': f"p{printed if printed is not None else 'null'}_phys_p{pnum:03d}_image_blocks",
            'nearby_heading': page_info.get('detected_section'),
            'label_map_source_unit_id': None,
            'width_px': width,
            'height_px': height,
            'byte_size': len(data),
        })
        per_page_block_count[pnum] += 1

doc.close()

# -------------------------------------------------------------------
# 2) Preserve existing rendered visual crops and add full page renders.
# -------------------------------------------------------------------
existing_manifest_path = ROOT / 'image_manifest.json'
existing = []
if existing_manifest_path.exists():
    try:
        existing = json.loads(existing_manifest_path.read_text(encoding='utf-8'))
    except Exception:
        existing = []

# Keep non-pdfblk existing entries (the manually rendered crops) and normalize method.
manual_crop_manifest = []
seen = set()
for item in existing:
    iid = item.get('image_id')
    if not iid or iid.startswith('pdfblk_'):
        continue
    if iid in seen:
        continue
    item = dict(item)
    item.setdefault('crop_source', 'page_render')
    item.setdefault('extraction_method', 'rendered_visual_crop_for_vector_or_context')
    if item.get('file_path') and (ROOT / item['file_path']).exists():
        try:
            with Image.open(ROOT / item['file_path']) as im:
                item['width_px'], item['height_px'] = im.size
        except Exception:
            pass
    manual_crop_manifest.append(item)
    seen.add(iid)

page_render_manifest = []
for page_info in page_map:
    rel = page_info.get('page_render_path')
    if not rel:
        continue
    path = ROOT / rel
    if not path.exists():
        continue
    pnum = int(page_info['physical_page'])
    printed = page_info.get('printed_page')
    printed_token = f'p{int(printed):03d}' if printed is not None else 'pnull'
    iid = f'page_render_phys_p{pnum:03d}_printed_{printed_token}'
    w = h = None
    try:
        with Image.open(path) as im:
            w, h = im.size
    except Exception:
        pass
    page_render_manifest.append({
        'image_id': iid,
        'file_path': rel,
        'printed_page': printed,
        'physical_page': pnum,
        'pdf_index_zero_based': page_info.get('pdf_index_zero_based'),
        'bbox': [0, 0, w, h] if w and h else None,
        'bbox_coordinate_system': 'rendered_page_pixels',
        'render_dpi': 108,  # current page_renders were created from the package generator; exact enough for existing assets
        'crop_source': 'full_page_render',
        'crop_margin_px': 0,
        'extraction_method': 'full_page_render_for_vlm_context',
        'visual_type': 'full_pdf_page_render',
        'knowledge_unit': page_info.get('knowledge_unit'),
        'source_group_id': f"p{printed if printed is not None else 'null'}_phys_p{pnum:03d}_full_page",
        'nearby_heading': page_info.get('detected_section'),
        'label_map_source_unit_id': None,
        'width_px': w,
        'height_px': h,
    })

# final manifest: manual crops first, PDF block images next, full-page renders last
final_manifest = manual_crop_manifest + block_manifest + page_render_manifest
(ROOT / 'image_manifest.json').write_text(json.dumps(final_manifest, ensure_ascii=False, indent=2), encoding='utf-8')

# -------------------------------------------------------------------
# 3) Build VLM-ready dataset variants: attach crop image when already present;
#    otherwise attach the full page render for that sample's source page.
# -------------------------------------------------------------------
manifest_by_id = {m['image_id']: m for m in final_manifest}
page_render_by_phys = {m['physical_page']: m for m in page_render_manifest}

def first_user_text(messages):
    for m in messages:
        if m.get('role') == 'user':
            c = m.get('content')
            if isinstance(c, str):
                return c
            if isinstance(c, list):
                return '\n'.join(x.get('text', '') for x in c if isinstance(x, dict) and x.get('type') == 'text')
    return ''


def build_vlm_row(row, attach_unanswerable=False):
    r = dict(row)
    eval_type = r.get('eval_type')
    if eval_type == 'unanswerable' and not attach_unanswerable:
        r['vlm_image_attached'] = False
        return r

    images = list(r.get('images') or [])
    image_ids = list(r.get('image_ids') or [])
    image_source = 'existing_sample_image'

    if not images:
        phys = None
        pr = r.get('physical_page_range') or []
        if isinstance(pr, list) and pr:
            phys = pr[0]
        if phys in page_render_by_phys:
            img = page_render_by_phys[phys]
            images = [img['file_path']]
            image_ids = [img['image_id']]
            image_source = 'source_page_render'

    # No available image -> leave original text row unchanged.
    if not images:
        r['vlm_image_attached'] = False
        return r

    # Build new messages: keep system messages; rewrite first user as multimodal.
    new_messages = []
    user_done = False
    original_messages = r.get('messages') or []
    for m in original_messages:
        if m.get('role') == 'user' and not user_done:
            text = first_user_text([m]) or r.get('question') or r.get('query') or ''
            content = [{'type': 'image', 'image': images[0]}, {'type': 'text', 'text': text}]
            new_messages.append({'role': 'user', 'content': content})
            user_done = True
        else:
            new_messages.append(m)
    if not user_done:
        q = r.get('question') or r.get('query') or ''
        new_messages.insert(0, {'role': 'user', 'content': [{'type':'image','image':images[0]}, {'type':'text','text':q}]})
    r['messages'] = new_messages
    r['images'] = images
    r['image_ids'] = image_ids
    r['vlm_image_attached'] = True
    r['vlm_image_source'] = image_source
    return r

train_rows = read_jsonl(ROOT / 'train_dataset.jsonl')
eval_rows = read_jsonl(ROOT / 'eval_dataset.jsonl')
vlm_train = [build_vlm_row(r, attach_unanswerable=False) for r in train_rows]
vlm_eval = [build_vlm_row(r, attach_unanswerable=False) for r in eval_rows]
write_jsonl(ROOT / 'train_dataset_vlm.jsonl', vlm_train)
write_jsonl(ROOT / 'eval_dataset_vlm.jsonl', vlm_eval)

# -------------------------------------------------------------------
# 4) Rewrite prepare_vlm_dataset.py with a valid converter.
# -------------------------------------------------------------------
prepare_script = r'''#!/usr/bin/env python3
"""Convert neutral multimodal JSONL into HF / vLLM / placeholder-style JSONL.

Usage examples:
  python prepare_vlm_dataset.py --input train_dataset_vlm.jsonl --output train_hf.jsonl --mode hf
  python prepare_vlm_dataset.py --input train_dataset_vlm.jsonl --output train_vllm.jsonl --mode vllm
  python prepare_vlm_dataset.py --input train_dataset_vlm.jsonl --output train_placeholder.jsonl --mode placeholder

Notes:
- Original dataset stores image paths as relative paths.
- HF mode keeps {"type":"image", "image":"relative/path.png"}; loaders can open it with PIL.
- vLLM mode converts to file:// absolute URLs.
- placeholder mode converts the first user content to "<image>\n..." text and stores images separately.
"""
import argparse
import json
from pathlib import Path


def iter_jsonl(path: Path):
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            yield json.loads(line)


def convert_content(content, root: Path, mode: str):
    if not isinstance(content, list):
        return content
    if mode == 'placeholder':
        texts = []
        has_image = False
        for item in content:
            if item.get('type') == 'image':
                has_image = True
            elif item.get('type') == 'text':
                texts.append(item.get('text', ''))
        return ('<image>\n' if has_image else '') + '\n'.join(t for t in texts if t)
    converted = []
    for item in content:
        if item.get('type') == 'image':
            rel = item.get('image')
            abs_path = (root / rel).resolve()
            if mode == 'vllm':
                converted.append({'type': 'image_url', 'image_url': {'url': 'file://' + str(abs_path)}})
            else:
                converted.append({'type': 'image', 'image': rel})
        elif item.get('type') == 'text':
            converted.append({'type': 'text', 'text': item.get('text', '')})
        else:
            converted.append(item)
    return converted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='train_dataset_vlm.jsonl')
    parser.add_argument('--output', default='vlm_ready.jsonl')
    parser.add_argument('--mode', choices=['hf', 'vllm', 'placeholder'], default='hf')
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    rows = []
    for row in iter_jsonl(root / args.input):
        row = dict(row)
        new_messages = []
        for msg in row.get('messages', []):
            msg = dict(msg)
            msg['content'] = convert_content(msg.get('content'), root, args.mode)
            new_messages.append(msg)
        row['messages'] = new_messages
        rows.append(row)

    with (root / args.output).open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(json.dumps({'written': len(rows), 'mode': args.mode, 'output': args.output}, ensure_ascii=False))


if __name__ == '__main__':
    main()
'''
prep = ROOT / 'prepare_vlm_dataset.py'
prep.write_text(prepare_script, encoding='utf-8')
prep.chmod(0o755)

# -------------------------------------------------------------------
# 5) Validation and audit reports.
# -------------------------------------------------------------------
def count_image_rows(rows):
    return sum(1 for r in rows if r.get('images') or r.get('image_ids'))

def missing_images(rows):
    missing = []
    for r in rows:
        for img in r.get('images') or []:
            if not (ROOT / img).exists():
                missing.append({'id': r.get('id'), 'image': img})
    return missing

manifest_missing = [m for m in final_manifest if not (ROOT / m['file_path']).exists()]
report = {
    'source_pdf': str(PDF.name),
    'pdf_total_pages': len(page_map) or None,
    'pages_with_pdf_image_blocks': len(per_page_block_count),
    'pdf_image_block_count': len(block_manifest),
    'rendered_visual_crop_count': len(manual_crop_manifest),
    'full_page_render_count': len(page_render_manifest),
    'image_manifest_count': len(final_manifest),
    'image_manifest_by_crop_source': dict(Counter(m['crop_source'] for m in final_manifest)),
    'image_manifest_by_visual_type_top20': dict(Counter(m['visual_type'] for m in final_manifest).most_common(20)),
    'train_rows': len(train_rows),
    'eval_rows': len(eval_rows),
    'original_train_image_rows': count_image_rows(train_rows),
    'original_eval_image_rows': count_image_rows(eval_rows),
    'vlm_train_rows': len(vlm_train),
    'vlm_eval_rows': len(vlm_eval),
    'vlm_train_image_rows': count_image_rows(vlm_train),
    'vlm_eval_image_rows': count_image_rows(vlm_eval),
    'vlm_train_missing_images': missing_images(vlm_train),
    'vlm_eval_missing_images': missing_images(vlm_eval),
    'manifest_missing_files_count': len(manifest_missing),
    'manifest_missing_files_sample': manifest_missing[:10],
    'passed': not manifest_missing and not missing_images(vlm_train) and not missing_images(vlm_eval),
}
(ROOT / 'image_extraction_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
(ROOT / 'image_audit_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

# Update dataset manifest with image fields.
manifest_path = ROOT / 'dataset_manifest.json'
try:
    dman = json.loads(manifest_path.read_text(encoding='utf-8'))
except Exception:
    dman = {}
dman.update({
    'image_count': len(final_manifest),
    'pdf_image_block_count': len(block_manifest),
    'rendered_visual_crop_count': len(manual_crop_manifest),
    'full_page_render_count': len(page_render_manifest),
    'vlm_train_count': len(vlm_train),
    'vlm_eval_count': len(vlm_eval),
    'vlm_train_image_rows': count_image_rows(vlm_train),
    'vlm_eval_image_rows': count_image_rows(vlm_eval),
    'image_extraction_validation_passed': report['passed'],
})
manifest_path.write_text(json.dumps(dman, ensure_ascii=False, indent=2), encoding='utf-8')

# Update README with direct training guidance.
readme = f'''# PDF_GEMMA4_DATASET_FINAL - image-fixed package

This package was updated after image extraction review.

## Main files

- `train_dataset.jsonl`: original text/mixed SFT dataset.
- `eval_dataset.jsonl`: original RAG evaluation dataset.
- `retrieval_corpus.jsonl`: source-unit-aware retrieval corpus.
- `train_dataset_vlm.jsonl`: VLM SFT dataset variant. Every train sample has a page/crop image attached where available.
- `eval_dataset_vlm.jsonl`: VLM evaluation variant. Answerable eval samples have a page/crop image attached where available.
- `image_manifest.json`: all image assets with page/bbox metadata.
- `image_extraction_report.json`: extraction and validation counts.
- `prepare_vlm_dataset.py`: converts neutral multimodal format into HF, vLLM, or placeholder format.

## Image extraction summary

- PDF internal raster image blocks extracted: {len(block_manifest)}
- Pages with PDF image blocks: {len(per_page_block_count)}
- Rendered visual crops preserved: {len(manual_crop_manifest)}
- Full page renders included in image manifest: {len(page_render_manifest)}
- Total `image_manifest.json` entries: {len(final_manifest)}
- VLM train rows with images: {count_image_rows(vlm_train)} / {len(vlm_train)}
- VLM eval rows with images: {count_image_rows(vlm_eval)} / {len(vlm_eval)}

## Recommended use

For text-only SFT, use:

```bash
train_dataset.jsonl
```

For Gemma4 multimodal/VLM SFT, use:

```bash
train_dataset_vlm.jsonl
```

Prepare a framework-specific JSONL:

```bash
python prepare_vlm_dataset.py --input train_dataset_vlm.jsonl --output train_hf.jsonl --mode hf
python prepare_vlm_dataset.py --input train_dataset_vlm.jsonl --output train_vllm.jsonl --mode vllm
python prepare_vlm_dataset.py --input train_dataset_vlm.jsonl --output train_placeholder.jsonl --mode placeholder
```

## Image path policy

- `images/pdf_image_blocks/`: extracted PDF raster image blocks.
- `images/*.png`: manually selected rendered visual crops for labeled diagrams/symbol pages.
- `page_renders/`: full page screenshots used as page-grounded VLM context.

The original dataset files are preserved to avoid breaking RAG evaluation. The VLM variants are the files to use when training with image inputs.
'''
(ROOT / 'README_dataset.md').write_text(readme, encoding='utf-8')

print(json.dumps(report, ensure_ascii=False, indent=2))
