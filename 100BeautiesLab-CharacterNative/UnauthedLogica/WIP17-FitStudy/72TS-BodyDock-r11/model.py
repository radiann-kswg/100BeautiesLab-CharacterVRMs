"""Create one local Z-up mechanism in mm, serialize Y-up GLB and VRM with shared motion."""
import sys, json, math
from pathlib import Path
from collections import defaultdict
from copy import deepcopy
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from math import pi, sin,cos, radians,sqrt
here=Path(__file__).resolve().parent
W=here.parent
sys.path[:0]=[str(W/'72TS-ArmoredVRM-r07'),str(W/'72TS-BodyDock-r10')]
import h_rig as h,armored as ar
import shell
T=np.minimum(np.arange(601),600-np.arange(601))
def phase(a,b):
    x=np.clip((T-a)/(b-a),0,1)
    return x*x*(3-2*x)
def quat(axis,deg):
    return euler(axis,deg).as_quat()
def euler(axis,deg,degrees=True):
    return Rot.from_euler(axis,np.asarray(deg)[...,None],degrees=degrees)
def tr(x=0,y=0,z=0):
    return np.stack(np.broadcast_arrays(x,y,z),-1)
def save(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    ar.save(path,data)
def dump(path,data):
    save(path,(json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
white='IS TS White';silver='IS TS Silver';gold='IS TS Gold bright';pink='IS TS Sakura'
dark='IS TS dark alloy';steel='IS TS satin alloy';red='IS TS Red';lamp='IS TS Lamp'

class Scene:
    def __init__(self,k,ball):
        self.k=k
        src=ar.carrier(k)
        assert h.sha(src)==ar.PINS[k]
        self.src,self.raw=h.unpack(src)
        self.inputs={'rig':h.PINS[k],'H':h.sha(src),'ball':h.sha(ball)}
        ballg,raw=h.unpack(ball)
        self.ball=ballg,raw
        g=self.g=dict(asset=dict(version='2.0',generator='72TS Body Dock r11'),buffers=[{}],nodes=[],scene=0,scenes=[dict(nodes=[0])])
        self.w=h.Writer(g)
        del g['skins']
        g['materials']=deepcopy(ballg['materials'][:17])
        assert len(g['materials'])==17 and g['materials'][16]['name']=='Serial'
        g['materials']+=deepcopy(self.src['materials'][17:17+len(h.exterior(k,h.unpack(h.base(k))[0])['materials'])])
        for key in ('samplers','textures','images'):g[key]=deepcopy(ballg[key])
        for im in g['images']:
            v=ballg['bufferViews'][im['bufferView']]
            off=v.get('byteOffset',0)
            im['bufferView']=self.w.blob(raw[off:off+v['byteLength']])
        self.ma={m['name']:i for i,m in enumerate(g['materials'])}
        self.data=defaultdict(lambda:defaultdict(list))
        self.nodes={};self.tracks={}
        root=self.src['nodes'][0]
        self.H=root['translation'][1]*1000
        self.node('H',None,np.array(root['translation'])*1000,root['rotation'])
        self.drop=100*phase(28,83) if k=='4030' else T*0
        self.node('Dock__Body','H',tr(z=-self.drop))
    def node(self,n,parent='Dock__Body',p=None,q=None,step=False):
        assert n not in self.nodes
        ix=len(self.g['nodes']);self.nodes[n]=ix
        d={'name':n}
        self.g['nodes'].append(d)
        if parent:self.g['nodes'][self.nodes[parent]].setdefault('children',[]).append(ix)
        for name,a in [('translation',p),('rotation',q)]:
            if a is None:continue
            a=np.asarray(a,float)
            if name=='translation':a=a*.001
            if a.ndim==2:
                assert len(a)==601 and np.allclose(a,a[::-1],atol=1e-8)
                if np.max(np.ptp(a,0))>1e-10:self.tracks[n,name]=(a,'STEP' if step else 'LINEAR')
                a=a[0]
            d[name]=a.tolist()
        return n
    def add(self,n,mat,v,f=None,uv=None):
        assert n in self.nodes,n
        if isinstance(mat,str):mat=self.ma[mat]
        v=np.asarray(v,float)
        if f is None:
            v=v.reshape(-1,3);f=np.arange(len(v)).reshape(-1,3)
        self.data[n][mat].append((v,np.asarray(f,dtype=np.int64),uv))
    def finish(self):
        g,w=self.g,self.w
        for n,mats in self.data.items():
            parts=[]
            for ma,items in mats.items():
                vs,fs,uv=zip(*items)
                v=(np.vstack(vs)*.001).astype('f')
                f=np.vstack([a+i for a,i in zip(fs,np.cumsum([0]+list(map(len,vs))))])
                f=f[~h.collapsed(v,f)]
                if not len(f):continue
                used=np.zeros(len(v),bool);used[f.ravel()]=True
                f=(np.cumsum(used)-1)[f]
                v=v[used]
                attrs=dict(POSITION=v,NORMAL=h.normals(v.astype(float),f))
                if any(x is not None for x in uv):
                    attrs['TEXCOORD_0']=np.vstack(uv)[used]
                parts.append(w.primitive(ma,attrs,f))
            assert parts,n
            g['nodes'][self.nodes[n]]['mesh']=len(g['meshes'])
            g['meshes'].append(dict(name=n,primitives=parts))
        clip(w,self.nodes,self.tracks)
        return h.pack(g,w.b)

def clip(w,lookup,tracks):
    time=w.acc((np.arange(601)/24)[:,None],bounds=True)
    anim=dict(name='CoreDeploy',channels=[],samplers=[])
    for (n,name),(a,mode) in tracks.items():
        anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=lookup[n],path=name)))
        anim['samplers'].append(dict(input=time,output=w.acc(a),interpolation=mode))
    w.g['animations']=[anim]

def vrm(k,path,dst):
    """Rebuild the H rigid skin with only retained faces, keeping the original H joint palette."""
    d,b=h.unpack(path)
    base=h.base(k)
    old,raw=h.unpack(base)
    g=h.exterior(k,old)
    w=h.Writer(g)
    ids=h.names(g)
    seat=len(g['nodes'])
    g['nodes'][ids[k+'_Core_1']].setdefault('children',[]).append(seat)
    g['nodes'].append(dict(name='TS350_Seat',rotation=d['nodes'][0]['rotation'],children=[]))
    mapping={0:seat};moving=[]
    for j,n in enumerate(d['nodes'][1:],1):
        if n['name'].startswith(k+'_'):continue
        mapping[j]=len(g['nodes'])
        item=deepcopy(n)
        if 'mesh' in item:moving.append(j);del item['mesh']
        g['nodes'].append(item)
    for j,i in mapping.items():
        children=[mapping[y] for y in d['nodes'][j].get('children',[]) if y in mapping]
        if children:g['nodes'][i]['children']=children
        else:g['nodes'][i].pop('children',None)
    mats={17+i:i for i in range(len(g['materials']))}
    for ma,m in enumerate(d['materials']):
        if ma not in mats:
            mats[ma]=len(g['materials']);g['materials'].append(deepcopy(m))
        else:assert g['materials'][mats[ma]]['name']==m['name']
    for key in ('samplers','textures','images'):g[key]=deepcopy(d[key])
    for im in g['images']:
        v=d['bufferViews'][im['bufferView']];off=v.get('byteOffset',0)
        im['bufferView']=w.blob(b[off:off+v['byteLength']])
    skin=deepcopy(old['skins'][0]);groups=defaultdict(list)
    W0=h.world(d);lost=0
    for i,n in enumerate(d['nodes']):
        if not n['name'].startswith(k+'_'):continue
        joint=skin['joints'].index(ids[n['name']])
        A=W0[i]
        for v,f,p in h.mesh(d,b,n):
            pos=(v.astype(float)@A[:3,:3].T+A[:3,3]).astype('f')
            bad=h.collapsed(pos,f);lost+=int(bad.sum());f=f[~bad]
            if not len(f):continue
            ix=np.unique(f);f=np.searchsorted(ix,f);pos=pos[ix]
            groups[mats[p['material']]].append((pos,f,joint))
    primitives=[]
    for ma,items in sorted(groups.items()):
        points,faces,bones=zip(*items)
        lengths=list(map(len,points))
        j=np.zeros((sum(lengths),4),'H');j[:,0]=np.repeat(bones,lengths)
        weights=np.zeros(j.shape,'f');weights[:,0]=1
        pts=np.vstack(points)
        f=np.vstack([idx.astype('int64')+i for idx,i in zip(faces,np.cumsum([0]+lengths))])
        primitives.append(w.primitive(ma,dict(POSITION=pts,NORMAL=h.normals(pts.astype(float),f),JOINTS_0=j,WEIGHTS_0=weights),f))
    skin['inverseBindMatrices']=w.copyacc(old,raw,skin['inverseBindMatrices'])
    g['skins'].append(skin)
    g['meshes'].append(dict(name='72TS'+k,primitives=primitives))
    class Counts(dict):
        def __setitem__(self,key,value):
            if key in self:value={x:v+self[key][x] for x,v in value.items()}
            super().__setitem__(key,value)
    dropped=Counts()
    batches=h.mechanism(k,d,b,w,mapping,moving,mats,dropped)
    tracks=h.paths(d,b)
    channels={}
    for (n,key),(t,v,m) in tracks.items():
        if n=='Dock__Body':
            assert key=='translation'
            n='hips';v=v.astype(float)@h.C+g['nodes'][ids[n]]['translation']
        elif n==k+'_Blade_3':
            # Orbit about the core centre. Blade 3 keeps its original weapon-cycle joint.
            anchor=h.world(g)[ids[n],:3,3]-W0[0,:3,3]
            rot=h.mat(v.astype(float))
            R=h.C.T@rot@h.C
            channels[n,'translation']=(R@anchor-anchor+g['nodes'][ids[n]]['translation'],m)
            v=Rot.from_matrix(R).as_quat()
        channels[n,key]=(v,m)
    clip(w,h.names(g),channels)
    action,=[deepcopy(a) for a in old['animations'] if a['name']=='cycle']
    cache={}
    for s in action['samplers']:
        for key in ('input','output'):
            if s[key] not in cache:cache[s[key]]=w.copyacc(old,raw,s[key])
            s[key]=cache[s[key]]
    g['animations'].append(action)
    g['nodes'][seat]['extras']=dict(clip='CoreDeploy',fps=24,end=600,source=h.sha(path))
    g['asset']['generator']='72TS Body Dock r11'
    g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-r11'+('-proxy' if k=='4060' else '')
    assert len(h.names(g))==len(g['nodes'])
    assert h.count(g)+lost+sum(v['total']for v in dropped.values())==h.count(d),(h.count(d),h.count(g),lost,dropped)
    save(dst,h.pack(g,w.b))
    files={}
    for key in ('cycle','lights'):
        src=base.with_name(base.name.replace('WIP.vrm',key+'.json'))
        save(dst.parent/src.name,src.read_bytes());files[src.name]=h.sha(src)
    return dict(vrm=h.sha(dst),triangles=h.count(g),skinBatches=batches,collapsedH=lost,collapsed=dropped,
                nodes=len(g['nodes']),tracks=len(channels),files=files)
