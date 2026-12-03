#!/usr/bin/env bash
cd /home/jovyan/2026-go-bgc-hackweek/poster/analysis/split_design || exit 1
export CHLAZ_DATA_RELEASE=2026_11_26
R=~/shared-public/chla-z/split-design/runs; LOG=~/shared-public/chla-z/split-design/glider_dark/tests_stages.log
O=$R/glider-test-spray-noratio; mkdir -p $O
if python -W ignore run_platform.py --platforms argo ooi glider --glider-dark --glider-below-dl half --skip-no-type --repeats 2 --n-jobs 4 \
   --glider-dark-table ~/shared-public/chla-z/split-design/glider_dark/glider_dark_spray_noratio.parquet --out $O > $O/run.log 2>&1; then
  python -W ignore skill_by_depth_platform.py glider-test-spray-noratio > $O/skill.txt 2>&1
  echo "STAGE $(date -u +%H:%M) glider-test-spray-noratio done" >> $LOG
else
  echo "STAGE $(date -u +%H:%M) glider-test-spray-noratio FAILED: $(tail -2 $O/run.log | tr '\n' ' ')" >> $LOG
fi
