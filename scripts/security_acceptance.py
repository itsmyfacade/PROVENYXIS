"""Adversarial browser check for untrusted document metadata rendering."""

from __future__ import annotations

import os

from playwright.sync_api import sync_playwright

PAYLOAD = '<img src=x onerror="window.__xss=1"> <script>window.__xss=2</script>'


def main() -> None:
    base_url = os.getenv("PROVENYXIS_BROWSER_URL", "http://127.0.0.1:8103")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()

        def route_documents(route):
            route.fulfill(json={"documents": [{
                "document_id": "adversarial-doc",
                "filename": PAYLOAD,
                "project": PAYLOAD,
                "department": PAYLOAD,
                "active_version_id": PAYLOAD,
                "access_policy": "public",
            }]})

        page.route("**/v1/documents", route_documents)
        page.goto(f"{base_url}/ui", wait_until="domcontentloaded")
        page.wait_for_function("document.querySelector('#library-count')?.textContent.includes('1 of 1 matching source')")
        assert page.locator("img[onerror]").count() == 0
        assert all(PAYLOAD not in text for text in page.locator("script").all_inner_texts())
        assert page.evaluate("window.__xss || 0") == 0
        assert page.locator("#documents").inner_text().count(PAYLOAD) >= 1
        browser.close()
    print("security acceptance passed: adversarial document metadata rendered as text")


if __name__ == "__main__":
    main()
