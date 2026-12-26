"""LD1 の外装どうしを結ぶ5本のリンクだけを、軸の位置・節の長さの配分・肘の向きを変えて作り直す。
paths.json の角度は、両端の軸を結ぶ線のまわりの肘の向き（度）。ほかの骨・外装・発光には触らない。"""
from pathlib import Path
import sys,json
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Armed-27/Tools'))
from packet import File,digest
parent=here.parent/'ReturnGuide/755IU-LD1';dest=here/'755IU-LD1';name='755IU-LD1-Armored-WIP.vrm'
clips={'ToGatling':'gatling','ToTwin':'twin'};F0=35
unit=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
def scene(m,clip):
    an,=[a for a in m.doc['animations'] if a['name']==clip];up={c:i for i,n in enumerate(m.nodes) for c in n.get('children',[])};done={}
    tr={(c['target']['node'],c['target']['path']):(an,c['sampler']) for c in an['channels']}
    def track(i,p,rest):return m.get(an['samplers'][tr[i,p][1]]['output']).astype(float) if (i,p) in tr else np.tile(m.nodes[i].get(p,rest),(145,1)).astype(float)
    def world(i):
        if i not in done:
            a=np.tile(np.eye(4),(145,1,1));a[:,:3,:3]=Rotation.from_quat(track(i,'rotation',(0,0,0,1))).as_matrix();a[:,:3,3]=track(i,'translation',(0,0,0))
            done[i]=world(up[i])@a if i in up else a
        return done[i]
    return an,tr,up,world
def put(m,acc,x):
    a=m.doc['accessors'][acc];n=m.put(x);a.clear();a.update(m.doc['accessors'].pop(n))
def build():
    m=File(parent/name);paths=json.loads((here/'paths.json').read_bytes());dest.mkdir(exist_ok=True)
    ibm=m.get(m.skin['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1);bind=lambda k:ibm[m.joints.index(m.lut[k])]
    sc={c:scene(m,c) for c in clips};js={c:json.loads((parent/f'755IU-LD1-Armored-{v}.json').read_bytes()) for c,v in clips.items()};info={}
    for f,s in paths.items():
        A,B=f+'_0',f+'_1';ends={}
        for c in clips:
            w=sc[c][3];ends[c]=[(w(m.lut[s[e]['bone']])@bind(s[e]['bone'])@np.r_[np.array(s[e]['point'])*.001,1])[:,:3] for e in('start','end')]
        D=[np.linalg.norm(y-x,axis=1) for x,y in ends.values()]
        half=.505*max(v.max() for v in D);dl=.5*s['ratio']*min(v.min() for v in D);L=half+dl,half-dl
        old=np.linalg.norm(sc['ToTwin'][3](m.lut[B])[0,:3,3]-sc['ToTwin'][3](m.lut[A])[0,:3,3])
        new={}
        for c,(x,y) in ends.items():
            ax=unit(y-x);rad=np.empty_like(ax);rad[F0]=unit(np.cross(ax[F0],[.358,.08,1.]))
            for i in [*range(F0+1,145),*range(F0-1,-1,-1)]:
                p=rad[i-1 if i>F0 else i+1];rad[i]=unit(p-ax[i]*(ax[i]@p))
            t=gaussian_filter1d(np.array(s['angles'][c],float),1.,mode='nearest')
            for g,v in s.get('trim',{}).get(c,{}).items():t[int(g)-1]+=v  # コマの間の接触を避ける微調整
            t=np.radians(t)[:,None]
            dirn=rad*np.cos(t)+np.cross(ax,rad)*np.sin(t);d=np.linalg.norm(y-x,axis=1);al=(d*d+L[0]**2-L[1]**2)/(2*d)
            e=x+al[:,None]*ax+np.sqrt(L[0]**2-al*al)[:,None]*dirn;n=unit(np.cross(ax,dirn))
            new[c]={A:(x,unit(e-x),n),B:(e,unit(y-e),n)}
        for j,k in enumerate((A,B)):
            for c in clips:
                an,tr,up,w=sc[c];o,z,n=new[c][k];W=np.tile(np.eye(4),(145,1,1));W[:,:3,:3]=np.stack([n,np.cross(z,n),z],-1);W[:,:3,3]=o
                i=m.lut[k]
                if i in up:W=np.linalg.inv(w(up[i]))@W
                q=Rotation.from_matrix(W[:,:3,:3]).as_quat()
                for u in range(1,145):
                    if q[u]@q[u-1]<0:q[u]*=-1
                for prop,arr,sign in(('translation',W[:,:3,3],[-1,1,1]),('rotation',q,[1,-1,-1,1])):
                    smp=an['samplers'][tr[i,prop][1]];smp['output']=m.put(arr)
                    t,=[t for t in js[c]['tracks'] if (t['bone'],t['rotation'])==(k,prop=='rotation')];t['data']=(arr.astype('f')*sign).round(8).ravel().tolist()
                    if c=='ToTwin':m.nodes[i][prop]=arr[0].astype(float).tolist()
            # 節の形は変えず、中ほどの長さだけを合わせる
            M=bind(k);Mi=np.linalg.inv(M)
            for nd in m.nodes:
                if not nd.get('name','').startswith(f'Service {k} '):continue
                for pr in m.doc['meshes'][nd['mesh']]['primitives']:
                    v=m.get(pr['attributes']['POSITION']).astype(float);l=v@M[:3,:3].T+M[:3,3];l[l[:,2]>old/2,2]+=L[j]-old
                    v=l@Mi[:3,:3].T+Mi[:3,3];idx=m.get(pr['indices']).ravel();tri=v[idx];q=tri.reshape(-1,3,3);nr=unit(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]))
                    j4=m.get(pr['attributes']['JOINTS_0'])[0];nv=len(tri)
                    pr['attributes'].update(POSITION=m.put(tri,bounds=True),NORMAL=m.put(nr.repeat(3,0)),JOINTS_0=m.put(np.tile(j4,(nv,1)),5123),WEIGHTS_0=m.put(np.tile([1,0,0,0],(nv,1))));pr['indices']=m.put(np.arange(nv)[:,None],5125)
        a0=max(np.linalg.norm(new['ToGatling'][k][0][0]-new['ToTwin'][k][0][0])*1000 for k in(A,B))
        info[f]=dict(lengthMm=[round(v*1000,2) for v in L],oldLengthMm=round(old*1000,2),startDifferenceMm=round(a0,2))
    m.write(dest/name)
    for p in parent.glob('*-Armored-*.json'):(dest/p.name).write_bytes(p.read_bytes())
    for c,v in clips.items():(dest/f'755IU-LD1-Armored-{v}.json').write_text(json.dumps(js[c],separators=(',',':')),encoding='utf8')
    a,b=File(parent/name),File(dest/name);assert a.doc['materials']==b.doc['materials'] and a.doc['skins'][0]['joints']==b.doc['skins'][0]['joints']
    names={f'Fold{x[4:]}' for x in paths};edit=[n['name'] for n,q in zip(a.nodes,b.nodes) if n!=q];assert all(any(x in e for x in names) for e in edit),edit
    (here/'candidate.json').write_text(json.dumps(dict(base=digest(parent/name),candidate=digest(dest/name),links=info),indent=1)+'\n',encoding='utf8');print(json.dumps(info,indent=1))
if __name__=='__main__':build()
