#!/usr/bin/env bash
cd /home/jovyan/2026-go-bgc-hackweek/poster/analysis/split_design || exit 1
export CHLAZ_DATA_RELEASE=2026_11_26 OMP_NUM_THREADS=2
LOG=~/shared-public/chla-z/split-design/glider_dark/tests_stages.log
if python -W ignore glider_leakage.py > ~/shared-public/chla-z/split-design/glider_dark/glider_leakage.log 2>&1; then
  echo "STAGE $(date -u +%H:%M) glider-leakage done" >> $LOG
else
  echo "STAGE $(date -u +%H:%M) glider-leakage FAILED" >> $LOG
fi
