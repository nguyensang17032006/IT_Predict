"""Enrich jobs_clean with estimated salaries; recommend links for a confirmed profile.
python training/salary_jobs.py enrich
python training/salary_jobs.py recommend --profile profile.json
Only load your own trusted .pkl. Never use estimated salaries as training labels.
"""
from pathlib import Path
import argparse
import hashlib
import json
import pickle
import unicodedata
from datetime import datetime, timezone
from urllib.parse import urlparse

import numpy as np
import pandas as pd

from src.domain.values import SKILLS, LOCATION, UNKNOWN, text, norm, parts, num
from src.infrastructure.pkl_predictor import feature_row
from src.domain.matching import rank_jobs as match_jobs

def root():
    starts=[Path.cwd(),Path(__file__).resolve().parent]
    for start in starts:
        for p in [start,*start.parents]:
            if (p/'preprocessing_data/output/jobs_clean.csv').is_file():return p
    return Path(__file__).resolve().parent.parent

def load_model(path):
    with path.open('rb') as f:model=pickle.load(f)
    meta=getattr(model,'career_predict_metadata_',None)
    if not meta:
        raise ValueError('Can pkl tu ban train moi nhat (co career_predict_metadata_). Hay train lai.')
    return model,meta,hashlib.sha256(path.read_bytes()).hexdigest()

def atomic_csv(df,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    df.to_csv(tmp,index=False,encoding='utf-8-sig',na_rep='')
    tmp.replace(path)

def enrich(jobs_path,model_path,output):
    if jobs_path.resolve()==output.resolve():raise ValueError('Khong ghi de jobs_clean.csv.')
    model,meta,digest=load_model(model_path)
    df=pd.read_csv(jobs_path,encoding='utf-8-sig',keep_default_na=False)
    required={'salary_type','salary_mid_million','salary_min_million','salary_max_million','url'}
    if not required.issubset(df):raise ValueError('Can jobs_clean.csv day du cot luong va URL, khong phai salary_train.csv.')
    df['salary_predicted_million']=np.nan
    df['salary_effective_million']=pd.to_numeric(df.salary_mid_million,errors='coerce')
    df['salary_value_source']='unavailable'
    df.loc[df.salary_effective_million.gt(0),'salary_value_source']='reported'
    bounds = pd.to_numeric(df.salary_min_million,errors='coerce').gt(0) | pd.to_numeric(df.salary_max_million,errors='coerce').gt(0)
    df.loc[df.salary_value_source.eq('unavailable') & bounds,'salary_value_source']='reported_bound'
    df['salary_prediction_status']='not_needed'
    df['salary_prediction_warning']=''
    df['salary_model_sha256']=''
    df['salary_predicted_at']=''
    pending=[];indices=[]
    for i,row in df.iterrows():
        if norm(row.salary_type)!='negotiable':continue
        if num(row.salary_mid_million) is not None:
            df.at[i,'salary_prediction_status']='conflicting_reported_value';continue
        vector,issues,unknown=feature_row(row.to_dict(),meta)
        df.at[i,'salary_prediction_warning']='; '.join(unknown)
        if issues:
            df.at[i,'salary_prediction_status']=';'.join(issues);continue
        pending.append(vector);indices.append(i)
    if pending:
        predictions=model.predict(pd.DataFrame(pending,columns=meta['features']))
        stamp=datetime.now(timezone.utc).isoformat()
        for i,pred in zip(indices,predictions):
            if not np.isfinite(pred) or pred<=0:
                df.at[i,'salary_prediction_status']='invalid_prediction';continue
            df.at[i,'salary_predicted_million']=float(pred)
            df.at[i,'salary_effective_million']=float(pred)
            df.at[i,'salary_value_source']='estimated'
            df.at[i,'salary_prediction_status']='predicted'
            df.at[i,'salary_model_sha256']=digest
            df.at[i,'salary_predicted_at']=stamp
    df.loc[df.salary_value_source.eq('unavailable') & df.salary_prediction_status.eq('not_needed'),'salary_prediction_status']='no_point_salary'
    atomic_csv(df,output)
    print(f'Saved {len(df)} rows: {output}')
    print(df.salary_value_source.value_counts().to_dict())
    return df

def rank_jobs(df, model, meta, digest, profile, top=20, max_gap=.5):
    vector, issues, unknown = feature_row(profile, meta)
    if issues or unknown: raise ValueError('; '.join(issues+unknown))
    estimate = float(model.predict(pd.DataFrame([vector], columns=meta['features']))[0])
    rows, target, unsupported = match_jobs(df.to_dict('records'), profile, estimate, digest, top, max_gap)
    return pd.DataFrame(rows), estimate, target, unsupported

def recommend(jobs_path, model_path, profile_path, output, top=20, max_gap=.5):
    if output.resolve() in {jobs_path.resolve(), profile_path.resolve()}:
        raise ValueError('Khong ghi de input.')
    model, meta, digest = load_model(model_path)
    profile = json.loads(profile_path.read_text(encoding='utf-8-sig'))
    df = pd.read_csv(jobs_path, encoding='utf-8-sig', keep_default_na=False)
    out, estimate, target, unsupported = rank_jobs(df, model, meta, digest, profile, top, max_gap)
    atomic_csv(out,output)
    print(f'Profile estimate: {estimate:.2f} million VND/month; target: {target:.2f}')
    print(f'Recommended {len(out)} jobs: {output}')
    if unsupported:print('Skills not supported by current model/matcher:',unsupported)
    return out

def main():
    base=root();parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for command in ['enrich','recommend']:
        p=sub.add_parser(command)
        p.add_argument('--model',type=Path,default=base/'training/output/salary_pipeline.pkl')
        p.add_argument('--jobs',type=Path,default=base/('preprocessing_data/output/jobs_clean.csv' if command=='enrich' else 'training/output/jobs_with_salary.csv'))
        p.add_argument('--output',type=Path,default=base/'training/output'/('jobs_with_salary.csv' if command=='enrich' else 'recommended_jobs.csv'))
        if command=='recommend':
            p.add_argument('--profile',type=Path,required=True);p.add_argument('--top',type=int,default=20)
            p.add_argument('--max-salary-gap',type=float,default=.5)
    args=parser.parse_args()
    if args.command=='enrich':enrich(args.jobs,args.model,args.output)
    else:recommend(args.jobs,args.model,args.profile,args.output,args.top,args.max_salary_gap)

if __name__=='__main__':main()
