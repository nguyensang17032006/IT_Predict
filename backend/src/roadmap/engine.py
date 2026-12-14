"""Independent roadmap domain. No salary or crawler schema changes."""
import re, math, csv, json
from pathlib import Path
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse
from functools import lru_cache
from difflib import SequenceMatcher

ROOT=Path(__file__).resolve().parents[3]
KB=json.loads(Path(__file__).with_name('knowledge.json').read_text(encoding='utf-8'))
# Legacy KB supplies aliases and cross-skill relationships only.
CURRICULUM={}
_curr=ROOT/'learning_data/curriculum/skill_topics.csv'
if _curr.exists():
    with _curr.open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['default_selected']=='True':CURRICULUM.setdefault(r['skill_id'],[]).append(r)
SLUGS={'Java':'java','React':'react','JavaScript':'javascript','C++':'cpp','C#':'csharp','SQL Server':'sql-server','REST API':'api-design','Software Testing':'qa','Spring':'spring-boot','Node.js':'nodejs','PostgreSQL':'postgresql'}
for name in ('C','C++','C#','SQL Server','Go','Rust','PHP','Kotlin','Swift','Ruby','Angular','Vue'):
    KB.setdefault(name,{'aliases':[],'requires':[],'topics':[],'practice':''})
for name,v in KB.items():
    entries=CURRICULUM.get(SLUGS.get(name,name.lower().replace(' ','-')),[])
    v['topics']=[r['topic_name'] for r in entries if not any(t['path'].startswith(r['path']+' > ') for t in entries)]
    v['practice']=''
KB['REST API']['aliases']+=['api','http','json']
KB['C++']['aliases']+=['cpp'];KB['C#']['aliases']+=['csharp'];KB['SQL Server']['aliases']+=['sqlserver','mssql']
ALIASES={a.casefold():k for k,v in KB.items() for a in [k,*v['aliases']]}
def canonical(s):
    s=str(s).strip(); return ALIASES.get(s.casefold(),s.casefold())
def skills(value):
    return {canonical(x) for x in (value if isinstance(value,list) else str(value or '').split(';')) if str(x).strip() and str(x).lower() not in ('unknown','nan','none')}
@lru_cache(maxsize=30000)
def detect(text):
    return {k for a,k in ALIASES.items() if re.search(r'(?<!\w)'+re.escape(a)+r'(?!\w)',text,re.I)}
def safe_url(url):
    p=urlparse(str(url)); return p.scheme in ('https','http') and bool(p.hostname) and not p.username and not p.password

def gap(job,known):
    required=skills(job.get('skills_std'))
    if not required: required=detect(job.get('requirements') or '')
    known=skills(known)
    return {'required':sorted(required),'matched':sorted(required&known),'missing':sorted(required-known),'coverage':len(required&known)/len(required) if required else None,'experience_required':job.get('experience_years'),'title':job.get('title'),'url':job.get('url')}

def order(target,known):
    pending=set(target)-set(known); todo=list(pending)
    while todo:
        for p in KB.get(todo.pop(),{}).get('requires',[]):
            if p not in known and p not in pending:pending.add(p);todo.append(p)
    done=set(known); result=[]
    while pending:
        ready=[s for s in pending if set(KB.get(s,{}).get('requires',[]))<=done]
        if not ready:raise ValueError('Cyclic prerequisites')
        s=min(ready,key=lambda s:(-sum(s in KB.get(t,{}).get('requires',[]) for t in pending),-(s in target),s))
        pending.remove(s);done.add(s);result.append(s)
    return result

def tokens(s):return set(re.findall(r'\w+',str(s).casefold()))
def preferences(p):
    def integer(k,lo,hi):
        v=p.get(k)
        if isinstance(v,bool) or not isinstance(v,int) or not lo<=v<=hi:raise ValueError('Invalid '+k)
        return v
    h=integer('hours',1,8); d=integer('days',1,7); w=integer('weeks',1,52)
    lang=p.get('language','both'); source='gfg'; budget='free'
    if lang not in ('vi','en','both') or source!='gfg' or budget not in ('free','any'):raise ValueError('Invalid preferences')
    return h*d*w,lang,source,budget,h*d,w

# Topic-first planner used by the interactive roadmap endpoint.
SLUGS.update({'Express.js':'expressjs','NestJS':'nestjs','Kafka':'kafka','Git':'git-github','Go':'golang','PostgreSQL':'postgresql-dba','Power BI':'power-bi'})

def curriculum_topics(skill):
    entries=CURRICULUM.get(SLUGS.get(skill,skill.lower().replace(' ','-')),[])
    leaves=[r for r in entries if not any(t['path'].startswith(r['path']+' > ') for t in entries)]
    if not leaves and KB.get(skill,{}).get('fallback_topics'):
        leaves=[dict(topic_id='fallback-'+str(i),topic_name=t,chapter=skill+' fundamentals',order_basis='curated_fallback') for i,t in enumerate(KB[skill]['fallback_topics'])]
    if skill=='CI/CD':
        leaves=[dict(topic_id='ci-'+str(i),topic_name=t,chapter='CI/CD fundamentals') for i,t in enumerate(('Continuous Integration','Build Pipeline','Automated Testing','Continuous Delivery','Deployment'))]
    if skill=='Java':
        basics=['Basic Syntax','Variables and Scopes','Data Types','Math Operations','Conditionals','Loops','Arrays','Strings and Methods','Type Casting','Lifecycle of a Program','Basics of OOP']
        leaves=sorted(leaves,key=lambda r: basics.index(r['topic_name'].strip()) if r['topic_name'].strip() in basics else len(basics)+int(r['learning_order']))
    return sorted(leaves,key=lambda r:int(r.get('learning_order',0))) if skill!='Java' else leaves

TOPIC_ALIASES={'variables and scopes':['variables','biến'],'data types':['kiểu dữ liệu'],'basic syntax':['syntax','cú pháp'],'conditionals':['if else','điều kiện'],'loops':['vòng lặp'],'arrays':['mảng'],'strings and methods':['strings','methods','chuỗi','phương thức'],'classes and objects':['class and object','lớp và đối tượng'],'what are apis':['api là gì','what is an api'],'why use version control?':['version control','quản lý phiên bản'],'git vs other vcs':['git vs svn','git vs other version control'],'installing git locally':['install git','git installation','cài đặt git'],'cluster (system)':['cluster'],'node (instance)':['node']}

def practice_minutes(topic):
    t=topic.casefold()
    if re.search(r'what is|what are|introduction|why |overview|usecases| vs ',t):return 0
    if re.search(r'concurrency|multithread|replication|sharding|distributed|transaction|security',t):return 30
    if re.search(r'install|setup|variable|syntax|data type|configuration',t):return 10
    return 15

def curriculum_plan(target,known,prefs,rows,mapping=None,selected=None):
    budget,lang,_,_,weekly,requested=preferences(prefs)
    ordered=order(target,known); slots=[]; phases=[]; used=set(); blocked=set(); daily=prefs['hours']*60; capacity=int(weekly*60)
    for skill in ordered:
        topics=curriculum_topics(skill); topics=[t for t in topics if selected is None or skill+':'+t['topic_id'] in selected]; requires=KB.get(skill,{}).get('requires',[])
        phase=dict(skill=skill,status='unplanned',hours=0,resources=[],practice_hours=0,requires=requires,topics=[t['topic_name'] for t in topics],uncovered_topics=[],deferred_topics=[],reason='curriculum_unavailable')
        phases.append(phase)
        if not topics and selected is not None and curriculum_topics(skill):
            phase.update(status='skipped',reason='user_selection');continue
        if not topics or blocked.intersection(requires):
            blocked.add(skill)
            if topics:phase['reason']='prerequisite_unavailable'
            continue
        for t in topics:
            name=t['topic_name']; practice=min(practice_minutes(name),daily-5)
            match=article_match(skill,name,rows,lang) if mapping is None else mapped_article(skill,t,rows,lang,mapping)
            watch=min(daily-practice,15 if practice==0 else 30 if practice<=15 else 45)
            minutes=watch+practice
            if not slots or slots[-1]['minutes']+minutes>capacity:slots.append(dict(week=len(slots)+1,minutes=0,lessons=[]))
            lesson=dict(id=skill+':'+t['topic_id'],skill=skill,chapter=t['chapter'],topic=name,hours=minutes/60,minutes=minutes,resource=None,practice_hours=practice/60,curriculum_source=t.get('order_basis','curated_fallback' if skill=='CI/CD' else 'dataset'))
            if match:
                r=match
                lesson['resource']=dict(resource_id=r['resource_id'],title=r['title'],url=r['url'],hours=watch/60,coverage_evidence='title_candidate',source='gfg',status=r['status'])
            else:phase['uncovered_topics'].append(name)
            lesson['resource_status']='matched' if match else 'unmapped'
            slots[-1]['lessons'].append(lesson);slots[-1]['minutes']+=minutes;phase['status']='planned';phase['reason']='resources_pending' if phase['uncovered_topics'] else 'selected_scope'
        own=[l for w in slots for l in w['lessons'] if l['skill']==skill];phase['hours']=sum(l['minutes'] for l in own)/60;phase['practice_hours']=sum(round(l['practice_hours']*60) for l in own)/60
    for w in slots:w['hours']=w['minutes']/60
    total=sum(w['minutes'] for w in slots)/60;weeks=len(slots)
    result=dict(schema_version=3,phases=phases,schedule=slots,total_hours=total,budget_hours=budget,weekly_hours=weekly,weeks=weeks,requested_weeks=requested,additional_weeks=max(0,weeks-requested),daily_hours=prefs['hours'],days_per_week=prefs['days'],unplanned=[p['skill'] for p in phases if p['status']=='unplanned'],generator='curriculum')
    validate_curriculum(result,ordered,rows);return result

def validate_curriculum(result,ordered,rows):
    lessons=[l for w in result['schedule'] for l in w['lessons']];allowed={r['resource_id']:r for r in rows if available(r)};seen=[];segments=set()
    if [p['skill'] for p in result['phases']]!=ordered:raise ValueError('Missing skill')
    for w in result['schedule']:
        if not w['lessons'] or w['minutes']>result['weekly_hours']*60:raise ValueError('Weekly capacity')
    for l in lessons:
        if l['minutes']>result['daily_hours']*60:raise ValueError('Lesson capacity')
        if not seen or seen[-1]!=l['skill']:seen.append(l['skill'])
        r=l['resource']
        if r:
            original=allowed[r['resource_id']]
            if r['url']!=original['url']:raise ValueError('Invalid resource URL')
    if seen!=[p['skill'] for p in result['phases'] if p['status']=='planned']:raise ValueError('Skill order')
    return True


def available(row):
    from urllib.parse import urlsplit
    p=urlsplit(row.get('url',''))
    return row.get('source')=='gfg' and row.get('status') in ('active','unverified') and p.scheme=='https' and p.netloc=='www.geeksforgeeks.org'

def load_resources(path):
    path=Path(path)
    if not path.exists():return []
    import sys
    if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
    from learning_data.run_sync import excluded
    return [r for r in json.loads(path.read_text(encoding='utf-8')).values() if available(r) and not excluded(r['url'],r['title'])]

def article_match(skill,topic,rows,lang):
    if lang=='vi':return None
    from urllib.parse import urlsplit
    def norm(s):
        s=re.sub(r'\bobject[ -]+oriented[ -]+programming\b','oop',s.casefold())
        s=re.sub(r'\boops\b','oop',s)
        s=re.sub(r'\btree[ -]+of[ -]+thoughts?\b|\btot\b','tree thought',s)
        s=re.sub(r'\bchain[ -]+of[ -]+thoughts?\b|\bcot\b','chain thought',s)
        return ' '.join(re.findall(r'[\w+#]+',s))
    def mentions(s, name):return bool(re.search(r'(?<![\w+#])'+re.escape(name.casefold())+r'(?![\w+#])',s.casefold()))
    aliases={'variables and scopes':['variables'],'strings and methods':['strings and methods'],'lifecycle of a program':['program execution','jdk jre jvm'],'math operations':['operators','arithmetic operators'],'input output':['basic input and output','input and output'],'basic input/output':['basic input and output'],'wrapper classes':['wrapper classes java'],'basics of oop':['oop','object oriented programming'],'oop':['object oriented programming'],'conditionals':['if else','conditional statements'],'loops':['loop','looping statements'],'classes and objects':['class and object']}
    filler={'basic','basics','introduction','intro','beginner','beginners','tutorial','explained','guide','in','of','for','to','the','a','an','concept','concepts','fundamentals','overview','with','examples','example','and'}
    names=[topic,*aliases.get(topic.casefold(),[])]
    skill_names=[skill,SLUGS.get(skill,skill),*KB.get(skill,{}).get('aliases',[])]
    def core(s):
        words=set(norm(s).split())-filler
        return {w[:-3]+'y' if len(w)>5 and w.endswith('ies') else w[:-1] if len(w)>3 and w.endswith('s') and not w.endswith(('ss','us','is')) else w for w in words}
    generic={'programming','development','system','application','design','type','method','tool','data','management','use','using','learn','understand','work','standard','model','feature','language','geeksforgeeks'}
    skill_words=set().union(*(core(n) for n in skill_names if n))
    def distinctive(words):return words-generic-skill_words
    import sys
    if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
    from learning_data.topic_matching import general, general_score
    candidates=[]
    languages={'java','javascript','python','c++','c#','kotlin','ruby','php','rust','swift','typescript','golang'}
    language_aliases={'cpp':'c++','csharp':'c#','js':'javascript','ts':'typescript','go':'golang'}
    target=language_aliases.get(skill.casefold(),skill.casefold())
    for r in rows:
        if not available(r):continue
        tagged=skill.casefold() in {x.casefold() for x in r.get('skills',[])}
        title=r['title']; path=urlsplit(r['url']).path.strip('/').split('/')
        evidence=any(mentions(title,n) for n in skill_names if n) or any(norm(path[0])==norm(n) for n in skill_names if n and path)
        # Skill association is required for ordinary local candidates, but title/URL evidence is only a bonus.
        if not tagged and not evidence and not general(skill,topic):continue
        if target in languages:
            competing={n for n in languages if n!=target and mentions(title,n)}
            category=language_aliases.get(path[0].casefold(),path[0].casefold()) if path else ''
            if competing or (category in languages and category!=target):continue
        base=title
        for n in sorted(skill_names,key=len,reverse=True):
            if n:base=re.sub(r'(?i)(?<![\w+#])'+re.escape(n)+r'(?![\w+#])',' ',base)
        base=norm(base); actual=core(base)-skill_words; score=general_score(skill,topic,title)
        for n in names:
            wanted=core(n)-skill_words
            if distinctive(wanted) and norm(n) in (norm(title),base):score=max(score,100)
            elif distinctive(wanted) and actual==wanted:score=max(score,90)
            elif distinctive(wanted) and wanted<=actual:score=max(score,70)
            elif len(wanted)==len(actual) and distinctive(wanted) and all(any(a==b or (min(len(a),len(b))>=5 and SequenceMatcher(None,a,b).ratio()>=0.88) for b in actual) for a in wanted):score=max(score,60)
            if distinctive(wanted & actual):
                score=max(score,35+min(15,int(15*len(wanted & actual)/len(wanted))))
        if score:candidates.append((score*10+int(evidence)*2+int(tagged),r['status']=='active',-len(title),r['resource_id'],r))
    return max(candidates,key=lambda x:x[:4])[-1] if candidates else None


def load_mapping(path):
    file=Path(path).parent/'topic_article_mapping.csv'
    if not file.exists():return {}
    with file.open(encoding='utf-8-sig') as f:
        return {(r['skill_id'],r['topic_id']):r for r in csv.DictReader(f)}

def mapped_article(skill,topic,rows,lang,mapping):
    if lang=='vi':return None
    slug=SLUGS.get(skill,skill.lower().replace(' ','-'))
    entry=mapping.get((slug,topic['topic_id']))
    if entry:
        for r in rows:
            if r['resource_id']==entry['resource_id'] and str(r.get('version'))==entry['article_version'] and r.get('status')=='active' and article_match(skill,topic['topic_name'],[r],lang):return r
    return article_match(skill,topic['topic_name'],[r for r in rows if r.get('status')=='active'],lang)

def reschedule(plan):
    """Pack ordered topics into daily sessions without reducing estimated time."""
    lessons=[l for w in plan['schedule'] for l in w['lessons']]
    daily=round(plan['daily_hours']*60)
    days_per_week=plan['days_per_week']
    slots=[]
    def new_day():
        if not slots or len(slots[-1]['days'])>=days_per_week:
            slots.append(dict(week=len(slots)+1,minutes=0,lessons=[],days=[]))
        w=slots[-1]
        w['days'].append(dict(day=len(w['days'])+1,minutes=0,sessions=[]))
        return w,w['days'][-1]
    for l in lessons:
        remaining=l['minutes']
        theory=l.get('theory_minutes',remaining-round(l['practice_hours']*60))
        offset=0
        while remaining:
            if not slots or slots[-1]['days'][-1]['minutes']==daily:
                w,d=new_day()
            else:
                w=slots[-1];d=w['days'][-1]
            take=min(remaining,daily-d['minutes'])
            study=min(theory,take)
            d['sessions'].append(dict(lesson_id=l['id'],minutes=take,
                theory_minutes=study,practice_minutes=take-study,
                offset_minutes=offset,final=take==remaining))
            theory-=study;remaining-=take;offset+=take
            d['minutes']+=take;w['minutes']+=take
        w['lessons'].append(l)
    for w in slots:
        w['hours']=w['minutes']/60
        for d in w['days']:d['hours']=d['minutes']/60
    for p in plan['phases']:
        own=[l for l in lessons if l['skill']==p['skill']]
        p['hours']=sum(l['minutes'] for l in own)/60
        p['practice_hours']=sum(l['practice_hours'] for l in own)
    plan.update(schedule=slots,total_hours=sum(l['minutes'] for l in lessons)/60,
        weeks=len(slots),additional_weeks=max(0,len(slots)-plan['requested_weeks']))
    return plan
