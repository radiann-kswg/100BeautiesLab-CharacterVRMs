# 使い方: bash par.sh <同時本数> <機番…>   描き込みし直し → 当たり検査（1機ずつ順に、本数だけ並べる）
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; export B
n=$1; shift; printf '%s\n' "$@" | xargs -P $n -I{} bash -c 'a=$(nice -n 10 "$B" -b -t 2 --factory-startup -P rig1.py -- {} 2>&1 | grep -E "^BONES|Error|line [0-9]" | grep -vi hip.dyn); b=$(nice -n 10 "$B" -b -t 2 rig-{}.blend -P chk1.py -- {} 2>&1 | grep -E "^CK|Error|line [0-9]" | grep -vi hip.dyn); echo "== {} $a"; echo "$b" | grep -v "core at rest \[\]"'
