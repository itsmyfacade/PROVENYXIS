# PyInstaller spec for the shared native shell.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

project = Path(SPECPATH).parent
datas = [(str(project / "frontend"), "frontend")]
datas += collect_data_files("webview")

a = Analysis(
    [str(project / "desktop" / "launcher.py")],
    pathex=[str(project / "src")],
    datas=datas,
    hiddenimports=["atlas.api", "atlas.ingest", "atlas.store"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="PROVENYXIS",
    icon=str(project / "frontend" / "provenyxis.ico"),
    debug=False,
    strip=False,
    upx=False,
    console=False,
)
