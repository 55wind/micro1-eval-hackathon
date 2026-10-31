#!/bin/sh
# usage: sh screen.sh <out_root> <effort> <backend:model>... ; DEVICES env selects devices, LAB env the lab script
PYW="C:/Users/nthin/AppData/Local/Programs/Python/Python310/pythonw.exe"
root=$1; effort=$2; shift 2
for spec in "$@"; do
  for d in ${DEVICES:-pool battery tank fridge}; do
    tag=$(echo "$spec" | tr ':/' '__')
    "$PYW" -I "${LAB:-devlab.py}" run "$d" "$spec" "$effort" "$root/${d}_${tag}" &
  done
done
wait
cat "$root"/*/summary.txt
for f in "$root"/*/error.log; do [ -f "$f" ] && { echo "== $f"; tail -3 "$f"; }; done
true
