#!/usr/bin/env bash
# Glider correction tests 1, 2, 4, 3 (#27), Eli 2026-12-03. Sequential, detached
# (setsid nohup) so it survives the agent session. Base for every test:
# argo_7d dark + DL "half", 2 repeats, same folds/seeds as the dl runs.
cd /home/jovyan/2026-go-bgc-hackweek/poster/analysis/split_design || exit 1
export CHLAZ_DATA_RELEASE=2026_11_26
R=~/shared-public/chla-z/split-design/runs
LOG=~/shared-public/chla-z/split-design/glider_dark/tests_stages.log
say() { echo "STAGE $(date -u +%H:%M) $*" >> "$LOG"; }
BASE="--platforms argo ooi glider --glider-dark --glider-below-dl half --skip-no-type --repeats 2 --n-jobs 4"
say "chain start"

fit() {  # name, extra flags...
  local name=$1; shift
  local O=$R/$name; mkdir -p "$O"
  if python -W ignore run_platform.py $BASE "$@" --out "$O" > "$O/run.log" 2>&1; then
    python -W ignore skill_by_depth_platform.py "$name" > "$O/skill.txt" 2>&1
    say "$name done"
  else
    say "$name FAILED: $(tail -2 "$O/run.log" | tr '\n' ' ')"
  fi
}

fit glider-test-spray-split --spray-split
fit glider-test-argo-calib --glider-dark-table ~/shared-public/chla-z/split-design/glider_dark/glider_calib_argo_model.parquet
fit glider-test-night --night-gliders
fit glider-test-deploy-offset --deploy-offset

python -W ignore compare_glider_tests.py > ~/shared-public/chla-z/split-design/glider_dark/glider_tests_summary.txt 2>&1 \
  && say "compare done" || say "compare FAILED"
say "ALL DONE"
