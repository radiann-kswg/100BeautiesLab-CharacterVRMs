"""Bind the delivered 4060 closed core. Preserve r11b as the comparison specimen."""
import sys
from pathlib import Path
hereC=Path(__file__).resolve().parent
B=hereC.parent/'72TS4060-BodyDock-r11b'
sys.path.insert(0,str(B))
from revise import *
PEER='72TS4060-Armor-r11'
PIN='9f24b01e1330764af290f3f2508106091f219cb0bfb34f5ce3bc63a8c4ecb9f1'
CORE='Transfer__Core'

def payload(S,node):
    g,b=S.ball
    world=h.world(g)
    # Verify that the default pose is exactly the closed pose of the first key.
    ids=h.names(g)
    for (n,k),(t,v,m) in h.paths(g,b).items():
        assert m=='STEP' and np.allclose(g['nodes'][ids[n]][k],v[0],atol=1e-6),n
    verts=[]
    serial=[]
    for i,item in enumerate(g['nodes']):
        if 'mesh' not in item:continue
        M=h.C@world[i,:3]
        for v,f,p in h.mesh(g,b,item):
            p0=(v.astype(float)@M[:,:3].T+M[:,3])*1000-[0,0,174.7]
            uv=p['attributes'].get('TEXCOORD_0')
            if p['material']==16:
                assert uv is not None
                serial.append((item['name'],len(f)))
            S.add(node,p['material'],p0,f,None if uv is None else h.array(g,b,uv))
            verts.append(p0)
    assert serial==[('Armor__Coil07',440)],serial
    # For each grounded key, raise or lower by the measured vertical support.
    points=np.vstack(verts)
    motion=S.tracks[node,'translation'][0]
    rot=Rot.from_quat(S.tracks[node,'rotation'][0]).as_matrix()
    for t in range(265,286):
        support=-(points@rot[t,2]).min()
        motion[np.minimum(T,285)==t,2]=(support-S.H)/1000
        if t==265:
            # Continue on the same ramp tangent to the new touchdown height.
            shift=(174.9-support)/math.tan(ramp4060.A)
            assert abs(shift)<5
            motion[T==t,1]+=shift/1000
            print('landing at 265: support, correction',support,shift,flush=True)
    assert abs(support-174.7)<.001
    assert len(g['meshes'])==992 and h.count(g)==209268
    return dict(meshes=len(g['meshes']),triangles=h.count(g),serial=serial)

def check_ground(folder):
    g,b=h.unpack(folder/'dock.glb')
    a=poses(g,b);idx=h.names(g)[CORE]
    points=np.vstack([p for p,f,m in h.mesh(g,b,g['nodes'][idx])]).astype(float)
    frames=np.arange(264,286)
    Q=a(idx)[frames]
    height=(np.min(Q[:,1,:3]@points.T,axis=1)+Q[:,1,3])*1000
    assert np.max(abs(height[1:]))<.001 and height[0]>0
    assert np.allclose(a(idx)[285:316],a(idx)[285])
    dump(folder/'landing.json',dict(frames=frames.tolist(),minZmm=height.tolist(),
         centerZmm=(Q[:,1,3]*1000).tolist(),centerYmm=(-Q[:,2,3]*1000).tolist()))
    print('floor',height,flush=True)

def integrate(out):
    src=W/PEER/(PEER+'.glb')
    if not src.exists():src=Path('.cache/72TS-VRM-r11/peer-0f587fd4')/PEER/src.name
    assert h.sha(src)==PIN and h.sha(original)==BASE
    S=Scene(K,src)
    S.inputs['baseDock']=BASE
    S.g['asset']['generator']='72TS4060 Body Dock r11c'
    armor(S)
    details={}
    ramp4060.door(S,lambda s,n:details.update(payload(s,n)))
    folder=out/K
    path=folder/'dock.glb'
    save(path,S.finish())
    name='72TS4060-Armored-WIP.vrm'
    tmp=out/'binding'/name
    info=vrm(K,path,tmp)
    g,b=h.unpack(tmp)
    g['asset']['generator']=S.g['asset']['generator']
    g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-r11c'
    save(folder/name,h.pack(g,bytearray(b)))
    for file in info['files']:save(folder/file,(tmp.parent/file).read_bytes())
    info.update(vrm=h.sha(folder/name),glb=h.sha(path),inputs=S.inputs,stage='r11',closed=details,
                ballSource=PEER+'/'+src.name)
    dump(folder/'build.json',info)
    print('H',info['vrm'],info['glb'],flush=True)
    verify(K,out,out)
    geometry(folder,real=True)
    check_ground(folder)
if __name__=='__main__':integrate(Path(sys.argv[1]))

