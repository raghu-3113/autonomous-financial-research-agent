"""Verify a signed-out visitor can open the public demo and run filing research."""
from playwright.sync_api import sync_playwright, expect


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.set_default_timeout(60000)
    try:
        page.goto("https://filingdesk.streamlit.app/", wait_until="domcontentloaded")
        print("Public page", page.title(), flush=True)
        for _ in range(45):
            app = next((f for f in page.frames if f.get_by_text("Financial research", exact=True).count()), None)
            if app:
                break
            page.wait_for_timeout(2000)
        if not app:
            for f in page.frames:
                print(f.locator("body").inner_text(timeout=3000)[:350])
            raise AssertionError("Dashboard did not start")
        app.get_by_text("Apple · AAPL", exact=False).first.wait_for()
        print("Apple report loaded", flush=True)
        app.get_by_text("NVIDIA · Export controls", exact=True).click()
        expect(app.get_by_role("textbox", name="Research question")).to_have_value(
            "What export control risks does NVIDIA disclose?", timeout=20000
        )
        app.get_by_role("button", name="Run research").click()
        app.get_by_text("NVIDIA · NVDA", exact=False).first.wait_for(timeout=20000)
        app.get_by_role("tab", name="Evidence").click()
        with page.expect_download() as download:
            app.get_by_text("Download Markdown", exact=True).click()
        report = download.value.path().read_text()
        assert "NVDA" in report and "export" in report.lower()
        print("NVIDIA evidence and download verified", flush=True)
    except Exception:
        for f in page.frames:
            if f.locator("body").count():
                print(f.locator("body").inner_text(timeout=5000)[:950])
        raise
    finally:
        browser.close()
