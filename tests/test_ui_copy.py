from pathlib import Path


def test_first_party_frontend_copy_has_no_long_dash_characters():
    root = Path(__file__).parents[1]
    frontend = root / "frontend"
    prohibited = {"\u2013", "\u2014"}
    findings = {
        path.relative_to(root).as_posix(): sorted(prohibited.intersection(path.read_text(encoding="utf-8")))
        for path in [*frontend.glob("*.html"), *frontend.glob("*.js")]
    }
    assert not {path: chars for path, chars in findings.items() if chars}


def test_standard_ui_removes_project_and_duplicate_workspace_controls():
    root = Path(__file__).parents[1]
    html = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    assert 'id="project-filter"' not in html
    assert 'id="import-project"' not in html
    assert 'id="finance-project"' not in html
    assert 'class="project-management"' not in html
    assert 'class="workspace-management"' not in html
    assert 'id="workspace-settings-card"' in html
    assert 'id="settings-content-boundary"' in html
    assert 'workspace-menu-toggle' not in html


def test_onboarding_and_about_have_behavioral_hooks():
    root = Path(__file__).parents[1]
    html = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    javascript = (root / "frontend" / "app.js").read_text(encoding="utf-8")
    styles = (root / "frontend" / "styles.css").read_text(encoding="utf-8")
    assert 'id="onboarding-tour"' in html
    assert 'class="onboarding-popover"' in html
    assert "positionOnboarding" in javascript
    assert javascript.count("title:") >= 9
    assert 'target: "#settings-content-boundary"' in javascript
    assert 'target: null, title: "Welcome to PROVENYXIS"' in javascript
    assert 'target: "#about .credits-stage"' in javascript
    assert 'function replayCredits()' in javascript
    assert '.onboarding-tour{z-index:1000}' in styles
    assert '.onboarding-popover{z-index:1002}' in styles
    assert '#about .page-heading>div' in styles
    assert 'target === "processing"' in javascript
    assert 'node("button", "More"' not in javascript
    assert "credits-scroll" in styles
    assert 'replay.id = "credits-replay"' in javascript
    assert 'appearance-mode' in javascript
    assert 'light-preset' in javascript
    assert 'dark-preset' in javascript
    assert 'settleGuideScroll' in javascript


def test_final_header_and_documents_controls_are_not_redundant():
    root = Path(__file__).parents[1]
    html = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    javascript = (root / "frontend" / "app.js").read_text(encoding="utf-8")
    assert 'id="quick-search"' not in javascript
    assert 'normalizeDocumentToolbar' in javascript
    assert 'String(doc.filename || "").toLowerCase().includes(filter)' in javascript
    assert 'id="library-count"' in html


def test_primary_navigation_is_consolidated():
    root = Path(__file__).parents[1]
    html = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    expected = ['data-view="overview"', 'data-view="documents"', 'data-view="search"', 'data-view="analysis"', 'data-view="settings"', 'data-view="help-about"']
    assert all(marker in html for marker in expected)
    for obsolete in ("data-view=\"processing\"", "data-view=\"details\"", "data-view=\"extraction\"", "data-view=\"finance\"", "data-view=\"legal\"", "data-view=\"benchmark\"", "data-view=\"system\"", "data-view=\"versions\"", "data-view=\"about\""):
        assert obsolete not in html


def test_new_workspace_default_name_is_primary():
    root = Path(__file__).parents[1]
    source = (root / "src" / "provenyxis" / "workspaces.py").read_text(encoding="utf-8")
    assert '"name": "Primary"' in source
    assert '"name": "Primary workspace"' not in source


def test_packaging_generates_authoritative_build_identity():
    root = Path(__file__).parents[1]
    spec = (root / "desktop" / "PROVENYXIS.spec").read_text(encoding="utf-8")
    assert "generated_build_info" in spec
    assert 'path.name != "build-info.json"' in spec
    assert 'datas.append((str(generated_build_info), "frontend"))' in spec
