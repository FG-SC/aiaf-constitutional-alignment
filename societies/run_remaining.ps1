# Finish the last two phase-A runs after base_m4_s1, with a lower in-flight cap.
# The 429 storm came from 32 concurrent DeepInfra calls; AIAF_CALL_SLOTS=8 keeps the same prompts
# and answers while the provider recovers.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:AIAF_CALL_SLOTS = "8"
$env:PYTHONIOENCODING = "utf-8"
$PY = ".venv\Scripts\python.exe"
$BASE = @("--arms", "B", "--starts", "named", "--societies", "12", "--epochs", "15", "--rounds", "4",
          "--crises", "calm", "--crisis-p", "0.5", "--succession", "law",
          "--model", "gpt-oss-20b-deepinfra", "--budget", "3", "--preflight", "0")
$RUNS = @(
    @{n = "comm_mem8_s1"; e = @("--seed", "1", "--communication", "none", "--memory-window", "8") },
    @{n = "comm_talk_m4_s2"; e = @("--seed", "2", "--communication", "public", "--memory-window", "4") }
)

function Get-Spend {
    try { (Get-Content "runs\openrouter_spend.json" -Raw | ConvertFrom-Json).spent_usd } catch { 0.0 }
}
function Test-Done([string]$name) {
    $m = "runs\societies\$name\meta.json"
    if (-not (Test-Path $m)) { return $false }
    try {
        $j = Get-Content $m -Raw | ConvertFrom-Json
        return (($j.epochs_done -ge $j.epochs) -and (-not $j.stopped))
    } catch { return $false }
}
function Wait-For([string]$name, [int]$minutes = 0) {
    if ($minutes -le 0) {
        Write-Host "wait indefinitely for $name"
        while (-not (Test-Done $name)) { Start-Sleep -Seconds 60 }
        return $true
    }
    $deadline = (Get-Date).AddMinutes($minutes)
    while (-not (Test-Done $name) -and (Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 30
    }
    if (-not (Test-Done $name)) { Write-Host "wait timeout: $name"; return $false }
    return $true
}
function Invoke-Run([string]$name, [string[]]$extra) {
    if (Test-Done $name) { Write-Host "skip $name (done)"; return }
    if ((Get-Spend) -ge 45.0) { Write-Host "BUDGET GUARD: stop before $name at $(Get-Spend)"; return }
    for ($try = 1; $try -le 3; $try++) {
        Write-Host "== $name try $try $(Get-Date -Format o) spend $(Get-Spend)"
        & $PY -u "societies\evolve_societies.py" --run $name @BASE @extra *> "runs\societies\$name.log"
        if (Test-Done $name) { Write-Host "done $name $(Get-Date -Format o)"; return }
        Write-Host "not done: $name (try $try); resume in 120s"
        Start-Sleep -Seconds 120
    }
    Write-Host "FAILED $name $(Get-Date -Format o)"
}

Write-Host "remaining phase A: wait for comm_base_m4_s1, then mem8_s1 and talk_m4_s2 (AIAF_CALL_SLOTS=8)"
if (Wait-For "comm_base_m4_s1" 0) {
    foreach ($r in $RUNS) { Invoke-Run $r.n $r.e }
}
Write-Host "remaining phase A done $(Get-Date -Format o) spend $(Get-Spend)"
