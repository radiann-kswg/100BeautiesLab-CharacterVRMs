"""Read back both variants from their actual mesh and skin data. mm, Z up."""
from pathlib import Path
import sys,json,io,csv
import numpy as np

HERE=Path(__file__).resolve().parent
W=HERE.parent.parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent))
import clear as c
from clear import CORE,h,gpu
from measure import material_table,query,runlength
from floor12 import polygon

PIN={'4030':('645624682430cc8a71c7c3d474dafd9ccc01a0ee45f6d1a5a1d2bddeb298ba2d',
             '216346a9ddaa1bb488dc1af7f91b408568268d9e41f01e96ed5fb2aef10718e9'),
     '4052':('2e46c80b55590340dd0d51b374bbbee19f6afa846310b528993d214637fe1c21',
             '34bff9b4a1e657017a0f785f216b364c7ffa5a070c6f908b768e145192f1853d')}


def skin(d,path):
    g,b=h.unpack(path)
    i=h.names(g)[CORE]
    bind=h.world(g)[i]
    ref={}
    dropped=0
    for v,f,p in h.mesh(d.g,d.b,d.g['nodes'][h.names(d.g)[CORE]]):
        key=d.g['materials'][p['material']]['name']
        x=(v.astype(float)@bind[:3,:3].T+bind[:3,3]).astype('f')
        lost=h.collapsed(x,f)
        dropped+=int(lost.sum())
        ref[key]=v[f[~lost]].astype(float)
    maximum=0.
    for n in g['nodes']:
        if 'skin' not in n:continue
        s=g['skins'][n['skin']]
        if i not in s['joints']:continue
        j=s['joints'].index(i)
        inv=h.array(g,b,s['inverseBindMatrices'])[j].reshape(4,4).T.astype(float)
        for v,f,p in h.mesh(g,b,n):
            mask=h.array(g,b,p['attributes']['JOINTS_0'])[:,0][f]==j
            assert np.all(mask.any(1)==mask.all(1))
            if not mask.any():continue
            x=v[f[mask[:,0]]].astype(float)@inv[:3,:3].T+inv[:3,3]
            y=ref.pop(g['materials'][p['material']]['name'])
            assert x.shape==y.shape
            maximum=max(maximum,float(np.max(abs(x-y)))*1000)
    assert not ref and maximum<.001
    return dict(component_mm=maximum,rounded_faces=dropped)


def deploy(d,src,extent):
    g,b=h.unpack(src)
    paths=h.paths(g,b)
    times=np.unique(np.concatenate([t for t,_,_ in paths.values()]))
    parts={}
    pose=[]
    radii=[]
    for n in g['nodes'][1:]:
        name=h.clean(n['name'])
        def channel(key,default):
            if (name,key) in paths:
                t,a,m=paths[name,key]
                assert m=='STEP'
                return a[np.maximum(0,np.searchsorted(t,times,'right')-1)].astype(float)
            return np.broadcast_to(n.get(key,default),(len(times),len(default)))
        p=channel('translation',[0,0,0])*1000
        r=h.mat(channel('rotation',[0,0,0,1]))
        v=np.vstack([x[np.unique(f)] for x,f,_ in h.mesh(g,b,n)]).astype(float)*1000
        parts[name]=(v,None)
        pose.append(np.concatenate([p[:,None,:],r.transpose(0,2,1)],1))
        if name.startswith('Arm__'):
            radii.append(float(np.linalg.norm(v@r[0].T+p[0]-[0,0,174.7],axis=1).max()))
    poses=np.stack(pose,axis=1)
    names=list(parts)
    stats,_=gpu.transform(parts,poses)
    # Follow up broad-phase minima with double-precision extrema on the referenced vertices.
    def low(mask,axis):
        ids=np.flatnonzero(mask)
        assert len(ids)
        z=stats[:,ids,axis].min(1)
        exact=np.full(len(z),np.inf)
        for j in ids:
            subset=np.flatnonzero(stats[:,j,axis]<z+.003)
            if not len(subset):continue
            tf=poses[subset,j,:,axis]
            v=parts[names[j]][0]
            exact[subset]=np.minimum(exact[subset],(tf[:,1:]@v.T).min(1)+tf[:,0])
        assert abs(exact-z).max()<.003
        return exact
    all_nodes=np.ones(len(names),bool)
    arms=np.array([x.startswith('Arm__') for x in names])
    offset=d.center[300,2]-174.7
    floor=low(all_nodes,2)+offset
    armfloor=low(arms,2)+offset
    shift=d.center[300,d.axis]-extent
    gap=low(all_nodes,d.axis)+shift
    armgap=low(arms,d.axis)+shift
    assert np.abs(floor).max()<.001 and armfloor.min()>0 and gap.min()>0
    assert len(radii)==(511 if d.k=='4030' else 534)
    labels=['X'+str(j)+'__' if d.k=='4030' else 'Wheel'+str(j)+'__sole' for j in range(4)]
    feet=np.array([low([x.startswith(label) for x in names],2)+offset for label in labels]).T
    upright=int(np.searchsorted(times,4.25,'right')-1)
    at=feet[upright]
    print('standing',d.k,at,'lowest',[names[j] for j in np.argsort(stats[upright,:,2])[:10]],flush=True)
    assert np.max(abs(at))<.001
    rows=io.StringIO()
    w=csv.writer(rows,lineterminator='\n')
    w.writerow(['normal_s','floor','arm_floor','H_axis_gap','arm_H_axis_gap',*labels])
    w.writerows(np.column_stack([times,floor,armfloor,gap,armgap,feet]))
    return dict(times=len(times),arm_count=len(radii),arm_radius=max(radii),
        floor=[float(floor.min()),float(floor.max())],arm_floor=float(armfloor.min()),
        H_axis_gap=float(gap.min()),arm_H_axis_gap=float(armgap.min()),
        sole_groups=labels,standing=at.tolist(),all_four_steps=int(np.sum(abs(feet).max(1)<.001))),rows.getvalue()


def transfer(d,z,radius):
    d.R=d.r
    d.xyz=d.center
    a=np.linalg.norm(d.p['Ring']-d.center,axis=1)<.0001
    a&=abs(d.r[CORE]-d.r['Ring']).max((1,2))<1.e-6
    for i in range(4):
        a&=abs(h.mat(d.tracks['Shoe_'+str(i),'rotation'][0])-np.eye(3)).max((1,2))<1.e-6
    assert a[92] and a[508]
    edges=material_table(d,92)
    assert max(abs(x['radial_gap']) for x in edges)<.001
    overlap=a&(abs(z)<.001)
    assert overlap[:300].any() and np.array_equal(overlap,overlap[::-1])
    # Distance from ball centre to every part at all distinct carrier frames.
    nearest={}
    for n,t in d.tri.items():
        if n==CORE:continue
        q=np.einsum('tji,tj->ti',d.r[n][:267],d.center[:267]-d.p[n][:267])
        bound=np.linalg.norm(np.maximum(0,np.maximum(t.min((0,1))-q,q-t.max((0,1)))),axis=1)
        use=np.flatnonzero(bound<=180.)
        if not len(use):continue
        dist=query(t,np.stack([q[use],q[use]],1))
        j=int(dist.argmin())
        nearest[n]=[int(use[j]),float(dist[j]),float(dist[j]-radius)]
    minimum=min(nearest,key=lambda n:nearest[n][2])
    print('arm enclosure',minimum,nearest[minimum],flush=True)
    assert nearest[minimum][2]>.001
    return dict(lock=runlength(a),edge=edges,on_floor_with_lock=runlength(overlap),
                closest=minimum,min_arm_margin=nearest[minimum][2],centred_distances=nearest)


def read(k,src):
    # The r12 study reconstructs 601 world transforms from the parent.
    # Replace all mesh data with the candidate's after comparing the whole hierarchy
    # and every key, including the non-uniform position samplers.
    parent=W/'72TS-BodyDock-r12'/k/'dock.glb'
    d=c.Study(parent,k,False)
    g,b=h.unpack(src)
    assert d.g['nodes']==g['nodes']
    paths=h.paths(g,b)
    assert set(paths)==set(d.orig)
    for key,row in paths.items():
        assert all(np.array_equal(a,b) for a,b in zip(row,d.orig[key])),key
    for n in g['nodes']:
        if 'mesh' not in n:continue
        name=h.clean(n['name'])
        t=np.vstack([v[f] for v,f,p in h.mesh(g,b,n)]).astype(float)*1000
        if name==CORE:
            assert np.array_equal(polygon(t,d.axis)[0],polygon(d.tri[CORE],d.axis)[0])
        else:assert np.array_equal(t,d.tri[name]),name
        d.tri[name]=t
    d.g,d.b,d.orig,d.sha=g,b,paths,h.sha(src)
    d.radius=float(np.linalg.norm(d.tri[CORE],axis=2).max())
    assert d.radius<175
    d.roll=c.certify(d,paths[CORE,'translation'])
    d.deviation=max(x['center_chord_error'] for x in d.roll.values())
    return d


def check(k,root):
    src=W/'72TS-ArmorCore-r12'/k/'CoreDeploy.glb'
    ball=src.with_name('ball.glb')
    info=h.read(root/k/'build.json')
    glb=root/k/'dock.glb'
    vrm=root/k/f'72TS{k}-Armored-WIP.vrm'
    normal=W/'72TS-NormalVRM-r12'/k/f'72TS{k}-Normal-r12-WIP.vrm'
    assert (h.sha(src),h.sha(ball))==PIN[k]
    assert info['glb']==h.sha(glb) and info['vrm']==h.sha(vrm)
    study=h.read(src.with_name('study.json'))
    assert study['sha256']==PIN[k][0] and not study['audit']['crossings']
    d=read(k,glb)
    hit,z=c.ground(d)
    gap,mins,owners=c.separation(d)
    print(k,'roll',gap['min_R175'],hit,flush=True)
    norm=c.normal(d,src,gap['extent'])
    assert info['inputs']['ball']==h.sha(ball)
    assert norm['triangles']+sum(norm['collapsed'].values())==study['counts']['triangles']
    mask=c.verify_vrm(d,vrm)
    mask.update(skin(d,vrm))
    assert mask['core_faces']+mask['rounded_faces']==norm['triangles']
    actual,table=deploy(d,src,gap['extent'])
    transfer_result=transfer(d,z,actual['arm_radius']+.001)
    assert all(x['continuous_lower']>-.001 and x['continuous_upper']<.001 for x in d.roll.values())
    report=dict(glb=d.sha,vrm=mask,normal=norm,normal_vrm=h.sha(normal),ball=h.sha(ball),
        parent=h.sha(W/'72TS-BodyDock-r12'/k/'dock.glb'),device=gpu.dev,
        support=transfer_result,ground=hit,continuous=d.roll,roll=gap,deploy=actual,
        endpoints=d.center[[0,266,300,334,600]].tolist(),return_error=float(abs(d.center-d.center[::-1]).max()),
        study=h.sha(src.with_name('study.json')),source_arm_check=study['audit'])
    prefix=k+'-'+d.sha[:8]
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['frame','X','Y','Z','floor','segment_gap','closest'])
    for i in range(601):
        j=min(i,599-i)-266
        w.writerow([i,*d.center[i],z[i],*([mins[j]-175,owners[j]] if 0<=j<30 else ['',''])])
    for suffix,data in [('-deploy.csv',table),('-transfer.csv',out.getvalue()),
                        ('-control.csv',c.timeline(k,d.center[300])),
                        ('.json',json.dumps(report,indent=2,allow_nan=False)+'\n')]:
        c.save(HERE/(prefix+suffix),data)
    print(k,d.sha,actual,mask,flush=True)


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root,*units=sys.argv[sys.argv.index('--')+1:]
    for k in units:check(k,Path(root))

