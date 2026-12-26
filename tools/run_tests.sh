#!/bin/bash
# Every test file in its own process, 4 at a time (some change module state). A file without pytest tests is a plain script and is run as one.
# Exit 1 when one fails or does not finish; prints the reason. Usage: bash tools/run_tests.sh [files]
# PART=2/4 takes every fourth file from the second on: GitHub runs the four parts beside each other (tests.yml).
cd "$(dirname "$0")/.." || exit 1
L=$(mktemp -d); export L
one() { n=$(basename "$1"); timeout 900 python -m pytest -q "$1" > "$L/$n" 2>&1; c=$?
  if [ $c = 5 ]; then timeout 900 python "$1" > "$L/$n" 2>&1; c=$?; fi
  [ $c = 0 ] || echo "$1 (exit $c)" >> "$L/BAD"; }
export -f one
F=("$@"); [ ${#F[@]} -gt 0 ] || F=(tests/test_*.py)
if [ -n "$PART" ]; then A=("${F[@]}"); F=(); for ((i=${PART%/*}-1; i<${#A[@]}; i+=${PART#*/})); do F+=("${A[i]}"); done; fi
[ ${#F[@]} -gt 0 ] || { echo "no test files in part $PART"; exit 1; }
printf '%s\0' "${F[@]}" | xargs -0 -P 4 -I{} bash -c 'one "$1"' _ {}
echo "${#F[@]} test files, $(cat "$L/BAD" 2>/dev/null | wc -l) failed"
[ -s "$L/BAD" ] || exit 0
while read -r f c; do echo "::group::$f $c"; tail -40 "$L/$(basename "$f")"; echo "::endgroup::"; echo "::error::$f $c"; done < "$L/BAD"; exit 1
