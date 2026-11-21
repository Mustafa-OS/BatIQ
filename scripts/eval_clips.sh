#!/usr/bin/env bash
# Batch-run the analysis CLI over local evaluation clips (not committed: data/raw-clips is git-ignored).
# Usage: scripts/eval_clips.sh <out_dir> [name ...]   (no names = every clip below)
# Sources, licences and levels for every clip are in data/raw-clips/sources.tsv.
set -u
OUT=${1:-var/eval}
shift || true
mkdir -p "$OUT"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
WANT=" $* "
run() { # name file trim [hand]
  if [ "$WANT" != "  " ] && [[ "$WANT" != *" $1 "* ]]; then return; fi
  local hand=${4:-right}
  "$PY" -m batiq_analysis.cli "$ROOT/data/raw-clips/$2" --action batting --hand "$hand" --trim "$3" \
    --plot "$OUT/$1.png" --json "$OUT/$1.json" --keep-proxy "$OUT/$1.mp4" 2>/dev/null \
    | grep -v -E "^(W0000|I0000|INFO:|WARNING: \[)" > "$OUT/$1.txt"
  echo "== $1"; head -40 "$OUT/$1.txt"
}
# High-standard (international, county, premier-league 1st XI)
run hampstead12   "northmiddx_hampstead_12/North_Middlesex_CC_v_Hampstead_CC_at_Crouch_End,_London_12.webm" 4.8:8.6
run hampstead83   "northmiddx_hampstead_83/North_Middlesex_CC_v_Hampstead_CC_at_Crouch_End,_London_83.webm" 1.2:4.0
run hampstead03   "northmiddx_hampstead_03/North_Middlesex_CC_v_Hampstead_CC_at_Crouch_End,_London_03.webm" 7.6:10.4
run hampstead22   "northmiddx_hampstead_22/North_Middlesex_CC_v_Hampstead_CC_at_Crouch_End,_London_22.webm" 2.6:5.6
run croft_sweep   "steven_croft_t20_2012/Steven_Croft_batting,_2012_(3).ogv.1080p.vp9.webm" 6.8:10.2
run croft_drive   "steven_croft_t20_2012/Steven_Croft_batting,_2012_(3).ogv.1080p.vp9.webm" 26.6:29.6
run gilchrist     "gilchrist_mcg_2007/Adam_gilchrist_mcg_v_india.ogv" 0.8:4.0 left
run patel         "samit_patel_odi_2011/Samit_Patel_batting,_July_2011.ogv" 7.6:10.6
run morgan1       "eoin_morgan_odi_2011/Eoin_Morgan_batting,_July_2011.ogv" 17.6:21.0
run morgan2       "eoin_morgan_odi_2011/Eoin_Morgan_batting,_July_2011.ogv" 37.2:40.8
run glamorgan21   "glamorgan_lancs_colwyn_21/Morgannwg_yn_erbyn_Lancaster_against_Glanmorgan_at_Bae_Colwyn_North_Wales_21.webm" 4.4:7.6
# Borderline level: evaluation only
run hatfield6     "hatfield_heath_v6_straight_drive/Hatfield_Heath_CC_v_Potter_Street_&_Church_Langley_CC_Video_6_straight_drive_for_four.webm.1080p.vp9.webm" 0.4:3.6
run hatfield4     "hatfield_heath_video4/Hatfield_Heath_CC_v_Potter_Street_&_Church_Langley_CC_Video_4_pull_shot.webm.720p.vp9.webm" 3.0:5.6
run buckhurst77   "buckhurst_upminster_077/Buckhurst_Hill_CC_v_Upminster_CC_at_Buckhurst_Hill,_Essex_077.webm.1080p.vp9.webm" 0:2.6
run buckhurst06   "buckhurst_upminster_006/Buckhurst_Hill_CC_v_Upminster_CC_at_Buckhurst_Hill,_Essex_006.webm.1080p.vp9.webm" 0.2:2.6
# Lower level: evaluation only
run bohemians65   "bohemians_pimlico_65_hook/Bohemians_CC_v_Pimlico_Strollers_CC_at_Crouch_End,_London,_England_65_Hook_shot_four_runs.webm.1080p.vp9.webm" 4.8:7.6
run bohemians66   "bohemians_pimlico_66_hook/Bohemians_CC_v_Pimlico_Strollers_CC_at_Crouch_End,_London,_England_66_Hook_shot_dead_ball_signal.webm.1080p.vp9.webm" 1.0:3.8
run highbeach87   "highbeach_stansted_087_hook/High_Beach_CC_v_Stansted_CC_at_High_Beach,_Essex_087.webm.1080p.vp9.webm" 0.8:3.4
run p38997477     "pexels_38997477/16592769_720_1280_60fps.mp4" 3.6:6.4
run p15172075     "pexels_15172075/15172075-hd_720_1280_60fps.mp4" 3.4:6.6
run p32543231     "pexels_32543231/13878247_1280_720_30fps.mp4" 1.4:4.2
