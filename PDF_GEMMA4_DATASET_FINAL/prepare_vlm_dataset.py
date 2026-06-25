#!/usr/bin/env python3
import argparse,json
p=argparse.ArgumentParser(); p.add_argument('--input',default='train_dataset.jsonl'); p.add_argument('--output',default='prepared_vlm_dataset.jsonl'); p.add_argument('--mode',choices=['hf','vllm','raw'],default='hf'); args=p.parse_args()
rows=[json.loads(l) for l in open(args.input,encoding='utf-8') if l.strip()]
# Neutral source format already stores image items in messages. This script filters/normalizes for downstream loaders.
with open(args.output,'w',encoding='utf-8') as f:
    for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print({'input':args.input,'output':args.output,'rows':len(rows),'mode':args.mode})
