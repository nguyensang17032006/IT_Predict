"""Authorized, resumable curriculum collection. Run from project root."""
import argparse, csv, hashlib, json, os, re, tempfile, time
from pathlib import Path
from datetime import datetime, timezone
import requests
from .importer import parse

ROOT = Path(__file__).parent
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')

def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)

def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True).encode('utf-8')

def fetch(session, url, delay=2):
    for attempt in range(3):
        time.sleep(delay)
        try:
            with session.get(url, timeout=(10, 45), allow_redirects=False, stream=True) as r:
                if r.status_code in (401,403,429):
                    raise PermissionError(f'HTTP {r.status_code}: stop collection; check permission or rate limit')
                if r.status_code >= 500: raise requests.ConnectionError(f'HTTP {r.status_code}')
                if r.status_code != 200: raise ValueError(f'HTTP {r.status_code}')
                chunks = bytearray()
                for chunk in r.iter_content(65536):
                    chunks.extend(chunk)
                    if len(chunks)>20_000_000: raise ValueError('Response too large')
                return json.loads(chunks)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == 2: raise
            time.sleep(2**attempt)

class ValidationError(ValueError):
    def __init__(self, message, details):
        super().__init__(message)
        self.details = details

def reconcile(slug, graph, tree):
    if not isinstance(graph,dict) or graph.get('slug') != slug or not isinstance(tree,list):
        raise ValueError('Unexpected schema or slug')
    details = {'graph_duplicates': [], 'tree_duplicates': [], 'conflicts': [],
               'ignored_nonknowledge': [], 'graph_only': [], 'tree_only': []}
    details.update({'resolved_duplicates': [], 'graph_overlays': [], 'empty_labels': [], 'tree_only_retained': []})
    def unique(items, key, name):
        result = {}
        for item in items:
            i = item[key]
            if not isinstance(i,str) or not i.strip(): raise ValueError('Empty node ID')
            if i in result:
                details[name+'_duplicates'].append(i)
                if result[i] != item: details['conflicts'].append({'source':name,'id':i})
            else: result[i] = item
        return result
    all_nodes = unique(graph['nodes'], 'id', 'graph')
    nodes = {i:n for i,n in all_nodes.items() if n['type'] in ('topic','subtopic')}
    groups = {}
    for t in tree: groups.setdefault(t['nodeId'], []).append(t)
    paths = {}
    for i, group in groups.items():
        texts = {t['text'] for t in group}
        if len(group)>1:
            details['tree_duplicates'].append(i)
        if len(texts)==1:
            paths[i]=group[0]
        else:
            label=nodes.get(i,{}).get('data',{}).get('label')
            parents={t['text'].rsplit(' > ',1)[0] for t in group}
            exact=[t for t in group if t['text'].split(' > ')[-1]==label]
            if len(parents)!=1 or len({t['text'] for t in exact})!=1:
                details['conflicts'].append({'source':'tree','id':i}); continue
            paths[i]=exact[0]
        if len(group)>1: details['resolved_duplicates'].append(i)
    details['ignored_nonknowledge'] = sorted(set(paths) & (set(all_nodes)-set(nodes)))
    paths = {i:t for i,t in paths.items() if i not in details['ignored_nonknowledge']}
    details['graph_only'] = sorted(set(nodes)-set(paths))
    details['tree_only'] = sorted(set(paths)-set(nodes))
    details['matched'] = len(set(nodes)&set(paths))
    for i in details['graph_only']:
        n=nodes[i]; label=n['data']['label']; pos=n['position']
        if not label.strip() and not any(i in (e['source'],e['target']) for e in graph['edges']):
            details['empty_labels'].append(i); del nodes[i]; continue
        candidates=[]
        for j in set(nodes)&set(paths):
            m=nodes[j]; q=m['position']
            if n['type']==m['type'] and label==m['data']['label'] and (pos==q or (n['data'].get('oldId')==j and abs(pos['x']-q['x'])<=10 and abs(pos['y']-q['y'])<=10)):
                candidates.append(j)
        if len(candidates)!=1:
            raise ValidationError('Unresolved graph-only node: '+slug,details)
        j=candidates[0]; details['graph_overlays'].append({'id':i,'kept':j}); del nodes[i]
    if not nodes or details['conflicts']: raise ValidationError('Unresolved graph/tree nodes: '+slug,details)
    matched={i:t for i,t in paths.items() if i in nodes}
    rows=parse({**graph,'nodes':list(nodes.values())},list(matched.values()))
    # Tree-only entries retain source hierarchy but have no verified visual priority.
    # Exclude from the default curriculum; append rather than invent visual positions.
    for i in details['tree_only']:
        t=paths[i]; parts=t['text'].split(' > ')
        if len(parts)<2 or not parts[-1].strip(): raise ValidationError('Invalid tree path: '+slug,details)
        details['tree_only_retained'].append(i)
        rows.append(dict(skill_id=slug,topic_id=i,topic_name=parts[-1],chapter=parts[1],path=t['text'],node_type='topic' if len(parts)==2 else 'subtopic',recommendation='unknown',default_selected=False,learning_order=len(rows)+1,order_basis='tree_only_unverified',source_url='https://roadmap.sh/'+slug))
    if any(not r['topic_name'].strip() for r in rows): raise ValueError('Empty topic')
    return rows, details

def validated(slug, graph, tree):
    return reconcile(slug,graph,tree)[0]

def merge(output, updates):
    import io
    path=output/'skill_topics.csv'
    old=[]
    if path.exists():
        with path.open(encoding='utf-8-sig') as f: old=list(csv.DictReader(f))
    rows=[r for r in old if r['skill_id'] not in updates]+[r for s in sorted(updates) for r in updates[s]]
    if not rows: return
    rows.sort(key=lambda r:(r['skill_id'],int(r['learning_order'])))
    for name,data in [('skill_topics.csv',rows),('skills.csv',[{'skill_id':s,'source_url':'https://roadmap.sh/'+s} for s in sorted({r['skill_id'] for r in rows})])]:
        buf=io.StringIO(newline=''); w=csv.DictWriter(buf,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
        atomic(output/name,buf.getvalue().encode('utf-8-sig'))

def collect(slugs, output, cache, refresh=False, delay=2, session=None):
    session=session or requests.Session()
    session.headers.update({'User-Agent':'CareerPredict curriculum research/1.0','Accept':'application/json'})
    report={}; updates={}
    report_path=output/'collection_report.json'
    cumulative=json.loads(report_path.read_bytes()) if report_path.exists() else {}
    def save_report():
        cumulative.update(report)
        atomic(report_path,encode(cumulative))
    for slug in dict.fromkeys(slugs):
        if not SLUG.fullmatch(slug): raise ValueError('Invalid slug: '+slug)
        path=cache/(slug+'.json')
        try:
            previous=json.loads(path.read_bytes()) if path.exists() else None
            if previous and not refresh:
                pair=previous; status='cached'
            else:
                graph=fetch(session,f'https://roadmap.sh/{slug}.json',delay)
                tree=fetch(session,f'https://roadmap.sh/api/v1-roadmap-tree-mapping/{slug}',delay)
                digest=hashlib.sha256(encode([graph,tree])).hexdigest()
                pair={'graph':graph,'tree':tree,'hash':digest,'checked_at':datetime.now(timezone.utc).isoformat()}
                status='unchanged' if previous and previous['hash']==digest else 'updated' if previous else 'new'
            if status != 'cached': atomic(cache/'raw'/ (slug+'.json'),encode(pair))
            rows,details=reconcile(slug,pair['graph'],pair['tree'])
            atomic(path,encode(pair)); updates[slug]=rows
            (cache/'raw'/(slug+'.json')).unlink(missing_ok=True)
            merge(output,{slug:rows})
            report[slug]={'status':status,'topics':len(rows),'hash':pair['hash'],'validation':details}
        except Exception as e:
            report[slug]={'status':'failed','error':str(e)}
            if isinstance(e,ValidationError): report[slug]['validation']=e.details
            if isinstance(e,PermissionError):
                save_report(); break
        save_report()
        print(slug,report[slug],flush=True)
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('--authorized',action='store_true');p.add_argument('--skills',nargs='+');p.add_argument('--all',action='store_true');p.add_argument('--failed-only',action='store_true');p.add_argument('--refresh',action='store_true');p.add_argument('--delay',type=float,default=2);p.add_argument('--output',type=Path,default=ROOT);p.add_argument('--cache',type=Path,default=ROOT/'cache');a=p.parse_args()
    if not a.authorized:p.error('Obtain permission for automated collection and intended use before passing --authorized.')
    if sum([a.all,bool(a.skills),a.failed_only])!=1:p.error('Choose --all, --skills or --failed-only')
    if a.delay<2:p.error('Minimum delay is 2 seconds')
    slugs=json.loads((ROOT/'roadmap_slugs.json').read_text()) if a.all else a.skills
    if a.failed_only:
        path=a.output/'collection_report.json'
        if not path.exists():p.error('No previous report')
        slugs=[k for k,v in json.loads(path.read_bytes()).items() if v['status']=='failed']
        if not slugs: print('No failed roadmaps'); return 0
    a.cache.mkdir(parents=True,exist_ok=True); lock=a.cache/'collector.lock'
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:p.error('Collector already running; remove stale lock only after checking processes')
    os.close(fd)
    try:
        report=collect(slugs,a.output,a.cache,a.refresh,a.delay)
        print(f'{sum(r["status"]!="failed" for r in report.values())}/{len(slugs)} successful')
        return int(len(report)!=len(slugs) or any(r['status']=='failed' for r in report.values()))
    finally:lock.unlink(missing_ok=True)
if __name__=='__main__':raise SystemExit(main())
