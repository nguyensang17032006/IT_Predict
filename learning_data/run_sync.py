"""GfG link registry. No article bodies are stored. Run from project root."""
import argparse,csv,hashlib,json,os,re,time,unicodedata,html
from collections import Counter
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit,urljoin
from contextlib import contextmanager
from .curriculum.collector import atomic
ROOT=Path(__file__).resolve().parent
import sys
if str(ROOT.parent/"backend") not in sys.path:sys.path.insert(0,str(ROOT.parent/"backend"))
BASE=ROOT/'processed/articles'
HOST='www.geeksforgeeks.org'
PIPELINE_VERSION="3.1"
BLOCKED=re.compile(r"(?:^|[- /])(quiz|quizzes|mcq|mcqs|courses|course|advertisement|interview[- ]questions|career[- ]paths?|cheat[- ]sheets?|salary|salaries|practice-problems|jobs|category|tag)(?:[- /]|$)",re.I)
def clean_title(value):
 return " ".join(unicodedata.normalize("NFKC",html.unescape(str(value or ""))).split()).removesuffix(" - GeeksforGeeks").removesuffix(" | GeeksforGeeks").strip()
def normalized_skill(skill):
 from src.roadmap.engine import canonical
 value=canonical(skill)
 return {"elasticsearch":"Elasticsearch","dart":"Dart"}.get(value,value)
def skill_id(skill):
 from src.roadmap.engine import SLUGS,canonical
 skill=normalized_skill(skill)
 return SLUGS.get(skill,skill.lower().replace(' ','-'))
def hub_id(url):return hashlib.sha256(url_normal(url).encode()).hexdigest()[:24]
def now():return datetime.now(timezone.utc).isoformat()
def read(path):return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
def write(path,obj):atomic(path,json.dumps(obj,ensure_ascii=False,indent=2).encode())
def url_normal(url):
 p=urlsplit(str(url).strip());path=p.path.rstrip('/')+'/'
 if p.scheme not in ('http','https') or p.netloc not in (HOST,'geeksforgeeks.org') or not re.fullmatch(r'/(?:[a-z0-9-]+/){1,2}',path):raise ValueError('Invalid GfG article URL')
 return 'https://'+HOST+path
@contextmanager
def locked(folder):
 folder.mkdir(parents=True,exist_ok=True);lock=folder/'sync.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd)
 try:yield
 finally:lock.unlink(missing_ok=True)
def excluded(url,title):
 return bool(BLOCKED.search(urlsplit(url).path) or BLOCKED.search(title) or re.search(r'\b30 days of\b',title,re.I))
def candidates_to_verify(rows,state,limit=0,refresh=False):
 out=[];seen=set()
 for row in rows:
  url=url_normal(row['url']);rid=hashlib.sha256(url.encode()).hexdigest()[:24]
  key=(url,skill_id(row['skill']),row.get('hub_id',''))
  if key in seen:continue
  seen.add(key);old=state.get(rid,{})
  if not refresh and excluded(url,row['title']):
   print(f'[FILTERED] {row["title"]}',flush=True);continue
  if not refresh and old.get('status')=='active' and skill_id(row['skill']) in old.get('skill_ids',[]) and (not row.get('hub_id') or any(o.get('hub_id')==row['hub_id'] for o in old.get('origins',[]))):
   print(f'[SKIP_EXISTING] {old["title"]}',flush=True);continue
  out.append(row)
 return out[:limit] if limit>0 else out

def sync(state,rows,stamp=None,report=None):
 stamp=stamp or now();stats=Counter();issues=[];seen=set()
 for row in rows:
  stats['received']+=1
  try:
   url=url_normal(row.get('url',''));title=clean_title(row.get('title'));skill=clean_title(row.get('skill'))
   if not title or not skill or len(title)>250:raise ValueError('invalid metadata')
   from src.roadmap.engine import canonical
   skill=normalized_skill(skill)
   if excluded(url,title):raise ValueError('non-lesson resource')
   status=row.get('status','unverified')
   if status not in ('active','inactive','unverified'):raise ValueError('invalid status')
  except (ValueError,TypeError) as exc:
   stats['rejected']+=1;issues.append({'url':str(row.get('url',''))[:500],'reason':str(exc)});continue
  stats['cleaned']+=int(title!=row.get('title'));stats['normalized']+=int(url!=row.get('url') or skill!=row.get('skill'))
  key=(url,skill,row.get("hub_id",""),row.get("collection_method",""),row.get("search_keyword",""))
  if key in seen:stats['duplicate']+=1;continue
  seen.add(key);rid=hashlib.sha256(url.encode()).hexdigest()[:24];old=state.get(rid,{});groups=sorted({normalized_skill(x) for x in old.get('skills',[])}|{skill})
  if status=='unverified' and old:status=old['status'];title=old['title'] if old['status']=='active' else title
  origins=list(old.get('origins',[]))
  if not origins and old:origins=[dict(skill_id=skill_id(x),hub_id='',method='legacy',keyword='') for x in old.get('skills',[])]
  if row.get('collection_method') or not old or skill not in old.get('skills',[]):
   origin=dict(skill_id=skill_id(skill),hub_id=row.get('hub_id',''),method=row.get('collection_method','manual'),keyword=row.get('search_keyword',''))
   if origin not in origins:origins.append(origin)
  payload=dict(title=title,url=url,skills=groups,source='gfg',status=status,skill_ids=sorted({skill_id(x) for x in groups}),origins=origins)
  digest=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest();changed=digest!=old.get('content_hash')
  event='new' if not old else 'unchanged' if not changed else 'inactive' if status=='inactive' and old['status']!='inactive' else 'reactivated' if status=='active' and old['status']=='inactive' else 'updated'
  stats[event]+=1;history=list(old.get('history',[]))
  if changed:history.append({'version':old.get('version',0)+1,'at':stamp,'event':event,'title':title,'status':status,'skills':groups})
  state[rid]={**payload,'resource_id':rid,'content_hash':digest,'version':old.get('version',0)+int(changed),'pipeline_version':PIPELINE_VERSION,'history':history,'first_seen_at':old.get('first_seen_at',stamp),'last_seen_at':stamp if status!='inactive' else old.get('last_seen_at',''),'last_checked_at':stamp if row.get('status') in ('active','inactive') else old.get('last_checked_at',''),'updated_at':stamp if changed else old['updated_at']}
 if report is not None:report.update({'counts':dict(stats),'rejected':issues})
 return state

def reports(folder,report):
 counts=report.get('counts',{});dataset=read(folder/'state.json');folder=folder/'reports'
 write(folder/'dataset_report.json',{'total_dataset':len(dataset),'eligible_dataset':sum(not excluded(r['url'],r['title']) for r in dataset.values()),'statuses':dict(Counter(r['status'] for r in dataset.values())), 'by_skill':dict(Counter(s for r in dataset.values() for s in r['skills'])), 'last_batch':report})
 for name,keys in {'collection':['received'],'filter':['rejected'],'cleaning':['cleaned'],'normalization':['normalized'],'deduplication':['duplicate'],'validation':['rejected'],'sync':['new','updated','unchanged','inactive','reactivated']}.items():
  write(folder/(name+'_report.json'),{'scope':'last_batch','counts':{k:counts.get(k,0) for k in keys},**({'rejected':report.get('rejected',[])} if name in ('filter','validation') else {})})
def registry_skills():
 path=ROOT/'skill_registry.csv'
 if not path.exists():return set()
 with path.open(encoding='utf-8-sig') as f:return {r['skill'] for r in csv.DictReader(f)}
def export(state,folder):
 import io
 fields=['resource_id','source','title','url','skills','status','version','content_hash','first_seen_at','last_seen_at','last_checked_at','updated_at','pipeline_version','skill_ids','hub_ids','collection_method','origins'];buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=fields,extrasaction="ignore");w.writeheader()
 for r in state.values():
  if excluded(r['url'],r['title']):continue
  w.writerow({**r,'skills':json.dumps(r['skills'],ensure_ascii=False),'skill_ids':json.dumps(r.get('skill_ids',[skill_id(x) for x in r['skills']])), 'hub_ids':json.dumps(sorted({o['hub_id'] for o in r.get('origins',[]) if o['hub_id']})), 'collection_method':next(iter(r.get('origins',[])),{}).get('method','legacy'),'origins':json.dumps(r.get('origins',[]),ensure_ascii=False)})
 atomic(folder/'learning_articles.csv',buf.getvalue().encode('utf-8-sig'))
def authorized():return os.getenv('GFG_COLLECTION_ENABLED','1')!='0'
def tutorial_links(soup):
 """Only content links preceding the first Explore/comment/footer boundary."""
 root=soup.select_one('.article--viewer_content, .article--viewer-content, article') or soup.select_one('main')
 if root is None:return []
 out=[]
 for node in root.descendants:
  if not getattr(node,'name',None):continue
  classes=' '.join(node.get('class',[])).lower()
  if node.name=='footer' or (node.name in ('h1','h2','h3','h4','h5','h6','div','span','p','button') and node.get_text(' ',strip=True).casefold() in ('explore','comment','comments')) or any(x in classes for x in ('comment-section','comments-section','article-comments','explore-section')):break
  if node.name=='a' and node.get('href') and not node.find_parent(['nav','header','aside','footer']):out.append(node)
 return out

class Client:
 def __init__(self):
  if not authorized() or os.getenv('GFG_SEARCH_AUTHORIZED')!='1':raise PermissionError('Explicit collection authorization required')
  self.driver=None
 def __enter__(self):return self
 def __exit__(self,*args):self.close()
 def close(self):
  if self.driver is not None:
   try:self.driver.quit()
   finally:self.driver=None
 def fetch(self,url,selector='h1, main, meta[property="og:title"]'):
  from selenium import webdriver
  from selenium.webdriver.common.by import By
  from selenium.webdriver.support.ui import WebDriverWait
  from selenium.common.exceptions import WebDriverException
  from types import SimpleNamespace
  try:
   if self.driver is None:
    options=webdriver.ChromeOptions();options.add_argument('--user-agent=CareerPredictArticleRegistry/1.0')
    options.set_capability('goog:loggingPrefs',{'performance':'ALL'})
    binary=os.getenv('GFG_BROWSER_BINARY')
    if binary:options.binary_location=binary
    self.driver=webdriver.Chrome(options=options);self.driver.set_page_load_timeout(30)
   time.sleep(max(3,float(os.getenv('GFG_REQUEST_DELAY','8'))));self.driver.get_log('performance');self.driver.get(url)
   status=None
   def document_status(driver):
    nonlocal status
    for entry in driver.get_log('performance'):
     msg=json.loads(entry['message'])['message'];params=msg.get('params',{})
     if msg['method']=='Network.responseReceived' and params.get('type')=='Document' and params['response']['url'].split('#')[0]==driver.current_url.split('#')[0]:status=int(params['response']['status'])
    if status in (401,403,429):raise PermissionError('HTTP '+str(status))
    if urlsplit(driver.current_url).hostname not in (HOST,'geeksforgeeks.org'):raise PermissionError('Unexpected redirect')
    if status is None:
     value=driver.execute_script("return performance.getEntriesByType('navigation')[0]?.responseStatus || 0")
     if isinstance(value,(int,float)) and 100<=value<=599:status=int(value)
    if status in (401,403,429):raise PermissionError('HTTP '+str(status))
    return status is not None
   from selenium.common.exceptions import TimeoutException
   try:WebDriverWait(self.driver,10).until(document_status)
   except TimeoutException:raise ValueError('Document status unavailable after retry: '+self.driver.current_url)
   print(f'[HTTP] {status} {self.driver.current_url}',flush=True)
   if status==200:
    def ready(d):
     challenge=d.find_elements(By.CSS_SELECTOR,'iframe[src*="recaptcha/api2/anchor"], iframe[src*="recaptcha/enterprise/anchor"], .g-recaptcha')
     return any(e.is_displayed() for e in challenge) or bool(d.find_elements(By.CSS_SELECTOR,selector))
    WebDriverWait(self.driver,20).until(ready)
    def challenged(d):
     return any(e.is_displayed() for e in d.find_elements(By.CSS_SELECTOR,'iframe[src*="recaptcha/api2/anchor"], iframe[src*="recaptcha/enterprise/anchor"], .g-recaptcha'))
    if challenged(self.driver):
     print('[CAPTCHA] Paused. Verify manually in browser; Ctrl+C to stop.',flush=True)
     while challenged(self.driver):
      time.sleep(2)
      document_status(self.driver)
     WebDriverWait(self.driver,30).until(lambda d:d.find_elements(By.CSS_SELECTOR,selector))
     document_status(self.driver)
     print('[RESUME] Verification page cleared',flush=True)
   def check():
    if status!=200:raise ValueError('HTTP '+str(status))
   return SimpleNamespace(text=self.driver.page_source,status_code=status,raise_for_status=check)
  except WebDriverException as exc:raise ValueError('Browser navigation failed: '+type(exc).__name__) from exc
 def discover(self,skill,page):
  from bs4 import BeautifulSoup
  page=url_normal(page);print(f'[OPEN] {skill} Tutorial: {page}',flush=True);r=self.fetch(page);r.raise_for_status()
  print('[EXTRACT] Lesson links',flush=True)
  if r.status_code!=200:raise ValueError('Unexpected HTTP status')
  soup=BeautifulSoup(r.text,'html.parser');out={}
  for a in tutorial_links(soup):
   try:u=url_normal(urljoin(page,a['href']))
   except ValueError:continue
   title=clean_title(a.get_text(' ',strip=True))
   if u!=page and title and len(title)<=200 and not excluded(u,title):out[u]=dict(skill=skill,title=title,url=u,status='unverified',hub_id=hub_id(page),collection_method='initial')
  from .skill_registry import record_hub
  if out:
   meta=soup.select_one('meta[property="og:title"]');heading=soup.select_one('h1');title=clean_title(meta.get('content') if meta else heading.get_text(' ',strip=True) if heading else skill)
   if len(out)<3 or not any(x in title.casefold() for x in ("tutorial","programming language","guide",skill.casefold())):return []
   record_hub(skill,page,title,len(out))
  for i,row in enumerate(out.values(),1):print(f'[LESSON {i}] {row["title"]}',flush=True)
  return list(out.values())
 def verify(self,row):
  from bs4 import BeautifulSoup
  r=self.fetch(row['url']);status=r.status_code
  if status in (404,410):return {**row,'status':'inactive'}
  if status!=200:return None
  soup=BeautifulSoup(r.text,'html.parser');meta=soup.select_one('meta[property="og:title"]');title=meta.get('content','').removesuffix(' - GeeksforGeeks').strip() if meta else ''
  if not title or '%%' in title:
   heading=soup.select_one('h1');title=clean_title(heading.get_text(' ',strip=True)) if heading else ''
  if not title or '%%' in title or not soup.select_one('meta[property="og:type"][content="article"]'):return None
  return {**row,'title':title,'status':'active'}
def main():
 from dotenv import load_dotenv
 load_dotenv(ROOT.parent/'.env');p=argparse.ArgumentParser();p.add_argument('--build-registry',action='store_true');p.add_argument('--initial',action='store_true');p.add_argument('--sync-registry',action='store_true');p.add_argument('--max-skills',type=int,default=0);p.add_argument('--input');p.add_argument('--skill');p.add_argument('--refresh',action='store_true');p.add_argument('--limit',type=int,default=10);p.add_argument('--search-skill');p.add_argument('--topic');a=p.parse_args();BASE.mkdir(parents=True,exist_ok=True)
 with locked(BASE):
  if a.build_registry:
   from .skill_registry import build_registry
   print('Registry skills:',len(build_registry()));return
  path=BASE/'state.json';state=read(path);rows=[]
  if a.sync_registry:
   from .skill_registry import build_registry
   registry=build_registry()
   if not authorized() or os.getenv("GFG_SEARCH_AUTHORIZED")!="1":
    print("[REGISTRY] Updated; collection pending authorization");return
   a.initial=True
   a.limit=0
  if a.input:
   with open(a.input,encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
   for r in rows:r['status']='unverified';r['collection_method']='manual'
  elif a.skill or a.refresh or a.initial or a.search_skill:
   with Client() as client:
    if a.initial:
     from .skill_registry import build_registry,save_registry,find_tutorial
     registry=build_registry();selected=registry[:a.max_skills] if a.max_skills>0 else registry
     if a.sync_registry:
      hubs=read(BASE/"tutorial_hubs.json")
      def due(entry):
       matches=[h for h in hubs.values() if entry["skill_id"] in h.get("skill_ids",[]) and h.get("status")=="active"]
       if entry["status"]!="complete" or not matches:return True
       try:return all((datetime.now(timezone.utc)-datetime.fromisoformat(h["last_crawled_at"])).total_seconds()>=7*86400 for h in matches)
       except (KeyError,ValueError):return True
      selected=[e for e in selected if due(e)]
     for entry in selected:
      skill=entry['skill']
      try:
       seed=next((h["url"] for h in read(BASE/"tutorial_hubs.json").values() if entry["skill_id"] in h.get("skill_ids",[]) and h.get("status")=="active"),None) if a.sync_registry else None
       seed=seed or find_tutorial(skill,client)
       if not seed:
        entry['status']='no_tutorial';print(skill,": no tutorial",flush=True);continue
       found=client.discover(skill,seed)
      except PermissionError as exc:
       entry['status']='access_denied'
       print(f'[ACCESS_DENIED] {skill}: {exc}',flush=True)
       save_registry(registry)
       break
      except (OSError,ValueError) as exc:
       entry['status']='failed';print(skill,':',str(exc),flush=True);continue
      entry['status']='discovered' if found else 'empty'
      batch=[]
      pending=candidates_to_verify(found,state,a.limit)
      if a.sync_registry and entry.get("status")=="discovered":
       # Recheck previously known lessons only when their own verification is due.
       existing={url_normal(r["url"]) for r in pending}
       for r in state.values():
        if entry["skill_id"] not in r.get("skill_ids",[]) or r["url"] in existing or excluded(r["url"],r["title"]):continue
        try:age=(datetime.now(timezone.utc)-datetime.fromisoformat(r.get("last_checked_at",""))).total_seconds()
        except ValueError:age=7*86400
        if age>=7*86400:pending.append(dict(skill=skill,title=r["title"],url=r["url"]));existing.add(r["url"])
      for candidate in pending:
       try:
        v=client.verify(candidate)
        if v:batch.append(v)
       except PermissionError as exc:
        entry['status']='access_denied'
        print(f'[ACCESS_DENIED] {skill}: {exc}',flush=True)
        report={}
        sync(state,batch,report=report)
        write(path,state)
        export(state,BASE)
        reports(BASE,report)
        save_registry(registry)
        return
       except (OSError,ValueError) as exc:
        print(f'[VERIFY_FAILED] {candidate["url"]}: {exc}',flush=True);continue
      entry["status"]="complete" if found and len(batch)==len(pending) and not a.limit else "pending"
      report={};sync(state,batch,report=report);write(path,state);export(state,BASE);reports(BASE,report);save_registry(registry)
      write(BASE/'reports'/('skill_'+skill_id(skill).replace('/','-')+'_report.json'),{'discovered':len(found),'attempted':len(pending),'verified':len(batch),'sync':report})
      print(f'[SAVED] {skill} lessons: {len(batch)} verified; {len(found)} discovered; {report.get("counts",{})}',flush=True)
     save_registry(registry);return
    elif a.search_skill:
     from .skill_registry import search
     if not a.topic:p.error('--topic required')
     rows=search(a.search_skill,a.topic,client)
    elif a.skill:
     from .skill_registry import find_tutorial
     seed=find_tutorial(a.skill,client)
     if not seed:p.error('No suitable tutorial found')
     rows=client.discover(a.skill,seed)
    else:rows=[dict(skill=s,title=r['title'],url=r['url']) for r in state.values() for s in r['skills']]
    rows=candidates_to_verify(rows,state,a.limit,refresh=a.refresh)
    verified=[];network_errors=[]
    for r in rows:
     try:
      v=client.verify(r)
      if v is not None:verified.append(v)
      else:network_errors.append({'url':r['url'],'reason':'unverified response'})
     except PermissionError:raise
     except (OSError,ValueError) as exc:network_errors.append({'url':r['url'],'reason':type(exc).__name__})
    write(BASE/'reports/network_report.json',{'attempted':len(rows),'verified':len(verified),'errors':network_errors});rows=verified
  else:p.error('Use --input CSV or --skill Java or --refresh')
  report={};sync(state,rows,report=report);write(path,state);export(state,BASE);reports(BASE,report);print('Registry:',len(state),'records; processed:',len(rows))
if __name__=='__main__':
 sys.modules['learning_data.run_sync']=sys.modules[__name__]
 main()
