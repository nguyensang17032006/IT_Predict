import pickle
import hashlib
import math
from functools import cached_property
import pandas as pd
from ..domain.values import SKILLS, LOCATION, UNKNOWN, text, norm, parts, num
from ..application.use_cases import DataUnavailable

def feature_row(row,meta):
    out={};issues=[];unknown=[]
    skills=parts(row.get('skills_std',row.get('skills')))
    loc=parts(row.get('job_location_type_std',row.get('job_location_types')))
    for c in meta['features']:
        if c in meta['categorical_features']:
            value=text(row.get(c))
            if norm(value) in UNKNOWN:issues.append('missing_'+c)
            if value not in meta['category_options'][c]:unknown.append(c+'='+value)
        elif c.startswith('skill_'):
            if c in row and text(row[c]):value=num(row[c])
            elif 'skills_std' in row or 'skills' in row:
                name=c.removeprefix('skill_')
                aliases=SKILLS.get(name)
                if aliases is None:issues.append('unsupported_feature_'+c);value=None
                else:value=int(bool(skills & {norm(a) for a in aliases}))
            else:issues.append('missing_skills');value=None
            if value not in (0,1):issues.append('invalid_'+c)
        elif c in LOCATION:
            value=num(row[c]) if c in row and text(row[c]) else int(norm(LOCATION[c]) in loc) if loc else None
            if value not in (0,1):issues.append('missing_or_invalid_'+c)
        else:
            value=num(row.get(c))
            if value is None or (c=='experience_years' and value<0):issues.append('missing_or_invalid_'+c)
        out[c]=value
    if all(c in out for c in LOCATION) and not any(out[c]==1 for c in LOCATION):issues.append('unknown_location_type')
    return out,sorted(set(issues)),unknown


class PklSalaryPredictor:
    def __init__(self, path):
        self.path = path

    @cached_property
    def bundle(self):
        try:
            data = self.path.read_bytes()
            model = pickle.loads(data)
            meta = model.career_predict_metadata_
            return model, meta, hashlib.sha256(data).hexdigest()
        except Exception as exc:
            raise DataUnavailable('Không đọc được PKL hoặc thiếu metadata. Kiểm tra model và môi trường train.') from exc

    def options(self):
        _, meta, _ = self.bundle
        return dict(categories=meta['category_options'], location_types=list(LOCATION.values()),
                    skills=sorted([v[0] for k,v in SKILLS.items() if 'skill_'+k in meta['features']]))

    def predict(self, profile):
        model, meta, digest = self.bundle
        vector, issues, unknown = feature_row(profile, meta)
        if issues or unknown:
            raise ValueError('Hồ sơ thiếu hoặc danh mục chưa được học: '+ '; '.join(issues+unknown))
        estimate = float(model.predict(pd.DataFrame([vector], columns=meta['features']))[0])
        if not math.isfinite(estimate) or estimate <= 0:
            raise ValueError('Lương dự đoán không hợp lệ.')
        return estimate, digest
