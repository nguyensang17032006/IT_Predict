import argparse,csv,json
from pathlib import Path
from collections import Counter
from .cleaning.course_normalizer import normalize_course
BASE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',type=Path,default=BASE/'processed/filtered/coursera_courses_filtered.json'); p.add_argument('--output',type=Path,default=BASE/'processed/cleaned'); a=p.parse_args()
    data=json.loads(a.input.read_text(encoding='utf-8-sig')); assert isinstance(data,list),'expected list'
    rows=[]; rejected=[]; seen=set(); duplicates=0
    for c in data:
        try:r=normalize_course(c)
        except (ValueError,TypeError,AttributeError) as e: rejected.append({'course_id':c.get('id') if isinstance(c,dict) else None,'error':str(e)}); continue
        if r['course_id'] in seen: duplicates+=1; continue
        seen.add(r['course_id']); rows.append(r)
    a.output.mkdir(parents=True,exist_ok=True)
    def save(name,obj): (a.output/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    report=dict(total=len(data),cleaned=len(rows),duplicates=duplicates,rejected=len(rejected),duration_status=dict(Counter(r['duration_status'] for r in rows)),levels=dict(Counter(r['level'] for r in rows)),missing_description=sum(not r['description'] for r in rows))
    save('courses_clean.json',rows); save('cleaning_report.json',report); save('rejected_courses.json',rejected); save('unparsed_workloads.json',[{k:r[k] for k in ('course_id','title','workload_raw')} for r in rows if r['duration_status']=='unparsed'])
    if rows:
        with (a.output/'courses_clean.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rows)
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
