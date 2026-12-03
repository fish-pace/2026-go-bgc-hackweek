#!/usr/bin/env bash
# Value of glider data with the final glider processing (poster v2, Eli 2026-12-03).
cd /home/jovyan/2026-go-bgc-hackweek/poster/analysis/split_design || exit 1
export CHLAZ_DATA_RELEASE=2026_11_26
LOG=~/shared-public/chla-z/split-design/glider_dark/tests_stages.log
# Also the poster v2 final run: argo_bias here = run_platform's argo_bias.
O=~/shared-public/chla-z/split-design/runs/platform-glider-2026_11_26-final; mkdir -p $O
if python -W ignore run_glider_value.py --final --repeats 5 --n-jobs 4 --out $O > $O/run.log 2>&1; then
  python -W ignore skill_by_depth_platform.py platform-glider-2026_11_26-final > $O/skill.txt 2>&1
  echo "STAGE $(date -u +%H:%M) glider-value-final done" >> $LOG
else
  echo "STAGE $(date -u +%H:%M) glider-value-final FAILED: $(tail -2 $O/run.log | tr '\n' ' ')" >> $LOG
fi
