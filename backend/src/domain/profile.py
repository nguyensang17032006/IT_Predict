import math
from .values import LOCATION

def validate_profile(payload):
    if not isinstance(payload, dict):
        raise ValueError("Gửi hồ sơ dạng JSON.")
    profile = {}
    for key in ("job_role_std", "location_std", "level_std", "work_type_std"):
        value = payload.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Chưa chọn {key}.")
        profile[key] = value.strip()
    for key in ("skills", "job_location_types"):
        value = payload.get(key)
        if not isinstance(value, list) or not value or any(
            not isinstance(item, str) or not item.strip() for item in value
        ):
            raise ValueError(f"Chọn ít nhất một giá trị cho {key}.")
        profile[key] = value
    if any(item not in LOCATION.values() for item in profile["job_location_types"]):
        raise ValueError("Hình thức làm việc không hợp lệ.")
    for key in ("experience_years", "desired_salary_million"):
        if key == "desired_salary_million" and key not in payload:
            continue
        value = payload.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{key} phải là số.")
        if not math.isfinite(value) or value < 0 or (key == 'desired_salary_million' and value == 0):
            raise ValueError(f'{key} không hợp lệ.')
        profile[key] = value
    return profile


