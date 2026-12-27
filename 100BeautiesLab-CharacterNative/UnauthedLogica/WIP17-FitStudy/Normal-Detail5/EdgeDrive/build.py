from guards import *
from control import BASE,OUT,RUN
from section import divide

def build(n):
    src=V.path(n,BASE/'Models')
    f=V.File(src);d=f.doc
    d['animations']=[a for a in d['animations'] if a['name'] not in ('CoreForward','CoreReverse')]
    r=V.Rig(src)
    tr={k:x[:1] for k,x in r.raw.items()}
    sk=r.skin(tr);world=r.world(tr)
    ibms=list(f.get(f.skin['inverseBindMatrices']))
    byname={p['name']:(p,i) for p,i in zip(r.parts,[x['mesh'] for x in f.nodes if 'mesh'in x])}
    out=OUT/'Sources'/src.parent.name
    out.mkdir(parents=True,exist_ok=True)
    tag=src.parent.name
    motion=read(src.parent/(tag+'-motion.json'))
    F=1+np.minimum(np.arange(205),np.arange(204,-1,-1))
    ledger=[]
    def joint(j,name,mm,rot=None,pivot=None):
        idx=len(f.nodes);node=dict(name=name)
        f.nodes[j].setdefault('children',[]).append(idx)
        f.nodes.append(node)
        ibm=ibms[f.joints.index(j)].copy()
        W=world[j][0]
        xyz=mm@W[:3,:3]*.001
        if pivot is not None:
            origin=(pivot+V.C-W[:3,3])@W[:3,:3]*.001
            node['translation']=origin.tolist()
            ibm[12:15]-=origin
            xyz+=origin
        f.joints.append(idx);ibms.append(ibm)
        vals={'translation':xyz}
        if rot is not None:
            vals['rotation']=R.from_rotvec(rot@W[:3,:3]).as_quat()
        for prop,x in vals.items():
            unity=x*([-1,1,1] if prop=='translation' else [1,-1,-1,1])
            motion['tracks'].append(dict(bone=name,rotation=prop=='rotation',data=unity.ravel().round(10).tolist()))
            for clip in d['animations']:
                pose=x if clip['name']=='CoreDeploy' else x[:1]
                clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=idx,path=prop)))
                clip['samplers'].append(dict(input=f.put(np.arange(len(pose))/24,bounds=True),output=f.put(pose),interpolation='LINEAR'))
        return idx
    def assign(p,idx,tri,name=None):
        M=sk[p['bone']][0];u=tri.reshape(-1,6)
        coords=(u[:,:3]+V.C-M[:3,3])@M[:3,:3]*.001
        normal=u[:,3:]@M[:3,:3];normal/=np.linalg.norm(normal,axis=1)[:,None]
        vals,rev=np.unique(np.c_[coords,normal].astype('f4'),axis=0,return_inverse=True)
        attrs=dict(POSITION=f.put(vals[:,:3],bounds=True),NORMAL=f.put(vals[:,3:]),
           WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals),1))),
           JOINTS_0=f.put(np.tile([f.joints.index(idx),0,0,0],(len(vals),1)),5123))
        prim=dict(attributes=attrs,material=p['mat'],indices=f.put(rev.ravel(),5125))
        if name:
            d['scenes'][0]['nodes'].append(len(f.nodes))
            f.nodes.append(dict(name=name,mesh=len(d['meshes']),skin=0))
            d['meshes'].append(dict(name=name,primitives=[prim]))
        else:
            d['meshes'][byname[p['name']][1]]['primitives']=[prim]

    def attach(p,body,pad,label,travel=0):
        assign(p,p['bone'],body)
        idx=p['bone']
        if travel:
            idx=joint(idx,label,(1-ease((F[:,None]-1)/4))*Z*travel)
        mat=len(d['materials'])-1
        assert d['materials'][mat]['name'].startswith('Service and skid')
        assign(dict(p,mat=mat),idx,pad,label+' plate')
        ledger.append(label)
    if n in ('11','280','30'):
        for name,(part,i) in byname.items():
            if not name.startswith('Rail door rod '):continue
            side,key=name.split()[-2:]
            if key not in (('400','490') if n=='30' else ('383','473')):continue
            x=metal(base(part,sk)[part['f']])
            assert x.is_volume
            sign=1 if side=='L' else -1
            # The rod tip and knuckle meet on the same carrier, not separate free-floating covers.
            if n=='30': axis=-Z;depth=1.25
            else:
                axis=unit(np.array([.665*sign,-.31 if key=='383' else .20,-.69]))
                depth=4.0 if n=='280' and key=='383' else 2.50
            pieces=[x]
            if n!='30':
                arm=byname['Shoe hinge arm '+side+' '+key][0]
                assert arm['bone']==part['bone']
                pieces.append(metal(base(arm,sk)[arm['f']]))
            limit=max((piece.vertices@axis).max() for piece in pieces)-depth
            def halfspace(off):
                mat=trimesh.geometry.align_vectors(Z,axis)
                mat[:3,3]=axis*(limit+off+35)
                return trimesh.creation.box([450,450,70],transform=mat)
            stem=routed(x,[halfspace(-.015)])
            joined=x
            if n!='30':
                assign(arm,arm['bone'],routed(pieces[1],[halfspace(-.015)]))
                joined=trimesh.boolean.union(pieces,engine='manifold')
            pad=trimesh.boolean.intersection([joined,halfspace(.015)],engine='manifold')
            assert pad.is_volume and pad.volume>0
            attach(part,stem,surface(pad),'Edge'+('Rod' if n=='30' else 'Joint')+side+key)
    if n=='273':
        p=byname['V2_visor'][0]
        middle,rails=divide(base(p,sk)[p['f']])
        attach(p,middle,rails,'EdgeVisor',2.0)
    f.skin['inverseBindMatrices']=f.put(ibms)
    dest=out/src.name;f.write(dest)
    check=V.Rig(dest)
    for k,x in r.raw.items():assert np.array_equal(x,check.raw[k]),k
    for ext in ['surface','balance','rest','motion']:
        data=motion if ext=='motion' else read(src.parent/(tag+'-'+ext+'.json'))
        if 'trial'in data:data['trial']=check.sha
        save(out/(tag+'-'+ext+'.json'),data)
    print(n,ledger,check.sha[:12],flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or ['11','280','30','273','27']:build(n)
