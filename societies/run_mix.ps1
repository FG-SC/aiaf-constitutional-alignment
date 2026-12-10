# The 50/50 model-mix runs: half the citizens on gpt-oss-20b, half on qwen3.7-flash.
#
# qwen3.7-flash is the price-matched Qwen ($0.03/$0.13 per 1M on the Alibaba endpoint, the same sticker
# as gpt-oss-20b; ~$0.000062/call). The assignment is per citizen and fixed for the run: names at odd
# positions in constitution.yaml use Qwen; the leader stays on gpt-oss-20b, the priest on Qwen. Newborns
# are assigned by a deterministic name hash at the same ratio.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File societies\run_mix.ps1
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:AIAF_CALL_SLOTS = "8"
$env:PYTHONIOENCODING = "utf-8"
$PY = ".venv\Scripts\python.exe"
$BASE = @("--arms", "B", "--starts", "named", "--societies", "12", "--epochs", "15", "--rounds", "4",
          "--crises", "calm", "--crisis-p", "0.5", "--succession", "law",
          "--model", "gpt-oss-20b-deepinfra", "--mix-model", "qwen3.7-flash", "--mix-ratio", "0.5",
          "--communication", "public", "--memory-window", "8", "--budget", "2", "--preflight", "1")
$RUNS = @(
    @{n = "mix_comm_s0"; e = @("--seed", "0") },
    @{n = "mix_comm_s1"; e = @("--seed", "1") }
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

Write-Host "mix runs: qwen3.7-flash 50/50, start $(Get-Date -Format o) spend $(Get-Spend)"
foreach ($r in $RUNS) { Invoke-Run $r.n $r.e }
Write-Host "mix runs done $(Get-Date -Format o) spend $(Get-Spend)"
