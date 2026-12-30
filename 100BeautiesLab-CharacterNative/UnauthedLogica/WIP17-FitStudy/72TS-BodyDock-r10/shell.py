"""Extract the real H exterior. All calculations use millimetres, z up, +y aft."""
import sys,json
from pathlib import Path
import numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
from scipy.spatial.transform import Rotation
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'72TS-ArmoredVRM-r07'))
import h_rig as h,armored as ar

def pieces(v,f):
    u,ii=np.unique(v.round(4),axis=0,return_inverse=True)
    idx=ii.reshape(-1)[f]
    edges=coo_matrix((np.ones(idx.size),(idx.ravel(),idx[:,[1,2,0]].ravel())),(len(u),len(u)))
    _,lab=connected_components(edges,directed=False)
    comp=lab[idx[:,0]]
    for i in np.unique(comp):
        yield v[f[comp==i]]

def rotate(p,angle):
    return p@Rotation.from_euler('z',angle,degrees=True).as_matrix().T

def leg(p,n,drop):
    # Keep the original bars rigid. Open the X and move the upper and lower
    # ends along their shoes. This is a pose study, not an IK solution.
    l,r=p.min((0,1)),p.max((0,1))
    c=(l+r)*.5
    radial=np.array([np.sign(c[0])*276,np.sign(c[1]+40)*353,0.])
    radial/=np.linalg.norm(radial)
    push=60*radial
    if n.startswith('Hip'):return p+push
    if n.startswith('TS_sole'):return p+push+[0,0,drop]
    if (r-l)[2]>390:
        axes=np.linalg.eigh(np.cov((p-c).reshape(-1,3).T))[1]
        axis=axes[:,-1]
        if axis[2]<0:axis=-axis
        normal=np.cross([0,0,1],axis);normal/=np.linalg.norm(normal)
        # 500 mm actual vertical pivot span in the source, 400 mm when lowered.
        angle=np.arccos(axis[2]*(500-drop)/500)-np.arccos(axis[2])
        rotation=Rotation.from_rotvec(angle*normal).as_matrix()
        # Additional displacement makes room for the longer projected lower links.
        return (p-c)@rotation.T+c+push+[0,0,drop*.5]
    f=np.clip((-c[2]-254)/500,0,1)
    if -655<c[2]<-410:f=.5
    return p+push+[0,0,f*drop]

def assemble(k,out):
    src=ar.carrier(k)
    assert h.sha(src)==ar.PINS[k]
    d,b=h.unpack(src)
    H=d['nodes'][0]['translation'][1]*1000
    materials={m['name']:m['pbrMetallicRoughness']['baseColorFactor'][:3] for m in d['materials']}
    out.mkdir(exist_ok=True,parents=True)
    sets=[{} for _ in range(3)]
    changed=[]
    for n in d['nodes']:
        if not n['name'].startswith(k+'_') or 'mesh' not in n:continue
        name=n['name'][5:]
        if name.startswith('Door_'):continue
        assert not n.get('rotation') and not n.get('translation')
        for v,f,pr in h.mesh(d,b,n):
            mat=d['materials'][pr['material']]['name']
            v=v.astype(float)*1000
            separate=k=='4030' and name.startswith(('Hip_','Scissor_1','Scissor_3','TS_sole','TS_deck','TS_base'))
            for p in pieces(v,f) if separate else [v[f]]:
                lo,hi=p.min((0,1)),p.max((0,1))
                c=(lo+hi)/2
                part=name
                if k=='4030' and (name=='TS_base_1' or (name=='TS_deck_1' and abs(c[0])<5 and abs(c[1])<5 and -216<c[2]<-200)):
                    changed.append([name,mat,len(p)])
                    continue
                moving=k=='4030' and (name.startswith(('Hip','TS_sole')) or name in ('Scissor_1','Scissor_3') or (name=='TS_deck_1' and c[2]<-240))
                for j,scene in enumerate(sets):
                    q=p
                    drop=(0,100,100)[j] if k=='4030' else 0
                    if moving and j:q=leg(p,name,drop)
                    if k=='4052' and j and name=='Blade_3':
                        q=rotate(p,45)
                    if k=='4052' and j and name=='TS_leaf_2':
                        rear=p[:,:,1]>p[:,:,0]
                        assert (rear==rear[:,:1]).all()
                        q=p.copy()
                        q[rear[:,0]]=rotate(p[rear[:,0]],45)
                    q=q+[0,0,H-drop]
                    scene.setdefault(part+'@'+mat,[]).append(q)
    print(k,'replaced floor',changed,flush=True)
    for j,scene in enumerate(sets,7):
        np.savez(out/f'{j:02d}.npz',**{name:np.vstack(data).astype('f') for name,data in scene.items()})
    info=dict(source=str(src.relative_to(here.parent)),sha=h.sha(src),height=H,colors=materials,removed=changed)
    (out/'h.json').write_text(json.dumps(info,indent=2),encoding='utf8')
if __name__=='__main__':
    for k in sys.argv[2:]:assemble(k,Path(sys.argv[1])/k)

