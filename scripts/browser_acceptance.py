"""Focused Playwright acceptance for the PROVENYXIS workbench."""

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
        expected_import_denial = False
        expected_import_response = False
        candidate_import_console_errors: list[str] = []

        def record_console(message) -> None:
            if message.type != "error":
                return
            if expected_import_denial and "403 (Forbidden)" in message.text:
                candidate_import_console_errors.append(message.text)
                return
            errors.append(message.text)

        def record_response(response) -> None:
            nonlocal expected_import_response
            if response.status == 403 and expected_import_denial and response.url.rstrip("/").endswith("/v1/documents"):
                expected_import_response = True
                return
            if response.status >= 400:
                errors.append(f"HTTP {response.status}: {response.url}")

        page.on("console", record_console)
        page.on("response", record_response)
        page.goto(f"{base_url}/ui", wait_until="domcontentloaded")
        page.wait_for_selector("#onboarding-tour:not([hidden])", timeout=15000)
        assert page.title() == "PROVENYXIS · Evidence Workbench"
        identity = page.request.get(f"{base_url}/build-info").json()
        assert identity.get("product") == "PROVENYXIS"
        assert page.request.get(f"{base_url}/v1/route-home/diagnostic-bundles").status != 200

        assert page.locator("#onboarding-tour:not([hidden])").count() == 1
        page.wait_for_function("document.querySelector('#onboarding-progress').textContent.includes('Step 1')")
        assert page.locator("#overview .page-heading.tour-target").count() == 0
        assert page.locator("#onboarding-popover").get_attribute("data-placement") == "center"
        first_popover = page.locator("#onboarding-popover").bounding_box()
        page.get_by_role("button", name="Next").click()
        page.wait_for_function("document.querySelector('#onboarding-progress').textContent.includes('Step 2')")
        assert page.locator("#workspace-button.tour-target").count() == 1
        page.get_by_role("button", name="Next").click()
        page.wait_for_function("document.querySelector('#onboarding-progress').textContent.includes('Step 3')")
        page.wait_for_timeout(250)
        tour_state = page.evaluate("({progress: document.querySelector('#onboarding-progress')?.textContent, target: document.querySelector('#upload-document')?.className, view: document.querySelector('#library')?.className})")
        assert "tour-target" in tour_state["target"], tour_state
        second_popover = page.locator("#onboarding-popover").bounding_box()
        assert first_popover and second_popover and first_popover != second_popover
        page.get_by_role("button", name="Next").click()
        page.wait_for_function("document.querySelector('#onboarding-progress').textContent.includes('Step 4')")
        assert "tour-target" in page.locator("#processing-panel").get_attribute("class")
        page.get_by_role("button", name="Skip").click()

        assert page.locator("#overview-health").inner_text() == "ok"
        assert page.locator("#version-count").inner_text()
        assert page.locator("#chunk-count").inner_text()
        assert page.locator("#job-count").inner_text()
        page.screenshot(path=str(output / "overview-desktop.png"), full_page=True)
        print("browser: overview passed", flush=True)

        page.get_by_role("button", name="Documents", exact=True).click()
        assert page.locator("#documents").count() == 1
        assert page.locator("#project-filter").count() == 0
        assert page.locator("#import-project").count() == 0
        assert page.locator(".project-management").count() == 0
        assert page.locator("#department-filter").count() == 1
        page.set_input_files("#file-upload", {"name": "browser-source.txt", "mimeType": "text/plain", "buffer": b"Browser acceptance source."})
        candidate_import_console_errors.clear()
        expected_import_response = False
        expected_import_denial = True
        page.get_by_role("button", name="Import", exact=True).click()
        page.wait_for_function("document.querySelector('#library-status').textContent.includes('imported')")
        expected_import_denial = False
        if candidate_import_console_errors and not (expected_import_response and len(candidate_import_console_errors) == 1):
            errors.extend(candidate_import_console_errors)
        candidate_import_console_errors.clear()
        print("browser: documents import passed", flush=True)

        page.get_by_role("button", name="Evidence details").click()
        if page.locator("#detail-doc option").count() > 1:
            page.locator("#detail-doc").select_option(index=1)
        page.get_by_role("button", name="Load details").click()
        page.wait_for_function("document.querySelector('#detail-result').textContent.includes('Versions')")
        print("browser: details passed", flush=True)
        page.get_by_role("button", name="Extraction inspector").click()
        if page.locator("#extract-doc option").count() > 1:
            page.locator("#extract-doc").select_option(index=1)
        page.get_by_role("button", name="Inspect extracted evidence").click()
        page.wait_for_function("document.querySelector('#extraction-result').textContent.length > 0")
        print("browser: extraction passed", flush=True)
        page.get_by_role("button", name="Versions").click()
        if page.locator("#version-doc option").count() > 1:
            page.locator("#version-doc").select_option(index=1)
        page.get_by_role("button", name="Load versions").click()
        page.wait_for_function("document.querySelector('#versions-result').textContent.length > 0")
        print("browser: versions passed", flush=True)
        page.get_by_role("button", name="Processing activity").click()
        page.wait_for_function("document.querySelector('#jobs-result').textContent.length > 0")
        print("browser: processing passed", flush=True)
        print("browser: document tools passed", flush=True)

        page.get_by_role("button", name="Search", exact=True).click()
        page.locator("#query").fill("budget variance forecast")
        page.get_by_role("button", name="Retrieve evidence").click()
        page.wait_for_function("document.querySelector('#search-status').textContent.includes('result')")
        page.get_by_role("button", name="Inspect source").first.click()
        assert page.locator("#details.active").count() == 1
        print("browser: retrieval passed", flush=True)

        page.get_by_role("button", name="Analysis", exact=True).click()
        assert page.locator("#finance-project").count() == 0
        assert page.locator("#finance-department").count() == 1
        page.get_by_role("button", name="Calculate variance").click()
        page.wait_for_function("document.querySelector('#finance-result').textContent.length > 0")
        assert "Actual expenditure:" in page.locator("#finance-result").inner_text()
        print("browser: finance passed", flush=True)

        page.get_by_role("button", name="Document comparison").click()
        legal_exercised = False
        legal_options = page.locator("#legal-document option")
        if legal_options.count() > 1:
            legal_fixture = page.locator("#legal-document option", has_text="synthetic-service-agreement")
            if legal_fixture.count():
                page.locator("#legal-document").select_option(value=legal_fixture.get_attribute("value"))
            else:
                page.locator("#legal-document").select_option(index=1)
            page.wait_for_function("document.querySelectorAll('#legal-previous option').length >= 2")
        if legal_options.count() > 1:
            if page.locator("#legal-previous option").count() >= 2 and page.locator("#legal-current option").count() >= 3:
                page.locator("#legal-previous").select_option(index=1)
                page.locator("#legal-current").select_option(index=2)
                page.get_by_role("button", name="Compare versions").click()
                page.wait_for_function("document.querySelector('#legal-result').textContent.length > 0")
                legal_exercised = True
        else:
            assert "agreement" in page.locator("#legal").inner_text().lower()
        print(f"browser: legal passed={legal_exercised}", flush=True)

        page.get_by_role("button", name="Settings", exact=True).click()
        page.get_by_role("button", name="Advanced diagnostics").click()
        page.get_by_role("button", name="Load artifacts").click()
        page.wait_for_function("document.querySelector('#benchmark-result').textContent.length > 0")
        benchmark_text = page.locator("#benchmark-result").inner_text()
        assert any(marker in benchmark_text.lower() for marker in ("historical artifacts", "persisted benchmark", "completed", "recall", "mrr")), benchmark_text
        print("browser: benchmark passed", flush=True)

        page.get_by_role("button", name="Settings", exact=True).click()
        assert page.locator("#quick-search").count() == 0
        assert page.locator("#appearance-mode").count() == 1
        assert page.locator("[data-preview-theme]").count() == 6
        page.get_by_role("button", name="Documents", exact=True).click()
        workbench_boxes = [page.locator(f"#library.active .workbench-subnav .secondary-button:nth-child({index})").bounding_box() for index in range(1, 5)]
        assert all(workbench_boxes), workbench_boxes
        widths = [round(box["width"], 2) for box in workbench_boxes if box]
        heights = [round(box["height"], 2) for box in workbench_boxes if box]
        assert max(widths) - min(widths) <= 1, widths
        assert max(heights) - min(heights) <= 1, heights
        source_name = page.locator("#documents tr").first.locator("td").first.inner_text()
        assert source_name and "No sources match" not in source_name
        page.locator("#doc-filter").fill(source_name[: max(1, min(len(source_name), 12))])
        assert page.locator("#documents tr").count() == 1
        assert "1 of" in page.locator("#library-count").inner_text()
        page.locator("#doc-filter").fill("does-not-exist")
        assert "0 of" in page.locator("#library-count").inner_text()
        page.locator("#doc-filter").fill("")
        page.get_by_role("button", name="Project", exact=True).click()
        assert page.locator("#project-menu-popover[hidden]").count() == 0
        page.keyboard.press("Escape")
        assert page.locator("#project-menu-popover:not([hidden])").count() == 0
        page.get_by_role("button", name="Project", exact=True).click()
        page.get_by_role("button", name="Overview", exact=True).click()
        assert page.locator("#project-menu-popover:not([hidden])").count() == 0
        page.get_by_role("button", name="Settings", exact=True).click()
        assert page.locator("#system-result").inner_text()
        assert page.locator(".workspace-management").count() == 0
        assert page.locator("#workspace-select").count() == 0
        assert page.locator("#workspace-settings-card").count() == 1

        page.get_by_role("button", name="Help & About", exact=True).click()
        roll = page.locator(".credits-roll")
        before = roll.bounding_box()["y"]
        page.wait_for_timeout(500)
        after = roll.bounding_box()["y"]
        assert after < before, (before, after)
        page.get_by_role("button", name="Pause credits").click()
        paused = roll.bounding_box()["y"]
        page.wait_for_timeout(500)
        assert abs(roll.bounding_box()["y"] - paused) < 2
        page.get_by_role("button", name="Resume credits").click()
        page.wait_for_timeout(500)
        assert roll.bounding_box()["y"] < paused
        page.get_by_role("button", name="Replay credits").click()
        page.wait_for_timeout(100)
        assert roll.bounding_box()["y"] > paused
        page.screenshot(path=str(output / "about-credits-desktop.png"), full_page=True)
        print("browser: about passed", flush=True)

        reduced = browser.new_page(viewport={"width": 1440, "height": 1000})
        reduced.emulate_media(reduced_motion="reduce")
        reduced.goto(f"{base_url}/ui#about", wait_until="domcontentloaded")
        reduced.wait_for_selector("#onboarding-tour:not([hidden])", timeout=15000)
        reduced.get_by_role("button", name="Skip").click()
        reduced.get_by_role("button", name="Help & About").click()
        reduced.wait_for_selector("#about.active", timeout=15000)
        assert reduced.locator(".credits-roll").evaluate("element => getComputedStyle(element).animationName") == "none"
        reduced.close()

        page.get_by_role("button", name="Choose workspace").click()
        page.screenshot(path=str(output / "workspace-selector-desktop.png"), full_page=True)
        page.locator(".workspace-menu-actions .text-button", has_text="Rename").first.click()
        assert page.locator(".workspace-menu-toggle").count() == 0
        page.locator(".app-dialog input[name='value']").fill("Browser acceptance renamed")
        page.locator(".app-dialog button[value='confirm']").click()
        page.wait_for_function("document.querySelector('#workspace-popover-status').textContent.includes('preserved')")
        page.get_by_role("button", name="Workspace settings").first.click()
        assert page.locator("#workspace-settings-card").is_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(output / "overview-mobile.png"), full_page=True)
        print("browser: workspace passed", flush=True)

        page.set_viewport_size({"width": 1440, "height": 1000})
        page.get_by_role("button", name="Settings", exact=True).click()
        page.locator("#replay-onboarding").click()
        for index in range(9):
            page.wait_for_function(
                "step => document.querySelector('#onboarding-progress').textContent.includes(`Step ${step}`)",
                arg=index + 1,
            )
            page.screenshot(path=str(output / f"onboarding-step-{index + 1}.png"), full_page=True)
            target_count = page.locator(".tour-target").count()
            assert target_count == (0 if index == 0 else 1), (index, target_count)
            if index < 8:
                page.get_by_role("button", name="Next").click()
            else:
                page.get_by_role("button", name="Finish").click()
        assert page.locator("#onboarding-tour:not([hidden])").count() == 0

        page.get_by_role("button", name="Settings", exact=True).click()
        page.locator("#replay-onboarding").click()
        page.get_by_role("button", name="Next").click()
        page.get_by_role("button", name="Next").click()
        page.get_by_role("button", name="Back").click()
        page.wait_for_function("document.querySelector('#onboarding-progress').textContent.includes('Step 2')")
        page.get_by_role("button", name="Skip").click()
        browser.close()
        if errors:
            raise AssertionError(f"browser console errors: {errors}")
    print(f"browser acceptance passed: contextual-tour, desktop, mobile, import, retrieval, finance, legal_exercised={legal_exercised}, about-motion")


if __name__ == "__main__":
    main()
