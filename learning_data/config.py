from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / 'raw'
PROCESSED_DIR = BASE_DIR / 'processed'
COURSERA_API_URL = 'https://api.coursera.org/api/courses.v1'
COURSERA_FIELDS = ['description', 'domainTypes', 'level', 'workload', 'primaryLanguages', 'partnerIds', 'photoUrl']
PAGE_LIMIT = 1000
REQUEST_TIMEOUT = 30
REQUEST_DELAY = 2
MAX_RETRIES = 3
