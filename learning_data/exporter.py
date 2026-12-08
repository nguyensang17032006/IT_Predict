"""Fixed CSV projections; state remains the authoritative store."""
import csv, json, os, tempfile
from collections import Counter
from datetime import datetime, timezone, timedelta

SCHEMAS = {
 'resources/learning_resources.csv': 'resource_id source_id source resource_type title description url image_url languages level duration_hours_min duration_hours_max',
 'metadata/coursera_metadata.csv': 'resource_id slug course_type partner_ids domains subdomains domain_pairs workload_raw',
 'metadata/youtube_metadata.csv': 'resource_id channel_id channel_title published_at tags availability',
 'management/resource_validation.csv': 'resource_id filter_score filter_status duration_status',
 'management/resource_sync.csv': 'resource_id source_hash content_hash version pipeline_version first_seen_at last_seen_at last_checked_at updated_at missing_count status',
}

def csv_write(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8-sig', newline='', dir=path.parent, delete=False) as f:
        tmp=f.name
        writer=csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k:json.dumps(row.get(k),ensure_ascii=False) if isinstance(row.get(k),(list,dict)) else row.get(k) for k in fields})
    os.replace(tmp,path)

def expire(state):
    cutoff=datetime.now(timezone.utc)-timedelta(days=30)
    ids=[rid for rid,x in state.items() if x['source']=='youtube' and datetime.fromisoformat(x['last_seen_at'])<=cutoff]
    for rid in ids: del state[rid]
    return len(ids)

def export(state,out,write):
    all_rows=[]; rows=[]
    for rid,x in sorted(state.items()):
        row={**(x['data'] or {}), **{k:v for k,v in x.items() if k not in ('data','history')}, 'resource_id':rid}
        if x['data'] is None: row['filter_status']='invalid'
        all_rows.append(row)
        if x['data'] and x['status']=='active' and not x['missing_count'] and row['filter_status']=='keep': rows.append(row)
    groups=[rows,[r for r in rows if r['source']=='coursera'],[r for r in rows if r['source']=='youtube'],all_rows,all_rows]
    for (name,fields),group in zip(SCHEMAS.items(),groups): csv_write(out/name,group,fields.split())
    write(out/'learning_resources.json',rows)
    report={'exported':len(rows),'states':dict(Counter(r['source']+':'+r['status'] for r in all_rows)), 'sources':dict(Counter(r['source'] for r in rows)), 'missing_description':sum(not r.get('description') for r in rows),'missing_duration':sum(r.get('duration_hours_min') is None for r in rows),'filter_status':dict(Counter(r['filter_status'] for r in all_rows))}
    write(out/'reports/filter_report.json',report['filter_status'])
    write(out/'reports/cleaning_report.json',{'duration_status_by_source':{s:dict(Counter(r.get('duration_status') or 'invalid' for r in all_rows if r['source']==s)) for s in ('coursera','youtube')}})
    write(out/'reports/validation_report.json',{'exported':len(rows),'missing_description':report['missing_description'],'missing_duration':report['missing_duration'],'invalid_records':sum(r['filter_status']=='invalid' for r in all_rows)})
    return report
