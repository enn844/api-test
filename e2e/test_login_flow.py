"""Playwright UI 自动化：登录 + 核心流程，带断言与截图。

运行前：
    pip install playwright pytest
    playwright install chromium
运行：
    pytest e2e -v
说明：默认不纳入 CI（pytest.ini 的 testpaths 只含 tests），因为它依赖外网与浏览器。
"""

import pytest

playwright_api = pytest.importorskip("playwright.sync_api")
sync_playwright = playwright_api.sync_playwright
expect = playwright_api.expect

BASE_URL = "https://the-internet.herokuapp.com"


@pytest.fixture(scope="module")
def page():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        pg = context.new_page()
        yield pg
        context.close()
        browser.close()


def test_login_success(page, tmp_path):
    page.goto(f"{BASE_URL}/login")
    expect(page.locator("h2")).to_contain_text("Login Page")

    page.fill("#username", "tomsmith")
    page.fill("#password", "SuperSecretPassword!")
    page.click("button[type=submit]")

    flash = page.locator(".flash.success")
    expect(flash).to_contain_text("You logged into a secure area!")
    expect(page).to_have_url(f"{BASE_URL}/secure")

    page.screenshot(path=str(tmp_path / "login_success.png"), full_page=True)
    assert (tmp_path / "login_success.png").exists()


def test_login_failure_shows_error(page, tmp_path):
    page.goto(f"{BASE_URL}/login")
    page.fill("#username", "tomsmith")
    page.fill("#password", "wrong-password")
    page.click("button[type=submit]")

    flash = page.locator(".flash.error")
    expect(flash).to_contain_text("Your password is invalid!")

    page.screenshot(path=str(tmp_path / "login_failure.png"), full_page=True)
    assert (tmp_path / "login_failure.png").exists()
