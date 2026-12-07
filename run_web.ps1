$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "Could not find .venv\Scripts\python.exe in $PSScriptRoot" -ForegroundColor Red
    Write-Host "Run this script from R:\PersonalProject\airLLm after copying these files there."
    exit 1
}
& $Python -m pip install -r (Join-Path $PSScriptRoot "requirements-ui.txt")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Start-Process "http://127.0.0.1:7860"
& $Python (Join-Path $PSScriptRoot "app.py")
