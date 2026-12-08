import argparse,json
from pathlib import Path
from collections import Counter
from .run_extraction_v2 import BASE,write_json

def main():
    p=argparse.ArgumentParser(); p.add_argument('--v1',type=Path,default=BASE/'processed/enriched/courses_enriched.json'); p.add_argument('--v2',type=Path,default=BASE/'processed/enriched_v2/courses_enriched.json'); a=p.parse_args()
    old={r['course_id']:r for r in json.loads(a.v1.read_text(encoding='utf-8-sig'))}; new={r['course_id']:r for r in json.loads(a.v2.read_text(encoding='utf-8-sig'))}; common=old.keys()&new.keys()
    report=dict(v1=len(old),v2=len(new),common=len(common),added=len(new.keys()-old.keys()),removed=len(old.keys()-new.keys()),v1_with_taught=sum(bool(r['skills_taught']) for r in old.values()),v2_with_taught=sum(bool(r['skills_taught']) for r in new.values()),status_transitions=dict(Counter(old[k]['prerequisite_status']+' -> '+new[k]['prerequisite_status'] for k in common)),changed_taught=sum(old[k]['skills_taught']!=new[k]['skills_taught'] for k in common),note='Coverage comparison only; no labeled accuracy metrics.')
    write_json(a.v2.parent/'comparison_report.json',report); print(json.dumps(report,indent=2))
if __name__=='__main__': main()
