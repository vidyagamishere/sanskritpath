import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright

@pytest.mark.ui
def test_landing_signin_and_learn(frontend_url: str, test_user: dict, report_dir):
    screenshots = report_dir / "screenshots"
    screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(frontend_url + "/", wait_until="domcontentloaded", timeout=30000)
        page.get_by_role("heading", name="Learn Sanskrit the way you’d learn a living language.").wait_for(timeout=15000)
        page.screenshot(path=str(screenshots / "landing.png"), full_page=True)
        page.goto(frontend_url + "/login", wait_until="domcontentloaded", timeout=30000)
        page.get_by_role("heading", name="Log in").wait_for(timeout=15000)
        page.screenshot(path=str(screenshots / "login.png"), full_page=True)
        page.locator('input[type="email"]').fill(test_user["email"])
        page.locator('input[type="password"]').fill(test_user["password"])
        page.get_by_role("button", name="Log in", exact=True).click()
        page.wait_for_function(
            """() => {
              const t = document.body && document.body.innerText || '';
              return t.includes('Today') || t.includes('When is your day?') || t.includes('The path could not load');
            }""",
            timeout=30000,
        )
        if page.get_by_text("When is your day?").count():
            page.get_by_role("button", name="Continue").click()
            page.get_by_role("heading", name="Daily goal").wait_for(timeout=10000)
            page.get_by_role("button", name="Continue").click()
            page.get_by_role("button", name="Start the path").wait_for(timeout=10000)
            page.get_by_role("button", name="Start the path").click()
            page.get_by_text("Today", exact=False).wait_for(timeout=30000)
        if page.get_by_text("The path could not load").count():
            page.screenshot(path=str(screenshots / "learn-home.png"), full_page=True)
            raise AssertionError("Learn page could not load the API")
        page.get_by_text("Today", exact=False).wait_for(timeout=20000)
        page.screenshot(path=str(screenshots / "learn-home.png"), full_page=True)
        browser.close()
