"""Densify only the runner tracks. Use the saved, quantized r11d surface and transforms."""
import sys
from pathlib import Path
from scipy.spatial.transform import Slerp
D=Path(__file__).resolve().parent.parent/'72TS4060-BodyDock-r11d'
sys.path.insert(0,str(D))
from support import *

PARENT=D/K
GLB='dock.glb'
VRM='72TS4060-Armored-WIP.vrm'
REF=W/'72TS-Path-r11d/4060-f2469e5f.csv'
GLBSHA='f2469e5fbb715e0435ebf5e27a880c4f0b83204af54605397bb895c8746469c6'
VRMSHA='82ed3f8009340ab1013731f044b676fe464c01141d165540e2f8ff3acc8f32c8'
DIV=128
START=150
END=265
F=np.arange(START*DIV,END*DIV+1)/DIV
PAD=[(support(s),'translation') for s in SIDES]

def sample(g,b):
    idx=h.names(g);world=poses(g,b);paths=h.paths(g,b)
    def triangles(n):
        return np.vstack([p[f] for p,f,m in h.mesh(g,b,g['nodes'][idx[n]])]).astype(float)*1000
    rel=np.linalg.inv(world(idx[LEAF]))@world(idx[CORE])
    assert np.max(abs(world(idx[LEAF])[START:END+1]-world(idx[LEAF])[START]))<1e-8
    keys=np.arange(START,END+1)
    rotations=Slerp(keys,Rot.from_matrix(rel[keys,:3,:3]))(F).as_matrix()
    offset=np.stack([np.interp(F,keys,rel[keys,i,3]*1000) for i in range(3)],axis=1)
    assert abs(rotations[:,0]-[-1,0,0]).max()<1e-7 and abs(offset[:,0]).max()<1e-6
    core=triangles(CORE)
    targets=[]
    for s,key in zip(SIDES,PAD):
        v=triangles(key[0]);assert len(v)==12
        x0,y0,z0=v.min((0,1));x1,y1,z1=v.max((0,1))
        edges=clip_band(core,-x1,-x0)
        # Discard edges wholly inside a circle that cannot reach the plane.
        # In YZ the nearest point of the original runner is about 130 mm away.
        bound=np.hypot(y0-offset[:,1],np.clip(offset[:,2],z0,z1)-offset[:,2]).min()
        assert bound>128
        edges=edges[np.max(np.sum(edges[:,:,1:]**2,axis=2),axis=1)>(bound-1)**2]
        assert len(edges)>0
        exact=np.array([y0-height(edges,r,p,z0,z1) for r,p in zip(rotations,offset)])
        assert np.isfinite(exact).all() and exact.max()<.8 and exact.min()>0
        # At entry regulate the approach, keeping the previous rest and key values.
        raw=-1000*paths[key][1][:,1].astype(float)
        goal=exact.copy()
        goal[:DIV]=np.minimum(goal[:DIV]-.00003,np.interp(F[:DIV],keys,raw[keys]))
        assert abs(goal[::DIV]-raw[keys]).max()<1e-5
        goal[::DIV]=raw[keys]
        print('support',s,'edges',len(edges),'travel',goal.min(),goal.max(),flush=True)
        targets.append(goal)
    return np.stack(targets,axis=1)

def pick(goal):
    # Keep every quarter frame, then split on the largest residual on either rail.
    step=DIV//4
    keep=set(range(0,len(F),step))
    stack=[(a,a+step) for a in range(0,len(F)-1,step)]
    while stack:
        a,b=stack.pop()
        if b-a<2:continue
        line=goal[a]+(goal[b]-goal[a])*np.arange(1,b-a)[:,None]/(b-a)
        err=np.max(abs(line-goal[a+1:b]),axis=1)
        if err.max()>.00012:
            k=a+1+int(err.argmax())
            keep.add(k);stack.extend([(a,k),(k,b)])
    return np.array(sorted(keep))

def packet(paths,goal,ix):
    old=paths[PAD[0]][0]
    frame=np.r_[np.arange(START),F[ix],np.arange(END+1,301)]
    frame=np.r_[frame,600-frame[-2::-1]]
    t=np.interp(frame,np.arange(601),old).astype('<f4')
    assert np.all(t[1:]>t[:-1])
    data={}
    for side,key in enumerate(PAD):
        prior=paths[key][1]
        v=np.zeros((len(frame),3),'<f4')
        v[:len(frame)//2+1,1]=np.r_[prior[:START,1],goal[ix,side]*-.001,prior[END+1:301,1]]
        v[len(frame)//2+1:]=v[len(frame)//2-1::-1]
        assert np.array_equal(v[np.searchsorted(t,old)],prior)
        data[key]=v
    return t,data

def write_variant(path,t,data,dst,glb=None):
    # Resize the two existing VEC3 views. Original sampler times remain shared
    # by all other tracks. Both runners use the same new SCALAR time accessor.
    g,b=h.unpack(path);a=g['animations'][0]
    replacements={}
    for ch in a['channels']:
        target=ch['target']
        key=(g['nodes'][target['node']]['name'],target['path'])
        if key not in data:continue
        sampler=a['samplers'][ch['sampler']]
        sampler['input']=len(g['accessors'])
        ac=g['accessors'][sampler['output']]
        assert ac['type']=='VEC3' and ac['count']==601
        ac['count']=len(t)
        replacements[ac['bufferView']]=data[key].tobytes()
    assert len(replacements)==2
    body=bytearray()
    for i,view in enumerate(g['bufferViews']):
        pos=view.get('byteOffset',0)
        parts=replacements.get(i,b[pos:pos+view['byteLength']])
        body.extend(bytes(-len(body)%4))
        view.update(byteOffset=len(body),byteLength=len(parts));body.extend(parts)
    body.extend(bytes(-len(body)%4))
    g['accessors'].append(dict(bufferView=len(g['bufferViews']),componentType=5126,
        count=len(t),type='SCALAR',min=[0.],max=[25.]))
    g['bufferViews'].append(dict(buffer=0,byteOffset=len(body),byteLength=t.nbytes))
    body.extend(t.tobytes())
    g['asset']['generator']='72TS4060 Body Dock r11e'
    if glb is not None:
        g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-r11e'
        g['nodes'][h.names(g)['TS350_Seat']]['extras']['source']=glb
    save(dst,h.pack(g,body))


def readback(name,dest,goal):
    old,raw=h.unpack(PARENT/name)
    g,b=h.unpack(dest/name)
    assert old['meshes']==g['meshes'] and old.get('skins')==g.get('skins')
    original=h.paths(dict(old,animations=old['animations'][:1]),raw)
    actual=h.paths(dict(g,animations=g['animations'][:1]),b)
    assert original.keys()==actual.keys()
    changed=[]
    for i,x in enumerate(old['bufferViews']):
        y=g['bufferViews'][i]
        def block(v,u):
            p=v.get('byteOffset',0)
            return u[p:p+v['byteLength']]
        if block(x,raw)!=block(y,b):changed.append(i)
    assert len(changed)==2
    assert len(g['bufferViews'])==len(old['bufferViews'])+1
    fx=np.arange(601)
    for key,(t,v,m) in original.items():
        tm,val,mode=actual[key]
        assert mode==m
        if key not in PAD:
            assert np.array_equal(tm,t) and np.array_equal(val,v)
        else:
            assert np.array_equal(tm[np.searchsorted(tm,t)],t)
            assert np.array_equal(val[np.searchsorted(tm,t)],v)
            assert np.array_equal(val,val[::-1])
    assert g['animations'][1:]==old['animations'][1:]
    ref=list(csv.DictReader(REF.open(encoding='utf-8-sig')))
    def distances(which,frame):
        sampleT=np.interp(frame,fx,actual[CORE,'translation'][0])
        s,v,m=actual[PAD[which]]
        return -1000*np.interp(sampleT,s,v[:,1])
    out={}
    for side,which in enumerate(SIDES):
        max_delta=max(float(abs(distances(side,t)-goal[:,side]).max()) for t in [F,600-F])
        checks=[]
        for row in ref:
            f=float(row['frame'])
            if int(row['side'])!=which or not (151<=f<=265):continue
            for t in [f,600-f]:
                checks.append(float(row['first_touch'])-distances(side,t))
        assert len(checks)==914 and max(map(abs,checks))<.0001
        assert max_delta<.0002,max_delta
        out[support(which)]=dict(denseMaxMm=max_delta,probeMinMm=float(min(checks)),
            probeMaxMm=float(max(checks)),probeSamples=len(checks))
    return out

def main(folder):
    assert h.sha(PARENT/GLB)==GLBSHA and h.sha(PARENT/VRM)==VRMSHA
    g,b=h.unpack(PARENT/GLB)
    goal=sample(g,b)
    ix=pick(goal)
    t,data=packet(h.paths(g,b),goal,ix)
    dest=folder/K
    write_variant(PARENT/GLB,t,data,dest/GLB)
    write_variant(PARENT/VRM,t,data,dest/VRM,h.sha(dest/GLB))
    info=h.read(PARENT/'build.json')
    info['inputs'].update(r11d=GLBSHA,r11dVrm=VRMSHA,gpuProbe=h.sha(REF))
    info.update(glb=h.sha(dest/GLB),vrm=h.sha(dest/VRM),supportKeys=len(t))
    for n in [*info['files'],'stroke.csv']:
        save(dest/n,(PARENT/n).read_bytes())
    dump(dest/'build.json',info)
    audit={n:readback(n,dest,goal) for n in [GLB,VRM]}
    assert audit[GLB]==audit[VRM]
    dump(dest/'verify.json',dict(glb=info['glb'],vrm=info['vrm'],originalFrames=601,
        supportKeys=len(t),unchangedTracks=38,division=DIV,checks=audit))
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['seconds','negative_x_mm','positive_x_mm'])
    for sec,l,r in zip(t,data[PAD[0]],data[PAD[1]]):
        writer.writerow([float(sec),-float(l[1])*1000,-float(r[1])*1000])
    save(dest/'subkeys.csv',stream.getvalue().encode())
    print(info['glb'],info['vrm'],len(t),audit[VRM],flush=True)
if __name__=='__main__':main(Path(sys.argv[1]))

