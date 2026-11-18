"""Download VietnamWorks HTML only; parsing belongs to 03_parse_raw.py.
Install: pip install selenium beautifulsoup4
Input: vnwork_job_links.csv (only active rows).
Output: details/<job_id>.html. No extra CSV or checkpoint.
Skip valid files downloaded today (Vietnam time); refresh on the next day.
"""
from pathlib import Path
from urllib.parse import urlparse, urljoin
from datetime import datetime, timezone, timedelta
import csv
import json
import re
import time
import random
from bs4 import BeautifulSoup
BASE_DIR = Path(__file__).resolve().parent
LINKS_FILE = BASE_DIR / 'vnwork_job_links.csv'
DETAIL_DIR = BASE_DIR / 'details'
BASE_URL = 'https://www.vietnamworks.com'
SITE_TZ = timezone(timedelta(hours=7))
HEADLESS = True    
FORCE_REFRESH = False
WAIT_SECONDS = 35
MAX_RETRIES = 3
DELAY_SECONDS = 2

def clean_url(value):
    if not isinstance(value, str) or not value.strip():
        return None
    p = urlparse(urljoin(BASE_URL, value.strip()))
    if p.scheme not in ('http', 'https') or p.hostname not in ('vietnamworks.com', 'www.vietnamworks.com'):
        return None
    if not re.search(r'-\d+-(?:jv|jd)$', p.path.rstrip('/'), re.I):
        return None
    return f'https://www.vietnamworks.com{p.path.rstrip("/")}'


def get_job_id(row, url):
    # URL ID is authoritative and safe as a filename.
    match = re.search(r'-(\d+)-(?:jv|jd)$', urlparse(url).path, re.I)
    return match.group(1) if match else None


def page_has_job_details(html):
    if not isinstance(html, str) or not html.strip():
        return False

    soup = BeautifulSoup(html, 'html.parser')
    text = soup.get_text(' ', strip=True).lower()
    if any(term in text[:1500] for term in (
        'verify you are human', 'checking your browser', 'access denied',
        'captcha', 'xác minh bạn là con người',
    )):
        return False

    def has_posting(value):
        if isinstance(value, list):
            return any(has_posting(v) for v in value)
        if isinstance(value, dict):
            kind = value.get('@type', [])
            if isinstance(kind, str):
                kind = [kind]
            if 'JobPosting' in kind and (value.get('title') or value.get('description')):
                return True
            return any(has_posting(v) for v in value.values() if isinstance(v, (dict, list)))
        return False

    for script in soup.select('script[type="application/ld+json"]'):
        try:
            if has_posting(json.loads(script.get_text())):
                return True
        except (ValueError, TypeError):
            continue
    detail = soup.select_one(
        "[class*='job-detail'], [class*='jobDetail'], "
        "[class*='job-description'], [class*='jobDescription']"
    )
    return bool(soup.select_one('h1') and detail and len(text) > 400)


def keep_job_tab(driver, job_handle):
    """Only manage tabs belonging to this WebDriver session."""
    handles = list(driver.window_handles)
    if job_handle not in handles:
        raise RuntimeError('Tab crawler đã đóng; dừng thay vì mở thêm Chrome.')
    for handle in handles:
        if handle != job_handle:
            driver.switch_to.window(handle)
            driver.close()
    driver.switch_to.window(job_handle)


def safe_expand_control(element):
    if (element.get_attribute('target') or '').lower() == '_blank':
        return False
    if element.tag_name.lower() == 'a':
        # Do not follow links to other pages, even when labelled "Xem thêm".
        href = (element.get_dom_attribute('href') or '').strip().lower()
        return not href or href.startswith('#') or href.startswith('javascript:')
    return True



def scroll_page(driver):
    """Cuộn toàn bộ trang xuống dưới rồi quay lại trên cùng."""
    height = driver.execute_script(
        "return document.documentElement.scrollHeight"
    )

    viewport = driver.execute_script(
        "return window.innerHeight"
    )

    position = 0

    while position < height:
        driver.execute_script(
            "window.scrollTo(0, arguments[0])", position
        )
        time.sleep(0.5)
        position += int(viewport * 0.7)

        # Cập nhật chiều cao nếu trang tải thêm nội dung
        height = driver.execute_script(
            "return document.documentElement.scrollHeight"
        )

    driver.execute_script(
        "window.scrollTo(0, document.documentElement.scrollHeight)"
    )
    time.sleep(1)

    # Cuộn ngược lên đầu trang
    driver.execute_script("window.scrollTo(0, 0)")
    time.sleep(1)


def expand_job_details(driver):
    """
    Cuộn đến và nhấn các nút mở rộng mô tả công việc.
    Ưu tiên đúng aria-label mà VietnamWorks đang dùng:
    - Xem đầy đủ mô tả công việc (có thể xuất hiện 2 nút)
    - Xem thêm
    """
    from selenium.webdriver.common.by import By
    from selenium.common.exceptions import (
        StaleElementReferenceException,
        ElementClickInterceptedException,
        WebDriverException
    )

    job_handle = driver.current_window_handle

    # Nhấn từng loại nút. Tìm lại element sau mỗi lần click vì React
    # có thể render lại DOM và làm element cũ mất hiệu lực.
    buttons_to_click = (
        ('Xem đầy đủ mô tả công việc', 3),
        ('Xem thêm', 2),
    )

    for aria_label, max_clicks in buttons_to_click:
        clicked_count = 0

        while clicked_count < max_clicks:
            selector = f'button[aria-label="{aria_label}"]'
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            target = None

            for element in elements:
                try:
                    if element.is_displayed() and element.is_enabled():
                        target = element
                        break
                except StaleElementReferenceException:
                    continue

            if target is None:
                break

            try:
                driver.execute_script(
                    """
                    arguments[0].scrollIntoView({
                        behavior: 'smooth',
                        block: 'center'
                    });
                    """,
                    target
                )
                time.sleep(0.8)

                try:
                    target.click()
                except (ElementClickInterceptedException, WebDriverException):
                    # Dùng JS click nếu click thường bị lớp giao diện che.
                    driver.execute_script(
                        "arguments[0].click();", target
                    )

                keep_job_tab(driver, job_handle)
                clicked_count += 1
                print(f'    Đã nhấn mở rộng: {aria_label}')
                time.sleep(1.5)

            except StaleElementReferenceException:
                # DOM vừa thay đổi; vòng lặp sẽ tìm lại nút.
                continue

    # Sau khi mở rộng, cuộn xuống hết để tải nội dung lazy-load,
    # sau đó quay lại đầu trang.
    scroll_page(driver)

    html = driver.execute_script(
        'return document.documentElement.outerHTML'
    )
    return html if isinstance(html, str) else (driver.page_source or "")


class JobGoneError(Exception):
    pass


def is_job_gone(driver):
    current = (driver.current_url or '').lower()
    path = urlparse(current).path.lower()

    # Kiểm tra URL redirect.
    if re.search(r'/(410|404)(?:/|$)', path):
        return True

    if any(x in path for x in ('/not-found', '/error')):
        return True

    # Kiểm tra nội dung trang.
    try:
        text = driver.execute_script(
            'return document.body ? document.body.innerText : ""'
        ) or ''
        text = text.lower()

        gone_messages = [
            'job not found',
            'this job is no longer available',
            'job is no longer available',
            'tin tuyển dụng không tồn tại',
            'tin tuyển dụng đã bị xóa',
            'tin tuyển dụng không còn tồn tại',
            'không tìm thấy công việc',
        ]

        return any(msg in text for msg in gone_messages)

    except Exception:
        return False


def mark_job_expired(job_id, reason='detail_page_410'):
    """
    Cập nhật tin đã bị xóa vào vnwork_job_links.csv.
    Chỉ thay đổi dòng có job_id tương ứng, giữ nguyên các dòng khác.
    """
    if not LINKS_FILE.is_file():
        print('    Không tìm thấy CSV để cập nhật trạng thái expired.')
        return

    with LINKS_FILE.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    if not fieldnames:
        print('    CSV không có header, không thể cập nhật trạng thái.')
        return

    for column in ('expired_at', 'status_reason', 'status_checked_at'):
        if column not in fieldnames:
            fieldnames.append(column)

    stamp = datetime.now(SITE_TZ).isoformat(timespec='seconds')
    updated = False

    for row in rows:
        row_url = clean_url(row.get('url', ''))
        row_id = get_job_id(row, row_url) if row_url else None

        if row_id == str(job_id):
            row['status'] = 'expired'
            row['expired_at'] = row.get('expired_at') or stamp
            row['status_reason'] = reason
            row['status_checked_at'] = stamp
            updated = True

    if updated:
        temp = LINKS_FILE.with_name(LINKS_FILE.name + '.tmp')
        with temp.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(
                f, fieldnames=fieldnames, extrasaction='ignore'
            )
            writer.writeheader()
            writer.writerows(rows)
        temp.replace(LINKS_FILE)
        print(f'    Đã cập nhật CSV: {job_id} -> expired ({reason})')
    else:
        print(f'    Không tìm thấy job_id {job_id} trong CSV để cập nhật.')


def wait_for_detail(driver):
    from selenium.webdriver.support.ui import WebDriverWait

    delay = random.uniform(10, 15)
    print(f'    Chờ trang tải {delay:.1f} giây...')
    time.sleep(delay)

    if is_job_gone(driver):
        raise JobGoneError(
            f'Tin đã bị xóa hoặc redirect: {driver.current_url}'
        )

    # Chờ đến khi trang có dữ liệu tuyển dụng hợp lệ.
    WebDriverWait(
        driver,
        WAIT_SECONDS,
        poll_frequency=1
    ).until(
        lambda d: (
            is_job_gone(d)
            or page_has_job_details(
                d.execute_script(
                    'return document.documentElement.outerHTML'
                ) or ''
            )
        )
    )

    if is_job_gone(driver):
        raise JobGoneError(
            f'Tin đã bị xóa: {driver.current_url}'
        )

    print('    Đang cuộn trang và tìm nút mở rộng...')
    scroll_page(driver)

    if is_job_gone(driver):
        raise JobGoneError(
            f'Tin đã bị xóa: {driver.current_url}'
        )

    html = expand_job_details(driver)

    if is_job_gone(driver):
        raise JobGoneError(
            f'Tin đã bị xóa: {driver.current_url}'
        )

    # Phòng trường hợp hàm mở rộng không lấy được HTML.
    if not html:
        html = driver.page_source or ''

    if not isinstance(html, str):
        raise RuntimeError('Không lấy được HTML hợp lệ')

    if not page_has_job_details(html):
        raise TimeoutError('HTML không hợp lệ hoặc chưa có nội dung tuyển dụng')

    return html


def make_driver():
    from selenium import webdriver

    options = webdriver.ChromeOptions()

    options.page_load_strategy = 'eager'

    if HEADLESS:
        options.add_argument('--headless=new')

    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1440,1000')

    options.add_argument(
        '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/130.0.0.0 Safari/537.36'
    )

    options.add_argument(
        '--disable-blink-features=AutomationControlled'
    )

    options.add_experimental_option(
        'excludeSwitches', ['enable-automation']
    )

    options.add_experimental_option(
        'useAutomationExtension', False
    )

    driver = webdriver.Chrome(options=options)

    try:
        driver.set_page_load_timeout(45)
        return driver

    except BaseException:
        driver.quit()
        raise

def already_downloaded_today(path):
    if FORCE_REFRESH or not path.is_file():
        return False
    try:
        downloaded_date = datetime.fromtimestamp(path.stat().st_mtime, SITE_TZ).date()
        if downloaded_date != datetime.now(SITE_TZ).date():
            return False
        return page_has_job_details(path.read_text(encoding='utf-8-sig'))
    except (OSError, UnicodeError):
        return False


def save_html(destination, html, expected_id):
    if not page_has_job_details(html):
        raise ValueError('Trang không có nội dung tuyển dụng hợp lệ')
    soup = BeautifulSoup(html, 'html.parser')
    canonical = soup.select_one('link[rel="canonical"]')
    if canonical:
        url = clean_url(canonical.get('href'))
        if not url or get_job_id({}, url) != expected_id:
            raise ValueError('Trang bị chuyển hướng sang tin khác')
    temp = destination.with_name(destination.name + '.tmp')
    temp.write_text(html, encoding='utf-8')
    temp.replace(destination)



def main():
    from selenium.common.exceptions import TimeoutException

    if not LINKS_FILE.is_file():
        raise FileNotFoundError(
            f'Thiếu {LINKS_FILE}; chạy bước 01 trước.'
        )

    with LINKS_FILE.open(
        encoding='utf-8-sig',
        newline=''
    ) as f:

        reader = csv.DictReader(f)

        if not {'url', 'status'}.issubset(reader.fieldnames or []):
            raise ValueError(
                'CSV phải có cột url và status; không tự tải tất cả.'
            )

        links = [
            row for row in reader
            if row['status'].strip().lower() == 'active'
        ]

    DETAIL_DIR.mkdir(parents=True, exist_ok=True)

    driver = None
    job_handle = None

    seen = set()

    saved = skipped = failed = 0

    try:
        for index, row in enumerate(links, 1):

            url = clean_url(row['url'])
            identity = get_job_id(row, url) if url else None

            if not identity:
                failed += 1
                print(
                    f'[{index}/{len(links)}] INVALID URL: {row["url"]}'
                )
                continue

            if identity in seen:
                skipped += 1
                continue

            seen.add(identity)

            destination = DETAIL_DIR / f'{identity}.html'

            if already_downloaded_today(destination):
                skipped += 1
                print(
                    f'[{index}/{len(links)}] '
                    f'SKIP {identity}: đã tải hôm nay'
                )
                continue

            print(
                f'\n[{index}/{len(links)}] '
                f'GET {identity}: {url}'
            )

            attempt = 0
            completed = False

            # Không bỏ qua link khi gặp lỗi tạm thời
            while not completed:

                attempt += 1

                try:
                    if driver is None:
                        print('    Đang khởi tạo Chrome...')
                        driver = make_driver()
                        job_handle = driver.current_window_handle

                    keep_job_tab(driver, job_handle)

                    print(
                        f'    Lần thử {attempt}: mở trang tuyển dụng'
                    )

                    driver.get(url)

                    current = driver.current_url.lower()

                    # Tin đã bị xóa
                    if any(
                        pat in current
                        for pat in (
                            '/410',
                            '/404',
                            '/error',
                            '/not-found'
                        )
                    ):
                        print(
                            f'    JOB ĐÃ XÓA: {current}'
                        )

                        reason = (
                            'detail_page_410'
                            if '/410' in current
                            else 'detail_page_not_found'
                        )
                        mark_job_expired(identity, reason)

                        failed += 1
                        completed = True
                        break

                    # Đợi tải trang, cuộn và mở rộng nội dung
                    html = wait_for_detail(driver)

                    keep_job_tab(driver, job_handle)

                    # Lưu HTML hợp lệ
                    save_html(
                        destination,
                        html,
                        identity
                    )

                    saved += 1
                    completed = True

                    print(
                        f'    SAVED: {destination.name}'
                    )

                except KeyboardInterrupt:
                    # Không để Ctrl+C vô tình làm mất tiến trình.
                    print(
                        '\n    Nhận Ctrl+C. '
                        'Chờ 15 giây rồi tiếp tục link hiện tại.'
                    )

                    try:
                        if driver is not None:
                            driver.execute_script('window.stop()')
                    except Exception:
                        pass

                    time.sleep(15)


                except JobGoneError as exc:
                    print(f'    JOB ĐÃ XÓA: {exc}')
                    print('    Bỏ qua link này, không retry.')

                    reason = (
                        'detail_page_410'
                        if '/410' in (driver.current_url or '').lower()
                        else 'detail_page_not_found'
                    )
                    mark_job_expired(identity, reason)

                    failed += 1
                    completed = True

                except Exception as exc:

                    print(
                        f'    Lỗi lần {attempt}: '
                        f'{type(exc).__name__}: {exc}'
                    )

                    # Dừng tải trang hiện tại, không đóng Chrome
                    try:
                        if driver is not None:
                            driver.execute_script('window.stop()')
                    except Exception:
                        pass

                    # Nếu Chrome bị lỗi phiên thì khởi tạo lại
                    try:
                        if driver is not None:
                            driver.current_window_handle
                    except Exception:
                        try:
                            driver.quit()
                        except Exception:
                            pass

                        driver = None
                        job_handle = None

                    print(
                        '    Chờ 15 giây rồi thử lại '
                        'chính link hiện tại...'
                    )

                    time.sleep(15)

            # Chỉ chuyển link sau khi đã xử lý xong link hiện tại
            if completed:
                print('    Chờ 5 giây trước link tiếp theo...')
                time.sleep(5)

    finally:
        if driver is not None:
            driver.quit()

    print('\n========== DONE ==========')
    print(f'Saved:   {saved}')
    print(f'Skipped: {skipped}')
    print(f'Failed:  {failed}')
    print(f'HTML: {DETAIL_DIR}')
    print('Chạy 03_parse_raw.py để tạo CSV dữ liệu.')


if __name__ == '__main__':
    main()
