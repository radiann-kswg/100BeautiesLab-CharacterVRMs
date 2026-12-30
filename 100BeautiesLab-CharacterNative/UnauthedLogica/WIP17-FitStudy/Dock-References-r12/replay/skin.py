"""Read-only binding check for every appended triangle in the supported payload, mm."""
from compare import W,Model,sha,np,json,read,matrix
from anchors import norm
from collections import defaultdict
from pathlib import Path
import argparse

def get(m,index):
    a=m.g['accessors'][index]
    b=m.g['bufferViews'][a['bufferView']]
    assert 'byteStride' not in b
    width=dict(SCALAR=1,VEC3=3,VEC4=4,MAT4=16)[a['type']]
    return np.frombuffer(m.raw,{5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],
        a['count']*width,m.start+b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,width)

def decode(m,vrm):
    out={}
    for obj in m.g['nodes']:
        if vrm:
            if 'skin' not in obj: continue
            spec=m.g['skins'][obj['skin']]
            names=[m.g['nodes'][j]['name'] for j in spec['joints']]
            if 'Transfer__Core' not in names:continue
            j=names.index('Transfer__Core')
            inv=get(m,spec['inverseBindMatrices'])[j].astype(float).reshape(4,4).T
        elif obj['name']!='Transfer__Core':continue
        for prim in m.g['meshes'][obj['mesh']]['primitives']:
            attr=prim['attributes']
            p=get(m,attr['POSITION'])
            f=get(m,prim['indices']).reshape(-1,3)
            if vrm:
                use=get(m,attr['JOINTS_0'])[:,0]==j
                if not use.any():continue
                assert np.array_equal(use[f].all(1),use[f].any(1))
                assert np.all(get(m,attr['WEIGHTS_0'])[use]==[1,0,0,0])
                f=f[use[f[:,0]]]
                xyz=p[f]@inv[:3,:3].T+inv[:3,3]
            else:xyz=p[f].astype(float)
            key=m.g['materials'][prim['material']]['name']
            assert key not in out
            out[key]=xyz*1000
    return out

def source_arms(m):
    out=defaultdict(list)
    for name,n in m.nodes.items():
        if not name.startswith('Arm__'): continue
        q=matrix(n['rotation'])
        shift=np.array(n['translation'])*1000-[0,0,174.7]
        for prim in m.g['meshes'][n['mesh']]['primitives']:
            key=m.g['materials'][prim['material']]['name']
            pts=get(m,prim['attributes']['POSITION']).astype(float)*1000@q.T+shift
            out[key].append(pts[get(m,prim['indices']).reshape(-1,3)])
    return {k:np.vstack(v) for k,v in out.items()}

def normal_arms(v):
    out=defaultdict(list)
    seen=set()
    for obj in v.g['nodes']:
        if 'skin' not in obj:continue
        spec=v.g['skins'][obj['skin']]
        bind=get(v,spec['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1)
        names=[v.g['nodes'][j]['name'] for j in spec['joints']]
        use=np.array([n.startswith('Arm__') for n in names])
        if not use.any():continue
        pose=np.tile(np.eye(4),(len(names),1,1))
        for j in np.flatnonzero(use):
            for kind in ['translation','rotation']:
                track=v.keys[names[j],kind]
                coords=get(v,track['output'])
                assert np.array_equal(coords[0],coords[-1]) and np.array_equal(coords[0],coords[-2])
                if kind=='translation':pose[j,:3,3]=coords[0]
                else:pose[j,:3,:3]=matrix(coords[0].astype(float))
        trans=pose@bind
        for prim in v.g['meshes'][obj['mesh']]['primitives']:
            attr=prim['attributes']
            joints=get(v,attr['JOINTS_0'])[:,0]
            f=get(v,prim['indices']).reshape(-1,3)
            take=use[joints[f[:,0]]]
            if not take.any():continue
            f=f[take]
            assert np.all(joints[f]==joints[f[:,:1]])
            assert np.all(get(v,attr['WEIGHTS_0'])[f]==[1,0,0,0])
            ids=joints[f[:,0]]
            seen.update(names[j] for j in np.unique(ids))
            p=get(v,attr['POSITION'])[f].astype(float)
            actual=p@trans[ids,:3,:3].transpose(0,2,1)+trans[ids,None,:3,3]
            key=v.g['materials'][prim['material']]['name']
            out[key].append(actual*1000-[0,0,174.7])
    assert seen=={n for n in v.nodes if n.startswith('Arm__')}
    return {k:np.vstack(m) for k,m in out.items()}

def degenerate(m):
    # Replicate the float32 conversion in the centred payload frame.
    from anchors import faces
    missing={}
    bound=0.
    for name,item in m.nodes.items():
        if 'mesh' not in item:continue
        r=matrix(np.array(item.get('rotation',[0,0,0,1])))
        p=faces(m,name)@r.T+np.array(item.get('translation',[0,0,0]))*1000-[0,0,174.7]
        a=(p*.001).astype('f').astype(float)
        mask=~np.any(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])!=0,axis=1)
        if mask.any():
            assert not name.startswith('Arm__')
            x=p[mask]
            bound=max(bound,float(norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])).max()/2))
            missing[name]=len(x)
    return dict(by_node=missing,max_area_before_mm2=bound)

def inspect(k,root):
    new=root/k
    old=W/'72TS-BodyDock-r12'/k
    base=W/'72TS-ArmorCore-r12'/k
    pair=read(W/'72TS-NormalVRM-r12'/k/'support.json')
    study=read(base/'study.json')
    record=read(new/'build.json')
    assert record['inputs']['ball']==pair['ball']==sha(base/'ball.glb')
    assert record['inputs']['mounts']==pair['mounts']==sha(base/'mounts.json')
    assert record['inputs']['normalMotion']==sha(base/'CoreDeploy.glb')==pair['motion']
    assert record['inputs']['normal']==pair['vrm']
    model=Model(base/'CoreDeploy.glb')
    assert len([n for n in model.nodes if n.startswith('Arm__')])==pair['rigidSupports']
    arms=source_arms(model)
    normal_path=W/'72TS-NormalVRM-r12'/k/f'72TS{k}-Normal-r12-WIP.vrm'
    assert sha(normal_path)==pair['vrm']
    deployed=normal_arms(Model(normal_path))
    assert set(deployed)==set(arms)
    assert sum(map(len,arms.values()))==study['counts']['arm_triangles']
    oldmeta=read(old/'build.json')
    results={}
    for typ,file in [('glb','dock.glb'),('vrm',f'72TS{k}-Armored-WIP.vrm')]:
        assert sha(new/file)==record[typ] and sha(old/file)==oldmeta[typ]
        x,y=Model(old/file),Model(new/file)
        assert x.keys.keys()==y.keys.keys()
        for key,a in x.keys.items():
            b=y.keys[key]
            assert a.get('interpolation','LINEAR')==b.get('interpolation','LINEAR')
            for prop in ['input','output']:
                assert np.array_equal(get(x,a[prop]),get(y,b[prop]))
        before=decode(x,typ=='vrm')
        after=decode(y,typ=='vrm')
        if typ=='glb':glb=after
        assert set(after)==set(before)|set(arms)
        errors=[]
        handover=[]
        radius=0.
        for material,actual in after.items():
            previous=before[material]
            assert np.array_equal(previous,actual[:len(previous)])
            extra=actual[len(previous):]
            if material not in arms:
                assert not len(extra)
                continue
            assert len(extra)==len(arms[material])
            errors.append(float(norm(extra-arms[material]).max()))
            handover.append(float(norm(extra-deployed[material]).max()))
            radius=max(radius,float(norm(extra).max()))
        assert max(errors)<.0003 and max(handover)<.0003
        assert radius<read(base/'outside.json')['reference_sphere_in_hull_mm']
        results[typ]=dict(sha=record[typ],previous_tracks_identical=len(y.keys),old_faces=sum(map(len,before.values())),
                          core_faces=sum(map(len,after.values())),max_arm_vertex_error_mm=max(errors),
                          max_switch_vertex_error_mm=max(handover),radius_mm=radius)
    assert results['vrm']['core_faces']==record['transferTriangles']
    prior_missing=pair['triangles']-study['counts']['arm_triangles']-results['glb']['old_faces']
    dropped=degenerate(model)
    assert prior_missing==sum(dropped['by_node'].values())
    lost_by_material={name:len(tris)-len(after[name]) for name,tris in glb.items() if len(tris)!=len(after[name])}
    assert all(key not in arms for key in lost_by_material)
    assert results['glb']['core_faces']==pair['triangles']-prior_missing
    assert results['vrm']['core_faces']==results['glb']['core_faces']-record['collapsed'].get('Transfer__Core',{}).get('total',0)
    return dict(ball=pair['ball'],normal=pair['vrm'],panels=pair['panels'],arms=pair['rigidSupports'],
                prior_glb_difference=prior_missing,prior_collapsed=dropped,removed_vrm=lost_by_material,
                arm_triangles=sum(map(len,arms.values())),checks=results)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=W/'72TS-BodyDock-r12b')
    args=parser.parse_args()
    print(json.dumps({k:inspect(k,args.root) for k in ('4030','4052')},indent=2))
