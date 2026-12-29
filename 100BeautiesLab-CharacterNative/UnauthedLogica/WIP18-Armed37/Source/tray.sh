# 軽い版ができた機体から順に、出し入れの途中を前後で比べる（2本並列）
export B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
one(){ f="$1"; n=$(basename "$f"); for i in $(seq 90); do grep -q "LITE.*\"$n\"" lite/log.txt && break; sleep 10; done; [ -f "lite/$n" ] || { echo "MISSING $n"; return; }; grep -q "LITE.*\"$n\"" lite/log.txt || { echo "MISSING $n"; return; }
 r=$(nice -n 10 "$B" -b -t 2 --factory-startup -P trayck.py -- "$f" "lite/$n" 2>&1 | grep -E "^TRAY|Error|line [0-9]"); echo "${r:-FAIL $n}"; }; export -f one
grep -v IS273 lite/list.txt | xargs -d '\n' -P 2 -I{} bash -c 'one "{}"'
