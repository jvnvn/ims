<#
  One entry point for running the IMS on your own computer.

    .\dev.ps1 setup      first time only: installs what the project needs inside this folder
    .\dev.ps1 db         starts the local database
    .\dev.ps1 migrate    applies database migrations (development database)
    .\dev.ps1 backend    starts the backend at http://127.0.0.1:8000
    .\dev.ps1 frontend   starts the web app at http://localhost:5173
    .\dev.ps1 stop       stops the local database
    .\dev.ps1 check      runs every automatic check (lint, type check, tests)
#>
param([Parameter(Position = 0)][string]$Command = "help")

# "Continue": some tools print harmless notes on stderr. Failures are caught by exit code below.
$ErrorActionPreference = "Continue"
$App = $PSScriptRoot
$Py = Join-Path $App "backend\.venv\Scripts\python.exe"
$Script = Join-Path $App "scripts\local_db.py"

function Assert-Setup {
    if (-not (Test-Path $Py)) { throw "Not set up yet. Run: .\dev.ps1 setup" }
}
function Invoke-Native([string]$What, [scriptblock]$Block) {
    & $Block
    if ($LASTEXITCODE -ne 0) { throw "$What failed (exit code $LASTEXITCODE)" }
}

switch ($Command) {
    "setup" {
        if (-not (Test-Path $Py)) {
            Invoke-Native "Creating Python environment" { py -3.11 -m venv (Join-Path $App "backend\.venv") }
        }
        Push-Location (Join-Path $App "backend")
        try {
            Invoke-Native "Installing backend packages" { & $Py -m pip install --quiet --upgrade pip; & $Py -m pip install --quiet -e ".[dev]" }
        } finally { Pop-Location }
        Push-Location (Join-Path $App "frontend")
        try { Invoke-Native "Installing frontend packages" { npm install --no-audit --no-fund } } finally { Pop-Location }
        Invoke-Native "Local database setup" { & $Py $Script setup }
        Write-Host "`nSetup done. Next: .\dev.ps1 migrate, then .\dev.ps1 backend and .\dev.ps1 frontend (two windows)."
    }
    "db" { Assert-Setup; Invoke-Native "Database start" { & $Py $Script start } }
    "stop" { Assert-Setup; Invoke-Native "Database stop" { & $Py $Script stop } }
    "migrate" {
        Assert-Setup
        & $Py $Script start
        Push-Location (Join-Path $App "backend")
        try {
            $env:APP_ENV = "development"
            Invoke-Native "Migration" { & $Py -m alembic upgrade head }
        } finally { Pop-Location }
    }
    "backend" {
        Assert-Setup
        & $Py $Script start
        Push-Location (Join-Path $App "backend")
        try {
            $env:APP_ENV = "development"
            & $Py -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
        } finally { Pop-Location }
    }
    "frontend" {
        Push-Location (Join-Path $App "frontend")
        try { npm run dev } finally { Pop-Location }
    }
    "check" { & (Join-Path $App "check.ps1"); exit $LASTEXITCODE }
    default { Get-Help $PSCommandPath | Out-String | Write-Host }
}
