# 1機の検査: bash one.sh <機番> [除いただけのコア.vrm]  画素比較のあと隔離Unityで再生（重い物は順に1本ずつ）
set -e; k=$1; PY=/c/Users/s-chi/AppData/Local/Programs/Python/Python312/python.exe; F=7274IS$k-Armored
if [ -n "$2" ]; then mkdir -p full0; "$PY" coreput.py vrm/$F-WIP.vrm "$2" full0/$F-WIP.vrm; nice -n 10 "/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" -b -t 2 --factory-startup -P trayck.py -- full0/$F-WIP.vrm full/$F-WIP.vrm 2>&1 | grep -E "^TRAY|Error|line [0-9]" || true; fi
rm -rf uf; "$PY" truthf.py uf full/$F-WIP.vrm; bash unityd.sh uf | tail -4; ls uf-result | wc -l
