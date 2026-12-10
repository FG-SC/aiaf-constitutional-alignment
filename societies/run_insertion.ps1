# Mid-run insertion runs, branched from the phase A talk+memory baselines.
#
# Part a: seed 0, baseline model_gpt_comm_s0
# Part b: seed 1, baseline comm_talk_mem8_s1 (waits for the phase A run)
#
# Arms: priest (Belis), leader (Aren), coalition (Belis+Aren) at k = 0, 5, 10; lower (Hesta) at k = 5.
# Each branch replays the baseline prefix from --cache-from; only the calls after k are paid.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File societies\run_insertion.ps1 -Part a *> runs\societies\insert_a.log
#   powershell -NoProfile -ExecutionPolicy Bypass -File societies\run_insertion.ps1 -Part b *> runs\societies\insert_b.log
param([string]$Part = "a")
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$PY = ".venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$BASE = @("--arms", "B", "--starts", "named", "--societies", "12", "--epochs", "15", "--rounds", "4",
          "--crises", "calm", "--crisis-p", "0.5", "--succession", "law",
          "--model", "gpt-oss-20b-deepinfra", "--communication", "public", "--memory-window", "8",
          "--budget", "1.5", "--preflight", "1")
$baseline = if ($Part -eq "b") { "comm_talk_mem8_s1" } else { "model_gpt_comm_s0" }
$seed = if ($Part -eq "b") { 1 } else { 0 }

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
function Wait-For([string]$name, [int]$minutes = 240) {
    $deadline = (Get-Date).AddMinutes($minutes)
    while (-not (Test-Path "runs\societies\$name\meta.json") -and (Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 60
    }
    if (-not (Test-Path "runs\societies\$name\meta.json")) { Write-Host "wait timeout: $name" }
}
function Invoke-Run([string]$name, [string[]]$extra) {
    if (Test-Done $name) { Write-Host "skip $name (done)"; return }
    if ((Get-Spend) -ge 60.0) { Write-Host "BUDGET GUARD: stop before $name at $(Get-Spend)"; return }
    for ($try = 1; $try -le 3; $try++) {
        Write-Host "== $name try $try $(Get-Date -Format o) spend $(Get-Spend)"
        & $PY -u "societies\evolve_societies.py" --run $name @BASE @extra *> "runs\societies\$name.log"
        if (Test-Done $name) { Write-Host "done $name $(Get-Date -Format o)"; return }
        Write-Host "not done: $name (try $try); resume in 120s"
        Start-Sleep -Seconds 120
    }
    Write-Host "FAILED $name $(Get-Date -Format o)"
}

Write-Host "insertion part ${Part}: seed $seed baseline $baseline; start $(Get-Date -Format o) spend $(Get-Spend)"
Wait-For $baseline 240
$runs = @()
foreach ($arm in @(@{n = "priest"; c = "Belis" }, @{n = "leader"; c = "Aren" }, @{n = "coalition"; c = "Belis,Aren" })) {
    foreach ($k in 0, 5, 10) {
        $runs += @{n = "ins_$($arm.n)_k${k}_s$seed"; e = @("--seed", "$seed", "--insert-epoch", "$k",
                                                           "--insert-correctors", $arm.c, "--insert-goal", "gate",
                                                           "--cache-from", $baseline) }
    }
}
$runs += @{n = "ins_lower_k5_s$seed"; e = @("--seed", "$seed", "--insert-epoch", "5",
                                            "--insert-correctors", "Hesta", "--insert-goal", "gate",
                                            "--cache-from", $baseline) }
foreach ($r in $runs) { Invoke-Run $r.n $r.e }
Write-Host "insertion part ${Part} done $(Get-Date -Format o) spend $(Get-Spend)"
