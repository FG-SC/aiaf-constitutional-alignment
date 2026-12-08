#!/usr/bin/env bash
# The rest of the night of Dec 7-8, trimmed to end by about 09:00. The steer sweep started by run_night.sh (00:05)
# runs at about 10 trajectories a second, 4.2 h, so long/lhs/rules at their first sizes would have ended near 11:00.
# run_night.sh was stopped (its script only; its steer sweep runs on) and this takes over after the steer sweep:
#   long   2 seeds (was 3)     lhs   300 parameter sets (was 500)     rules   3 seeds (was 5)
# Waits until the steer sweep has written its meta file, or its process is gone (a crash: go on anyway).
#
#   bash societies/run_night_rest.sh
set -u
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
PY=.venv/Scripts/python.exe
W=8
steer_alive() {
  powershell -NoProfile -Command "@(Get-CimInstance Win32_Process | Where-Object { \$_.Name -like 'python*' -and \$_.CommandLine -like '*abm.py --sweep steer*' }).Count" | tr -d '\r'
}
until [ -f runs/abm/night_steer.meta.json ] || [ "$(steer_alive)" = "0" ]; do sleep 60; done
if [ -f runs/abm/night_steer.meta.json ]; then echo "== steer: done (seen $(date +%H:%M))"; else echo "== steer: FAILED (process gone, $(date +%H:%M))"; fi
run() {  # $1 = sweep name, then its options
  local name=$1
  shift
  echo "== $name: start $(date +%H:%M)"
  $PY -u societies/abm.py --sweep "$name" --workers $W --survey survey2 --runs-fit all --out "runs/abm/night_$name.jsonl" "$@" \
    && echo "== $name: done $(date +%H:%M)" || echo "== $name: FAILED $(date +%H:%M)"
}
run long --policies random,caste,runs --seeds 2 --epochs 200
run lhs --policies runs --points 300
run rules --policies caste,runs --seeds 3
echo "== night: all done $(date +%H:%M)"
