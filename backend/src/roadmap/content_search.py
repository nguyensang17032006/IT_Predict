import json, os, sys, re
from functools import lru_cache
from .engine import ROOT, SLUGS, tokens
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from learning_data.content_rag import db, encoder, MODEL

@lru_cache(maxsize=1)
def model():
    print('[MODEL] Loading BGE-M3', flush=True)
    result=encoder()
    print('[MODEL] Ready', flush=True)
    return result

def title_terms(text,skill):
    words=set(re.findall(r'[a-z0-9]+',text.casefold()))
    return words-set(re.findall(r'[a-z0-9]+',skill.casefold()))-{'a','an','the','in','of','for','with','statement','query','examples','example','tutorial','basics','basic','introduction','how','to','and','geeksforgeeks'}

def title_match(topic,title,skill):
    a=title_terms(topic,skill); b=title_terms(title,skill)
    return bool(a and a<=b), len(a&b)/max(1,len(a))

def attach(plan,rows):
    import numpy as np
    from collections import defaultdict
    from contextlib import closing
    allowed={r['resource_id']:r for r in rows if r['status']=='active'}
    lessons=[l for w in plan['schedule'] for l in w['lessons']]
    groups=defaultdict(list)
    for l in lessons:l.update(retrieved_knowledge=[],resource_status='unmapped')
    if not lessons:return plan
    with closing(db()) as c:
        for rid,skills,cid,content,vec in c.execute('SELECT a.id,a.skills,c.id,c.content,c.vector FROM articles a JOIN chunks c ON a.id=c.resource_id WHERE c.model=?',(MODEL,)):
            if rid not in allowed:continue
            v=np.frombuffer(vec,dtype=np.float32)
            item=(rid,cid,content,v,set(tokens(content)))
            for s in {s.casefold() for s in json.loads(skills)}:groups[s].append(item)
    if not groups:return plan
    queries=[l['skill']+' '+l['chapter']+' '+l['topic'] for l in lessons]
    vectors=model().encode(queries,normalize_embeddings=True,batch_size=16,show_progress_bar=True)
    threshold=float(os.getenv('ROADMAP_RAG_MIN_SCORE','0.55'))
    matrices={}
    for i,(l,q) in enumerate(zip(lessons,vectors),1):
        skill=l['skill'];slug=SLUGS.get(skill,skill.lower().replace(' ','-'));terms=set(tokens(l['topic']));candidates=[]
        key=tuple(sorted({skill.casefold(),slug.casefold()}))+(q.shape,)
        if key not in matrices:
            unique={(r[0],r[1]):r for s in key[:-1] for r in groups.get(s,[]) if r[3].shape==q.shape}
            items=list(unique.values());matrices[key]=(items,np.stack([r[3] for r in items]) if items else None)
        items,mat=matrices[key]
        if mat is not None:
            for (rid,cid,content,v,words),semantic in zip(items,mat@q):
                semantic=float(semantic)
                if not np.isfinite(semantic):continue
                direct,title_score=title_match(l['topic'],allowed[rid]['title'],skill)
                lexical=len(terms&words)/max(1,len(terms))
                score=.85*semantic+.15*lexical+.10*title_score
                # Preserve semantic-only candidates under the original threshold.
                if .85*semantic+.15*lexical>=threshold or (direct and semantic>=.35):
                    candidates.append((direct,score,rid,cid,content,semantic,lexical))
        best=[];counts={}
        for direct,s,rid,cid,t,sem,lex in sorted(candidates,key=lambda x:(x[1],x[0]),reverse=True):
            if counts.get(rid,0)>=3:continue
            best.append(dict(resource_id=rid,chunk_id=cid,content=t,score=round(s,3),title=allowed[rid]['title'],title_match=direct,semantic=round(sem,3),lexical=round(lex,3)))
            counts[rid]=counts.get(rid,0)+1
            if len(best)>=8:break
        l['retrieved_knowledge']=best
        l['resource_status']='pending_analysis' if best else 'unmapped'
        print(f"[RAG] {i}/{len(lessons)} {skill} {l['topic']}: {len(best)} chunks",flush=True)
    return plan
