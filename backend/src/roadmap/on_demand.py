"""Topic-scoped discovery with progress reporting and no retry cooldown."""
import os, sys, time, logging
from pathlib import Path
from .engine import ROOT, load_resources, curriculum_plan, order, curriculum_topics, CURRICULUM, SLUGS, load_mapping
log=logging.getLogger(__name__)

def replenish_curriculum(target, known):
    """Try missing skill roadmaps only with explicit permission; keep curated fallback."""
    from dotenv import load_dotenv
    load_dotenv(ROOT/'.env')
    if os.getenv('ROADMAP_CURRICULUM_AUTHORIZED')!='1':return
    if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
    from learning_data.curriculum.collector import collect, SLUG
    import csv, json
    folder=ROOT/'learning_data/curriculum'; cache=folder/'cache';cache.mkdir(parents=True,exist_ok=True)
    lock=cache/'collector.lock'
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:return
    os.close(fd)
    try:
        report_path=folder/'collection_report.json'
        previous=json.loads(report_path.read_text(encoding='utf-8')) if report_path.exists() else {}
        slugs=[]
        for skill in order(target,known):
            slug=SLUGS.get(skill,skill.lower().replace(' ','-').replace('.',''))
            if slug in CURRICULUM or not SLUG.fullmatch(slug) or skill=='CI/CD':continue
            
            slugs.append(slug)
        limit=max(0,int(os.getenv("ROADMAP_CURRICULUM_MAX_SKILLS","0")))
        if slugs:
            selected=slugs[:limit] if limit else slugs
            print(f"[ON-DEMAND][ROADMAP] Fetch: {selected}",flush=True)
            collect(selected,folder,cache)
        else:print("[ON-DEMAND][ROADMAP] No missing curriculum",flush=True)
        with (folder/'skill_topics.csv').open(encoding='utf-8-sig') as f:
            updated={}
            for row in csv.DictReader(f):
                if row['default_selected']=='True':updated.setdefault(row['skill_id'],[]).append(row)
        CURRICULUM.update(updated)
    except (OSError,ValueError,RuntimeError) as exc:log.warning('Curriculum discovery failed: %s',type(exc).__name__)
    finally:lock.unlink(missing_ok=True)

def replenish_content(path, plan, rows, progress=None):
    """Discover and index missing evidence, then let the caller retrieve again."""
    import json, hashlib
    from contextlib import closing
    from bs4 import BeautifulSoup
    from learning_data.run_sync import Client, authorized, locked, read, write, sync, export, url_normal, excluded, clean_title
    from learning_data.skill_registry import search, topic_queries
    from learning_data.content_rag import db, extract, chunks, MODEL
    from .content_search import model, title_match
    from .retrieval import fallback_candidate
    import numpy as np
    path=Path(path)
    allowed={r['resource_id']:r for r in rows if r['status']=='active'}
    missing=[l for w in plan['schedule'] for l in w['lessons'] if not l.get('retrieved_knowledge') or (os.getenv('ROADMAP_ON_DEMAND_WEAK','0')=='1' and not fallback_candidate(l,allowed))]
    def emit(msg):
        print('[ON-DEMAND][GFG] '+msg,flush=True)
        if progress:progress('Đang tạo lộ trình học tập: '+msg)
    emit(f'Missing topics: {len(missing)}')
    if not missing:return rows,False
    if not authorized() or os.getenv('GFG_SEARCH_AUTHORIZED')!='1' or os.getenv('GFG_CONTENT_AUTHORIZED')!='1' or os.getenv('ROADMAP_ON_DEMAND_AUTHORIZED','1')!='1':
        emit('SKIP: collection authorization disabled');return rows,False
    changed=False;attempted=set()
    limit=max(0,int(os.getenv('ROADMAP_ON_DEMAND_MAX_TOPICS','0')))
    try:
        with locked(path.parent), Client() as client, closing(db()) as c:
            state=read(path)
            for i,l in enumerate(missing[:limit] if limit else missing,1):
                skill,topic=l['skill'],l['topic'];slug=SLUGS.get(skill,skill.lower().replace(' ','-'))
                emit(f'{i}/{len(missing)} {skill} | {topic}: SEARCHING')
                q=model().encode([skill+' '+l['chapter']+' '+topic],normalize_embeddings=True)[0]
                found=False
                for keyword in topic_queries(skill,topic,l['chapter']):
                    emit('QUERY '+keyword)
                    try:
                        candidates=search(skill,topic,client,keyword=keyword)
                        candidates.sort(key=lambda r:title_match(topic,r['title'],skill),reverse=True)
                        for r in candidates:
                            url=url_normal(r['url']);rid=hashlib.sha256(url.encode()).hexdigest()[:24]
                            if excluded(url,r['title']) or (skill,topic,rid) in attempted:continue
                            attempted.add((skill,topic,rid))
                            old=state.get(rid,{})
                            if old.get('status')=='active' and skill.casefold() in {x.casefold() for x in old.get('skills',[])+old.get('skill_ids',[])} and c.execute('SELECT 1 FROM chunks WHERE resource_id=? AND model=?',(rid,MODEL)).fetchone():
                                continue
                            try:
                                emit('FETCH '+r['title'])
                                response=client.fetch(url);response.raise_for_status()
                                soup=BeautifulSoup(response.text,'html.parser');meta=soup.select_one('meta[property="og:title"]');h=soup.select_one('h1')
                                title=clean_title(meta.get('content') if meta else '')
                                if not title or '%%' in title:title=clean_title(h.get_text(' ',strip=True) if h else '')
                                if not title or '%%' in title or excluded(url,title) or not soup.select_one('meta[property="og:type"][content="article"]'):continue
                                text=extract(response.text);parts=chunks(text)
                                vectors=model().encode([title+'\n'+x for x in parts],normalize_embeddings=True)
                                terms=set(__import__('src.roadmap.engine',fromlist=['tokens']).tokens(topic))
                                direct,_=title_match(topic,title,skill)
                                scores=[(.85*float(v@q)+.15*len(terms & set(__import__('src.roadmap.engine',fromlist=['tokens']).tokens(t)))/max(1,len(terms)),float(v@q)) for t,v in zip(parts,vectors)]
                                threshold=float(os.getenv('ROADMAP_RAG_MIN_SCORE','0.55'))
                                if not any(s>=threshold or (direct and sem>=.35) for s,sem in scores):
                                    emit('REJECT '+title+' (low relevance)');continue
                                sync(state,[{**r,'url':url,'title':title,'status':'active','collection_method':'on_demand'}])
                                record=state.get(rid)
                                if not record or record['status']!='active':continue
                                with c:
                                    c.execute('INSERT OR REPLACE INTO articles VALUES (?,?,?,?,?,?)',(rid,url,title,json.dumps(record['skills']+record.get('skill_ids',[])),text,hashlib.sha256(text.encode()).hexdigest()))
                                    c.execute('DELETE FROM chunks WHERE resource_id=?',(rid,))
                                    c.executemany('INSERT INTO chunks VALUES (?,?,?,?,?)',[(rid+':'+str(j),rid,t,np.asarray(v,dtype=np.float32).tobytes(),MODEL) for j,(t,v) in enumerate(zip(parts,vectors))])
                                write(path,state);export(state,path.parent);changed=True;found=True
                                emit(f'SAVED {title} | {len(parts)} chunks | {rid}');break
                            except PermissionError:raise
                            except Exception as exc:emit(f'CANDIDATE ERROR {type(exc).__name__}: {exc}')
                        if found:break
                    except PermissionError:raise
                    except Exception as exc:emit(f'SEARCH ERROR {type(exc).__name__}: {exc}')
                emit(f'{skill} | {topic}: '+('INDEXED' if found else 'NO MATCH'))
    except FileExistsError:emit('SKIP: another dataset writer holds sync.lock')
    except PermissionError as exc:emit(f'STOP: {exc}')
    except Exception as exc:emit(f'ERROR {type(exc).__name__}: {exc}')
    emit(f'DONE | updated={changed}')
    return load_resources(path),changed
