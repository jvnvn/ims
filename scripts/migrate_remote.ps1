<#
  Runs the database migrations (`alembic upgrade head`) against a database in the cloud
  (for example the free Neon TEST database), from your own computer.

    .\scripts\migrate_remote.ps1                (asks for host, database, user, password)
    .\scripts\migrate_remote.ps1 -Verify        (also checks the server's certificate: verify-full)

  Safety rules built in:
    * You type the connection details yourself, here, in this window. Nothing is saved to a file,
      to git, or to your command history. The password is hidden while you type.
    * Only the TEST environment is used: the database name must end with _test.
    * It never reads env\*.env, so local development passwords are never mixed in.
    * It uses the migration login (ims_migrator), never the app login.
    * Local computers are refused: this is for the cloud only (use .\dev.ps1 migrate locally).
#>
param(
    [string]$DbHost,
    [string]$Database = "ims_test",
    [string]$User = "ims_migrator",
    [int]$Port = 5432,
    [switch]$Verify
)

$ErrorActionPreference = "Stop"
$App = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $App "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { throw "Not set up yet. Run: .\dev.ps1 setup" }

if (-not $DbHost) { $DbHost = Read-Host "Database host (for example ep-xxxx.ap-southeast-1.aws.neon.tech)" }
$DbHost = $DbHost.Trim()
if (-not $DbHost) { throw "No host given." }
if ($DbHost -match '^(localhost|127\.|::1|\[::1\])' -or $DbHost.StartsWith("/")) {
    throw "That is a local computer. This helper is for the cloud only. Use .\dev.ps1 migrate for your own computer."
}
if ($DbHost -match '[\s/@:?#]') { throw "The host must be a plain address only (no https://, no user name, no port)." }
if (-not $Database.EndsWith("_test")) { throw "The database name must end with _test (this helper is for the TEST database only)." }
if ($User -ne "ims_migrator") { throw "Use the migration login ims_migrator, not the app login." }

Write-Host ""
Write-Host "About to run migrations on:"
Write-Host "  host      $DbHost"
Write-Host "  database  $Database"
Write-Host "  login     $User"
Write-Host "  encryption $(if ($Verify) { 'verify-full (checks the certificate)' } else { 'require (encrypted)' })"
$answer = Read-Host "Type YES to continue"
if ($answer -ne "YES") { Write-Host "Cancelled. Nothing was changed."; exit 1 }

$secure = Read-Host "Password for $User (typing is hidden)" -AsSecureString
$plain = [System.Net.NetworkCredential]::new("", $secure).Password
if (-not $plain) { throw "No password given." }

$names = "APP_ENV", "IMS_IGNORE_ENV_FILE", "DB_HOST", "DB_PORT", "DB_NAME", "DB_SSLMODE",
         "DB_SSLROOTCERT", "DB_MIGRATOR_USER", "DB_MIGRATOR_PASSWORD"
try {
    $env:APP_ENV = "test"
    $env:IMS_IGNORE_ENV_FILE = "1"
    $env:DB_HOST = $DbHost
    $env:DB_PORT = "$Port"
    $env:DB_NAME = $Database
    $env:DB_SSLMODE = if ($Verify) { "verify-full" } else { "require" }
    $env:DB_SSLROOTCERT = if ($Verify) { "system" } else { "" }
    $env:DB_MIGRATOR_USER = $User
    $env:DB_MIGRATOR_PASSWORD = $plain
    Push-Location (Join-Path $App "backend")
    try {
        & $Py -m alembic upgrade head
        if ($LASTEXITCODE -ne 0) { throw "Migration failed (exit code $LASTEXITCODE)." }
    } finally { Pop-Location }
    Write-Host "Migrations are up to date on $Database." -ForegroundColor Green
} finally {
    foreach ($n in $names) { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
    $plain = $null; $secure = $null
}
