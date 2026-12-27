"""Unity で動かした骨の位置を、記録から焼いた VRM のクリップと比べる。python unity_check.py <DockPairResults/bones.tsv>"""
import sys,json,struct,collections
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent.parent;rows=collections.defaultdict(dict)
for l in Path(sys.argv[1]).read_text().splitlines():
    c=l.split('\t');rows[c[0],int(c[1])][c[2]]=np.array(c[3:],float).reshape(3,4)
rep={}
for u in('LE2','LR1','LR3'):
    n=f'755IU-{u}-LD1-Docked';raw=(base/n/f'{n}-WIP.vrm').read_bytes();k=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+k]);off=28+k
    def get(i):
        a=d['accessors'][i];w={'VEC3':3,'VEC4':4}[a['type']];return np.frombuffer(raw,'<f4',a['count']*w,off+d['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1,w)
    an=d['animations'][0];tr={(c['target']['node'],c['target']['path']):get(an['samplers'][c['sampler']]['output']) for c in an['channels']};N=d['nodes'];J=d['skins'][0]['joints'];par={c:i for i,x in enumerate(N) for c in x.get('children',[])};err=0;ang=0
    fs=[f for v,f in rows if v==u];assert len(fs)==7
    for f in fs:
        W={}
        for j in J:
            t=tr[j,'translation'][f-1] if (j,'translation') in tr else N[j]['translation'];x,y,z,w=tr[j,'rotation'][f-1] if (j,'rotation') in tr else (0,0,0,1)
            m=np.eye(4);m[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]];m[:3,3]=t
            W[j]=W[par[j]]@m if j in par else m
            g=rows[u,f][N[j]['name']];s=np.diag([-1,1,1]);err=max(err,np.abs(g[:,3]-s@W[j][:3,3]).max()*1000);ang=max(ang,np.abs(g[:,:3]-s@W[j][:3,:3]@s).max())
    rep[u]=dict(frames=fs,bones=len(J),maxPositionErrorMm=round(float(err),5),maxRotationElementError=round(float(ang),7));assert err<.05
print(json.dumps(rep,indent=1))
