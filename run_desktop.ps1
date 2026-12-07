$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "Could not find .venv\Scripts\python.exe in $PSScriptRoot" -ForegroundColor Red
    exit 1
}
& $Python -m pip install -r (Join-Path $PSScriptRoot "requirements-ui.txt")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python (Join-Path $PSScriptRoot "desktop.py")
