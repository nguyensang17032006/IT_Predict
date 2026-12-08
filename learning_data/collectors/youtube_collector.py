"""Official API, bounded discovery and explicit ID verification."""
import os, re, time
import requests
BASE='https://www.googleapis.com/youtube/v3/'
DEFAULT_QUERIES=['Python programming tutorial','Java programming tutorial','JavaScript tutorial','SQL database tutorial','Docker tutorial','Git tutorial','Linux command line tutorial','React programming tutorial','Node.js tutorial','software testing tutorial','CI CD tutorial','machine learning tutorial','lập trình Python','lập trình JavaScript']

def request(endpoint, **params):
    key=os.environ.get('YOUTUBE_API_KEY')
    if not key: raise RuntimeError('Set YOUTUBE_API_KEY')
    for attempt in range(4):
        try:
            r=requests.get(BASE+endpoint,params={**params,'key':key},timeout=30)
        except requests.RequestException:
            if attempt==3: raise RuntimeError('YouTube network failure') from None
        else:
            if r.ok:
                data=r.json()
                if not isinstance(data.get('items'),list): raise RuntimeError('Invalid YouTube response')
                return data
            if r.status_code not in (429,500,502,503,504) or attempt==3:
                raise RuntimeError(f'YouTube API HTTP {r.status_code}; check key/quota')
        time.sleep(2**attempt)

def lookup(ids):
    found={}
    ids=sorted(set(ids))
    for i in range(0,len(ids),50):
        batch=ids[i:i+50]
        data=request('videos',part='snippet,contentDetails,status',id=','.join(batch),maxResults=50)
        for row in data['items']:
            if row.get('id') not in batch: raise RuntimeError('Unexpected video ID')
            found[row['id']]=row
    return found

def collect(queries, pages, known_ids):
    ids=set(known_ids)
    for query in queries:
        token=None
        for _ in range(pages):
            params=dict(part='snippet',type='video',q=query,maxResults=50,videoEmbeddable='true')
            if token: params['pageToken']=token
            data=request('search',**params)
            ids.update(x['id']['videoId'] for x in data['items'] if x.get('id',{}).get('videoId'))
            token=data.get('nextPageToken')
            if not token: break
    found=lookup(ids)
    return list(found.values()), set(known_ids)-set(found)

def duration_seconds(value):
    m=re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?',value or '')
    if not m or not any(m.groups()): return None
    d,h,mn,s=map(lambda x:int(x or 0),m.groups())
    return d*86400+h*3600+mn*60+s
