<#
  The one command that runs every automatic check: .\check.ps1  (or .\dev.ps1 check)
  Runs everything even if one step fails, then prints a summary. Exit code 0 = all passed.
  Uses the `test` environment and the fake-data `ims_test` database only.
#>
$ErrorActionPreference = "Continue"
$App = $PSScriptRoot
$Py = Join-Path $App "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { Write-Host "Not set up yet. Run: .\dev.ps1 setup"; exit 2 }

$results = [ordered]@{}
function Step([string]$Name, [string]$Dir, [scriptblock]$Block) {
    Write-Host "`n=== $Name ==="
    Push-Location (Join-Path $App $Dir)
    try { & $Block; $ok = ($LASTEXITCODE -eq 0) } catch { Write-Host $_; $ok = $false } finally { Pop-Location }
    $results[$Name] = $ok
}

$env:APP_ENV = "test"
Step "Start local database"         "."        { & $Py scripts\local_db.py start }
Step "Apply migrations (test DB)"   "backend"  { & $Py -m alembic upgrade head }
Step "Backend lint (ruff)"          "backend"  { & $Py -m ruff check . ../tests ../migrations; if ($LASTEXITCODE -eq 0) { & $Py -m ruff format --check . ../tests ../migrations } }
Step "Backend type check (mypy)"    "backend"  { & $Py -m mypy }
Step "Backend tests (pytest, incl. cross-business suite)" "backend" { & $Py -m pytest -v }
Step "Frontend lint (eslint)"       "frontend" { npm run --silent lint }
Step "Frontend type check (tsc)"    "frontend" { npm run --silent typecheck }
Step "Frontend tests (vitest)"      "frontend" { npm run --silent test }

Write-Host "`n=========== SUMMARY ==========="
$failed = 0
foreach ($name in $results.Keys) {
    if ($results[$name]) { Write-Host "PASS  $name" -ForegroundColor Green }
    else { Write-Host "FAIL  $name" -ForegroundColor Red; $failed++ }
}
if ($failed -eq 0) { Write-Host "`nALL CHECKS PASSED" -ForegroundColor Green; exit 0 }
Write-Host "`n$failed CHECK(S) FAILED" -ForegroundColor Red; exit 1
