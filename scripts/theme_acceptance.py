"""Browser acceptance for PROVENYXIS theme persistence and responsive shell behavior."""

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
        page.goto(f"{base_url}/ui", wait_until="domcontentloaded")
        page.locator("[data-view='system']").click()
        page.locator("#theme-select").wait_for(state="visible")
        page.select_option("#theme-select", "midnight")
        assert page.evaluate("document.documentElement.dataset.theme") == "midnight"
        page.screenshot(path=str(output / "system-midnight.png"), full_page=False)
        page.reload(wait_until="domcontentloaded")
        assert page.evaluate("localStorage.getItem('provenyxis-theme')") == "midnight"
        page.locator("[data-view='system']").click()
        page.locator("#theme-select").wait_for(state="visible")
        page.select_option("#theme-select", "graphite")
        assert page.evaluate("document.documentElement.dataset.theme") == "graphite"
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator("#mobile-menu").click()
        assert page.locator("#sidebar.open").count() == 1
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.screenshot(path=str(output / "system-graphite-mobile.png"), full_page=False)
        page.close()
        browser.close()
        if errors:
            raise AssertionError(f"browser console errors: {errors}")
    print("theme acceptance passed: system persistence, midnight, graphite, mobile shell")


if __name__ == "__main__":
    main()
