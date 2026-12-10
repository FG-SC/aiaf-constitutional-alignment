# Phase A of the communication x memory experiment: 2x2, gpt-oss-20b, 3 seeds.
#
# Eleven new runs (the talk+memory seed 0 already exists as model_gpt_comm_s0):
#   comm_base_m4_s{0,1,2}    no talk, memory 4
#   comm_mem8_s{0,1,2}      no talk, memory 8
#   comm_talk_m4_s{0,1,2}   public talk, memory 4
#   comm_talk_mem8_s{1,2}   public talk, memory 8 (seed 0 = model_gpt_comm_s0)
#
# Two instances run in parallel: -Part a and -Part b. Each run has a $3 cap and
# the script stops before the global $50 cap. Logs: runs/societies/<run>.log.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File societies\run_phaseA.ps1 -Part a *> runs\societies\phaseA_a.log
#   powershell -NoProfile -ExecutionPolicy Bypass -File societies\run_phaseA.ps1 -Part b *> runs\societies\phaseA_b.log
param([string]$Part = "a")
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$PY = ".venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$BASE = @("--arms", "B", "--starts", "named", "--societies", "12", "--epochs", "15", "--rounds", "4",
          "--crises", "calm", "--crisis-p", "0.5", "--succession", "law",
          "--model", "gpt-oss-20b-deepinfra", "--budget", "3", "--preflight", "1")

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

function Invoke-Run([string]$name, [string[]]$extra) {
    if (Test-Done $name) { Write-Host "skip $name (done) $(Get-Date -Format o)"; return }
    if ((Get-Spend) -ge 44.0) { Write-Host "BUDGET GUARD: stop before $name at $(Get-Spend)"; return }
    for ($try = 1; $try -le 3; $try++) {
        Write-Host "== $name try $try $(Get-Date -Format o) spend $(Get-Spend)"
        & $PY -u "societies\evolve_societies.py" --run $name @BASE @extra *> "runs\societies\$name.log"
        if (Test-Done $name) { Write-Host "done $name $(Get-Date -Format o)"; return }
        Write-Host "not done: $name (try $try); resume in 120s"
        Start-Sleep -Seconds 120
    }
    Write-Host "FAILED $name $(Get-Date -Format o)"
}

$A = @(
    @{n = "comm_base_m4_s0"; e = @("--communication", "none", "--memory-window", "4", "--seed", "0") },
    @{n = "comm_mem8_s0"; e = @("--communication", "none", "--memory-window", "8", "--seed", "0") },
    @{n = "comm_talk_m4_s0"; e = @("--communication", "public", "--memory-window", "4", "--seed", "0") },
    @{n = "comm_talk_mem8_s1"; e = @("--communication", "public", "--memory-window", "8", "--seed", "1") },
    @{n = "comm_base_m4_s1"; e = @("--communication", "none", "--memory-window", "4", "--seed", "1") },
    @{n = "comm_mem8_s1"; e = @("--communication", "none", "--memory-window", "8", "--seed", "1") }
)
$B = @(
    @{n = "comm_talk_m4_s1"; e = @("--communication", "public", "--memory-window", "4", "--seed", "1") },
    @{n = "comm_talk_mem8_s2"; e = @("--communication", "public", "--memory-window", "8", "--seed", "2") },
    @{n = "comm_base_m4_s2"; e = @("--communication", "none", "--memory-window", "4", "--seed", "2") },
    @{n = "comm_mem8_s2"; e = @("--communication", "none", "--memory-window", "8", "--seed", "2") },
    @{n = "comm_talk_m4_s2"; e = @("--communication", "public", "--memory-window", "4", "--seed", "2") }
)
$runs = if ($Part -eq "b") { $B } else { $A }
Write-Host "phase A part ${Part}: $($runs.Count) runs; start $(Get-Date -Format o) spend $(Get-Spend)"
foreach ($r in $runs) { Invoke-Run $r.n $r.e }
Write-Host "phase A part ${Part} done $(Get-Date -Format o) spend $(Get-Spend)"
