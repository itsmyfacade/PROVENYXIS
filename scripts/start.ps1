param([int]$Port = 8100)
$ErrorActionPreference = "Stop"
$env:HF_HOME = Join-Path $PSScriptRoot "..\.model-cache"
& .\.venv\Scripts\python.exe -m uvicorn src.provenyxis.api:app --host 127.0.0.1 --port $Port
