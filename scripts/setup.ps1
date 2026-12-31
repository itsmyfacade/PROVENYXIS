param(
  [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
& $Python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& $Python scripts/build_pillow_backport.py --install --python .\.venv\Scripts\python.exe
& .\.venv\Scripts\python.exe -m pip install -e ".[documents,semantic,dev]"
Write-Host "PROVENYXIS environment created at $((Resolve-Path .venv).Path)"
