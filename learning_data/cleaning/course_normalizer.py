from urllib.parse import quote
from .text_cleaner import clean_text
from .duration_parser import parse_duration
from .content_hasher import content_hash

def strings(values):
    return sorted({v.strip() for v in (values or []) if isinstance(v,str) and v.strip()})
def normalize_course(c):
    cid=str(c.get('id') or '').strip(); title=clean_text(c.get('name')); slug=str(c.get('slug') or '').strip()
    if not cid or not title or not slug: raise ValueError('missing id, title or slug')
    raw=str(c.get('workload') or '').strip(); lo,hi,status=parse_duration(raw)
    level=str(c.get('level') or '').lower().strip(); level=level if level in {'beginner','intermediate','advanced'} else 'unknown'
    pairs=sorted({(str(d.get('domainId') or ''),str(d.get('subdomainId') or '')) for d in c.get('domainTypes',[]) if isinstance(d,dict)})
    r=dict(course_id=cid,source='coursera',title=title,slug=slug,url='https://www.coursera.org/learn/'+quote(slug,safe=''),description=clean_text(c.get('description')),domain_pairs=[dict(domain=a,subdomain=b) for a,b in pairs],domains=sorted({a for a,b in pairs if a}),subdomains=sorted({b for a,b in pairs if b}),level=level,workload_raw=raw or None,duration_hours_min=lo,duration_hours_max=hi,duration_status=status,languages=sorted({s.lower() for s in strings(c.get('primaryLanguages'))}),partner_ids=strings(c.get('partnerIds')),image_url=c.get('photoUrl'),course_type=c.get('courseType'))
    r['content_hash']=content_hash(r)
    f=c.get('filter_result') or {}; r['filter_score']=f.get('score'); r['title_skill_signals']=strings(f.get('title_skill_signals')); r['description_skill_signals']=strings(f.get('description_skill_signals'))
    return r
