"""Authorized GFG content ingestion; resumable SQLite corpus and semantic index."""
import argparse, json, os, sqlite3, hashlib
from pathlib import Path
from bs4 import BeautifulSoup
BASE=Path(__file__).resolve().parent/'processed/articles'
MODEL='BAAI/bge-m3'
def db(path=None):
    p=Path(path or os.getenv('ROADMAP_CONTENT_DB',str(BASE/'content.sqlite3')));p.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(p,timeout=30);c.execute('PRAGMA journal_mode=WAL');c.execute('CREATE TABLE IF NOT EXISTS articles(id TEXT PRIMARY KEY, url TEXT, title TEXT, skills TEXT, content TEXT, digest TEXT)');c.execute('CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY, resource_id TEXT, content TEXT, vector BLOB, model TEXT)');return c

def extract(html):
    s=BeautifulSoup(html,'html.parser');root=s.select_one('.article--viewer_content, .article--viewer-content, article')
    if root is None:raise ValueError('Article content not found')
    for n in root.select('script,style,nav,aside,footer,header,button,iframe,form,.comment-section,.comments-section,.explore-section'):n.decompose()
    out=[]
    for n in root.find_all(['h1','h2','h3','h4','p','li','pre','table']):
        if n.find_parent(['pre','li','table','p']):continue
        t=n.get_text('\n' if n.name=='pre' else ' ',strip=True)
        if t.casefold() in ('explore','comment','comments'):break
        if t:out.append(t)
    text='\n\n'.join(out)
    if len(text)<150:raise ValueError('Insufficient article content')
    return text

def chunks(text):
    # Preserve paragraph boundaries when possible, cap long blocks by characters.
    out=[];current=''
    for p in text.split('\n\n'):
        for i in range(0,len(p),1800):
            part=p[i:i+1800]
            if len(current)+len(part)>2200 and current:out.append(current);current=''
            current=(current+'\n\n'+part).strip()
    if current:out.append(current)
    return out

def encoder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL)

def main():
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1]/'.env')
    p=argparse.ArgumentParser();p.add_argument('--skill');p.add_argument('--limit',type=int,default=0);p.add_argument('--audit',action='store_true');p.add_argument('--refresh',action='store_true');a=p.parse_args()
    from .run_sync import Client, excluded, url_normal
    rows=[r for r in json.loads((BASE/'state.json').read_text(encoding='utf-8')).values() if r['status']=='active' and not excluded(r['url'],r['title']) and (not a.skill or a.skill.casefold() in {str(x).casefold() for x in r['skills']+r.get('skill_ids',[])})]
    with db() as c:
        done={r[0] for r in c.execute('SELECT id FROM articles')};print(f'[AUDIT] Eligible: {len(rows)} | Indexed: {sum(r["resource_id"] in done for r in rows)} | Chunks: {c.execute("SELECT count(*) FROM chunks").fetchone()[0]}')
        if a.audit:return
        if os.getenv('GFG_CONTENT_AUTHORIZED')!='1':raise SystemExit('Set GFG_CONTENT_AUTHORIZED=1 only if authorized to collect and store content.')
        model=encoder();count=0
        with Client() as client:
            for r in rows:
                rid=r['resource_id']
                if rid in done and not a.refresh:continue
                if a.limit and count>=a.limit:break
                count+=1;print('[FETCH]',r['title'],flush=True)
                try:
                    response=client.fetch(url_normal(r['url']));response.raise_for_status();text=extract(response.text);digest=hashlib.sha256(text.encode()).hexdigest();old=c.execute('SELECT digest,title,skills FROM articles WHERE id=?',(rid,)).fetchone();skills_json=json.dumps(r['skills']+r.get('skill_ids',[]))
                    if old==(digest,r['title'],skills_json) and c.execute('SELECT 1 FROM chunks WHERE resource_id=? AND model=?',(rid,MODEL)).fetchone():
                        print('[UNCHANGED]',rid,flush=True);continue
                    parts=chunks(text);vectors=model.encode([r['title']+'\n'+x for x in parts],normalize_embeddings=True)
                    with c:
                        c.execute('INSERT OR REPLACE INTO articles VALUES (?,?,?,?,?,?)',(rid,r['url'],r['title'],json.dumps(r['skills']+r.get('skill_ids',[])),text,hashlib.sha256(text.encode()).hexdigest()))
                        c.execute('DELETE FROM chunks WHERE resource_id=?',(rid,));c.executemany('INSERT INTO chunks VALUES (?,?,?,?,?)',[(rid+':'+str(i),rid,t,v.astype('float32').tobytes(),MODEL) for i,(t,v) in enumerate(zip(parts,vectors))])
                    print('[SAVED]',rid,len(parts),flush=True)
                except (ValueError,OSError) as e:
                    if isinstance(e,PermissionError):raise
                    print('[ERROR]',str(e),flush=True)
if __name__=='__main__':main()
