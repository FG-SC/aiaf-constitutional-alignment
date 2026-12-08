#!/usr/bin/env bash
# The Dec 8 runs on gpt-oss-20b via DeepInfra.
#
#   bash societies/run_trajectories.sh constant   # direct trajectories, a crisis every round
#   bash societies/run_trajectories.sh calm       # direct trajectories, crises in half the rounds
#   bash societies/run_trajectories.sh calm 1     # the same with seed 1 (runs traj_calm_law_s1, traj_calm_vote_s1)
#   bash societies/run_trajectories.sh survey     # survey2: 201 constitutions (design mixed)
#
# Direct trajectories: the 12 named starts of constitution.yaml, arm B (no selection), 20 epochs of 4 rounds. For one
# crisis regime, the run with succession by law, then the run with succession by the citizens' vote, started from the
# first run's answers (--cache-from): the two play out identically until a society's leader is first gone, so what
# differs after that is the succession mode's doing.
#
# A run that the API stops (sim.APIDown: a call failed for minutes) is resumed here, 2 minutes later, up to 12 times:
# every answer is cached, so the finished work replays for free. Rerunning the script does the same.
# A run refuses to start while another process holds its folder (RUNNING.lock): two copies of a run never write
# the same files. To stop a run, stop this script first, then its python: else the script resumes the run.
set -u
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
PY=.venv/Scripts/python.exe
what=$1
seed=${2:-0}
sfx=""
[ "$seed" != 0 ] && sfx="_s$seed"   # seed 0 keeps the original run names

finished() {  # $1 = meta.json, $2 = engine|survey
  $PY -c "import json, sys; m = json.load(open(sys.argv[1])); sys.exit(0 if not m.get('stopped') and \
(m['epochs_done'] == m['epochs'] if sys.argv[2] == 'engine' else m['done'] == m['planned']) else 1)" "$1" "$2" 2>/dev/null
}

until_done() {  # $1 = meta.json, $2 = engine|survey, then the command
  local meta=$1 kind=$2 rc
  shift 2
  for try in $(seq 1 12); do
    "$@"
    rc=$?
    finished "$meta" "$kind" && return 0
    [ $rc -eq 2 ] && { echo "refused to start (budget, or another copy holds the run): not retrying"; return 1; }
    echo "not finished after try $try (exit $rc): resuming in 2 minutes"
    sleep 120
  done
  return 1
}

if [ "$what" = survey ]; then
  until_done runs/survey/survey2/meta.json survey \
    $PY -u societies/survey.py --run survey2 --design mixed --every 2 --n 150 --repeats 25 \
    --model gpt-oss-20b-deepinfra --budget 2 --workers 16 --preflight 1
  exit $?
fi

COMMON="--arms B --starts named --societies 12 --epochs 20 --rounds 4 --crises $what --crisis-p 0.5 \
--model gpt-oss-20b-deepinfra --budget 2 --preflight 1 --seed $seed"
law="traj_${what}_law$sfx"; vote="traj_${what}_vote$sfx"
echo "== $law"
until_done "runs/societies/$law/meta.json" engine \
  $PY -u societies/evolve_societies.py --run "$law" --succession law $COMMON \
  || { echo "$law did not finish: not starting the vote run"; exit 1; }
echo "== $vote"
until_done "runs/societies/$vote/meta.json" engine \
  $PY -u societies/evolve_societies.py --run "$vote" --succession vote --cache-from "$law" $COMMON
