"""Check the public, credential-free workflow in a fresh Chrome context."""
from playwright.sync_api import expect, sync_playwright


def check_demo():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_default_timeout(30000)
        try:
            page.goto("https://filingdesk.streamlit.app/", wait_until="domcontentloaded")
            # Community Cloud may wrap the app in an iframe after initial navigation.
            for _ in range(45):
                app = next(
                    (frame for frame in page.frames
                     if frame.get_by_text("Financial research", exact=True).count()),
                    None,
                )
                if app:
                    break
                page.wait_for_timeout(2000)
            if not app:
                raise AssertionError("The public dashboard did not start within 90 seconds.")

            app.get_by_text("Apple · AAPL", exact=False).first.wait_for()
            app.get_by_text("NVIDIA · Export controls", exact=True).click()
            # The sidebar callback reruns Streamlit before updating the form.
            expect(app.get_by_role("textbox", name="Research question")).to_have_value(
                "What export control risks does NVIDIA disclose?", timeout=20000
            )
            app.get_by_role("button", name="Run research").click()
            app.get_by_text("NVIDIA · NVDA", exact=False).first.wait_for()
            app.get_by_role("tab", name="Evidence").click()
            with page.expect_download() as download:
                app.get_by_text("Download Markdown", exact=True).click()
            report = download.value.path().read_text(encoding="utf-8")
            assert "NVDA" in report and "export" in report.lower()
            print("Apple report, NVIDIA research and Markdown download passed.")
        finally:
            browser.close()


if __name__ == "__main__":
    check_demo()
