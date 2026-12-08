import re, unicodedata
N=r'(\d+(?:\.\d+)?)'
R=N+r'(?:\s*-\s*'+N+r')?'
H=r'(?:hours?|hrs?|h|horas?|heures?|stunden?|час(?:а|ов)?)'
M=r'(?:minutes?|mins?|m|minutos?|минут(?:а|ы)?)'
def parse_duration(raw):
    if not raw or not raw.strip(): return None,None,'missing'
    s=unicodedata.normalize('NFKC',raw).casefold().strip().replace('–','-').replace('—','-')
    s=re.sub(r'(?<=\d),(?=\d)', '.',s).rstrip('. ')
    s=re.sub(r'^(?:approximately|about|approx\.?|around)\s*','',s)
    for unit in ('week','module','day'):
        p=rf'{R}\s*{unit}s?(?:\s+of study)?\s*,?\s*{R}\s*{H}\s*(?:/|per\s+|a\s+){unit}s?'
        m=re.fullmatch(p,s)
        if m:
            a,b,c,d=m.groups(); lo=float(a)*float(c); hi=float(b or a)*float(d or c)
            if 0<lo<=hi: return round(lo,4),round(hi,4),'parsed'
    m=re.fullmatch(rf'{N}\s*{H}\s*{N}\s*{M}',s)
    if m:
        v=float(m[1])+float(m[2])/60
        if v>0:return round(v,4),round(v,4),'parsed'
    for unit,factor in [(H,1),(M,1/60)]:
        m=re.fullmatch(rf'{R}\s*{unit}',s)
        if m:
            lo=float(m[1])*factor; hi=float(m[2] or m[1])*factor
            if 0<lo<=hi:return round(lo,4),round(hi,4),'parsed'
    return None,None,'unparsed'

# V2: conservative additional formats; retain all V1 successful results.
_parse_v1 = parse_duration

def parse_duration(raw):
    old = _parse_v1(raw)
    if old[2] != 'unparsed':
        return old
    s = unicodedata.normalize('NFKC', raw).casefold().strip()
    s = s.translate(str.maketrans({'–':'-', '—':'-', '−':'-', '～':'-', '~':' ', '≈':' '}))
    s = re.sub(r'(?<=\d),(?=\d)', '.', s)
    words = 'one two three four five six seven eight nine ten eleven twelve'.split()
    for i,w in enumerate(words,1): s = re.sub(r'\b'+w+r'\b',str(i),s)
    for pattern,repl in [(r'\b(?:horas?|heures?|ore|stunden?|jam)\b','hours'),(r'\b(?:minutos?|mninutes)\b','minutes'),(r'\b(?:semanas?|semaines?|settimane?|minggu)\b','weeks'),(r'\b(?:por|par)\s+weeks\b','per week'),(r'\b(?:semanales|hebdomadaires)\b','per week'),(r'\b(?:to|or|a|à)\b(?=\s*\d)','-'),(r'(?<=\d)\s*-\s*(?=hours?\b|minutes?\b)',' '),(r'\s+and\s+(?=\d+\s*(?:minutes?|mins?))',' ')]:
        s=re.sub(pattern,repl,s)
    s=re.sub(r'\s+',' ',s).strip(' .')
    def result(lo,hi):
        return (round(lo,4),round(hi,4),'parsed') if 0<lo<=hi else (None,None,'unparsed')
    # Explicit total, even if weekly schedule or video breakdown follows.
    m=re.search(rf'\b{R}\s*{H}\s+(?:in\s+)?total\b',s)
    if not m: m=re.search(rf'\btotal\s+of\s+{R}\s*{H}\b',s)
    if m: return result(float(m[1]),float(m[2] or m[1]))
    # Exactly one calendar count and one weekly/module rate; avoid complex schedules.
    if not re.search(r'\b(?:optional|first|final|last|less|up to|at least|no more|each day)\b',s):
        for unit in ('week','module','day'):
            counts=list(re.finditer(rf'\b{R}\s*-?\s*{unit}s?\b',s))
            rates=list(re.finditer(rf'\b{R}\s*({H}|{M})\s*(?:/\s*|per\s+|a\s+){unit}s?\b',s))
            if len(counts)==1 and len(rates)==1:
                a,b=counts[0].groups(); c,d,u=rates[0].groups(); factor=1/60 if re.fullmatch(M,u) else 1
                # Other numeric values may indicate additional phases.
                rest=s[:]; spans=sorted([counts[0].span(),rates[0].span()],reverse=True)
                for start,end in spans: rest=rest[:start]+rest[end:]
                if not re.search(r'\d',rest): return result(float(a)*float(c)*factor,float(b or a)*float(d or c)*factor)
    # Strip only recognized harmless wrappers, never arbitrary numeric fragments.
    s=re.sub(r'^(?:this course requires|the estimated workload is|estimated workload:|approximately|about|approx\.?|around)\s*','',s)
    s=re.sub(r'\s+(?:of study|of work|of video training|of videos and readings|videos and labs|of videos, quizzes, and optional work\. study time varies; see the faq)\.?$','',s)
    s=re.sub(r'(?<=\d),\s*(?=\d+\s*(?:minutes?|mins?))',' ',s)
    return _parse_v1(s) if s else old
