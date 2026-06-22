from __future__ import annotations

import os

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager


@pytest.mark.ui
def test_fr3_page_loads():
    """
    Minimal Selenium smoke test for FR3 UI.

    Disabled by default to keep unit tests stable in CI/local environments
    that do not have browser runtime support. Enable with:
      RUN_UI_TESTS=1 pytest -q tests/ui --junitxml=reports/ui-junit.xml
    """
    if os.getenv("RUN_UI_TESTS", "0") != "1":
        pytest.skip("Set RUN_UI_TESTS=1 to enable Selenium UI tests.")

    base_url = os.getenv("UI_BASE_URL", "http://127.0.0.1:8765")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
    )
    try:
        driver.get(f"{base_url}/fr3.html")
        assert "FR 3.0" in driver.title
        assert driver.find_element(By.ID, "btn-init").is_displayed()
        assert driver.find_element(By.ID, "source-type").is_displayed()
    finally:
        driver.quit()
