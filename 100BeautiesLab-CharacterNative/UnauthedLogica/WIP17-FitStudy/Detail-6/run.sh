#!/bin/bash
# bash run.sh <機番>...  dump → 時刻配分 → 原本 → VRM と動き → 全コマの交差(3本並列)
cd "$(dirname "$0")"; export B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" W="$(cygpath -m "$PWD")" L="$(cygpath -m "$PWD/../../../../.cache/detail6")" PYTHONUTF8=1 OPENBLAS_NUM_THREADS=2
one(){ n=$1; b(){ nice -n 10 "$B" -b --factory-startup --python-exit-code 1 -t 2 -P "$@"; }
 b build.py -- dump $n > "$L/d$n.log" 2>&1 && nice -n 10 py -3.12 -B timing.py $n > "$L/t$n.txt" 2>&1 && b build.py -- write $n > "$L/b$n.log" 2>&1 && b ../../WIP09-Blender-Shared/JointLedger/series/tools/export.py -- "$W/Models" 0.9.2-detail6 $n > "$L/e$n.log" 2>&1 || { grep -hA12 Traceback "$L"/[dbte]$n.*; return 1; }
 grep -h SAVED "$L/b$n.log"; grep -h '^VRM' "$L/e$n.log"; head -1 "$L/t$n.txt"
 ( cd ../../WIP13 && py -3.12 -B rigid.py "$W/Models" 7274IS$n ) && rm -f Models/7274IS$n/7274IS$n-motion.glb   # 動きは motion.json に入る
 b ../Deploy-35/pairs.py -- "$W/Models/7274IS$n/7274IS$n-WIP.vrm" "$L/new$n.json" > "$L/p$n.log" 2>&1; grep -h tested "$L/p$n.log"; }
export -f one; printf '%s\n' "$@" | xargs -P 3 -n 1 bash -c 'one "$0"'
