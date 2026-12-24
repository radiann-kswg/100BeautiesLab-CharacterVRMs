"""Append the two local bearing centres needed for continuous Unity sampling."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'WIP13'))
from extract_motion import read
for d in sorted(Path('series14').glob('7274IS*')):
    clip=d/(d.name+'-motion.json')
    data=json.loads(clip.read_text())
    doc,fetch=read(d/(d.name+'-WIP.vrm'))
    skin=doc['skins'][0]
    inverse=np.array(fetch(skin['inverseBindMatrices'])).reshape(-1,4,4).transpose(0,2,1)
    matrices={doc['nodes'][i]['name']:m for i,m in zip(skin['joints'],inverse)}
    paths={(t['bone'],t['rotation']) for t in data['tracks']}
    data['supports']=[]
    for name,j in json.loads((d/'audit.json').read_text(encoding='utf8'))['linkage'].items():
        chain=[name+'.'+str(i) for i in range(j['stages'])]
        assert (chain[0],True) in paths and all((k,False) in paths for k in chain[1:])
        x,y,z=j['socket_mm']
        def local(bone):
            v=matrices[bone]@np.array([x,z,-y,1000])*.001
            return dict(zip('xyz',[-v[0],v[1],v[2]]))
        data['supports'].append(dict(chain=chain,seat=j['tip'],endLocal=local(chain[-1]),seatLocal=local(j['tip'])))
    clip.write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf8')
