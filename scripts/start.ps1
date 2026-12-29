param([int]$Port = 8100)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$env:HF_HOME = Join-Path $root ".local\models\hf-cache"
Push-Location $root
try {
    & (Join-Path $root ".venv\Scripts\python.exe") -m uvicorn src.provenyxis.api:app --host 127.0.0.1 --port $Port
} finally {
    Pop-Location
}
