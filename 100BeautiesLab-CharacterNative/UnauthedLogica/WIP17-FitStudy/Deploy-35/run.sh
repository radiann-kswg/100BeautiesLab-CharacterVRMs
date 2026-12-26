#!/bin/bash
# bash run.sh <unit>...  : dump → timing.py のあとに、原本を作り、VRM と動きを書き出し、全コマの交差を数える(機体ごとに並列)
cd "$(dirname "$0")"; B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; R=../..; L=../../../../.cache/corecheck; W="$(cygpath -m "$PWD")"
one(){ n=$1
 nice -n 10 "$B" -b --factory-startup --python-exit-code 1 -P build.py -- write $n > $L/b$n.log 2>&1 || { grep -A9 Traceback $L/b$n.log; return 1; }; grep SAVED $L/b$n.log
 nice -n 10 "$B" -b --factory-startup --python-exit-code 1 -P $R/WIP09-Blender-Shared/JointLedger/series/tools/export.py -- "$W/Models" 0.9.1-deploy35 $n > $L/e$n.log 2>&1 || { grep -A9 Traceback $L/e$n.log; return 1; }; grep '^VRM' $L/e$n.log; }
for n in "$@"; do one $n & done; wait
( cd ../../WIP13 && py -3.12 -B rigid.py "$W/Models" "${@/#/7274IS}" ) || exit 1
for n in "$@"; do rm -f "Models/7274IS$n/7274IS$n-motion.glb"; done   # 動きは motion.json に入る
for n in "$@"; do nice -n 10 "$B" -b --factory-startup --python-exit-code 1 -t 2 -P pairs.py -- "$W/Models/7274IS$n/7274IS$n-WIP.vrm" "$W/pairs-$n.json" > $L/p$n.log 2>&1 & done; wait
