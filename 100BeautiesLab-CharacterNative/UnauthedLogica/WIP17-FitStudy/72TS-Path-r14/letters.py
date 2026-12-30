"""Compare silhouettes of the existing Unity number photographs without editing them."""
from pathlib import Path
import sys,json
from PIL import Image
import numpy as np
from dial import h,HERE,W

def measure(path):
    with Image.open(path) as src:
        assert src.size==(1680,1260)
        dark=np.asarray(src)[545:715,590:1090,:3].max(2)<145
    y,x=np.nonzero(dark)
    assert x.min()>0 and x.max()<499 and y.min()>0 and y.max()<169
    # Read the same relative locations in each ink box, allowing for zoom.
    u=np.rint(np.linspace(x.min(),x.max(),400)).astype(int)
    v=np.rint(np.linspace(y.min(),y.max(),72)).astype(int)
    return dark[np.ix_(v,u)]

def score(a,b):
    return float((a&b).sum()/(a|b).sum())

root=Path(sys.argv[1]) if len(sys.argv)>1 else W/'72TS-Unity-r13'
result={}
for k in ['4030','4052']:
    ref=measure(root/'serial'/(k+'-300-number.png'))
    for case in ['serial','lite']:
        for j in (299,300,402,504,505):
            name=case+'/'+k+'-'+str(j)+'-number.png'
            sample=measure(root/name)
            upright=score(ref,sample)
            inverted=score(ref,sample[::-1,::-1])
            mirrored=score(ref,sample[:,::-1])
            print(name,round(upright,4),round(inverted,4),round(mirrored,4))
            result[name]=dict(upright=upright,inverted=inverted,mirrored=mirrored,sha=h.sha(root/name))
            if case=='lite' and j==402:
                assert inverted>.90 and inverted>max(upright,mirrored)+.1
            else:assert upright>.90 and upright>max(inverted,mirrored)+.1
data=(json.dumps(result,indent=2)+'\n').encode()
file=HERE/'letters.json'
if not file.exists():
    with file.open('xb') as f:f.write(data)
assert file.read_bytes()==data
