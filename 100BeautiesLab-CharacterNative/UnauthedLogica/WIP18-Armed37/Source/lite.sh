B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; export B
xargs -d '\n' -P 3 -I{} bash -c 'nice -n 10 "$B" -b -t 2 --factory-startup -P corelite.py -- "{}" "lite/$(basename "$(cygpath -u "{}")")" 800 2>&1 | grep -E "LITE|Error|line [0-9]" || echo "FAIL {}"' < lite/list.txt
