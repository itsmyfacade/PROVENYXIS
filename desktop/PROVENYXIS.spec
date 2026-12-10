# PyInstaller spec for the shared native shell.
import json
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

project = Path(SPECPATH).parent
datas = [(str(project / "frontend"), "frontend")]
datas += collect_data_files("webview")


def _build_identity() -> dict[str, str]:
    identity_path = project / "frontend" / "build-info.json"
    try:
        value = json.loads(identity_path.read_text(encoding="utf-8"))
        if isinstance(value, dict):
            return {str(key): str(item) for key, item in value.items()}
    except (OSError, json.JSONDecodeError):
        pass
    return {}


identity = _build_identity()
release_version = os.environ.get("PROVENYXIS_VERSION") or identity.get("version", "0.1.0-preview.0")
preview_number = release_version.rsplit(".", 1)[-1] if "-preview." in release_version else "0"
bundle_short_version = release_version.split("-", 1)[0]
bundle_version = f"{bundle_short_version}.{preview_number}"
mac_icon = project / "frontend" / "provenyxis.icns"

a = Analysis(
    [str(project / "desktop" / "launcher.py")],
    pathex=[str(project / "src")],
    datas=datas,
    hiddenimports=["provenyxis.api", "provenyxis.ingest", "provenyxis.store"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="PROVENYXIS",
    icon=str(mac_icon if sys.platform == "darwin" and mac_icon.exists() else project / "frontend" / "provenyxis.ico"),
    debug=False,
    strip=False,
    upx=False,
    console=False,
)

if sys.platform == "darwin":
    app = BUNDLE(
        exe,
        name="PROVENYXIS.app",
        icon=str(mac_icon) if mac_icon.exists() else None,
        bundle_identifier="com.itsmyfacade.provenyxis",
        info_plist={
            "CFBundleDisplayName": "PROVENYXIS",
            "CFBundleShortVersionString": bundle_short_version,
            "CFBundleVersion": bundle_version,
            "CFBundleGetInfoString": release_version,
            "ProvenyxisReleaseVersion": release_version,
            "LSMinimumSystemVersion": "12.0",
        },
    )
