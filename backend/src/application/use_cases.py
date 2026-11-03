from .ports import SalaryPredictor, JobRepository
from ..domain.profile import validate_profile
from ..domain.matching import rank_jobs

class DataUnavailable(Exception):
    pass

class CareerService:
    def __init__(self, predictor: SalaryPredictor, jobs: JobRepository):
        self.predictor, self.jobs = predictor, jobs

    def options(self):
        return {**self.predictor.options(), 'job_count': len(self.jobs.list_jobs())}

    def predict(self, payload):
        profile = validate_profile(payload)
        estimate, digest = self.predictor.predict(profile)
        jobs, target, unsupported = rank_jobs(self.jobs.list_jobs(), profile, estimate, digest)
        return dict(estimated_salary_million=round(estimate, 2),
                    target_salary_million=round(target, 2), jobs=jobs,
                    unsupported_skills=unsupported)
