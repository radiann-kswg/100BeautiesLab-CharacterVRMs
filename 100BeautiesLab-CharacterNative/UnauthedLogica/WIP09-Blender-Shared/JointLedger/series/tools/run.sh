# run.sh <unit>: model -> plan -> .blend
set -e; u=$1; R=/home/user/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica/WIP13/series13
v/bin/python bl/bi/plan.py $u bl/bi/out/$u.pkl
v/bin/python bl/bi/apply.py $R/7274IS$u/7274IS$u-WIP.blend bl/bi/out/7274IS$u-jointed.blend bl/bi/out/$u.pkl 2>&1 | tail -2
