# c.sh <unit>: rig pickle + full check
v/bin/python bl/sim.py bl/bi/out/7274IS$1-jointed.blend bl/bi/out/rig-$1.pkl 2>&1 | tail -1; v/bin/python bl/bi/chk.py $1
