from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any


@dataclass
class JobRaw:
    source: str
    job_id: str
    title: str
    company: str = ""
    location: str = ""
    level: str = ""
    experience_min: Optional[float] = None
    experience_max: Optional[float] = None
    salary_raw_min: Optional[float] = None
    salary_raw_max: Optional[float] = None
    currency: str = ""
    salary_text: str = ""
    skills: str = ""
    work_type: str = ""
    job_location_type: str = ""
    url: str = ""
    status: str = "active"
    posted_date: str = ""
    valid_through: str = ""
    collected_at: Optional[datetime] = None


@dataclass
class JobClean:
    job_uid: str
    source: str
    job_id: str
    title: str
    company: str = ""
    job_role_std: str = ""
    location_std: str = ""
    level_std: str = ""
    experience_years: Optional[float] = None
    salary_min_million: Optional[float] = None
    salary_max_million: Optional[float] = None
    salary_mid_million: Optional[float] = None
    skills_std: str = ""
    work_type_std: str = ""
    job_location_type_std: str = ""
    url: str = ""
    status: str = "active"


@dataclass
class PipelineStep:
    name: str
    script: str
    source_key: str = ""


@dataclass
class PipelineRun:
    source: str
    total_steps: int
    status: str = "running"  # running, success, error, stopped
    current_step: str = ""
    current_step_index: int = 0
    total_jobs_collected: int = 0
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    error_message: Optional[str] = None
    id: Optional[int] = None

