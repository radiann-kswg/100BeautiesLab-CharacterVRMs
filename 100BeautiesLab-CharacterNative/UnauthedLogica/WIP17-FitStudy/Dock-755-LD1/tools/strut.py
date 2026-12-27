# 支柱の段どうしの隙間：全コマで、隣り合う箱の「長手方向の重なり」を世界座標で測る
import json,struct,sys,re
import numpy as np
for u in('LE2','LR1','LR3'):
    n=f'755IU-{u}-LD1-Docked';raw=open(f'WIP17-FitStudy/Dock-755-LD1/{n}/{n}-WIP.vrm','rb').read();k=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+k]);off=28+k
    def get(i):
        a=d['accessors'][i];w={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];t={5126:'<f4',5121:'u1',5123:'<u2'}[a['componentType']];v=d['bufferViews'][a['bufferView']]
        return np.frombuffer(raw,t,a['count']*w,off+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
    N=d['nodes'];an=d['animations'][0];tr={(c['target']['node'],c['target']['path']):get(an['samplers'][c['sampler']]['output']) for c in an['channels']};par={c:i for i,x in enumerate(N) for c in x.get('children',[])}
    J=d['skins'][0]['joints'];F=max(len(v) for v in tr.values())
    def loc(j,f):
        t=tr[j,'translation'][f] if(j,'translation')in tr else N[j].get('translation',(0,0,0));x,y,z,w=tr[j,'rotation'][f] if(j,'rotation')in tr else N[j].get('rotation',(0,0,0,1))
        m=np.eye(4);m[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]];m[:3,3]=t;return m
    def world(j,f):
        m=loc(j,f)
        while j in par:j=par[j];m=loc(j,f)@m
        return m
    B={}
    for x in N:
        if 'mesh' in x and 'skin' in x:
            for p in d['meshes'][x['mesh']]['primitives']:
                a=p['attributes'];js=d['skins'][x['skin']];b=js['joints'][int(get(a['JOINTS_0'])[0,0])];nm=N[b]['name']
                if re.search(r'Lift|Fore\d|Fore[A-Z]?\d',nm):
                    ib=get(js['inverseBindMatrices'])[int(get(a['JOINTS_0'])[0,0])].reshape(4,4).T;v=get(a['POSITION']);B.setdefault(b,[]).append((ib@np.c_[v,np.ones(len(v))].T).T)
    names=sorted((N[b]['name'],b) for b in B);print(u,[x for x,_ in names])
    for (a,ba),(c,bc) in zip(names,names[1:]):
        if re.sub(r'\d+$','',a)!=re.sub(r'\d+$','',c):continue
        g=[]
        for f in range(0,F,3):
            P=[(world(b,f)@np.vstack(B[b]).T).T[:,:3] for b in(ba,bc)]
            R=world(ba,f)[:3,:3];ax=np.ptp(np.vstack(B[ba])[:,:3],axis=0).argmax();q=[p@R[:,ax] for p in P];g.append(max(q[0].min(),q[1].min())-min(q[0].max(),q[1].max()))
        print('  ',a,c,'最大の隙間 mm',round(max(g)*1000,1))
