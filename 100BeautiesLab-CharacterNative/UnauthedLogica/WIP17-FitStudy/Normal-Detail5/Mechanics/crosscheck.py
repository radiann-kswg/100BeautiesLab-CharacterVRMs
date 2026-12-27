"""Invoke the companion checkout's read-only Deploy-35 measurement, without changing either source."""
import sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'Deploy-35'))
from between import measure
rows={}
for n in ['11','273','30','27','280']:
    f=f'7274IS{n}/7274IS{n}-WIP.vrm'
    rows[n]=measure(here/'Models'/f)
    print(n,rows[n],flush=True)
(here/'drift.json').write_bytes((json.dumps(rows,indent=1)+'\n').encode())