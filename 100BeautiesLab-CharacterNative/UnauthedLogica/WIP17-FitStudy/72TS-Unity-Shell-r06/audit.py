"""Audit the captured local matrices, render counts, support and reverse symmetry."""
import sys,json,struct
from pathlib import Path
import numpy as np
from PIL import Image

out=Path(sys.argv[1])
items=json.loads((out/'inputs.json').read_text('utf8'))['items']
assert [r['id'] for r in items]==['4030','4052','4060','4060-drive']
records=[]
for item in items:
    k=item['id'];grid=item['grid'];feed=k.endswith('drive')
    with (out/(k+'.bin')).open('rb') as f:
        nodes,samples=struct.unpack('<ii',f.read(8))
        names=[]
        for _ in range(nodes):
            _,n=struct.unpack('<ii',f.read(8))
            names.append(f.read(n).decode('utf-8'))
        times=np.fromfile(f,dtype='<f',count=samples)
    x=np.loadtxt(out/(k+'.csv'),delimiter=',',skiprows=1)
    assert x.shape==(samples,10) and np.isfinite(x).all()
    assert np.array_equal(x[:,0],np.arange(samples)) and np.array_equal(x[:,1].astype('<f'),times)
    assert x[:,6].sum()==0 and x[:,2].max()<.01 and x[:,4].max()<.01
    pad=float(abs(x[:,7]).max());assert pad<.01
    stroke=dict(zip(['4030','4052','4060'],[252.,272.,320.]))[k[:4]]
    assert abs(x[:,8].max()-stroke)<.01
    if feed:
        assert abs(x[:,8]-stroke).max()<.01
        diff=float(abs(x[0,7:]-x[grid-1,7:]).max())
        shots=[0,130,261,391,522]
    else:
        assert abs(x[[0,242],8]).max()<.01 and abs(x[19:224,8]-stroke).max()<.01
        diff=float(abs(x[:grid,7:]-x[grid-1::-1,7:]).max())
        shots=[0,10,19,60,106,174,223,242]
    assert diff<.01
    frames=[k+'-%03d.png'%m for m in shots]+([] if feed else [k+'-106-plate.png'])
    for name in frames:
        with Image.open(out/name) as im:
            assert im.size==(960,720)
            rgb=np.asarray(im.convert('RGB'),dtype=np.int16)
            mask=(abs(rgb-rgb[0,0])>20).any(axis=2)
            assert mask.sum()>1500,name
            if 'plate' not in name:
                assert not (mask[0].any() or mask[-1].any() or mask[:,0].any() or mask[:,-1].any()),name
    summary=dict(**item,max_position_mm=float(x[:,2].max()),max_rotation_deg=float(x[:,4].max()),
          pad_mm=pad,stroke_mm=float(x[:,8].max()),return_mm=diff,failed=int(x[:,6].sum()),screenshots=frames)
    records.append(summary)
    print(k,samples,summary['max_position_mm'],summary['max_rotation_deg'],pad,diff)
(out/'results.json').write_bytes((json.dumps(records,indent=2)+'\n').encode())
