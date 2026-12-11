from pathlib import Path


def test_nsis_installer_is_per_user_and_preserves_workspace():
    script = Path(__file__).parents[1] / "desktop" / "PROVENYXIS.nsi"
    text = script.read_text(encoding="utf-8")
    assert "RequestExecutionLevel user" in text
    assert "$LOCALAPPDATA\\Programs\\PROVENYXIS" in text
    assert "DeleteRegKey HKCU" in text
    assert "USERPROFILE" not in text
    assert "RMDir \"$INSTDIR\"" in text


def test_windows_workflow_uses_nsis_install_and_uninstall_contract():
    workflow = (Path(__file__).parents[1] / ".github" / "workflows" / "desktop-release.yml").read_text(encoding="utf-8")
    assert "ArgumentList @('/S', \"/D=$installRoot\")" in workflow
    assert "Join-Path $installRoot \"Uninstall PROVENYXIS.exe\"" in workflow
    assert "ArgumentList @('/S')" in workflow
    for obsolete in ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/DIR=", "unins000.exe", "/CLOSEAPPLICATIONS"):
        assert obsolete not in workflow
