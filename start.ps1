# CineTwin Local Launcher (Windows PowerShell)
# Builds the frontend if needed and serves the complete full-stack app at http://127.0.0.1:5000

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Test-Path "$Root\frontend\dist\index.html")) {
    Write-Host "Building React frontend..." -ForegroundColor Cyan
    Push-Location "$Root\frontend"
    npm run build
    Pop-Location
}

Write-Host "Starting CineTwin full-stack server on http://127.0.0.1:5000 ..." -ForegroundColor Green
Push-Location "$Root\backend"
python app.py
Pop-Location
