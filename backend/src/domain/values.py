import math
import unicodedata

SKILLS = {
 'angular':['Angular'], 'aws':['AWS'], 'azure':['Azure'], 'cpp':['C++'],
 'csharp':['C#','CSharp'], 'css':['CSS'], 'deep_learning':['Deep Learning'],
 'docker':['Docker'], 'dotnet':['.NET','DotNet'], 'flutter':['Flutter'],
 'gcp':['GCP','Google Cloud'], 'git':['Git'], 'html':['HTML'], 'java':['Java'],
 'javascript':['JavaScript'], 'kotlin':['Kotlin'], 'kubernetes':['Kubernetes'],
 'linux':['Linux'], 'machine_learning':['Machine Learning'], 'mongodb':['MongoDB'],
 'mysql':['MySQL'], 'nodejs':['Node.js','NodeJS'], 'php':['PHP'],
 'postgresql':['PostgreSQL'], 'powerbi':['Power BI','PowerBI'], 'python':['Python'],
 'pytorch':['PyTorch'], 'react':['React','ReactJS'], 'react_native':['React Native'],
 'redis':['Redis'], 'sap':['SAP'], 'selenium':['Selenium'], 'spring':['Spring','Spring Boot'],
 'sql':['SQL'], 'sqlserver':['SQL Server'], 'swift':['Swift'],
 'tensorflow':['TensorFlow'], 'typescript':['TypeScript'], 'vue':['Vue.js','VueJS']}
UNKNOWN = {'','unknown','nan','none','null','<na>','n/a'}
LOCATION = {'job_location_onsite':'Onsite','job_location_hybrid':'Hybrid','job_location_remote':'Remote'}

def text(v):
    return '' if v is None or (not isinstance(v,(list,dict)) and (isinstance(v, float) and math.isnan(v))) else str(v).strip()

def norm(v):
    return unicodedata.normalize('NFKC',text(v)).casefold()

def parts(v):
    if isinstance(v,list): return {norm(x) for x in v if text(x)}
    return {norm(x) for x in text(v).split(';') if text(x)}

def num(v):
    try:
        value=float(v)
        return value if math.isfinite(value) else None
    except (ValueError,TypeError):return None

