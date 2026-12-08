import argparse,csv,json,random
from pathlib import Path
from collections import Counter
from .extraction.extractor import extract
BASE=Path(__file__).resolve().parent

def write_json(path,data):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    tmp.replace(path)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,default=BASE/'processed/cleaned/courses_clean.json')
    parser.add_argument('--output',type=Path,default=BASE/'processed/enriched')
    args=parser.parse_args()
    rows=json.loads(args.input.read_text(encoding='utf-8-sig'))
    if not isinstance(rows,list) or not rows: raise ValueError('Expected nonempty course array')
    ids=[r['course_id'] for r in rows]
    if len(set(ids))!=len(ids): raise ValueError('Duplicate course IDs')
    result=[extract(r) for r in rows]
    out=args.output; out.mkdir(parents=True,exist_ok=True)
    report={'total':len(rows),'enriched':len(result),'with_skills_taught':sum(bool(r['skills_taught']) for r in result),'without_skills_taught':sum(not r['skills_taught'] for r in result),'prerequisite_status':dict(Counter(r['prerequisite_status'] for r in result)),'with_ambiguous_skills':sum(bool(r['ambiguous_skills']) for r in result),'skill_coverage':dict(Counter(s for r in result for s in r['skills_taught']).most_common())}
    write_json(out/'courses_enriched.json',result)
    write_json(out/'extraction_report.json',report)
    rng=random.Random(42); sample=[]
    for group in ('required','recommended','not_required','unknown'):
        pool=[r for r in result if r['prerequisite_status']==group]
        sample.extend(dict(r,manual_review={'correct':None,'notes':''}) for r in rng.sample(pool,min(20,len(pool))))
    write_json(out/'manual_review_sample.json',sample)
    with (out/'courses_enriched.csv.tmp').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(result[0])); writer.writeheader()
        for r in result: writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})
    (out/'courses_enriched.csv.tmp').replace(out/'courses_enriched.csv')
    print(json.dumps({k:v for k,v in report.items() if k!='skill_coverage'},indent=2))
if __name__=='__main__': main()
