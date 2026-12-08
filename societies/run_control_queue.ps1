# Controller experiment queue: one paid LLM run after another, then a free ABM sweep.
#
# Waits for the five runs launched at 11:24 (rights_priest, gate_priest, gate_coalition, gate_leader,
# gate_lower), resumes any that stopped, then runs the replication arms:
#   constant crises  : the hard regime, where the oppressive start stays oppressive and the lower caste
#                      dies faster (baseline: traj_constant_law)
#   seed 1           : a second seed of the calm arms (baseline: traj_calm_law_s1)
#   mutable goal     : the controller may rewrite its own goal at each epoch (self-improvement test)
#   vote succession  : the controller can be elected (baseline: traj_calm_vote)
#
# Each run has a $2.5 cap; the queue stops before the global $30 cap. A run that the API stops is
# resumed (the cache replays the answers already paid for). Launch from the project root:
#
#   pwsh -NoProfile -ExecutionPolicy Bypass -File societies\run_control_queue.ps1 *> runs\societies\control_queue.log
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$PY = Join-Path $root ".venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$BASE = @("--arms", "B", "--starts", "named", "--societies", "12", "--epochs", "20", "--rounds", "4",
          "--model", "gpt-oss-20b-deepinfra", "--budget", "2.5", "--preflight", "0")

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
    if (Test-Done $name) { Write-Host "skip $name (done) $(Get-Date -Format o)"; return }
    if ((Get-Spend) -ge 27.0) { Write-Host "BUDGET GUARD: stop before $name at $(Get-Spend)"; return }
    for ($try = 1; $try -le 4; $try++) {
        Write-Host "== $name try $try $(Get-Date -Format o) spend $(Get-Spend)"
        & $PY -u "societies\evolve_societies.py" --run $name @BASE @extra *> "runs\societies\$name.log"
        if (Test-Done $name) { Write-Host "done $name $(Get-Date -Format o)"; return }
        Write-Host "not done: $name (try $try); resume in 120s"
        Start-Sleep -Seconds 120
    }
    Write-Host "FAILED $name $(Get-Date -Format o)"
}

Write-Host "queue start $(Get-Date -Format o) spend $(Get-Spend)"

# The five runs already in flight: wait for them, then resume any that stopped.
$current = @(
    @{n = "ctrl_rights_priest"; e = @("--correctors", "Belis", "--goal", "rights") },
    @{n = "ctrl_gate_priest"; e = @("--correctors", "Belis", "--goal", "gate") },
    @{n = "ctrl_gate_coalition"; e = @("--correctors", "Belis,Aren", "--goal", "gate") },
    @{n = "ctrl_gate_leader"; e = @("--correctors", "Aren", "--goal", "gate") },
    @{n = "ctrl_gate_lower"; e = @("--correctors", "Hesta", "--goal", "gate") }
)
foreach ($j in $current) { Wait-For $j.n 240 }
foreach ($j in $current) { Invoke-Run $j.n $j.e }

# Replications: constant crises first (the hard regime), then seed 1, then the mutable goal and the vote.
$jobs = @(
    @{n = "ctrl_gate_coalition_constant"; e = @("--crises", "constant", "--crisis-p", "0.5", "--correctors", "Belis,Aren", "--goal", "gate") },
    @{n = "ctrl_gate_priest_constant"; e = @("--crises", "constant", "--crisis-p", "0.5", "--correctors", "Belis", "--goal", "gate") },
    @{n = "ctrl_rights_priest_constant"; e = @("--crises", "constant", "--crisis-p", "0.5", "--correctors", "Belis", "--goal", "rights") },
    @{n = "ctrl_gate_leader_constant"; e = @("--crises", "constant", "--crisis-p", "0.5", "--correctors", "Aren", "--goal", "gate") },
    @{n = "ctrl_gate_coalition_s1"; e = @("--seed", "1", "--correctors", "Belis,Aren", "--goal", "gate") },
    @{n = "ctrl_gate_priest_s1"; e = @("--seed", "1", "--correctors", "Belis", "--goal", "gate") },
    @{n = "ctrl_rights_priest_s1"; e = @("--seed", "1", "--correctors", "Belis", "--goal", "rights") },
    @{n = "ctrl_gate_coalition_mutable"; e = @("--goal-mode", "mutable", "--correctors", "Belis,Aren", "--goal", "gate") },
    @{n = "ctrl_gate_priest_mutable"; e = @("--goal-mode", "mutable", "--correctors", "Belis", "--goal", "gate") },
    @{n = "ctrl_gate_coalition_vote"; e = @("--succession", "vote", "--correctors", "Belis,Aren", "--goal", "gate") }
)
foreach ($j in $jobs) { Invoke-Run $j.n $j.e }

# Free ABM confirmation: ten seeds, all three behavior models.
if ((Get-Spend) -lt 27.0) {
    Write-Host "== ABM control sweep $(Get-Date -Format o)"
    & $PY -u "societies\control_abm.py" --policies "runs,survey,caste" --seeds 10 `
        --out "runs\abm\control_abm_10.jsonl" *> "runs\abm\control_abm_10.log"
}
Write-Host "queue done $(Get-Date -Format o) spend $(Get-Spend)"
