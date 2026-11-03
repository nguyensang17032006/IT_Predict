import csv
from functools import cached_property
from ..application.use_cases import DataUnavailable

class CsvJobRepository:
    def __init__(self, path):
        self.path = path

    @cached_property
    def rows(self):
        try:
            with self.path.open(encoding='utf-8-sig', newline='') as f:
                reader = csv.DictReader(f)
                required = {'status','url','job_role_std','salary_value_source','salary_effective_million','salary_model_sha256'}
                if not required.issubset(reader.fieldnames or []):
                    raise ValueError('CSV thiếu cột. Chạy enrich trước.')
                return list(reader)
        except Exception as exc:
            raise DataUnavailable('Không đọc được jobs_with_salary.csv. Kiểm tra file và chạy enrich.') from exc

    def list_jobs(self):
        return self.rows
