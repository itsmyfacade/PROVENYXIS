from pathlib import Path


def test_nsis_installer_is_per_user_and_preserves_workspace():
    script = Path(__file__).parents[1] / "desktop" / "PROVENYXIS.nsi"
    text = script.read_text(encoding="utf-8")
    assert "RequestExecutionLevel user" in text
    assert "$LOCALAPPDATA\\Programs\\PROVENYXIS" in text
    assert "DeleteRegKey HKCU" in text
    assert "USERPROFILE" not in text
    assert "RMDir \"$INSTDIR\"" in text
