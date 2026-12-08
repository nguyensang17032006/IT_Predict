"""Shared Playwright browser helper with stealth anti-bot flags and human-like delays."""

import os
import random
import sys
import time

DEFAULT_USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
    'AppleWebKit/537.36 (KHTML, like Gecko) '
    'Chrome/130.0.0.0 Safari/537.36'
)

STEALTH_INIT_SCRIPT = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'languages', { get: () => ['vi-VN', 'vi', 'en-US', 'en'] });
"""

_CHROME_MISSING = False


def should_run_headless():
    """Chạy headless trong Docker/Linux không có DISPLAY; mở Chrome thật khi chạy terminal có GUI."""
    env_val = os.environ.get('PLAYWRIGHT_HEADLESS')
    if env_val is not None:
        return env_val.strip().lower() in ('true', '1', 'yes')
    if sys.platform.startswith('linux') and not os.environ.get('DISPLAY'):
        return True
    return False


def launch_stealth_browser(playwright, timeout_ms=20000, prefer_chrome=True):
    """Mở Chrome với cờ chống nhận diện bot; tự fallback sang Chromium của Playwright nếu thiếu Chrome."""
    global _CHROME_MISSING

    headless = should_run_headless()
    args = [
        '--no-sandbox',
        '--disable-dev-shm-usage',
        '--disable-blink-features=AutomationControlled',
        '--window-size=1280,800',
    ]
    options = dict(headless=headless, timeout=timeout_ms, args=args)

    if prefer_chrome and not _CHROME_MISSING:
        try:
            return playwright.chromium.launch(channel='chrome', **options)
        except Exception as exc:
            message = str(exc)
            missing_browser = any(term in message.lower() for term in (
                "executable doesn't exist", 'executable does not exist',
                'distribution', 'not found', 'cannot find',
            ))
            if not missing_browser:
                raise
            _CHROME_MISSING = True
            print('    Không tìm thấy Google Chrome; dùng Chromium của Playwright cho phiên này.', flush=True)

    return playwright.chromium.launch(**options)


def create_stealth_context(browser, action_timeout_ms=None, navigation_timeout_ms=None):
    """Tạo browser context tiếng Việt kèm User-Agent thật và ẩn navigator.webdriver."""
    context = browser.new_context(
        locale='vi-VN',
        timezone_id='Asia/Ho_Chi_Minh',
        user_agent=DEFAULT_USER_AGENT,
        viewport={'width': 1280, 'height': 800},
    )
    context.add_init_script(STEALTH_INIT_SCRIPT)
    if action_timeout_ms is not None:
        context.set_default_timeout(action_timeout_ms)
    if navigation_timeout_ms is not None:
        context.set_default_navigation_timeout(navigation_timeout_ms)
    return context


def human_delay(min_seconds, max_seconds=None, reason=None):
    """Ngủ với khoảng trễ ngẫu nhiên giống người dùng thật để tránh anti-bot."""
    seconds = random.uniform(min_seconds, max_seconds) if max_seconds is not None else float(min_seconds)
    seconds = max(0.0, seconds)
    if reason:
        print(f'    {reason} ({seconds:.1f}s)...', flush=True)
    time.sleep(seconds)
    return seconds
