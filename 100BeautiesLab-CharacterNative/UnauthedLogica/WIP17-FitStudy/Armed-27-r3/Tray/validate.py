"""Read the exported VRM and verify the seats against the two mating surfaces."""
from seats_tray import *
from scipy.spatial.transform import Rotation


def frames(d):
    clip=next(a for a in d.doc['animations'] if a['name']=='CoreTray')
    parents={c:i for i,node in enumerate(d.nodes) for c in node.get('children',[])}
    tracks={}
    for channel in clip['channels']:
        k=channel['target']
        tracks[k['node'],k['path']]=d.get(clip['samplers'][channel['sampler']]['output']).astype(float)
    count=max(map(len,tracks.values()))
    assert count==205
    matrices={}
    def world(j):
        if j in matrices: return matrices[j]
        node=d.nodes[j]
        pose=np.tile(np.eye(4),(count,1,1))
        assert (j,'scale') not in tracks and np.allclose(node.get('scale',1),1)
        pose[:,:3,:3]=Rotation.from_quat(tracks.get((j,'rotation'),node.get('rotation',[0,0,0,1]))).as_matrix()
        pose[:,:3,3]=tracks.get((j,'translation'),node.get('translation',[0,0,0]))
        matrices[j]=world(parents[j])@pose if j in parents else pose
        return matrices[j]
    data={}
    for j,offset in zip(d.joints,d.get(d.skin['inverseBindMatrices'])):
        p=world(j)@offset.reshape(4,4).T.astype(float)
        p[:,:3,3]*=1000
        data[d.nodes[j]['name']]=p
    return data


def area(q):
    return abs(np.sum(q[:,0]*np.roll(q[:,2],1)-np.roll(q[:,0],1)*q[:,2]))*.5


def audit(n):
    src=source(n)
    dest=work/tag(n)/src.name
    rec=json.loads((dest.parent/'posts.json').read_bytes())
    assert rec['source']==digest(src) and rec['result']==digest(dest)
    for k,sha in rec['sidecars'].items():
        file=tag(n)+'-Armored-'+k+'.json'
        assert digest(dest.parent/file)==sha==digest(src.parent/file)
    base,d=File(src),File(dest)
    core,tray,added=[],[],[]
    extras=set(o['name'] for o in d.nodes[len(base.nodes):])
    assert len(extras)==2
    for node in d.nodes[len(base.nodes):]:
        pr,=d.doc['meshes'][node['mesh']]['primitives']
        a=pr['attributes']
        assert (d.get(a['WEIGHTS_0'])==[1,0,0,0]).all()
        assert (d.get(a['JOINTS_0'])[:,0]==d.joints.index(d.lut['Tray'])).all()
    for name,key,mat,v,f in iterparts(d):
        if name in extras:
            assert key=='Tray'
            added.append(v[f])
        elif key=='Tray':tray.append(v[f])
        elif key=='Core':core.append(v[f])
    core,tray,added=map(np.concatenate,(core,tray,added))
    assert (added.min((0,1))[[0,2]]>tray.min((0,1))[[0,2]]).all()
    assert (added.max((0,1))[[0,2]]<tray.max((0,1))[[0,2]]).all()
    T=frames(d)
    relative=np.linalg.inv(T['Tray'])@T['Core']
    # The tray and core keep exactly the same relative transform at every
    # sample. Solve the clipped gap once in this common rigid frame.
    drift=float(np.max(np.abs(relative-relative[0])))
    assert drift<1e-10
    y=relative[0]
    core=core@y[:3,:3].T+y[:3,3]
    for row in rec['seats']:
        x,z=row['x'],row['z']
        plate=row['plate']
        top=added[(abs(added[:,:,0]-x)<13).all(1)]
        lo,hi=top[:,:,1].min(),top[:,:,1].max()
        assert len(top)==252
        assert abs(hi-plate-row['height'])<.0002
        cap=np.unique(top[top[:,:,1]>=hi-.0001][:,[0,2]],axis=0)
        angles=np.arctan2(cap[:,1]-z,cap[:,0]-x)
        cap=cap[np.argsort(angles)]
        assert len(cap)==16
        assert np.allclose(np.linalg.norm(cap-[x,z],axis=1),12,atol=.0001)
        foot=np.unique(top[top[:,:,1]<=lo+.0001][:,[0,2]],axis=0)
        assert np.array_equal(foot, np.unique(cap,axis=0))
        gap=float(clip(core,cap)[:,1].min()-hi)
        assert .0398<gap<.0502,(n,x,gap)
        delta=plate-lo
        assert .3498<delta<.3502
        topfaces=tray[(abs(tray[:,:,1]-plate)<.0002).all(1)]
        contact=sum(area(q) for q in clip(topfaces,cap,True))
        assert abs(contact-area(np.c_[cap[:,0],np.zeros(16),cap[:,1]]))<.02
        assert clip(tray,cap)[:,1].max()<=plate+.0002
        row.update(gap_mm=round(gap,6),inset_mm=round(delta,6),plate_face_mm2=round(contact,3))
    def rest(k):
        q=T[k]
        return float(np.max(abs(q[0]-q[-1])))
    rec.update(frames=205,relative_drift=drift,travel_mm=np.round(T['Tray'][87,:3,3]-T['Tray'][0,:3,3],5).tolist(),
               end_delta_mm=max(rest('Tray'),rest('Core')))
    assert rec['end_delta_mm']<.0001
    print(n,[float(s['gap_mm']) for s in rec['seats']],rec['travel_mm'],flush=True)
    return rec


if __name__=='__main__':
    reports={}
    for n in heights:
        item=audit(n)
        check=work/tag(n)/'pairs.json'
        if check.is_file():
            bvh=json.loads(check.read_bytes())
            assert bvh['sha256']==item['result']
            assert sum(s['frames'] for s in bvh['clips'].values())==301
            assert not any(s['hit_pairs'] for s in bvh['clips'].values())
            item['clips']=bvh['clips']
            reports[tag(n)]=item
    assert len(reports)==len(heights), 'Run region_pairs.py on each cached VRM first.'
    (here/'proof.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf8',newline='\n')
