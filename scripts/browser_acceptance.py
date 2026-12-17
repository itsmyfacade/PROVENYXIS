"""Direct Playwright acceptance for the PROVENYXIS workbench."""

from __future__ import annotations

import os
from pathlib import Path

from playwright.sync_api import sync_playwright


def main() -> None:
    base_url = os.getenv("PROVENYXIS_BROWSER_URL", "http://127.0.0.1:8103")
    output = Path(os.getenv("PROVENYXIS_BROWSER_ARTIFACTS", "data/runtime/browser-acceptance"))
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors: list[str] = []
        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
        page.goto(f"{base_url}/ui", wait_until="networkidle")
        assert page.title() == "PROVENYXIS · Evidence Workbench"
        assert page.locator("#overview-health").inner_text() == "ok"
        assert page.locator("#version-count").inner_text()
        assert page.locator("#chunk-count").inner_text()
        assert page.locator("#job-count").inner_text()
        page.screenshot(path=str(output / "overview-desktop.png"), full_page=True)
        page.get_by_role("button", name="Document library").click()
        assert page.locator("#documents").count() == 1
        page.get_by_role("button", name="Document details").click()
        if page.locator("#detail-doc option").count() > 1:
            page.locator("#detail-doc").select_option(index=1)
        page.get_by_role("button", name="Load details").click()
        page.wait_for_function("document.querySelector('#detail-result').textContent.includes('Versions')")
        page.get_by_role("button", name="Extraction inspector").click()
        if page.locator("#extract-doc option").count() > 1:
            page.locator("#extract-doc").select_option(index=1)
        page.get_by_role("button", name="Inspect extracted evidence").click()
        page.wait_for_function("document.querySelector('#extraction-result').textContent.length > 0")
        page.get_by_role("button", name="Version history").click()
        if page.locator("#version-doc option").count() > 1:
            page.locator("#version-doc").select_option(index=1)
        page.get_by_role("button", name="Load versions").click()
        page.wait_for_function("document.querySelector('#versions-result').textContent.length > 0")
        page.get_by_role("button", name="Processing monitor").click()
        page.get_by_role("button", name="Refresh jobs").click()
        page.wait_for_function("document.querySelector('#jobs-result').textContent.length > 0")
        page.get_by_role("button", name="Retrieval lab").click()
        page.locator("#query").fill("budget variance forecast")
        page.get_by_role("button", name="Retrieve evidence").click()
        page.wait_for_function("document.querySelector('#search-status').textContent.includes('result')")
        assert "result" in page.locator("#search-status").inner_text()
        page.get_by_role("button", name="Inspect source").first.click()
        assert page.locator("#details.active").count() == 1
        assert "Versions" in page.locator("#detail-result").inner_text()
        page.get_by_role("button", name="Finance").click()
        if page.locator("#finance-project option").count() > 1:
            page.locator("#finance-project").select_option(index=1)
        if page.locator("#finance-department option").count() > 1:
            page.locator("#finance-department").select_option(index=1)
        page.get_by_role("button", name="Calculate variance").click()
        page.wait_for_function("document.querySelector('#finance-result').textContent.length > 0")
        finance_text = page.locator("#finance-result").inner_text()
        assert "Variance:" in finance_text, finance_text
        assert "Budget:" in finance_text, finance_text
        assert "Actual:" in finance_text, finance_text
        assert "Sources:" in finance_text, finance_text
        page.get_by_role("button", name="Legal").click()
        if page.locator("#legal-document option").count() > 1:
            page.locator("#legal-document").select_option(index=1)
            page.wait_for_timeout(250)
        if page.locator("#legal-previous option").count() > 1:
            page.locator("#legal-previous").select_option(index=1)
        if page.locator("#legal-current option").count() > 2:
            page.locator("#legal-current").select_option(index=2)
        page.get_by_role("button", name="Compare versions").click()
        page.wait_for_function("document.querySelector('#legal-result').textContent.length > 0")
        legal_text = page.locator("#legal-result").inner_text()
        assert "Added:" in legal_text, legal_text
        assert "Audit clause added" in legal_text, legal_text
        page.get_by_role("button", name="Benchmark").click()
        page.get_by_role("button", name="Load artifacts").click()
        page.wait_for_function(
            "document.querySelector('#benchmark-result').textContent.includes('corrected-pretrained-2000-v2.json') || document.querySelector('#benchmark-result').textContent.includes('No benchmark artifacts available')"
        )
        benchmark_text = page.locator("#benchmark-result").inner_text()
        assert "No benchmark artifacts available" in benchmark_text or "completed" in benchmark_text.lower(), benchmark_text
        page.get_by_role("button", name="System health").click()
        assert page.locator("#system-result").inner_text()
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(output / "overview-mobile.png"), full_page=True)
        browser.close()
        if errors:
            raise AssertionError(f"browser console errors: {errors}")
    print("browser acceptance passed: desktop, mobile, navigation, retrieval, finance, legal")


if __name__ == "__main__":
    main()
