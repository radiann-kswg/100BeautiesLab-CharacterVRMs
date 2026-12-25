set -e
v/bin/python bl/jnt/fold4.py bl/jnt/fq5.json bl/jnt/fold4-181.pkl
FOLD_LEGS=bl/jnt/leg-t.3.pkl v/bin/python bl/jnt/apply_fold4.py bl/grp/w13/7274IS181-WIP.blend bl/jnt/out/7274IS181-WIP-jointed-fold-v3.blend bl/jnt/fold4-181.pkl 2>&1 | tail -3
v/bin/python bl/sim.py bl/jnt/out/7274IS181-WIP-jointed-fold-v3.blend bl/jnt/out/rig-fold4.pkl | tail -1
SK=$(v/bin/python -c "
import sys,numpy as np
sys.path.insert(0,'bl')
from fk import Rig
A=Rig('bl/grp/out13/rig181.pkl');B=Rig('bl/jnt/out/rig-fold4.pkl')
print(','.join(b for b in A.objs if np.abs(A.xf(1)[b]-B.xf(1)[b]).max()>1e-3))")
echo "moved in core: $SK"
(VERIFY_SKIP_F1=$SK v/bin/python bl/jnt/verify.py bl/grp/out13/rig181.pkl bl/jnt/out/rig-fold4.pkl bl/jnt/fold4-181-motion.pkl > bl/jnt/f4/verify.log 2>&1) &
(v/bin/python bl/jnt/facts4.py > bl/jnt/f4/facts.log 2>&1) &
(v/bin/python bl/jnt/connect.py bl/jnt/out/rig-fold4.pkl 4 > bl/jnt/f4/conn-rig-fold4.log 2>&1) &
wait
cat bl/jnt/f4/verify.log; tail -25 bl/jnt/f4/conn-rig-fold4.log | cut -c1-300; head -14 bl/jnt/f4/facts.log
