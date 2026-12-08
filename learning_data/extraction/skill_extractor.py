from collections import defaultdict
from .skill_dictionary import matches, normalize
from .context_patterns import TEACH, clauses
from .prerequisite_extractor import prerequisite_role

def extract(course):
    evidence=defaultdict(list)
    roles=defaultdict(set)
    def add(skill,role,text,source):
        roles[skill].add(role)
        if len(evidence[skill])<5:
            evidence[skill].append({'role':role,'source':source,'text':text[:700]})
    title=normalize(course.get('title'))
    description=normalize(course.get('description'))
    for skill in matches(title): add(skill,'title_candidate',title,'title')
    for clause in clauses(description):
        role=prerequisite_role(clause)
        teaching=bool(TEACH.search(clause))
        # Mixed teaching/requirement clauses are deliberately not asserted.
        if role and teaching: role='ambiguous'
        elif not role: role='taught' if teaching else 'related'
        for skill in matches(clause): add(skill,role,clause,'description')
    taught=set(); required=set(); recommended=set(); negated=set(); related=set(); ambiguous=set()
    for skill, r in roles.items():
        if 'not_required' in r: negated.add(skill)
        if 'required' in r and 'not_required' in r: ambiguous.add(skill); continue
        if 'required' in r: required.add(skill)
        elif 'recommended' in r: recommended.add(skill)
        if 'taught' in r and not r.intersection({'required','recommended'}): taught.add(skill)
        elif 'taught' in r: ambiguous.add(skill)
        if 'ambiguous' in r or ('title_candidate' in r and skill not in taught|required|recommended): ambiguous.add(skill)
        if skill not in taught|required|recommended: related.add(skill)
    status='required' if required else 'recommended' if recommended else 'not_required' if negated else 'unknown'
    return dict(course, skills_taught=sorted(taught), prerequisites=sorted(required), recommended_prerequisites=sorted(recommended), not_required_skills=sorted(negated), related_skills=sorted(related), ambiguous_skills=sorted(ambiguous), topics=sorted(taught), skill_evidence=dict(evidence), prerequisite_status=status, extraction_version=1)
