import json
import time
import requests
from learning_data.config import (
    COURSERA_API_URL, COURSERA_FIELDS, PAGE_LIMIT, REQUEST_TIMEOUT,
    REQUEST_DELAY, MAX_RETRIES, RAW_DIR,
)


def fetch_page(session, start=0):
    params = {'start': start, 'limit': PAGE_LIMIT,
              'fields': ','.join(COURSERA_FIELDS)}
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = session.get(COURSERA_API_URL, params=params,
                                   timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:
            status = error.response.status_code if error.response is not None else None
            if status is not None and status < 500 and status != 429:
                raise
            if attempt == MAX_RETRIES:
                raise
            delay = 2 ** (attempt + 1)
            if status == 429:
                retry_after = error.response.headers.get('Retry-After', '')
                if retry_after.isdigit():
                    delay = max(delay, int(retry_after))
            print(f'Request failed: {error}; retry in {delay}s')
            time.sleep(delay)


def collect_courses(max_pages=None):
    courses = {}
    seen_cursors = set()
    start = 0
    page = 0
    with requests.Session() as session:
        while True:
            if str(start) in seen_cursors:
                raise RuntimeError('Repeated pagination cursor')
            seen_cursors.add(str(start))
            data = fetch_page(session, start)
            elements = data['elements']
            paging = data['paging']
            for course in elements:
                if course.get('id'):
                    courses[course['id']] = course
            page += 1
            print(f'Page: {page} | Received: {len(elements)} | Unique: {len(courses)}')
            next_start = paging.get('next')
            if next_start is None or next_start == '':
                break
            if max_pages is not None and page >= max_pages:
                break
            start = next_start
            time.sleep(REQUEST_DELAY)
    return list(courses.values())


def save_courses(courses, filename='coursera_courses.json'):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / filename
    temp = path.with_suffix('.tmp')
    with temp.open('w', encoding='utf-8') as file:
        json.dump(courses, file, ensure_ascii=False, indent=2)
    temp.replace(path)
    print(f'Saved {len(courses)} courses: {path}')
