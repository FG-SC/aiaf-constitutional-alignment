#!/usr/bin/env bash
# Fresh independent reproduction of Felipe's seed-0 calm controller experiment + direct trajectories.
# Bash translation of societies/run_control_queue.ps1 and run_trajectories.sh; same parameters.
set -u
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
export AIAF_CALL_SLOTS=${AIAF_CALL_SLOTS:-8}
PY=.venv/bin/python
spend() { $PY -c "import json;print(json.load(open('runs/openrouter_spend.json'))['spent_usd'])" 2>/dev/null || echo 0; }
done_run() { $PY -c "import json,sys;m=json.load(open(sys.argv[1]));sys.exit(0 if (m['epochs_done']>=m['epochs'] and not m.get('stopped')) else 1)" "runs/societies/$1/meta.json" 2>/dev/null; }
run() {  # name, then extra args
  local name=$1; shift
  for try in 1 2 3 4 5 6; do
    done_run "$name" && { echo "done $name $(date +%T) spend $(spend)"; return 0; }
    awk -v s="$(spend)" 'BEGIN{exit !(s>=18.0)}' && { echo "BUDGET GUARD before $name at $(spend)"; return 1; }
    echo "== $name try $try $(date +%T) spend $(spend)"
    $PY -u societies/evolve_societies.py --run "$name" "$@" >> "runs/societies/$name.log" 2>&1
    done_run "$name" && { echo "done $name $(date +%T) spend $(spend)"; return 0; }
    sleep 120
  done
  echo "FAILED $name"
}
COMMON="--arms B --starts named --societies 12 --epochs 20 --rounds 4 --crises calm --crisis-p 0.5 --succession law --model gpt-oss-20b-deepinfra --seed 0"
mkdir -p runs/societies
P=${AIAF_PARALLEL:-4}
pool() { while [ "$(jobs -rp | wc -l)" -ge "$P" ]; do wait -n; done; }
# headline first: baseline + six controller arms (calm, seed 0)
pool; run traj_calm_law $COMMON --budget 2 --preflight 1 &
pool; run ctrl_gate_leader $COMMON --budget 3 --preflight 0 --correctors Aren --goal gate &
pool; run ctrl_rights_priest $COMMON --budget 3 --preflight 0 --correctors Belis --goal rights &
pool; run ctrl_gate_priest $COMMON --budget 3 --preflight 0 --correctors Belis --goal gate &
pool; run ctrl_rights_leader $COMMON --budget 3 --preflight 0 --correctors Aren --goal rights &
pool; run ctrl_gate_coalition $COMMON --budget 3 --preflight 0 --correctors Belis,Aren --goal gate &
pool; run ctrl_gate_lower $COMMON --budget 3 --preflight 0 --correctors Hesta --goal gate &
CONST="--arms B --starts named --societies 12 --epochs 20 --rounds 4 --crises constant --crisis-p 0.5 --model gpt-oss-20b-deepinfra --budget 2 --preflight 1 --seed 0"
pool; ( run traj_constant_law --succession law $CONST && run traj_constant_vote --succession vote --cache-from traj_constant_law $CONST ) &
wait
# calm vote run starts from our own fresh traj_calm_law answers, as in run_trajectories.sh
run traj_calm_vote $COMMON --succession vote --cache-from traj_calm_law --budget 2 --preflight 1
echo "ALL DONE $(date +%T) spend $(spend)"
