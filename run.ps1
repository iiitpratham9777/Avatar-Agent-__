$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    python -m venv (Join-Path $PSScriptRoot ".venv")
}
$dependenciesReady = & $python -c "import fastapi, uvicorn, pydantic_settings" 2>$null
if ($LASTEXITCODE -ne 0) {
    & $python -m pip install -r (Join-Path $PSScriptRoot "requirements.txt")
}
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
