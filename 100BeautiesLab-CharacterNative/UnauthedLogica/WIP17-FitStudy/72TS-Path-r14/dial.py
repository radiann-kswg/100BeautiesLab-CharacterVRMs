"""Read letters in the local UV chart; carry the chart through the stored rigid transforms."""
import hashlib
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
W=HERE.parent
sys.path.insert(0,str(W/'72TS-ArmoredVRM-r07'))
import h_rig as h

DIAL='Dial__Serial'
CROWN='Armor__Crown'
CORE='Transfer__Core'
CLOSED=np.eye(3)
STANDING=np.array([[-1.,0,0],[0,0,1],[0,1,0]])

def extract(file,bone):
    g,b=h.unpack(file)
    nodes=h.names(g)
    i=nodes[bone]
    m,=[i for i,v in enumerate(g['materials']) if v['name']=='Serial']
    tex=g['materials'][m]['pbrMetallicRoughness']['baseColorTexture']
    assert not tex.get('texCoord') and not tex.get('extensions')
    image=g['images'][g['textures'][tex['index']]['source']]
    view=g['bufferViews'][image['bufferView']]
    a=view.get('byteOffset',0)
    sha=hashlib.sha256(b[a:a+view['byteLength']]).hexdigest()
    parts=[]
    for n in g['nodes']:
        if 'mesh' not in n:continue
        for p in g['meshes'][n['mesh']]['primitives']:
            if p['material']!=m:continue
            attrs=p['attributes']
            v=h.array(g,b,attrs['POSITION']).astype(float)
            f=h.array(g,b,p['indices']).reshape(-1,3)
            uv=h.array(g,b,attrs['TEXCOORD_0']).astype(float)
            if 'skin' in n:
                s=g['skins'][n['skin']]
                j=s['joints'].index(i)
                assert (h.array(g,b,attrs['JOINTS_0'])[f,0]==j).all()
                assert (h.array(g,b,attrs['WEIGHTS_0'])[f]==[1,0,0,0]).all()
                inv=h.array(g,b,s['inverseBindMatrices'])[j].reshape(4,4).T.astype(float)
                v=v@inv[:3,:3].T+inv[:3,3]
            else:assert n['name']==bone
            parts.append((v*1000,f,uv))
    (v,f,uv),=parts
    assert len(f)==4752
    return g,b,v,f,uv,sha

def axes(v,f,uv):
    # Locate four chart points on actual triangles. Exclude triangles where
    # clamping has flattened the unprinted area of the texture.
    a,b,c=uv[f].transpose(1,0,2)
    p,q=(b-a).T
    r,s=(c-a).T
    det=p*s-r*q
    ok=(abs(det)>1e-12)&(uv[f,1].min(1)>.624)&(uv[f,1].max(1)<.899)
    def point(u,w):
        x,y=([.5+u,.716145814-w]-a).T
        t=(x*s-y*r)/np.where(ok,det,1)
        z=(y*p-x*q)/np.where(ok,det,1)
        j=np.flatnonzero(ok&(t>=-1e-7)&(z>=-1e-7)&(t+z<=1.0000001))[0]
        return [1-t[j]-z[j],t[j],z[j]]@v[f[j]]
    right=point(.20,0)-point(-.20,0)
    up=point(0,.045)-point(0,-.045)
    assert abs(np.linalg.norm(right)-74)<.001 and abs(np.linalg.norm(up)-16.65)<.001
    basis=np.stack([right,up,np.cross(right,up)])
    return basis/np.linalg.norm(basis,axis=1)[:,None]

def symmetry(g,b,v,f,rot):
    # Index by radial row and polar sector, independently of face ordering.
    rad=np.linalg.norm(v[:,:2],axis=1)
    _,row=np.unique(rad.round(2),return_inverse=True)
    az=np.arctan2(v[:,1],v[:,0])*72/np.pi
    sector=np.rint(az).astype(int)
    assert np.array_equal(np.bincount(row),[1]+[144]*17)
    code=lambda j:np.where(row>0,(row-1)*144+1+(sector+j)%144,0)
    base=code(0)
    assert len(np.unique(base))==len(v)
    inv=np.argsort(base)
    def topology(index):
        a=index[f].astype(np.int64)
        i=np.argmin(a,axis=1)
        return np.sort((np.take_along_axis(a,(i[:,None]+np.arange(3))%3,axis=1)@np.array([10**8,10**4,1])))
    source=topology(base)
    rim=row==17
    fixed=np.vstack([p for p,ix,_ in h.mesh(g,b,g['nodes'][h.names(g)[CROWN]])]).astype(float)*1000
    assert set(map(tuple,v[rim])).issubset(set(map(tuple,fixed)))
    pitch=np.rint(np.arctan2(rot[:,1,0],rot[:,0,0])*72/np.pi).astype(int)%144
    assert pitch.min()==0 and pitch.max()==72
    err=seam=0.
    for j in np.unique(pitch):
        dest=code(j)
        assert np.array_equal(source,topology(dest))
        ids=np.flatnonzero(pitch==j)
        for i in ids:
            d=np.linalg.norm(v@rot[i].T-v[inv[dest]],axis=1)
            err=max(err,float(d.max()))
            seam=max(seam,float(d[rim].max()))
    assert err<.0001
    return dict(steps=len(rot),orientations=len(np.unique(pitch)),max_shift_deg=float(pitch.max()*2.5),
                error_mm=err,rim_vertices=int(rim.sum()),rim_mm=seam)

def probe(file,ref=None):
    bone=DIAL if ref is not None else CROWN
    g,b,v,f,uv,sha=extract(file,bone)
    chart=axes(v,f,uv)
    paths=h.paths(g,b)
    times=np.unique(np.concatenate([t for t,x,m in paths.values()]))
    assert len(times)==237 and all(m=='STEP' for t,x,m in paths.values())
    def at(name,key):
        t,a,m=paths[name,key]
        return a[np.maximum(0,np.searchsorted(t,times,'right')-1)].astype(float)
    i=h.names(g)[bone]
    world=h.world(g)
    parent=h.parent_of(g)[i]
    root=h.C@world[parent,:3,:3]
    assert np.max(abs(root-np.eye(3)))<1e-6
    ancestors=set()
    while True:
        ancestors.add(h.clean(g['nodes'][parent]['name']))
        if parent not in h.parent_of(g):break
        parent=h.parent_of(g)[parent]
    assert not any(n in ancestors for n,key in paths)
    r=root@h.mat(at(bone,'rotation'))
    basis=chart@r.transpose(0,2,1)
    rest=chart@(h.C@world[i,:3,:3]).T
    pose=basis[np.searchsorted(times,[0,4.25,8.5],'right')-1]
    standing=STANDING if ref else STANDING*np.array([[-1],[-1],[1]])
    expected=np.stack([CLOSED,standing,CLOSED])
    assert abs(pose-expected).max()<1e-5,pose
    assert abs(rest-(standing if file.suffix=='.vrm' else CLOSED)).max()<1e-5,rest
    info=dict(sha=h.sha(file),atlas=sha,faces=len(f),default_axes=rest.tolist(),axes=pose.tolist())
    if ref:
        ref_info,verts,tex,old_paths=ref
        assert ref_info['atlas']==sha and np.array_equal(uv[f],tex)
        err=float(abs(v[f]-verts).max())
        assert err<.001,err
        info['local_mm']=err
        assert paths.keys()==old_paths.keys()|{(DIAL,'translation'),(DIAL,'rotation')}
        for k in old_paths:
            assert all(np.array_equal(x,y) for x,y in zip(paths[k],old_paths[k])),k
        assert np.array_equal(at(CROWN,'translation'),at(DIAL,'translation'))
        if file.suffix=='.glb':
            rel=h.mat(at(CROWN,'rotation')).transpose(0,2,1)@r
            info['symmetry']=symmetry(g,b,v,f,rel)
    return info,v[f],uv[f],paths

def normal(k):
    old=W/'72TS-Smooth-r13'/k
    new=W/'72TS-Serial-r14'/k
    prev=probe(old/'CoreDeploy.glb')
    state=probe(new/'CoreDeploy.glb',prev)
    skin=probe(new/f'72TS{k}-Normal-r14-WIP.vrm',prev)
    old_axes=prev[0]['axes']
    g,b,v,f,uv,sha=extract(new/'ball.glb',DIAL)
    assert sha==prev[0]['atlas'] and np.array_equal(uv[f],prev[2])
    world=h.C@h.world(g)[h.names(g)[DIAL],:3]
    closed=v[f]@world[:,:3].T+1000*world[:,3]-[0,0,174.7]
    assert abs(axes(v,f,uv)@world[:,:3].T-CLOSED).max()<1e-5
    return dict(old=prev[0],motion=state[0],vrm=skin[0],ball=h.sha(new/'ball.glb')), (closed,uv[f],sha)

def match(file,ref):
    g,b,v,f,uv,sha=extract(file,CORE)
    assert sha==ref[2] and np.array_equal(uv[f],ref[1])
    err=float(abs(v[f]-ref[0]).max())
    assert err<.001,err
    frame=axes(v,f,uv)
    assert abs(frame-CLOSED).max()<1e-5,frame
    return dict(sha=h.sha(file),closed_mm=err,axes=frame.tolist())
