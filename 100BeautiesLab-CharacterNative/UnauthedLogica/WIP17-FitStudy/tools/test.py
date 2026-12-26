"""Verify the standalone glTF clips directly. Lengths in mm, glTF Y up."""
import sys,struct,json,hashlib,os
import numpy as np
import fcl
from scipy.spatial.transform import Rotation, Slerp
from pathlib import Path
from itertools import combinations
W=Path(__file__).resolve().parents[1]
def parse(path):
    raw=path.read_bytes();size=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+size])
    def get(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v
        return np.frombuffer(raw,{5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']],
            a['count']*dict(VEC3=3,VEC4=4,SCALAR=1)[a['type']],28+size+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
    nodes=doc['nodes'];p={v:k for k,n in enumerate(nodes) for v in n.get('children',[])}
    tracks={};frames=np.arange(817)/4
    clip,=doc['animations']
    for ch in clip['channels']:
        sm=clip['samplers'][ch['sampler']]
        assert sm['interpolation']=='LINEAR' and np.max(np.abs(get(sm['input']).ravel()*24-np.arange(205)))<.0001
        t=ch['target'];data=get(sm['output']).astype(float);attr=t['path'];i=t['node']
        assert (i,attr) not in tracks
        if attr=='rotation':
            tracks[i,attr]=Slerp(np.arange(205),Rotation.from_quat(data))(frames).as_matrix()
        else:
            assert attr=='translation'
            tracks[i,attr]=np.stack([np.interp(frames,np.arange(205),a) for a in data.T],axis=1)
    log=json.loads(path.with_name('joints.json').read_text())
    assert {nodes[k]['name'] for k,t in tracks}=={x['group'] for x in log['drives']}
    cache={};groups={};parts=[]
    def pose(i):
        if i in cache:return cache[i]
        n=nodes[i];assert 'matrix' not in n and np.allclose(n.get('scale',[1]*3),1)
        mat=np.repeat(np.eye(4)[None],817,axis=0)
        mat[:,:3,:3]=tracks.get((i,'rotation'),Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix())
        mat[:,:3,3]=1000*np.array(tracks.get((i,'translation'),n.get('translation',[0,0,0])))
        if i in p:mat=pose(p[i])@mat
        cache[i]=mat;return mat
    for i,n in enumerate(nodes):
        if 'mesh' not in n:continue
        prim,=doc['meshes'][n['mesh']]['primitives'];assert 'targets' not in prim
        v=get(prim['attributes']['POSITION']).astype('d')*1000;f=get(prim['indices']).reshape(-1,3).astype('i')
        a=i
        while a in p and (a,'rotation') not in tracks and (a,'translation') not in tracks:a=p[a]
        M=pose(i);mat=pose(a)
        loc=np.linalg.inv(mat[0])@M[0]
        assert np.max(np.abs(mat@loc-M))<.0001
        v=v@loc[:3,:3].T+loc[:3,3]
        idx=len(parts);parts.append((n['name'],v,f));groups.setdefault(a,[]).append(idx)
    return {nodes[k]['name']:(pose(k),ix) for k,ix in groups.items()},parts
class Piece:
    def __init__(s,m,pieces):
        v=np.concatenate([v for _,v,_ in pieces])
        f=np.vstack([f+offset for (_,v,f),offset in zip(pieces,np.cumsum([0]+[len(v) for _,v,_ in pieces[:-1]]))])
        body=fcl.BVHModel();body.beginModel(len(f),len(v));body.addSubModel(np.ascontiguousarray(v),np.ascontiguousarray(f));body.endModel()
        s.obj=fcl.CollisionObject(body)
        s.ts=[fcl.Transform(np.ascontiguousarray(q[:3,:3]),np.ascontiguousarray(q[:3,3])) for q in m]
        lo=v.min(0);hi=v.max(0);c=m[:,:3,:3]@((lo+hi)/2)+m[:,:3,3];h=np.abs(m[:,:3,:3])@((hi-lo)/2)
        s.lo=c-h;s.hi=c+h
    def hits(s,b,frm):
        tt=frm[((s.hi[frm]>=b.lo[frm])&(s.lo[frm]<=b.hi[frm])).all(1)]
        for k in tt:
            s.obj.setTransform(s.ts[k]);b.obj.setTransform(b.ts[k])
            if fcl.collide(s.obj,b.obj,fcl.CollisionRequest(),fcl.CollisionResult()):yield int(k)
def check(key):
    path=W/f'Modules/{key}/{key}.glb'
    groups,parts=parse(path)
    blocks={k:Piece(m,[parts[i] for i in ix]) for k,(m,ix) in groups.items()}
    # Connectivity is a separate test: a visible bolt must actually have a seat.
    for key2,(transform,ix) in groups.items():
        solids=[Piece(transform[:1],[parts[i]]).obj for i in ix]
        connected={0}
        todo=[0]
        while todo:
            i=todo.pop()
            for j in range(len(ix)):
                if j in connected:continue
                gap=fcl.distance(solids[i],solids[j],fcl.DistanceRequest(),fcl.DistanceResult())
                if gap<.04:
                    connected.add(j)
                    todo.append(j)
        assert len(connected)==len(ix),(key2,[parts[ix[j]][0] for j in range(len(ix)) if j not in connected])
    singles={};pairs={}
    for a,b in combinations(blocks,2):
        hits=np.array(list(blocks[a].hits(blocks[b],np.arange(817))))
        if len(hits):
            for k in [a,b]:
                m,ix=groups[k]
                for i in ix:
                    if i not in singles:singles[i]=Piece(m,[parts[i]])
            for i in groups[a][1]:
                for j in groups[b][1]:
                    start=next(singles[i].hits(singles[j],hits),None)
                    if start is not None:pairs[parts[i][0]+' / '+parts[j][0]]=start/4+1
    radii=[];bounds=[];trip=hold=rotation=motion=0.
    for k,(m,ix) in groups.items():
        v=np.concatenate([parts[i][1] for i in ix])
        for idx in [0,816]:radii.append(float(np.max(np.linalg.norm(v@m[idx,:3,:3].T+m[idx,:3,3],axis=1))))
        R=m[:,:3,:3]
        rotation=max(rotation,float(abs(R.transpose(0,2,1)@R-np.eye(3)).max()),float(abs(np.linalg.det(R)-1).max()))
        def delta(a,b):
            d=a-b
            return float(np.max(np.linalg.norm(d[:,:3,3],axis=1)+np.linalg.norm(d[:,:3,:3],axis=(1,2))*np.linalg.norm(v,axis=1).max()))
        trip=max(trip,delta(m,m[::-1]));hold=max(hold,delta(m[348:469],m[348]));motion=max(motion,delta(m,m[0]))
        bounds.append(np.stack([blocks[k].lo.min(0),blocks[k].hi.max(0)]))
    rec=dict(id=key,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),groups=len(groups),parts=len(parts),
             samples=817,closed_radius_mm=max(radii),return_bound_mm=trip,hold_bound_mm=hold,rigidity_error=rotation,
             movement_bound_mm=motion,intersections=pairs,box_mm=[np.min(bounds,0)[0].tolist(),np.max(bounds,0)[1].tolist()])
    rec['connection_tolerance_mm']=.04
    if 'KIT_NATIVE' in os.environ:
        native=np.load(Path(os.environ['KIT_NATIVE'])/(key+'.npz'))
        assert set(native['names'])==set(groups)
        m=np.stack([groups[n][0][4*(native['frames']-1)] for n in native['names']],axis=1)
        m[:,:,:3,3]*=.001
        rec['blend_matrix_error']=float(np.abs(native['data']-m).max())
        rec['blend_poses']=len(native['frames'])
        assert rec['blend_matrix_error']<.00001
    if key=='B':
        deck=groups['B_LevelDeck'][0];rod=groups['B_Rocker-37'][0]
        displacement=deck@[-74,0,0,1]-rod@[88,0,0,1]
        rec['free_pivot_error_mm']=float(np.linalg.norm(displacement[:,:3],axis=1).max())
        rec['deck_tilt_rad']=float(Rotation.from_matrix(deck[:,:3,:3]).magnitude().max())
        assert rec['free_pivot_error_mm']<.001 and rec['deck_tilt_rad']<.00001
    if key=='G':
        bolt=groups['G_Crossbolt'][0][:,1,3];tray=groups['G_Probe'][0][:,0,3]
        assert (bolt[tray>.001]>21.99).all()
        rec['pin_when_detached_mm']=float(bolt[tray>.001].min())
    print(key,len(parts),len(groups),round(max(radii),2),round(trip,6),len(pairs),list(pairs.items())[:13],flush=True)
    assert trip<.002 and hold<.002 and rotation<1e-6 and motion>10 and max(radii)<175
    (path.parent/'check.json').write_text(json.dumps(rec,indent=2)+'\n')
    return not pairs
if __name__=='__main__':
    assert all([check(k) for k in (sys.argv[1:] or list('ABCDEFG'))])
