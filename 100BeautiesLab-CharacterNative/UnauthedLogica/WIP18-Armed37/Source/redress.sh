# 使い方: bash redress.sh 393 240 …   動きはそのまま、描き込みだけやり直して骨組みを作り直す（標本 job-*.pkl が要る）
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
for u in "$@"; do echo "== $u"; nice -n 10 "$B" -b -t 2 --factory-startup -P rig1.py -- $u 2>&1 | grep -E "BONES|Error|line [0-9]" | grep -vi hip.dyn; done
