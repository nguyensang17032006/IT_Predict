import argparse
import json
from collections import Counter
from pathlib import Path
from .filters.relevance_scoring import classify
BASE = Path(__file__).resolve().parent

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
    tmp.replace(path)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,default=BASE/'raw/coursera_courses.json')
    p.add_argument('--output-dir',type=Path,default=BASE/'processed/filtered')
    args=p.parse_args()
    with args.input.open(encoding='utf-8-sig') as f: data=json.load(f)
    if isinstance(data,dict): data=data['elements']
    if not isinstance(data,list): raise ValueError('Expected course list')
    groups={k:[] for k in ('keep','review','exclude')}
    reasons=Counter(); outside=0
    for course in data:
        result=classify(course)
        groups[result['status']].append({**course,'filter_result':result})
        reasons[result['reason']]+=1
        outside+=int(result['status']=='keep' and not result['it_domain'])
    for key,name in [('keep','filtered'),('review','review'),('exclude','excluded')]:
        save(args.output_dir/f'coursera_courses_{name}.json',groups[key])
    stats={'total':len(data),**{k:len(v) for k,v in groups.items()},'kept_outside_it_domains':outside,'reasons':dict(reasons)}
    save(args.output_dir/'filter_report.json',stats)
    print(json.dumps(stats,indent=2))

if __name__=='__main__': main()
