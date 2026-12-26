"""Reopen the VRM and reconstruct positions from the external Unity tracks."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
from collections import defaultdict
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(path('jointed.blend')),load_ui=False)
doc,read=decode(path('WIP.vrm'))
assert not doc.get('animations')
nodes=doc['nodes'];skin,=doc['skins'];idx=skin['joints']
inv={i:M(j.reshape(4,4).T.tolist()) for i,j in zip(idx,read(skin['inverseBindMatrices']))}
parent={k:i for i,n in enumerate(nodes) for k in n.get('children',[])}
keys=[nodes[i]['name'] for i in idx]
human=doc['extensions']['VRMC_vrm']['humanoid']['humanBones']
assert len(human)==19 and all(nodes[v['node']]['name']==k for k,v in human.items())
vlist=defaultdict(list);flist=defaultdict(list);labels=defaultdict(list)
length=defaultdict(int);sizes=defaultdict(list);shells=defaultdict(list)
for node in nodes:
    if 'mesh' not in node:continue
    obj=bpy.data.objects[node['name']]
    p,=doc['meshes'][node['mesh']]['primitives']
    assert not p.get('targets') and node['skin']==0
    a=p['attributes'];assert np.all(read(a['WEIGHTS_0'])==[1,0,0,0])
    i,=np.unique(read(a['JOINTS_0'])[:,0])
    key=keys[i];assert obj.vertex_groups[0].name==key
    v=read(a['POSITION'])[:,[0,2,1]]*[1000,-1000,1000]
    f=read(p['indices']).reshape(-1,3).astype(int)
    assert np.max(abs(np.linalg.norm(read(a['NORMAL']),axis=1)-1))<1e-4
    assert not obj.data.shape_keys and len(obj.data.polygons)==len(f)
    vlist[key].append(v);flist[key].append(f+length[key]);length[key]+=len(v)
    for label,start,count in json.loads(obj['parts']):
        labels[key].extend([label]*count)
        if key!='Core':shells[label].append(v[f[start:start+count]])
compare='study' in sys.argv[1:-4]
if compare:
    from study_parts import preview
    def trial(key,mat,label,v,f):
        assert key in keys
        vlist[key].append(np.array(v))
        flist[key].append(np.array(f)+length[key])
        length[key]+=len(v)
        labels[key].extend([label]*len(f))
    preview(trial)
V0={k:np.vstack(v) for k,v in vlist.items()};F={k:np.vstack(f) for k,f in flist.items()}
modelV=np.vstack(list(V0.values()))
R=dict(seats=json.loads(bpy.context.scene['support_mm']),unit=unit,triangles=sum(map(len,F.values())),bones=len(keys),parts=len(doc['meshes']),materials=len(doc['materials']),
       lights=dict(mtoon_materials=sum('VRMC_materials_mtoon' in m.get('extensions',{}) for m in doc['materials'])),
       sha256={p.name:sha(p) for p in [corefile,study,*dest.glob(model+'-*')]},
       z_mm=[float(modelV[:,2].min()),float(modelV[:,2].max())],
       core_radius_mm=float(np.linalg.norm(V0['Core']-center,axis=1).max()))
assert R['core_radius_mm']<175
# Check boundary and winding on exterior components including panel seams.
bad={}
for label,gs in shells.items():
    tri=np.vstack(gs)
    pts,ix=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    f=ix.reshape(-1,3)
    e=np.concatenate([f[:,[i,(i+1)%3]] for i in range(3)])
    _,count=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    a,b,c=(tri-tri[0,0]).transpose(1,0,2)
    if not np.all(count==2) or len(np.unique(e,axis=0))!=len(e) or (np.cross(a,b)*c).sum()<=0:
        bad[label]=int(np.sum(count!=2))
R['exterior_defects']=bad
def build(arr):
    v=[];f=[];names=[];i=0
    for k,vv in arr:
        v.append(vv);f.append(F[k]+i);i+=len(vv);names.extend(labels[k])
    pts=np.vstack(v)
    return BVHTree.FromPolygons(pts.tolist(),np.vstack(f).tolist(),all_triangles=True),names,pts.min(0),pts.max(0)
def move(v,m):return v@m[:3,:3].T+1000*m[:3,3]
C=M(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
for clip,count in [('tray',205),('cycle',96)]:
    trk=json.loads(path(clip+'.json').read_text())
    assert trk['frames']==count and trk['fps']==24
    tracks={(t['bone'],t['rotation']):np.reshape(t['data'],(count,-1)) for t in trk['tracks']}
    assert all(k in keys for k,_ in tracks)
    def pose(t):
        world={};result={}
        for i in idx:
            n=nodes[i];k=n['name']
            loc=tracks[k,False][t]*[-1,1,1] if (k,False) in tracks else n['translation']
            q=tracks[k,True][t]*[1,-1,-1,1] if (k,True) in tracks else (0,0,0,1)
            world[i]=world.get(parent.get(i),M.Identity(4))@tr(loc,Q((q[3],*q[:3])).normalized())
            result[k]=np.array(C@world[i]@inv[i]@C.transposed())
        return result
    poses=[pose(t) for t in range(count)]
    def delta(a,b):return max(float(abs(a[k]-b[k]).max()*1000) for k in keys)
    final=poses[-1].copy()
    if unit=='225' and clip=='cycle':
        keys_fifo=sorted(k for k in keys if k.startswith('Pallet'))
        max_pitch=0
        for k,next_key in zip(keys_fifo,keys_fifo[1:]+keys_fifo[:1]):
            max_pitch=max(max_pitch,float(np.abs(move(V0[k],final[k])-V0[next_key]).max()))
            final[k]=poses[0][k]
        R['pitch_match_mm']=max_pitch
        assert max_pitch<.005
    error=delta(poses[0],final);assert error<.005,error
    if clip=='tray':
        assert all(delta(poses[87],p)<.005 for p in poses[87:118])
        assert all(delta(p,q)<.005 for p,q in zip(poses,poses[::-1]))
    moving=[k for k in V0 if any(np.max(abs(p[k]-poses[0][k]))>1e-6 for p in poses)]
    if clip=='tray':assert not build([('Core',V0['Core'])])[0].overlap(build([('Tray',V0['Tray'])])[0])
    static=build([(k,v) for k,v in V0.items() if k not in moving and k!='Core'])
    # The support pads fit the real core, so they are inside the nominal sphere.
    # Keep them in the other collision checks, but not in the envelope test.
    envelope=static if 'Tray' in moving else build([(k,v) for k,v in V0.items() if k not in moving and k not in ('Core','Tray')])
    hits={};lo=1e6;clear=1e6;peak=0
    skip='quick' in sys.argv
    # Tray return and hold are position-identical. Check the distinct outward samples.
    for t,p in enumerate(poses[:88 if clip=='tray' else count]):
        if skip and t%6 and t not in (87,95):continue
        groups={'body':static}
        cc=move(center,p['Core'])
        clear=min(clear,envelope[0].find_nearest(cc)[3]-175)
        peak=max(peak,np.linalg.norm(cc-center))
        for k in moving:
            if k=='Core':continue
            g=build([(k,move(V0[k],p[k]))])
            lo=min(lo,g[2][2])
            if k!='Tray':clear=min(clear,g[0].find_nearest(cc)[3]-175)
            for j,h in groups.items():
                if np.any(g[2]>h[3]) or np.any(h[2]>g[3]):continue
                for a,b in g[0].overlap(h[0]):
                    pair=g[1][a]+' / '+h[1][b]
                    if pair not in hits:hits[pair]=[t+1,t+1]
                    hits[pair][1]=t+1
            groups[k]=g
    R[clip]=dict(frame_count=count,moving=moving,return_error_x1000=error,core_stroke_mm=float(peak),clearance_175_mm=float(clear),
              min_moving_z_mm=float(lo),surface_hits=hits)
    print(unit,clip,round(clear,3),len(hits),list(hits)[:7],flush=True)
R['sampled']='quick' if skip else 'all integer poses, mirrored return'
print(R['z_mm'],R['triangles'],'defects',list(bad)[:9],len(bad),flush=True)
out=dest/'check.json'
if compare:
    out=scratch/('study-'+unit+'.json')
    R=dict(unit=unit,base=R['sha256'][model+'-WIP.vrm'],script=sha(tools/'study_parts.py'),
           sampled=R['sampled'],tray=R['tray'],cycle=R['cycle'])
out.write_text(json.dumps(R,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
