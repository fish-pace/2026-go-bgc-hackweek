#!/usr/bin/env bash
# Poster v2 final glider configuration (Eli, 2026-12-03, #27): release 2026_11_26,
# argo_7d dark, DL half, Spray without the Sauzede ratio, Spray own offset,
# deep_offset_flag deployments kept (they have a dark). 5 repeats.
# Superseded: kept Sprays scored much worse, so the final run is
# glider_value_final.sh (flagged dropped); this output was renamed
# runs/platform-glider-2026_11_26-final-keepflag.
cd /home/jovyan/2026-go-bgc-hackweek/poster/analysis/split_design || exit 1
export CHLAZ_DATA_RELEASE=2026_11_26
R=~/shared-public/chla-z/split-design/runs; LOG=~/shared-public/chla-z/split-design/glider_dark/tests_stages.log
N=platform-glider-2026_11_26-final; O=$R/$N; mkdir -p $O
if python -W ignore run_platform.py --platforms argo ooi glider --glider-dark --glider-below-dl half --skip-no-type --repeats 5 --n-jobs 4 \
   --glider-dark-table ~/shared-public/chla-z/split-design/glider_dark/glider_dark_spray_noratio.parquet \
   --spray-split --keep-deep-offset --out $O > $O/run.log 2>&1; then
  python -W ignore skill_by_depth_platform.py $N > $O/skill.txt 2>&1
  echo "STAGE $(date -u +%H:%M) $N done" >> $LOG
else
  echo "STAGE $(date -u +%H:%M) $N FAILED: $(tail -2 $O/run.log | tr '\n' ' ')" >> $LOG
fi
