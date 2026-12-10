# Build the reproducibility database.
param([switch]$Full)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$cli = @("societies\build_db.py", "--out", "data\aiaf.sqlite")
if ($Full) {
    $cli += "--full"
} else {
    $cli += "--full-detail"
}
& ".venv\Scripts\python.exe" @cli
if ($LASTEXITCODE -ne 0) { throw "build_db.py failed" }
Write-Host "database built"
