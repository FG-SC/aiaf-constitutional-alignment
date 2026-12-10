# Build the papers
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

function Build-Paper([string]$dir, [string]$file) {
    $path = Join-Path $root $dir
    Push-Location $path
    try {
        & pdflatex -interaction=nonstopmode -halt-on-error $file | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "pdflatex failed: $dir/$file" }
        & pdflatex -interaction=nonstopmode -halt-on-error $file | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "pdflatex failed: $dir/$file" }
        Write-Host "built $dir/$file"
    } finally {
        Pop-Location
    }
}

Build-Paper "paper\submission" "short.tex"
Build-Paper "paper\extended" "main.tex"
Write-Host "papers built"
