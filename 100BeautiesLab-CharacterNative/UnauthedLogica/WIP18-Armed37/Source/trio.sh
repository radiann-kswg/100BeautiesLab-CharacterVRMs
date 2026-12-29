# 上限を超える機番: コアを入れ、武装側の見えない面を除き、前後を画素で比べる。Blenderは1本ずつ。 bash trio.sh 573 574
set -e; PY=/c/Users/s-chi/AppData/Local/Programs/Python/Python312/python.exe; B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
N="D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica/WIP18-NormalCore37/out"
for k in "$@"; do F=7274IS$k-Armored-WIP.vrm; sha256sum "$N/7274IS${k}A/7274IS${k}A-core-lite.vrm" | cut -c1-16
"$PY" coreput.py vrm/$F "$N/7274IS${k}A/7274IS${k}A-core-lite.vrm" full0/$F
nice -n 10 "$B" -b -t 2 --factory-startup -P bodylite.py -- full0/$F full/$F 2>&1 | grep -E "LITE|Error|line [0-9]"
nice -n 10 "$B" -b -t 2 --factory-startup -P trayck.py -- full0/$F full/$F 2>&1 | grep -E "^TRAY|Error|line [0-9]"
cp vrm/7274IS$k-Armored-{tray,cycle,lights}.json full/; done
