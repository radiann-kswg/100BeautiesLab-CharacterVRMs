"""Read actual rigid vertices under the loaded poses on both sides of the handoff."""
from diagnose import *
import hashlib

MARK='Armor__Coil07'

def plate(path,frame):
    g,b=h.unpack(path)
    ids=h.names(g)
    armed=CORE in ids
    target=CORE if armed else MARK
    i=ids[target]
    m,=[k for k,x in enumerate(g['materials']) if x['name']=='Serial']
    tex=g['materials'][m]['pbrMetallicRoughness']['baseColorTexture']['index']
    image=g['images'][g['textures'][tex]['source']]
    view=g['bufferViews'][image['bufferView']]
    a=view.get('byteOffset',0)
    image_sha=hashlib.sha256(b[a:a+view['byteLength']]).hexdigest()
    clips=[x for x in g.get('animations',[]) if x['name']=='CoreDeploy']
    tracks=h.paths(dict(g,animations=clips),b) if clips else {}
    parents=h.parent_of(g)
    world=np.eye(4)
    j=i
    while True:
        n=g['nodes'][j]
        assert 'scale' not in n and 'matrix' not in n
        def at(key,default):
            ident=(h.clean(n['name']),key)
            if ident not in tracks:return n.get(key,default)
            t,x,motion=tracks[ident]
            index=int(np.searchsorted(t.astype(float),frame/24.,'right'))
            if motion=='STEP':return x[max(0,index-1)]
            near=int(np.argmin(abs(t.astype(float)*24-frame)))
            assert motion=='LINEAR' and abs(float(t[near])*24-frame)<.0001
            return x[near]
        local=np.eye(4)
        local[:3,:3]=h.mat(at('rotation',[0,0,0,1]))[0]
        local[:3,3]=at('translation',[0,0,0])
        world=local@world
        if j not in parents:break
        j=parents[j]
    M=h.C@world[:3]
    rot=np.diag([-1,-1,1])
    if armed:assert abs(M[:,:3]-rot).max()<1.e-6
    items=[]
    for n in g['nodes']:
        if 'mesh' not in n:continue
        for prim in g['meshes'][n['mesh']]['primitives']:
            if prim['material']!=m:continue
            f=h.array(g,b,prim['indices']).reshape(-1,3)
            attrs=prim['attributes']
            v=h.array(g,b,attrs['POSITION']).astype(float)[f]
            if 'skin' in n:
                skin=g['skins'][n['skin']]
                j=skin['joints'].index(i)
                assert (h.array(g,b,attrs['JOINTS_0'])[f,0]==j).all()
                assert (h.array(g,b,attrs['WEIGHTS_0'])[f,0]==1).all()
                inv=h.array(g,b,skin['inverseBindMatrices'])[j].reshape(4,4).T.astype(float)
                v=v@inv[:3,:3].T+inv[:3,3]
            else:assert n['name']==target
            v=(v@M[:,:3].T+M[:,3])*1000
            if not armed:v=v@rot.T+np.array(h.read(HERE/'hold.json')['origin_mm'])
            items.append((v,h.array(g,b,attrs['TEXCOORD_0'])[f]))
    (v,uv),=items
    assert len(v)==440
    return v,uv,image_sha

if __name__=='__main__':
    src=source()
    dock=W/'72TS4060-BodyDock-Lite-r13/4060/dock.glb'
    reference,texture,sha=plate(dock,300)
    errors={}
    for path,frames in [(src,[0,204]),(src.with_name('72TS4060-Normal-r12-WIP.vrm'),[0,204]),
             (W/'72TS4060-ClosedLite-r13/ball.glb',[0]),(dock,[299,301]),
             (dock.with_name('72TS4060-Armored-WIP.vrm'),[299,300,301])]:
        for frame in frames:
            v,uv,image=plate(path,frame)
            delta=float(np.linalg.norm(reference-v,axis=2).max())
            same_uv=np.array_equal(texture,uv)
            print(path.name,frame,delta,same_uv,sha==image)
            assert delta<.001 and same_uv and sha==image
            errors[path.name+'@'+str(frame)]=delta
    store('handover.json',dict(atlas=sha,serial_triangles=len(reference),same_uv=True,maximum_mm=errors))
