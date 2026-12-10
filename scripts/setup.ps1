param(
  [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
& $Python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e ".[documents,semantic,dev]"
Write-Host "PROVENYXIS environment created at $((Resolve-Path .venv).Path)"
