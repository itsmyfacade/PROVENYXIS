# PyInstaller spec for the shared native shell.
import json
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

project = Path(SPECPATH).parent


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
build_commit = os.environ.get("RENDER_GIT_COMMIT") or os.environ.get("PROVENYXIS_COMMIT") or identity.get("commit", "unknown")
build_id = os.environ.get("PROVENYXIS_BUILD_ID") or identity.get("build_id", "local")
build_timestamp = os.environ.get("PROVENYXIS_BUILD_TIMESTAMP") or identity.get("build_timestamp", "unknown")

build_root = Path(os.environ.get("PROVENYXIS_BUILD_ROOT", str(project / "build"))).expanduser().resolve()
generated_build_info = build_root / "build-info.json"
generated_build_info.parent.mkdir(parents=True, exist_ok=True)
generated_build_info.write_text(
    json.dumps(
        {
            "product": "PROVENYXIS",
            "version": release_version,
            "commit": build_commit,
            "build_id": build_id,
            "build_timestamp": build_timestamp,
        },
        indent=2,
    ),
    encoding="utf-8",
)
frontend_root = project / "frontend"
datas = [
    (str(path), str(Path("frontend") / path.relative_to(frontend_root).parent))
    for path in frontend_root.rglob("*")
    if path.is_file() and path.name != "build-info.json"
]
datas.append((str(generated_build_info), "frontend"))
datas += collect_data_files("webview")
datas += collect_data_files("kernels")
preview_number = release_version.rsplit(".", 1)[-1] if "-preview." in release_version else "0"
bundle_short_version = release_version.split("-", 1)[0]
bundle_version = f"{bundle_short_version}.{preview_number}"
mac_icon = project / "frontend" / "provenyxis.icns"


def _windows_version_file() -> Path:
    """Create ignored PyInstaller metadata for a named Windows executable."""
    parts = tuple(int(part) if part.isdigit() else 0 for part in bundle_short_version.split("."))
    file_version = (parts + (0, 0, 0, 0))[:4]
    path = build_root / "provenyxis-version-info.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "VSVersionInfo(\n"
        f"  ffi=FixedFileInfo(filevers={file_version}, prodvers={file_version}, "
        "mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),\n"
        "  kids=[\n"
        "    StringFileInfo([StringTable('040904B0',[\n"
        "      StringStruct('CompanyName', 'PROVENYXIS'),\n"
        "      StringStruct('FileDescription', 'PROVENYXIS Evidence Retrieval'),\n"
        "      StringStruct('FileVersion', '" + release_version + "'),\n"
        "      StringStruct('InternalName', 'PROVENYXIS.exe'),\n"
        "      StringStruct('OriginalFilename', 'PROVENYXIS.exe'),\n"
        "      StringStruct('ProductName', 'PROVENYXIS'),\n"
        "      StringStruct('ProductVersion', '" + release_version + "'),\n"
        "      StringStruct('LegalCopyright', 'Copyright © 2026 Oneidy Constanza-Garcia'),\n"
        "    ])]),\n"
        "    VarFileInfo([VarStruct('Translation', [1033, 1200])])\n"
        "  ]\n"
        ")\n",
        encoding="utf-8",
    )
    return path

a = Analysis(
    [str(project / "desktop" / "launcher.py")],
    pathex=[str(project / "src")],
    datas=datas,
    hiddenimports=["provenyxis.api", "provenyxis.ingest", "provenyxis.store", "kernels"],
    noarchive=False,
)
pyz = PYZ(a.pure)
if sys.platform == "darwin":
    # A macOS .app is an onedir bundle. Keeping binaries and resources in the
    # COLLECT tree avoids PyInstaller's unsupported onefile-in-BUNDLE mode.
    exe = EXE(
        pyz,
        a.scripts,
        name="PROVENYXIS",
        exclude_binaries=True,
        icon=str(mac_icon) if mac_icon.exists() else None,
        debug=False,
        strip=False,
        upx=False,
        console=False,
    )
    collected = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        name="PROVENYXIS",
    )
    app = BUNDLE(
        collected,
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
else:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        name="PROVENYXIS",
        icon=str(project / "frontend" / "provenyxis.ico"),
        version=str(_windows_version_file()) if sys.platform == "win32" else None,
        debug=False,
        strip=False,
        upx=False,
        console=False,
    )
