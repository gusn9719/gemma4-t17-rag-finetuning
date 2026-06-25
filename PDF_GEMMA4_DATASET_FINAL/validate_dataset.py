#!/usr/bin/env python3
import json, re
from pathlib import Path
from collections import Counter
BASE=Path(__file__).resolve().parent
BAD=re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffd]')
def read_jsonl(p):
    rows=[]
    with open(p,encoding='utf-8') as f:
        for i,line in enumerate(f,1):
            if line.strip():
                try: rows.append(json.loads(line))
                except Exception as e: raise SystemExit(f'JSONL parse error {p}:{i}: {e}')
    return rows
train=read_jsonl(BASE/'train_dataset.jsonl'); evals=read_jsonl(BASE/'eval_dataset.jsonl'); corpus=read_jsonl(BASE/'retrieval_corpus.jsonl')
source_units=json.load(open(BASE/'source_units.json',encoding='utf-8'))
source_ids={s['source_unit_id'] for s in source_units}; chunk_ids={c['chunk_id'] for c in corpus}
errors=[]
def req(cond,msg):
    if not cond: errors.append(msg)
req(len(train)>=300, 'train count < 300'); req(len(evals)>=60, 'eval count < 60')
req(len({r.get('sample_type') for r in train+evals})>=4, 'sample_type count < 4')
mandatory=['id','split','sample_type','knowledge_unit','source_group_id','source_unit_id','source_unit_ids','printed_page_range','physical_page_range','pdf_index_range','section','messages']
for r in train+evals:
    for k in mandatory:
        req(k in r, f'{r.get("id")} missing {k}')
    req(isinstance(r.get('messages'),list) and len(r['messages'])>=2, f'{r.get("id")} bad messages')
    req(r['messages'][-1].get('content')==r.get('answer'), f'{r.get("id")} answer/message mismatch')
    req(not BAD.search(json.dumps(r,ensure_ascii=False)), f'{r.get("id")} OCR/control noise')
    for sid in r.get('source_unit_ids',[]): req(sid in source_ids, f'{r.get("id")} missing source_unit {sid}')
    if r.get('requires_image'):
        req(r.get('image_path'), f'{r.get("id")} requires image but no image_path')
        req((BASE/r['image_path']).exists(), f'{r.get("id")} image_path missing')
    else:
        req(not r.get('image_path') and not r.get('image_id'), f'{r.get("id")} text sample has image fields')
for r in evals:
    req('contexts' not in r, f'{r.get("id")} uses forbidden contexts field')
    if r.get('eval_type','answerable')=='unanswerable':
        req(r.get('gold_context') is None, f'{r.get("id")} unanswerable gold_context not null')
        req(r.get('gold_contexts')==[], f'{r.get("id")} unanswerable gold_contexts not empty')
        req(r.get('gold_source_unit_ids')==[], f'{r.get("id")} unanswerable gold_source_unit_ids not empty')
        req(r.get('gold_chunk_ids')==[], f'{r.get("id")} unanswerable gold_chunk_ids not empty')
    else:
        req(r.get('gold_context') is not None, f'{r.get("id")} answerable gold_context null')
        req(len(r.get('gold_contexts') or [])>=1, f'{r.get("id")} answerable gold_contexts empty')
        req(len(r.get('gold_source_unit_ids') or [])>=1, f'{r.get("id")} answerable gold_source_unit_ids empty')
        req(len(r.get('gold_chunk_ids') or [])>=1, f'{r.get("id")} answerable gold_chunk_ids empty')
        for c in r.get('gold_chunk_ids',[]): req(c in chunk_ids, f'{r.get("id")} missing chunk {c}')
    if r.get('sample_type')=='multi_hop_qa': req(len(r.get('source_unit_ids') or [])>=2, f'{r.get("id")} multi-hop source count < 2')
train_q={r['question'] for r in train}; eval_q={r['question'] for r in evals}; req(not train_q & eval_q, 'question overlap')
train_a={r['answer'] for r in train}; eval_a={r['answer'] for r in evals}; req(not train_a & eval_a, 'answer overlap')
train_pair={(r['question'],r['answer']) for r in train}; eval_pair={(r['question'],r['answer']) for r in evals}; req(not train_pair & eval_pair, 'QA pair overlap')
train_sid={s for r in train for s in r.get('source_unit_ids',[])}; eval_sid={s for r in evals for s in r.get('source_unit_ids',[])}; req(not train_sid & eval_sid, 'source_unit_ids overlap')
train_img={r.get('image_id') for r in train if r.get('image_id')}; eval_img={r.get('image_id') for r in evals if r.get('image_id')}; req(not train_img & eval_img, 'image_id overlap')
result={'validation_passed': not errors, 'error_count':len(errors), 'errors':errors[:100], 'train_count':len(train), 'eval_count':len(evals), 'sample_type_count':len({r.get('sample_type') for r in train+evals}), 'train_image_count':sum(1 for r in train if r.get('requires_image')), 'eval_image_count':sum(1 for r in evals if r.get('requires_image'))}
print(json.dumps(result,ensure_ascii=False,indent=2))
with open(BASE/'validation_result.json','w',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2)
if errors: raise SystemExit(1)
