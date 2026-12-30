"""Independent readback of the delivered 4060 ball and its real serial plate."""
import hashlib
import numpy as np
from dock_read import h,CORE,W
from measure import query,runlength,gpu

PIN='9f24b01e1330764af290f3f2508106091f219cb0bfb34f5ce3bc63a8c4ecb9f1'


def image_sha(g,b,m):
    ref=g['materials'][m]['pbrMetallicRoughness']['baseColorTexture']['index']
    i=g['images'][g['textures'][ref]['source']]
    v=g['bufferViews'][i['bufferView']]
    a=v.get('byteOffset',0)
    return hashlib.sha256(b[a:a+v['byteLength']]).hexdigest()


def compare(d):
    folder='72TS4060-Armor-r11'
    src=W/folder/(folder+'.glb')
    if not src.exists():
        src=W.parents[2]/'.cache/72TS-VRM-r11/peer-0f587fd4'/folder/src.name
    assert h.sha(src)==PIN
    g,b=h.unpack(src)
    paths=h.paths(g,b)
    expected={}
    owners={}
    uv=[]
    assert set(g['nodes'][0]['children'])==set(range(1,len(g['nodes'])))
    for n in g['nodes'][1:]:
        name=n['name']
        def first(key,default):
            if (name,key) in paths:return paths[name,key][1][0].astype(float)
            return np.array(n.get(key,default),float)
        r=h.mat(first('rotation',[0,0,0,1])[None])[0]
        shift=first('translation',[0,0,0])*1000-[0,0,174.7]
        for v,f,p in h.mesh(g,b,n):
            m=p['material']
            t=v.astype(float)[f]@r.T*1000+shift
            expected.setdefault(m,[]).append(t)
            owners.setdefault(m,[]).extend([name]*len(t))
            if m==16:
                assert name=='Armor__Coil07'
                uv.append(h.array(g,b,p['attributes']['TEXCOORD_0'])[f])
    G,B=h.unpack(d.source)
    n=G['nodes'][h.names(G)[CORE]]
    error=0.
    face_names=[]
    for v,f,p in h.mesh(G,B,n):
        m=p['material']
        source=np.vstack(expected.pop(m))
        actual=v[f].astype(float)*1000
        assert actual.shape==source.shape,(m,len(actual),len(source))
        error=max(error,float(abs(actual-source).max()))
        face_names+=owners[m]
        if m==16:
            assert np.array_equal(h.array(G,B,p['attributes']['TEXCOORD_0'])[f],np.vstack(uv))
            serial=actual
    img=image_sha(g,b,16)
    assert not expected and img==image_sha(G,B,16) and len(serial)==440 and error<.001
    assert len(face_names)==len(d.tri[CORE])
    return dict(armor_sha=PIN,triangles=len(face_names),max_error=error,serial_faces=len(serial),
                texture_sha=img,uv_equal=True),np.array(face_names),serial


def contacts(d,owners):
    leaf='Ramp__Leaf'
    assert np.max(abs(d.R[CORE][:,0]-d.R[CORE][0,0]))<1.e-6
    assert np.max(abs(d.R[CORE][:,0,0]+1.))<1.e-6 and np.max(abs(d.xyz[:,0]))<.0001
    # Any material that reaches the ramp must extend past its closest radial
    # distance. Keep a 0.1 mm guard, then test the actual bounded triangles.
    tri=d.tri[CORE]
    rad=np.linalg.norm(tri,axis=2).max(1)
    result={}
    for n in [leaf,'Feed__-1_3','Feed__1_3']:
        q=d.relative(n)[:301]
        dist=query(d.tri[n],np.stack([q,q],1))
        samples=np.flatnonzero(dist<=d.radius+.02)
        band=np.where(rad>=dist.min()-.1)[0]
        hit=[]
        example=None
        for j in map(int,samples):
            # Transform the local obstacle into ball space. Cull faces too
            # far away in X, Y or Z before sending the smaller batch to GPU.
            obs=(d.world(n,j)-d.xyz[j])@d.R[CORE][j]
            low=obs.min(1)
            high=obs.max(1)
            use=np.linalg.norm(np.maximum(0.,np.maximum(low,-high)),axis=1)<=d.radius+.01
            if not use.any():continue
            t=obs[use]
            sel=band[((tri[band].min(1)<t.max((0,1))+.01)&
                      (tri[band].max(1)>t.min((0,1))-.01)).all(1)]
            if not len(sel):continue
            pair=gpu.crossing({CORE:tri[sel]},{n:t},np.zeros(3),np.zeros(3))
            if pair['pairs']:
                event=pair['events'][0]
                idx=sel[event['face'][0]]
                hit.append([j,pair['pairs'],str(owners[idx])])
                if example is None:example=event['triangles']
        result[n]=dict(minimum=float(dist.min()),tested_keys=samples.tolist(),hits=hit,example=example)
        print('surface',n,len(samples),len(hit),hit[:2],flush=True)
    return result


def analyse(d):
    out,labels,serial=compare(d)
    print('payload',out,flush=True)
    out['contacts']=contacts(d,labels)
    # Number faces and support planes, measured in the signed direction of gravity.
    r=d.R[CORE][:301]
    z=r[:,2]@serial.reshape(-1,3).T+d.xyz[:301,2,None]
    out['serial_min_z']=float(z.min())
    out['serial_low_key']=int(z.min(1).argmin())
    out['serial_stop_min_z']=float(z[-1].min())
    out['serial_max_abs_x']=float(np.abs(serial[:,:,0]).max())
    out['turn_deg']=float(np.rad2deg(np.unwrap(np.arctan2(r[:,1,2],r[:,2,2]))[[0,300]]@np.array([-1.,1.])))
    out['serial_stop_axis']=r[-1,:,2].tolist()
    # Roller axle-to-surface distances are lower bounds for finite radius-8 rollers.
    gaps={}
    for n in ['Feed__-1_3','Feed__1_3']:
        v=np.array([[-7,0,-174.14],[7,0,-174.14]])
        assert abs(d.R[n]-np.eye(3)).max()<1.e-6
        seg=v[None]+(d.p[n]-d.xyz)[:,None,:]
        gap=query(d.tri[CORE],np.einsum('tni,tij->tnj',seg,d.R[CORE])[:152])-8.
        gaps[n]=[float(gap.min()),float(gap.max())]
    out['feed_capsule_gap']=gaps
    return out
