from __future__ import annotations

import os
import shutil
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
PHP_API_URL = os.getenv("PHP_API_URL", "http://localhost:8000/api").rstrip("/")
CHAT_API_URL = os.getenv("CHAT_API_URL", "http://localhost:8001/api").rstrip("/")

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@sistema.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@123")


def _should_run_headless() -> bool:
    env = os.getenv("HEADLESS", "").strip().lower()
    if env in {"1", "true", "yes"}:
        return True
    if env in {"0", "false", "no"}:
        return False
    return not bool(os.getenv("DISPLAY"))


def _build_chrome_service() -> Service:
    system_driver = shutil.which("chromedriver")
    if system_driver:
        return Service(executable_path=system_driver)
    return Service(ChromeDriverManager().install())


@pytest.fixture(scope="function")
def driver():
    options = Options()
    if _should_run_headless():
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1440,960")
    options.add_argument("--disable-gpu")

    service = _build_chrome_service()
    browser = webdriver.Chrome(service=service, options=options)
    browser.implicitly_wait(2)
    yield browser
    browser.quit()


@pytest.fixture(scope="function")
def wait(driver):
    return WebDriverWait(driver, 20)


def login_as_admin(driver, wait):
    driver.get(f"{FRONTEND_URL}/login")
    email_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="input-email"]')))
    password_input = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-password"]')
    submit_btn = driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-login"]')

    email_input.clear()
    email_input.send_keys(ADMIN_EMAIL)
    password_input.clear()
    password_input.send_keys(ADMIN_PASSWORD)
    submit_btn.click()

    wait.until(EC.url_contains("/dashboard"))
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="metric-total-itens"]')))
