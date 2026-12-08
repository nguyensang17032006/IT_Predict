"""Demand-driven registry and GfG public search discovery."""
import csv, io, os, re
from collections import Counter
from .run_sync import ROOT, BASE, HOST, url_normal, clean_title, atomic, write
REGISTRY=ROOT/'skill_registry.csv'

def build_registry():
    from src.roadmap.engine import skills, SLUGS, CURRICULUM, order, curriculum_topics
    with (ROOT.parent/'preprocessing_data/output/jobs_clean.csv').open(encoding='utf-8-sig') as f:
        counts=Counter(s for r in csv.DictReader(f) if r['status']=='active' for s in skills(r['skills_std']))
    with (ROOT/'curriculum/skills.csv').open(encoding='utf-8-sig') as f:
        slugs={r['skill_id'] for r in csv.DictReader(f)} & set(CURRICULUM)
    def slug(s):return SLUGS.get(s,s.lower().replace(' ','-'))
    selected={s for s in counts if slug(s) in slugs}
    previous={}
    if REGISTRY.exists():
        with REGISTRY.open(encoding="utf-8-sig") as f:previous={r["skill_id"]:r for r in csv.DictReader(f)}
    unique={}
    for s in sorted(selected,key=lambda s:(-counts[s],s)):unique.setdefault(slug(s),s)
    selected=set(unique.values())
    rows=[]
    for s in sorted(selected,key=lambda s:(-counts[s],s)):
        rows.append(dict(skill=s,skill_id=slug(s),job_count=counts[s],curriculum_status='available' if slug(s) in slugs else 'fallback' if curriculum_topics(s) else 'unavailable',status=previous.get(slug(s),{}).get('status','candidate')))
    save_registry(rows)
    write(BASE/'reports/registry_report.json',{'skills':len(rows),'excluded_job_skills':sorted(set(counts)-selected),'missing_curriculum':sorted(s for s in selected if not curriculum_topics(s))})
    return rows

def save_registry(rows):
    b=io.StringIO();w=csv.DictWriter(b,fieldnames=['skill','skill_id','job_count','curriculum_status','status']);w.writeheader();w.writerows(rows);atomic(REGISTRY,b.getvalue().encode('utf-8-sig'))

def record_hub(skill,url,title,count):
    from .run_sync import hub_id,skill_id,now,read
    path=BASE/'tutorial_hubs.json';state=read(path);hid=hub_id(url);old=state.get(hid,{})
    payload=dict(hub_id=hid,skill_id=old.get('skill_id',skill_id(skill)),skill_ids=sorted(set(old.get('skill_ids',[]))|{skill_id(skill)}),title=title,url=url,status='active')
    changed=any(old.get(k)!=v for k,v in payload.items())
    state[hid]={**payload,'version':old.get('version',0)+int(changed),'first_seen_at':old.get('first_seen_at',now()),'last_checked_at':now(),'last_crawled_at':now(),'article_count':count}
    write(path,state);b=io.StringIO();w=csv.DictWriter(b,fieldnames=list(state[hid]));w.writeheader();w.writerows({**r,'skill_ids':__import__('json').dumps(r['skill_ids'])} for r in state.values());atomic(BASE/'tutorial_hubs.csv',b.getvalue().encode('utf-8-sig'))
    return hid

def parse_search(html_text,skill,keyword):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    soup=BeautifulSoup(html_text,'html.parser');out={}
    # Only search result containers, not global navigation or advertisements.
    for a in soup.select('.gsc-webResult .gs-title a[href], a.gs-title[href], .search-results a[href], .search-result a[href], [data-testid="search-result"] a[href]'):
        try:u=url_normal(urljoin('https://'+HOST,a['href']))
        except ValueError:continue
        title=clean_title(a.get_text(' ',strip=True))
        if title:out[u]=dict(skill=skill,title=title,url=u,status='unverified',collection_method='on_demand',search_keyword=keyword)
    return list(out.values())

def search(skill, topic, client=None, keyword=None):
    from urllib.parse import urlencode
    from .run_sync import Client

    if client is None:
        with Client() as owned:
            return search(skill, topic, owned, keyword)

    keyword = keyword or f'{skill} {topic}'.strip()

    url = 'https://' + HOST + '/search/?' + urlencode({
        'gq': keyword
    })

    print(f'[SEARCH] {keyword}', flush=True)

    if os.getenv('GFG_SEARCH_AUTHORIZED') != '1':
        raise PermissionError('Search authorization required')

    response = client.fetch(
        url,
        'a.gs-title[href], .gs-no-results-result'
    )

    response.raise_for_status()

    rows = parse_search(response.text, skill, keyword)

    print(f'[RESULTS] {keyword}: {len(rows)}', flush=True)

    return rows

def topic_queries(skill,topic,chapter=''):
    from .topic_matching import queries
    return queries(skill,topic,chapter)

def find_tutorial(skill, client=None):
    queries = [
        f'{skill} Tutorial',
        f'Learn {skill}',
        f'{skill} Complete Guide'
    ]

    for keyword in queries:
        rows = search(
            skill,
            'Tutorial',
            client,
            keyword=keyword
        )

        for r in rows:
            title = r['title'].casefold()

            if skill.casefold() in title and any(
                x in title for x in (
                    'tutorial',
                    'programming language',
                    'complete guide'
                )
            ):
                print(
                    f'[FOUND] {skill}: {r["url"]}',
                    flush=True
                )
                return r['url']

    print(f'[NO_TUTORIAL] {skill}', flush=True)
    return ''
