"""Audit Roadmap leaf topics and fill missing GFG metadata. Run from project root."""
import argparse,csv,os,sys
from collections import defaultdict,Counter
from .topic_matching import general
from .run_sync import ROOT,BASE,Client,read,write,sync,export,locked,excluded,authorized,normalized_skill,hub_id,url_normal
from .skill_registry import search,topic_queries
from src.roadmap.engine import article_match,SLUGS,KB

def topics(all_leaves=False):
    names={v:k for k,v in SLUGS.items()}
    names.update({k.lower().replace(' ','-'):k for k in KB if k.lower().replace(' ','-') not in names})
    with (ROOT/'skill_registry.csv').open(encoding='utf-8-sig') as f:
        names.update({r['skill_id']:r['skill'] for r in csv.DictReader(f)})
    with (ROOT/'curriculum/skill_topics.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    parents={(r['skill_id'],p) for r in rows for p in [' > '.join(r['path'].split(' > ')[:i]) for i in range(1,len(r['path'].split(' > ')))]}
    for r in rows:
        if (all_leaves or r['default_selected']=='True') and (r['skill_id'],r['path']) not in parents:
            yield names.get(r['skill_id'],r['skill_id']),r

def index(state):
    out=defaultdict(list)
    for r in state.values():
        if r['status']=='active' and not excluded(r['url'],r['title']):
            for s in r['skills']:out[s.casefold()].append(r)
    return out

def audit(state,groups,match):
    eligible={r['resource_id']:r for r in state.values() if r['status']=='active' and not excluded(r['url'],r['title'])}
    tutorial={rid for rid,r in eligible.items() if any(o.get('hub_id') for o in r.get('origins',[]))}
    used=set(); details=[]; per=[]
    for skill,ts in groups.items():
        count=0; ids=set(); sid=ts[0]['skill_id']
        for t in ts:
            r=match(skill,t)
            if r:count+=1;used.add(r['resource_id']);ids.add(r['resource_id'])
            details.append(dict(skill=skill,skill_id=sid,topic_id=t['topic_id'],topic=t['topic_name'],resource_id=r['resource_id'] if r else '',title=r['title'] if r else '',status='metadata_match' if r else 'unmapped'))
        local={rid for rid,r in eligible.items() if sid in r.get('skill_ids',[])}
        per.append(dict(skill=skill,roadmap_topics=len(ts),gfg_articles=len(local),tutorial_articles=len(local&tutorial),mapped=count,unmapped=len(ts)-count,used_articles=len(ids)))
    total=len(details);mapped=sum(x['status']=='metadata_match' for x in details)
    result=dict(roadmap_topics=total,roadmap_all_leaf_topics=len({(t['skill_id'],t['topic_id']) for _,t in topics(True)}),gfg_total_records=len(state),gfg_unique_eligible_articles=len(eligible),gfg_tutorial_hubs=len(read(BASE/'tutorial_hubs.json')),gfg_tutorial_articles=len(tutorial),gfg_statuses=dict(Counter(r['status'] for r in eligible.values())),mapped_roadmap_topics=mapped,unmapped_roadmap_topics=total-mapped,used_gfg_articles=len(used),unused_gfg_articles=len(set(eligible)-used),coverage=mapped/total if total else 0,by_skill=per,basis='Local snapshot; default selected leaf topics; metadata matches, not human verified relevance')
    print(f'[AUDIT] Roadmap topics: {total} | GFG articles: {len(eligible)} | Tutorial articles: {len(tutorial)}',flush=True)
    print(f'[AUDIT] Mapped: {mapped} | Unmapped: {total-mapped} | Coverage: {result["coverage"]:.2%}',flush=True)
    write(BASE/'reports/gap_audit.json',result)
    import io
    from .run_sync import atomic
    buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=['skill','skill_id','topic_id','topic','resource_id','title','status']);w.writeheader();w.writerows(details);atomic(BASE/'reports/gap_audit_topics.csv',buf.getvalue().encode('utf-8-sig'))
    return total,total-mapped

def main():
    from dotenv import load_dotenv
    from contextlib import nullcontext
    from .run_sync import skill_id
    load_dotenv(ROOT.parent/'.env')
    p=argparse.ArgumentParser();p.add_argument('--audit',action='store_true');p.add_argument('--skill');p.add_argument('--limit',type=int,default=0);p.add_argument('--retry',action='store_true');a=p.parse_args()
    path=BASE/'state.json';report=BASE/'reports/gap_report.json';checkpoint=BASE/'reports/gap_checkpoint.json'
    with (nullcontext() if a.audit else locked(BASE)):
        state=read(path);idx=index(state);groups=defaultdict(list)
        seen=set()
        for skill,t in topics():
            key=(t['skill_id'],t['topic_id'])
            if key in seen:continue
            seen.add(key)
            if not a.skill or a.skill.casefold() in (skill.casefold(),t['skill_id']):groups[skill].append(t)
        def match(skill,t):return article_match(skill,t['topic_name'],[r for r in state.values() if r['status']=='active' and not excluded(r['url'],r['title'])] if general(skill,t['topic_name']) else idx[skill.casefold()],'both')
        total,missing=audit(state,groups,match)
        if a.audit:return
        if not authorized() or os.getenv('GFG_SEARCH_AUTHORIZED')!='1':raise PermissionError('Explicit collection authorization required')
        cp=read(checkpoint)
        if cp.get('matching_version')!=4:cp['unmapped']={};cp['matching_version']=4
        done=cp.setdefault('unmapped',{});cache=cp.setdefault('search_cache',{});hubs_done=cp.setdefault('hubs',{})
        if a.retry:done.clear();cache.clear();hubs_done.clear()
        def save():write(path,state);write(checkpoint,cp)
        def candidates(skill,rows):
            return [{**r,'source':'gfg','skills':[skill],'resource_id':r['url']} for r in rows if not excluded(r['url'],r['title'])]
        def verify_match(client,skill,t,rows):
            nonlocal idx
            pool=candidates(skill,rows)
            while pool:
                best=article_match(skill,t['topic_name'],pool,'both')
                if not best:
                    for r in pool:print('[REJECT]',t['topic_name'],'->',r['title'], '(metadata mismatch)',flush=True)
                    return None
                pool.remove(best)
                old=state.get(hub_id(best['url']),{})
                v={**best,'title':old['title'],'status':'active'} if old.get('status')=='active' else client.verify(best)
                if v and v['status']=='active' and article_match(skill,t['topic_name'],candidates(skill,[v]),'both'):
                    v['collection_method']='gap_fill';v['skill']=skill;sync(state,[v]);save();idx=index(state)
                    return match(skill,t)
            return None
        attempts=[];searched=0
        try:
            with Client() as client:
                # Complete every known tutorial before starting keyword searches.
                registry={t['skill_id']:skill for skill,ts in groups.items() for t in ts}
                hubs=read(BASE/'tutorial_hubs.json')
                for h in hubs.values():
                    if h.get('status')!='active':continue
                    for sid in h.get('skill_ids',[h.get('skill_id')]):
                        if a.skill and sid not in registry:continue
                        skill=registry.get(sid,sid)
                        print('[HUB]',skill,h['url'],flush=True)
                        found=client.discover(skill,h['url'])
                        skipped=added=failed=0
                        for row in found:
                            rid=hub_id(row['url']);old=state.get(rid,{})
                            if old.get('status')=='active' and old.get('title') and '%%' not in old['title']:
                                # Associate existing URL with this hub without fetching again.
                                sync(state,[{**row,'title':old['title'],'status':'unverified'}]);skipped+=1;continue
                            try:v=client.verify(row)
                            except (ValueError,OSError) as exc:
                                print('[LESSON_ERROR]',row['url'],str(exc),flush=True);failed+=1;continue
                            if v and v['status']=='active':
                                sync(state,[v]);added+=1;save()
                            else:failed+=1
                        save();idx=index(state)
                        print(f'[HUB_DONE] Found: {len(found)} | Skipped: {skipped} | Added: {added} | Failed: {failed}',flush=True)
                # Retry prior unmapped topics using refreshed tutorials and search results.
                done.clear();cache.clear();write(checkpoint,cp)
                for skill,ts in groups.items():
                    sid=ts[0]['skill_id']
                    pending=[t for t in ts if not match(skill,t)]
                    print(f'[SKILL] {skill}: {len(ts)-len(pending)} local matches, {len(pending)} gaps',flush=True)
                    for t in ts:
                        existing=match(skill,t)
                        if existing:
                            if sid not in existing.get('skill_ids',[]):
                                sync(state,[{**existing,'skill':skill,'collection_method':'shared_prerequisite'}]);save();idx=index(state)
                            continue
                        key=sid+'|'+t['topic_id']
                        if key in done:continue
                        if a.limit>0 and searched>=a.limit:return
                        searched+=1;chosen=None
                        print('[GAP]',skill,t['topic_name'],flush=True)
                        for q in topic_queries(skill,t['topic_name'],t['chapter']):
                            ck=sid+'|'+q.casefold()
                            if ck not in cache:
                                cache[ck]=search(skill,t['topic_name'],client,keyword=q);write(checkpoint,cp)
                            chosen=verify_match(client,skill,t,cache[ck])
                            if chosen:break
                        if not chosen:done[key]=True
                        save();attempts.append({'skill':skill,'topic_id':t['topic_id'],'status':'matched' if chosen else 'unmapped'})
                        print('[MATCHED]' if chosen else '[UNMAPPED]',skill,t['topic_name'],flush=True)
        except KeyboardInterrupt:print('[PAUSE] Interrupted; progress saved',flush=True)
        finally:
            save();export(state,BASE)
            write(report,{'total':total,'covered_before':total-missing,'covered_after':sum(bool(match(s,t)) for s,ts in groups.items() for t in ts),'attempts':attempts})
if __name__=='__main__':main()
