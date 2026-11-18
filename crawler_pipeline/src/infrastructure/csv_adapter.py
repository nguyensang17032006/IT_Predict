import csv
from pathlib import Path
from datetime import datetime
from typing import List, Tuple, Optional
from ..domain.entities import JobRaw, JobClean
from ..domain.repositories import IFileStorage


def _to_float(v) -> Optional[float]:
    if v is None or str(v).strip() == '':
        return None
    try:
        return float(v)
    except Exception:
        return None


class CsvStorageAdapter(IFileStorage):
    """Adapter xử lý file CSV và hệ thống tệp cục bộ."""

    def parse_raw_csv(self, file_path: Path, source_name: str) -> List[JobRaw]:
        if not file_path.exists():
            return []

        jobs = []
        with open(file_path, mode='r', encoding='utf-8-sig', errors='ignore') as f:
            reader = csv.DictReader(f)
            for row in reader:
                job_id = str(row.get('job_id') or '').strip()
                title = str(row.get('title') or '').strip()
                if not job_id:
                    continue

                jobs.append(JobRaw(
                    source=source_name,
                    job_id=job_id,
                    title=title,
                    company=str(row.get('company') or '').strip(),
                    location=str(row.get('location') or '').strip(),
                    level=str(row.get('level') or '').strip(),
                    experience_min=_to_float(row.get('experience_min')),
                    experience_max=_to_float(row.get('experience_max')),
                    salary_raw_min=_to_float(row.get('salary_raw_min')),
                    salary_raw_max=_to_float(row.get('salary_raw_max')),
                    currency=str(row.get('currency') or '').strip(),
                    salary_text=str(row.get('salary_text') or '').strip(),
                    skills=str(row.get('skills') or '').strip(),
                    work_type=str(row.get('work_type') or '').strip(),
                    job_location_type=str(row.get('job_location_type') or '').strip(),
                    url=str(row.get('url') or '').strip(),
                    status=str(row.get('status') or 'active').strip(),
                    posted_date=str(row.get('posted_date') or '').strip(),
                    valid_through=str(row.get('valid_through') or '').strip()
                ))
        return jobs

    def parse_clean_csv(self, file_path: Path) -> List[JobClean]:
        if not file_path.exists():
            return []

        jobs = []
        with open(file_path, mode='r', encoding='utf-8-sig', errors='ignore') as f:
            reader = csv.DictReader(f)
            for row in reader:
                job_uid = str(row.get('job_uid') or '').strip()
                title = str(row.get('title') or '').strip()
                if not job_uid:
                    continue

                jobs.append(JobClean(
                    job_uid=job_uid,
                    source=str(row.get('source') or '').strip(),
                    job_id=str(row.get('job_id') or '').strip(),
                    title=title,
                    company=str(row.get('company') or '').strip(),
                    job_role_std=str(row.get('job_role_std') or '').strip(),
                    location_std=str(row.get('location_std') or '').strip(),
                    level_std=str(row.get('level_std') or '').strip(),
                    experience_years=_to_float(row.get('experience_years')),
                    salary_min_million=_to_float(row.get('salary_min_million')),
                    salary_max_million=_to_float(row.get('salary_max_million')),
                    salary_mid_million=_to_float(row.get('salary_mid_million')),
                    skills_std=str(row.get('skills_std') or '').strip(),
                    work_type_std=str(row.get('work_type_std') or '').strip(),
                    job_location_type_std=str(row.get('job_location_type_std') or '').strip(),
                    url=str(row.get('url') or '').strip(),
                    status=str(row.get('status') or 'active').strip()
                ))
        return jobs

    def get_file_metadata(self, file_path: Path) -> Tuple[bool, str, int, str]:
        if not file_path.is_file():
            return False, "0 KB", 0, "Chưa có"

        try:
            stat = file_path.stat()
            size_bytes = stat.st_size
            if size_bytes >= 1024 * 1024:
                size_str = f"{size_bytes / (1024 * 1024):.2f} MB"
            else:
                size_str = f"{size_bytes / 1024:.1f} KB"

            last_modified = datetime.fromtimestamp(stat.st_mtime).strftime('%d/%m/%Y %H:%M:%S')

            # Đếm chuẩn theo cột ID
            records_count = 0
            with open(file_path, mode='r', encoding='utf-8-sig', errors='ignore') as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header:
                    id_idx = 0
                    for idx, col in enumerate(header):
                        if col.strip().lower() in ('job_id', 'job_uid', 'id'):
                            id_idx = idx
                            break
                    for r in reader:
                        if r and len(r) > id_idx and r[id_idx].strip():
                            records_count += 1

            return True, size_str, records_count, last_modified
        except Exception:
            return False, "0 KB", 0, "Chưa có"

