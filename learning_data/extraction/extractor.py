import re
from collections import defaultdict
from .skill_dictionary import matches, normalize
SPLIT=re.compile(r'(?<=[.!?])\s+|[;\n•]+|,?\s+(?:but|however|whereas|and (?=you (?:will|should|must|need)))\s+',re.I)
REQ=re.compile(r"\b(?:you (?:should|must|need to) (?:have|know|be familiar|be comfortable)|(?:participants|learners|students) (?:should|must|need to) (?:have|know|be familiar)|(?:course|project) (?:requires|assumes)|prior (?:knowledge|experience)|prerequisites?\s*:|(?:basic|solid|good|foundational) (?:understanding|knowledge|foundation) (?:of|in|for)|familiarity with|it is required that|is vital to complete)\b",re.I)
NEG=re.compile(r'\b(?:no (?:prior |previous )?(?:knowledge|experience|skills)|not required|no (?:prior |previous )?[^.!?;]{1,80} (?:experience|knowledge|skills) (?:is |are )?required|not necessary|do not need|without prior)\b',re.I)
OPT=re.compile(r'\b(?:recommend(?:s|ed)?|helpful|beneficial|preferable|optional|an asset)\b',re.I)
FUT=re.compile(r'\b(?:prepared to move on|move on to learning|previous guided projects|future courses|next course|prepare you for (?:learning|studying))\b',re.I)
TEACH=re.compile(r"\b(?:learn|master|explore|covers|introduces|teaches|focuses on|shows you how|gain|develop|hands-on|you(?:'ll| will) (?:be able to|build|use|implement|apply|understand|work|call)|students will|after completing|by the end|delves into|in-depth exploration)\b",re.I)
TITLE=re.compile(r'\b(?:basics|fundamentals|essentials|introduction|beginner|advanced|mastering|learn|course|development|building|with|using)\b',re.I)
def extract(course):
    evidence=defaultdict(list); roles=defaultdict(set); requirements=[]; groups=[]
    def add(s,r,t,source='description'):
        roles[s].add(r)
        if len(evidence[s])<12: evidence[s].append(dict(role=r,source=source,text=t[:1200]))
    title=normalize(course.get('title')); desc=normalize(course.get('description'))
    for s in matches(title): add(s,'title_candidate',title,'title')
    objective=False
    desc=re.sub(r"(?i)\s+(?=this course is (?:ideal|designed)|before starting)","; ",desc)
    desc=re.sub(r"\s+(?=\d+\.\s+[A-Z])","; ",desc)
    for text in SPLIT.split(desc):
        text=text.strip()
        if not text: continue
        # Separate explicit future-learning suffix from current learning.
        future=FUT.search(text)
        if future and future.start()>0:
            for s in matches(text[future.start():]): add(s,'future_learning',text[future.start():])
            text=text[:future.start()]
        skills=matches(text)
        req=REQ.search(text); neg=NEG.search(text); opt=OPT.search(text)
        if re.search(r'\b(?:by the end|after completing).*?(?:able to|:)\b',text,re.I) or re.search(r'by the end.*:',text,re.I): objective=True
        if re.search(r'\b(?:this course is (?:ideal|designed)|you should|prerequisites?)\b',text,re.I): objective=False
        if neg: role='not_required'
        elif req: role='recommended' if opt else 'required'
        elif FUT.search(text): role='future_learning'
        elif TEACH.search(text) or objective or re.search(r"^(?:integrate|configure|implement|optimize|test|debug|install|apply|explain|analyze|understand|build|create|develop)\b",text,re.I): role='taught'
        else: role='related'
        if role in ('required','recommended'):
            # Restrict to requirement phrase, not earlier subject/audience.
            skills=matches(text[min(req.start(),opt.start()) if opt else req.start():]); level='basic' if re.search(r'\b(?:basic|foundational|fundamental)\b',text,re.I) else 'advanced' if re.search(r'\badvanced\b',text,re.I) else 'unknown'
            generic=bool(re.search(r'any programming language|a programming language such as',text,re.I))
            if generic:
                examples=re.split(r'such as|for example',text,flags=re.I,maxsplit=1)
                if len(examples)>1:
                    for s in matches(examples[1]): add(s,'alternative',text)
                    skills=matches(examples[0])
                skills.add('Programming')
            # Only infer OR for a simple two-skill phrase; mixed groups remain unresolved.
            operator='OR' if len(skills)==2 and re.search(r'\bor\b',text,re.I) and not re.search(r'\band\b',text,re.I) else 'AND'
            if skills:
                groups.append(dict(operator=operator,skills=sorted(skills),type=role,level=level,evidence=text[:1200],needs_review=bool(re.search(r'\bor\b',text,re.I) and operator!='OR' and not generic)))
                for s in skills: requirements.append(dict(skill=s,level=level,type=role))
        for s in skills: add(s,role,text)
    taught=set(); required=set(); recommended=set(); negated=set(); related=set(); ambiguous=set(); confidence={}
    for s,r in roles.items():
        if 'required' in r and 'not_required' in r: ambiguous.add(s)
        elif 'required' in r: required.add(s)
        elif 'recommended' in r: recommended.add(s)
        if 'not_required' in r: negated.add(s)
        score=3*('title_candidate' in r)+5*('taught' in r)+1*('related' in r)
        if 'future_learning' in r and 'taught' not in r: score-=5
        if 'taught' in r or ('title_candidate' in r and TITLE.search(title) and not r.intersection({'required','recommended','future_learning'})):
            taught.add(s)
        elif 'title_candidate' in r: ambiguous.add(s)
        if s not in taught|required|recommended: related.add(s)
        confidence[s]=dict(score=score,level='high' if score>=7 else 'medium' if score>=3 else 'low')
    # Flat prerequisites exclude alternatives; consumers must inspect groups.
    alternatives={s for g in groups if g['operator']=='OR' for s in g['skills']}
    mandatory={s for g in groups if g['operator']=='AND' and g['type']=='required' and not g['needs_review'] for s in g['skills']}
    required=(required-alternatives)| (required&mandatory)
    status='required' if any(g['type']=='required' for g in groups) else 'recommended' if recommended else 'not_required' if negated else 'unknown'
    return dict(course,skills_taught=sorted(taught),prerequisites=sorted(required),recommended_prerequisites=sorted(recommended),not_required_skills=sorted(negated),related_skills=sorted(related),ambiguous_skills=sorted(ambiguous),topics=sorted(taught),skill_evidence=dict(evidence),prerequisite_status=status,extraction_version="2.1",skill_requirements=requirements,requirement_groups=groups,skill_confidence=confidence,future_learning=sorted(s for s,r in roles.items() if 'future_learning' in r))
