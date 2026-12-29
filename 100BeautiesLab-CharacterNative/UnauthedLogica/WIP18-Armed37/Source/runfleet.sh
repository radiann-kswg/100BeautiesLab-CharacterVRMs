# 使い方: bash runfleet.sh 241 240 …   一機ずつ 標本3分担 → 骨組み
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; f(){ grep -E "RIGID|BONES|^PH|^VRM|Error|line [0-9]" | grep -vi hip.dyn; }
for u in "$@"; do echo "== $u"; for i in 0 1 2; do JOB=$i "$B" -b --factory-startup -P rig1.py -- $u 2>&1 | f & done; wait; "$B" -b --factory-startup -P rig1.py -- $u 2>&1 | f; done
