import re, unicodedata
from .skill_dictionary import SKILLS, WEAK
from .domain_filter import is_it_domain
from .context_filter import TECH, PRACTICE, REACT, REACT_CONTEXT
from .negative_filter import NEGATIVE, AI

def normalize(v):
    return unicodedata.normalize('NFKC',str(v or '')).casefold()
# Combined regex acts as a quick prefilter; individual patterns preserve overlapping skills.
PATTERNS={s:re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(normalize(a)) for a in aliases)+r')(?!\w)') for s,aliases in SKILLS.items()}

def hits(text):
    result={s for s,p in PATTERNS.items() if p.search(text)}
    if REACT.search(text) and REACT_CONTEXT.search(text): result.add('React')
    return result

def classify(course):
    t=normalize(course.get('name')); d=normalize(course.get('description'))
    th=hits(t); dh=hits(d); domain=is_it_domain(course)
    if REACT.search(t) and REACT_CONTEXT.search(t+' '+d): th.add('React')
    strong_t=th-WEAK; strong_d=dh-WEAK
    # Specific contextual topics can establish relevance without a named tool.
    technical_title=bool(strong_t or re.search(r'\b(?:data structures|software development|programming|missing data|zero trust|user interface design|figma|blockchain architecture|monte carlo)\b',t))
    negative=bool(NEGATIVE.search(t)); context=bool(TECH.search(t+' '+d)); practice=bool(PRACTICE.search(d))
    points={'it_domain':2*domain,'technical_title':5*technical_title,'technical_description':2*bool(strong_d),'technical_context':2*context,'practice':int(bool(practice and (technical_title or strong_d or context))),'negative_topic':-4*negative,'nontechnical_ai':-3*bool(negative and AI.search(t) and not context)}
    score=sum(points.values())
    status='keep' if score>=5 else 'review' if score>=2 else 'exclude'
    if negative and not technical_title and status=='keep': status='review'
    if status=='exclude' and (th or dh or domain): status='review'
    return {'status':status,'reason':'score_'+status,'score':score,'score_breakdown':points,'it_domain':domain,'title_skill_signals':sorted(th),'description_skill_signals':sorted(dh),'version':2}
