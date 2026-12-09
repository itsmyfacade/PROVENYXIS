param(
  [int]$Port = 8100,
  [string]$Question = "Why would a partner receive HTTP 403 after deployment?",
  [string]$ScenarioId = "SCN-001"
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $root ".venv\Scripts\python.exe"
if (!(Test-Path $python)) { throw "ATLAS virtual environment not found: $python" }

$env:ATLAS_ACCEPTANCE_PORT = [string]$Port
$env:ATLAS_ACCEPTANCE_QUESTION = $Question
$env:ATLAS_ACCEPTANCE_SCENARIO = $ScenarioId
& $python (Join-Path $root "scripts\host_acceptance.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
