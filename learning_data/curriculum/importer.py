"""Import user-provided graph/tree pairs; visual order is not a prerequisite claim."""
import argparse,csv,json,re
from pathlib import Path

def parse(graph,tree):
    slug=graph['slug']; nodes={n['id']:n for n in graph['nodes'] if n['type'] in ('topic','subtopic')}
    paths={t['nodeId']:t['text'].split(' > ') for t in tree}
    if set(nodes)!=set(paths): raise ValueError('Graph/tree node mismatch: '+slug)
    def pos(n):
        p=n.get('positionAbsolute') or n['position'];return p['y'],p['x'],n['id']
    bypath={tuple(p):i for i,p in paths.items()}
    def key(i):
        p=paths[i];return tuple(pos(nodes[bypath[tuple(p[:j])]]) for j in range(2,len(p)+1) if tuple(p[:j]) in bypath)
    rows=[]
    for order,i in enumerate(sorted(nodes,key=key),1):
        n=nodes[i]; p=paths[i]; label=(n['data'].get('legend') or {}).get('label','').lower(); kind='recommended' if 'personal recommendation' in label else 'alternative' if 'alternative option' in label else 'flexible' if 'not strict' in label else 'unmarked'
        rows.append(dict(skill_id=slug,topic_id=i,topic_name=n['data']['label'],chapter=p[1],path=' > '.join(p),node_type=n['type'],recommendation=kind,default_selected=kind!='alternative',learning_order=order,order_basis='visual_hierarchy_inferred',source_url='https://roadmap.sh/'+slug))
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,default=Path(__file__).parent);a=p.parse_args(); rows=[]
    for f in sorted(a.input.glob('*_graph.json')):
        rows+=parse(json.loads(f.read_text(encoding='utf-8-sig')),json.loads(f.with_name(f.name.replace('_graph','_tree')).read_text(encoding='utf-8-sig')))
    if not rows:raise ValueError('No graph/tree pairs')
    a.output.mkdir(parents=True,exist_ok=True)
    for name,data in [('skill_topics.csv',rows),('skills.csv',[dict(skill_id=s,source_url='https://roadmap.sh/'+s) for s in sorted({r['skill_id'] for r in rows})])]:
        with (a.output/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    print(len(rows),'topics imported')
if __name__=='__main__':main()
