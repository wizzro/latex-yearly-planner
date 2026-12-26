#!/usr/bin/env bash

# Build the planner with the events of calendars.txt and update it on the reMarkable.
# Every variable below can be set from outside, e.g. NAME=trial ./update.sh

set -eo pipefail
cd "$(dirname "$0")"

export PLANNER_YEAR="${PLANNER_YEAR:-$(date +%Y)}"
export TZ="${TZ:-Europe/Paris}"
export TRANSLATION="${TRANSLATION-french}"
export PASSES="${PASSES:-2}"
export CFG="${CFG:-cfg/base.yaml,cfg/rm2.base.yaml,cfg/template_months_on_side.yaml,cfg/rm2.mos.default.yaml,cfg/rm2.mos.default.dailycal.yaml}"
export NAME="${NAME:-rm2.mos.default.dailycal.francais.${PLANNER_YEAR}}"
export PLANNER_ICS="${PLANNER_ICS:-$(cat calendars.txt)}"
# Without the build date, two builds of the same planner are identical, and only real changes are uploaded.
export SOURCE_DATE_EPOCH=0

mkdir -p out
if command -v flock > /dev/null; then
  exec 9> out/update.lock
  flock -n 9 || { echo "update.sh: already running"; exit 0; }
fi

if [ -t 1 ]; then
  echo "$(date +%T) building the planner, which takes a minute or more; follow it with: tail -f out/update.log"
elif [ -n "$PLANNER_VERBOSE" ]; then
  echo "$(date +%T) building the planner"
fi
if ! ./single.sh > out/update.log 2>&1; then
  tail -n 20 out/update.log >&2
  echo "update.sh: the build failed, nothing was uploaded; see out/update.log" >&2
  exit 1
fi

python3 sync.py "${NAME}.pdf" "${FOLDER:-/}"
