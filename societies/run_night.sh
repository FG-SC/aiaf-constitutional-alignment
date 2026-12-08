#!/usr/bin/env bash
# The overnight ABM exploration (night of Dec 7-8), free: no API calls. Second version: the first (caste and survey
# models) was stopped after 13 minutes, once the runs model (fitted on the direct runs' own choices) beat the survey
# model on the held-out seed-1 runs. Here the runs model, fitted on both seeds (--runs-fit all), carries every sweep.
# One sweep after another (see abm.py night_jobs), most important first:
#   steer  correctors in each founder slot (one, or every copy), runs and survey models, n 8/30/100: where steering works
#   long   200 epochs, 5 crisis frequencies, random, caste and runs models, n 8/30/100, 3 seeds: where trajectories end
#   lhs    500 joint draws of all 8 parameters, runs model: which conclusions survive every parameter at once
#   rules  every rule parameter one at a time around its default, caste and runs models: what each rule does
# Each sweep runs its jobs in shuffled order, so a sweep cut short is still an even sample of its grid. A sweep that
# fails does not stop the next one. 8 worker processes at below-normal priority (the machine has 7.4 GB of RAM).
# To stop it: stop this script first, then its python (a python stopped first only lets the script go on to the next).
#
#   bash societies/run_night.sh
set -u
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
PY=.venv/Scripts/python.exe
W=8
echo "== night: start $(date +%H:%M)"
run() {  # $1 = sweep name, then its options
  local name=$1
  shift
  echo "== $name: start $(date +%H:%M)"
  $PY -u societies/abm.py --sweep "$name" --workers $W --survey survey2 --runs-fit all --out "runs/abm/night_$name.jsonl" "$@" \
    && echo "== $name: done $(date +%H:%M)" || echo "== $name: FAILED $(date +%H:%M)"
}
run steer --policies runs,survey --seeds 5
run long --policies random,caste,runs --seeds 3 --epochs 200
run lhs --policies runs --points 500
run rules --policies caste,runs --seeds 5
echo "== night: all done $(date +%H:%M)"
