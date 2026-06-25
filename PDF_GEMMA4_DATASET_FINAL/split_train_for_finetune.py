#!/usr/bin/env python3
import argparse,json,random
p=argparse.ArgumentParser(); p.add_argument('--input',default='train_dataset.jsonl'); p.add_argument('--ratio',type=float,default=0.9); p.add_argument('--seed',type=int,default=42); args=p.parse_args()
rows=[json.loads(l) for l in open(args.input,encoding='utf-8') if l.strip()]
random.Random(args.seed).shuffle(rows); n=int(len(rows)*args.ratio)
for fn,data in [('finetune_train.jsonl',rows[:n]),('finetune_validation.jsonl',rows[n:])]:
    with open(fn,'w',encoding='utf-8') as f:
        for r in data: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print({'train':n,'validation':len(rows)-n})
