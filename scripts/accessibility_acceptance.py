"""Targeted accessibility and responsive acceptance; not a full WCAG audit."""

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
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors: list[str] = []
        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
        page.goto(f"{base_url}/ui", wait_until="networkidle")
        assert page.locator("nav[aria-label='Workbench views']").count() == 1
        assert page.locator("input,select,textarea").evaluate_all("els => els.every(el => el.getAttribute('aria-label') || el.labels?.length)")
        assert page.locator("button").evaluate_all("els => els.every(el => (el.innerText || el.getAttribute('aria-label') || '').trim())")
        assert page.locator("h1").count() >= 1
        page.locator("#mobile-menu").click()
        page.keyboard.press("Escape")
        assert page.locator("#sidebar.open").count() == 0
        page.locator("#workspace-button").focus()
        assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle !== 'none'")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.emulate_media(reduced_motion="reduce")
        assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
        assert page.evaluate(
            "Array.from(document.styleSheets).some(sheet => { try { return Array.from(sheet.cssRules).some(rule => String(rule.conditionText || '').includes('prefers-reduced-motion')); } catch (_) { return false; } })"
        )
        page.screenshot(path=str(output / "accessibility-mobile-overview.png"), full_page=False)
        page.close()
        browser.close()
        if errors:
            raise AssertionError(f"browser console errors: {errors}")
    print("accessibility acceptance passed: labels, names, focus, drawer, overflow, reduced motion")


if __name__ == "__main__":
    main()
