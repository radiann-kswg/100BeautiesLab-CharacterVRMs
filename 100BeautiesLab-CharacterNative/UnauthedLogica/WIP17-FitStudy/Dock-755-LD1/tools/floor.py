"""床（y=0）より下に出る部品が無いことを、全コマ・全頂点で確かめる。python floor.py [LE2 LR1 LR3]"""
import sys
from pathlib import Path
import json,struct
import numpy as np
class R:
    def __init__(s,p):
        raw=open(p,'rb').read();k=struct.unpack_from('<I',raw,12)[0];s.d=d=json.loads(raw[20:20+k]);s.o=28+k;s.raw=raw;s.N=d['nodes']
        a=d['animations'][0];s.tr={(c['target']['node'],c['target']['path']):s.get(a['samplers'][c['sampler']]['output']) for c in a['channels']}
        s.J=d['skins'][0]['joints'];s.par={c:i for i,x in enumerate(s.N) for c in x.get('children',[])};s.F=max(map(len,s.tr.values()));s.ib=s.get(d['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        s.parts=[]
        for x in s.N:
            if 'mesh' in x:
                p=d['meshes'][x['mesh']]['primitives'][0]['attributes'];j=int(s.get(p['JOINTS_0'])[0,0]);s.parts.append((x['name'],j,(np.c_[s.get(p['POSITION']),np.ones(len(s.get(p['POSITION'])))]@s.ib[j].T)[:,:3]*1000))
    def get(s,i):
        a=s.d['accessors'][i];w={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];t={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
        return np.frombuffer(s.raw,t,a['count']*w,s.o+s.d['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1,w).astype(float if t=='<f4' else int)
    def world(s):
        W=np.zeros((s.F,len(s.J),4,4))
        for j in s.J:
            t=s.tr.get((j,'translation'),np.tile(s.N[j]['translation'],(s.F,1)))*1000;q=s.tr.get((j,'rotation'),np.tile([0,0,0,1.],(s.F,1)));x,y,z,w=q.T
            m=np.zeros((s.F,4,4));m[:,3,3]=1;m[:,:3,3]=t
            m[:,:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]).transpose(2,0,1)
            W[:,j]=W[:,s.par[j]]@m if j in s.par else m
        return W
base=Path(__file__).resolve().parent.parent;bad=0
for u in sys.argv[1:] or('LE2','LR1','LR3'):
    n=f'755IU-{u}-LD1-Docked';r=R(base/n/f'{n}-WIP.vrm');W=r.world();low=np.full(r.F,np.inf);who=[]
    for nm,j,v in r.parts:
        y=(W[:,j,1,:3]@v.T).min(1)+W[:,j,1,3];low=np.minimum(low,y)
        if y.min()<-.01:who.append((nm,round(float(y.min()),2)))
    print(u,'コマ',r.F,'最低点 mm',round(float(low.min()),4),'〜',round(float(low.max()),4),'床の下に出る部品',who);bad+=len(who)
assert not bad
