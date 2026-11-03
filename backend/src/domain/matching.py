from urllib.parse import urlparse
from .values import SKILLS, num, norm, parts, text

def salary_gap(row,target):
    # Estimates are points, disclosed ranges remain ranges; one-sided pay stays one-sided.
    if row.get('salary_value_source')=='estimated':lo=hi=num(row.get('salary_effective_million'))
    else:
        lo=num(row.get('salary_min_million'));hi=num(row.get('salary_max_million'))
        if lo is None and hi is None:lo=hi=num(row.get('salary_effective_million'))
    if lo is None and hi is None:return None
    if lo is not None and target<lo:return (lo-target)/max(target,1)
    if hi is not None and target>hi:return (target-hi)/max(target,1)
    return 0.0

def rank_jobs(jobs, profile, estimate, digest, top=10, max_gap=.5):
    target=num(profile.get('desired_salary_million')) if 'desired_salary_million' in profile else estimate
    if target is None or target<=0:raise ValueError('Lương mong muốn phải > 0')
    ranked=[]
    candidate=parts(profile['skills'])
    def skill_features(values):return {key for key,aliases in SKILLS.items() if values & {norm(a) for a in aliases}}
    supported_names={norm(a) for aliases in SKILLS.values() for a in aliases}
    candidate_keys=skill_features(candidate)
    candidate_tokens={'known:'+k for k in candidate_keys} | {'raw:'+k for k in candidate-supported_names}
    def label(token):return SKILLS[token[6:]][0] if token.startswith('known:') else token[4:]
    unsupported=sorted(candidate - {norm(a) for aliases in SKILLS.values() for a in aliases})
    for row in jobs:
        if norm(row.get('status'))!='active':continue
        parsed=urlparse(text(row.get('url')))
        if parsed.scheme not in {'http','https'} or not parsed.hostname:continue
        if norm(row.get('job_role_std'))!=norm(profile.get('job_role_std')):continue
        if profile.get('location_std') and not parts(row.get('location_std')) & parts(profile['location_std']):continue
        if profile.get('job_location_types') and not parts(row.get('job_location_type_std')) & parts(profile['job_location_types']):continue
        if text(row.get('work_type_std')) and norm(row.get('work_type_std'))!=norm(profile.get('work_type_std')):continue
        exp=num(row.get('experience_years'))
        if exp is None or exp>float(profile['experience_years']):continue
        if row.get('salary_value_source')=='estimated' and row.get('salary_model_sha256')!=digest:continue
        gap=salary_gap(row,target)
        if gap is None or gap>max_gap:continue
        job_skills=parts(row.get('skills_std'))
        keys=skill_features(job_skills) if job_skills else {c.removeprefix('skill_') for c in row if c.startswith('skill_') and num(row[c])==1}
        job_tokens={'known:'+k for k in keys} | {'raw:'+k for k in job_skills-supported_names}
        matched=job_tokens & candidate_tokens;missing=job_tokens-candidate_tokens
        if not job_tokens or not matched:continue  # No claim of a skills match without evidence.
        coverage=len(matched)/len(job_tokens)
        score=.75*coverage+.25/(1+gap)
        ranked.append({**row,'candidate_salary_estimated_million':estimate,
                       'candidate_salary_target_million':target,'skill_coverage':round(coverage,4),
                       'matched_skills':'; '.join(sorted(label(k) for k in matched)),
                       'missing_skills':'; '.join(sorted(label(k) for k in missing)),
                       'other_job_skills':'; '.join(sorted(job_skills-{norm(a) for aliases in SKILLS.values() for a in aliases})),
                       'salary_gap_ratio':round(gap,4),'ranking_score':round(score,4)})
    ranked.sort(key=lambda row: (row['ranking_score'], row['skill_coverage']), reverse=True)
    unique = {}; 
    for row in ranked:
        unique.setdefault(row['url'], row)
    return list(unique.values())[:top], target, unsupported
