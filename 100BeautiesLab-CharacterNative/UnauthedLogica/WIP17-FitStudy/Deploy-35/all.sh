#!/bin/bash
# bash all.sh <機番>...  : 動きを直す → 時刻配分 → 書き出しと接触の計算 → 前後の比較
cd "$(dirname "$0")"; B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
for n in "$@"; do nice -n 10 "$B" -b --factory-startup --python-exit-code 1 -t 2 -P build.py -- dump $n 2>&1 | grep -E "DUMP|Error|line|肩" & done; wait
PYTHONUTF8=1 py -3.12 -B timing.py "$@" && bash run.sh "$@" && PYTHONUTF8=1 py -3.12 -B compare.py
