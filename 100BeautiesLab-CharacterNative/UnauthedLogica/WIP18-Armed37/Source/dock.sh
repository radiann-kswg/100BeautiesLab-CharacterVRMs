# 284・285の合体へ本物のコアを2つ入れ、見えない面を除き、出し入れと合体の動きを前後で画素比較。 bash dock.sh
set -e; PY=/c/Users/s-chi/AppData/Local/Programs/Python/Python312/python.exe; B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; F=7274IS284-285-Docked-WIP.vrm
N="D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica/WIP18-NormalCore37/out"
"$PY" coreput.py vrm0/$F "$N/7274IS284A/7274IS284A-core-lite.vrm" chk/d1.vrm 284_; "$PY" coreput.py chk/d1.vrm "$N/7274IS285A/7274IS285A-core-lite.vrm" full0/$F 285_
nice -n 10 "$B" -b -t 2 --factory-startup -P bodylite.py -- full0/$F full/$F 2>&1 | grep -E "LITE|Error|line [0-9]"
for c in CoreTray Dock; do CLIP=$c nice -n 10 "$B" -b -t 2 --factory-startup -P trayck.py -- full0/$F full/$F 2>&1 | grep -E "^TRAY|Error|line [0-9]" | sed "s/^/$c /"; done
