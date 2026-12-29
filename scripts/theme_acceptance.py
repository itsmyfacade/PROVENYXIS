"""Browser acceptance for PROVENYXIS theme persistence and responsive shell behavior."""

from __future__ import annotations

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from provenyxis.dev_paths import local_path


def main() -> None:
    base_url = os.getenv("PROVENYXIS_BROWSER_URL", "http://127.0.0.1:8103")
    output = Path(os.getenv("PROVENYXIS_BROWSER_ARTIFACTS", str(local_path("acceptance", "browser-acceptance"))))
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors: list[str] = []
        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
        page.on("response", lambda response: errors.append(f"HTTP {response.status}: {response.url}") if response.status >= 500 else None)
        page.goto(f"{base_url}/ui", wait_until="domcontentloaded")
        page.locator("[data-view='settings']").click()
        page.locator("#appearance-mode").wait_for(state="visible")
        themes = ["signature-light", "cobalt", "editorial", "signature-dark", "midnight-indigo", "ember"]
        for theme in themes:
            page.locator(f"[data-preview-theme='{theme}']").click()
            assert page.evaluate("document.documentElement.dataset.theme") == theme
            page.screenshot(path=str(output / f"theme-{theme}.png"), full_page=False)
        page.reload(wait_until="domcontentloaded")
        assert page.evaluate("JSON.parse(localStorage.getItem('provenyxis-theme-preferences')).dark") == "ember"
        page.locator("[data-view='settings']").click()
        page.select_option("#appearance-mode", "light")
        page.select_option("#light-preset", "cobalt")
        assert page.evaluate("document.documentElement.dataset.theme") == "cobalt"
        page.select_option("#appearance-mode", "dark")
        assert page.evaluate("document.documentElement.dataset.theme") == "ember"
        page.select_option("#appearance-mode", "system")
        page.emulate_media(color_scheme="light")
        page.reload(wait_until="domcontentloaded")
        assert page.evaluate("document.documentElement.dataset.theme") == "cobalt"
        page.emulate_media(color_scheme="dark")
        page.reload(wait_until="domcontentloaded")
        assert page.evaluate("document.documentElement.dataset.theme") == "ember"
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator("#mobile-menu").click()
        assert page.locator("#sidebar.open").count() == 1
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.screenshot(path=str(output / "system-system-dark-mobile.png"), full_page=False)
        page.close()
        browser.close()
        if errors:
            raise AssertionError(f"browser console errors: {errors}")
    print("theme acceptance passed: six presets, persisted preferences, system switching, mobile shell")


if __name__ == "__main__":
    main()
