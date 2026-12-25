import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
from collections import Counter,defaultdict
from itertools import combinations
from read import Model
x=Model()
bpy.ops.wm.open_mainfile(filepath=str(path('jointed.blend')),load_ui=False,use_scripts=False)
s=bpy.context.scene
rig,=[o for o in s.objects if o.type=='ARMATURE']
objs={o.name:o for o in s.objects if o.type=='MESH'}
assert set(objs)==set(x.parts)
human=x.ext['humanoid']['humanBones']
assert x.ext['specVersion']=='1.0' and len(set(v['node'] for v in human.values()))==len(human)==19
assert all(x.nodes[d['node']]['name']==name for name,d in human.items())
def bone(i):return x.nodes[i]['name']
def transform(v,m):return v@m[:3,:3].T+m[:3,3]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=dict(model=model,bones=len(x.keys),parts=len(objs),humanoid=len(human),materials=len(x.doc['materials']),
            triangles=sum(len(p[2]) for p in x.parts.values()),fps=24,sha256={p.name:digest(p) for p in
            [study,corefile,proof,study.with_suffix('.py'),*dest.glob(model+'-*')]})
assert s.render.fps==24 and len(rig.data.bones)==len(x.keys)
coreparts={}
regions=defaultdict(list)
shells=defaultdict(list)
for name,(i,v,f,mat,normals,uv) in x.parts.items():
    o=objs[name]
    assert len(o.vertex_groups)==1 and o.vertex_groups[0].name==bone(i)
    assert len(o.modifiers)==1 and o.modifiers[0].object==rig
    assert not o.data.shape_keys and not o.hide_render
    assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<1e-7
    assert all(len(v.groups)==1 and v.groups[0].weight==1 for v in o.data.vertices)
    m=o.data
    assert m.materials[0].name==x.doc['materials'][mat]['name']
    coords=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get('co',coords)
    index=np.empty(3*len(f),'i');m.loops.foreach_get('vertex_index',index)
    assert len(m.polygons)==len(f) and np.array_equal(v[f.ravel()],coords.reshape(-1,3)[index])
    if uv is not None:
        data=np.empty(len(index)*2,'f');m.uv_layers.active.data.foreach_get('uv',data)
        assert np.max(abs(uv[f.ravel()]-data.reshape(-1,2)*[1,-1]-[0,1]))<1e-6
    area=o['area']
    region=area
    assert x.nodes[next(j for j,n in enumerate(x.nodes) if n['name']==name)]['extras']['parts']==json.loads(o['parts'])
    for label,first,count in json.loads(o['parts']):
        tris=v[f[first:first+count]]*1000
        shells[label].append(tris)
        if area=='Core':coreparts[label]=tris
        regions[region].append((i,tris,label))
report.update(single_weight=True,scale_keys=0,shape_keys=0,exact_rest_triangles=True)
# Weld only split normals and material seams, in mm. Check each connected component.
issues={};stats=Counter()
def volume(label,arrays):
    pts,inv=np.unique(np.vstack(arrays).reshape(-1,3),axis=0,return_inverse=True)
    m=bpy.data.meshes.new('shell')
    m.from_pydata(pts.tolist(),[],inv.reshape(-1,3).tolist())
    bm=bmesh.new();bm.from_mesh(m);bpy.data.meshes.remove(m)
    for face in bm.faces:
        if face.tag:continue
        stack=[face];face.tag=True
        origin=face.verts[0].co.copy()
        vol=0;closed=True
        while stack:
            f=stack.pop()
            for e in f.edges:
                if not e.is_manifold or not e.is_contiguous:closed=False
                for other in e.link_faces:
                    if not other.tag:
                        other.tag=True;stack.append(other)
            a,b,c=[v.co-origin for v in f.verts]
            vol+=a.dot(b.cross(c))/6
        kind='open' if not closed else 'negative' if vol<0 else 'zero' if not vol else 'positive'
        stats[kind]+=1
        if kind!='positive':issues[label]=(kind,vol)
    bm.free()
for label,arrays in shells.items():
    if label not in coreparts:volume(label,arrays)
report['armor_shells']={k:stats[k] for k in ('positive','negative','zero','open')}
report['armor_issues']=issues.copy()
print('armor',stats,issues,flush=True)
stats.clear();issues.clear()
for label,arr in coreparts.items():volume(label,[arr])
report['core_shells']={k:stats[k] for k in ('positive','negative','zero','open')}
report['core_issues']=issues.copy()
normal=list(core())
stats.clear();issues.clear()
for label,v,f,_ in normal:volume(label,[v[f]])
report['source_core_shells']={k:stats[k] for k in ('positive','negative','zero','open')}
report['source_core_issues']=issues.copy()
assert set(coreparts)=={k for k,*_ in normal}
rv=np.vstack(list(coreparts.values())).reshape(-1,3)
radius=float(np.linalg.norm(rv-center,axis=1).max())
error=0;removed=0;internal={}
for label,v,f,_ in normal:
        tri=coreparts[label]-center
        a,b,c=np.asarray((v+center)*.001,'f')[f].transpose(1,0,2)
        keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-14
        removed+=int(sum(~keep))
        error=max(error,float(np.linalg.norm(tri-v[f[keep]],axis=-1).max()))
assert radius<175 and error<.001
report['core_marks']=[k for k in coreparts if 'mark' in k or 'logo' in k or 'LTI' in k or 'crest' in k]
assert not any('LTI' in k for k in shells if k not in coreparts)
report['core']=dict(center_mm=center.tolist(),radius_mm=radius,diameter_mm=radius*2,kept_parts=len(coreparts),
    source_parts=len(normal),unchanged_parts_F1_max_mm=error,removed_tiny_triangles=removed,internal=internal,
    source_radius_mm=float(max(np.linalg.norm(v,axis=1).max() for _,v,_,_ in normal)))
print('core',report['core'],flush=True)

items,poses,scenes=inventory()
assert set(items)=={k for k in shells if k[:2] in ('L.','R.')}
report['armor_ids']={k:o.data.name for k,o in sorted(items.items())}
items=set(items)
bpy.data.batch_remove(ids=list(scenes)+list({o for sc in scenes for o in sc.objects}))
owner={label:i for parts in regions.values() for i,t,label in parts}
report['plates']={'L.Belt.002':'АМ-ЛГ 755ИУ.ЛД1','R.Belt.002':'60'}
def verify(clip,mats,record):
    twin=clip=='ToTwin'
    errors=[];coords=defaultdict(list)
    for k in items:
        a=poses[0][k]
        b=poses[2 if twin else 1][k]
        xyz=np.vstack(shells[k]).reshape(-1,3)
        ref=transform(xyz,np.array(b@a.inverted()))+[0,0,712]
        actual=transform(xyz*.001,mats[owner[k]])*1000
        errors.append(np.linalg.norm(actual-ref,axis=1).max())
        coords[k[0] if twin else 'RL'].append(actual)
    lengths={k:float(np.ptp(np.vstack(arr)[:,1])) for k,arr in coords.items()}
    record.update(length_mm=lengths,armor_id_count=len(errors),target_max_mm=float(max(errors)))
    assert max(errors)<.002 and all(abs(v-(800 if twin else 1100))<.002 for v in lengths.values())
    bones={}
    for j in x.keys:
        if not bone(j).startswith(('GunGrip','GunSpin','Core')):continue
        world=mats[j]@np.array(rig.data.bones[bone(j)].matrix_local)
        bones[bone(j)]=world.tolist()
    record['world_blender_m']=bones
    assert np.allclose(np.array(bones['Core'])[:3,3],[0,-.780,.790],atol=1e-6)
    if not twin:assert np.allclose(bones['GunSpinR'],bones['GunSpinL'],atol=1e-6)
    dock={}
    for j,key,reach in [(3,'LE2',385),(4,'LR1',240),(5,'LR3',330)]:
        if twin!=(j==5):continue
        offsets={}
        for h in ('RL' if twin else 'R'):
            wrist=np.eye(4)
            wrist[:3,3]=[.522 if h=='L' else -.522,(-318-reach)*.001,.86]
            offsets[h]=wrist@np.linalg.inv(bones['GunGrip'+h])
        worst=0
        for uid in items:
            align=offsets[uid[0] if twin else 'R']
            xyz=np.vstack(shells[uid]).reshape(-1,3)
            ref=transform(xyz,np.array(poses[j][uid]@poses[0][uid].inverted()))
            actual=transform(xyz*.001,align@mats[owner[uid]])*1000
            worst=max(worst,float(np.linalg.norm(actual-ref,axis=1).max()))
        dock[key]=dict(placement_max_mm=worst,transforms_m={h:a.tolist() for h,a in offsets.items()})
        assert worst<.002,worst
    record['d2']=dock

assert report['triangles']<=250000 and report['materials']<=40
assert set(x.anim)=={'CoreTray','ArmsCycle','ToGatling','ToTwin'}
assert all(not fc.data_path.endswith('scale') for action in bpy.data.actions for layer in action.layers
           for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves)
weights=np.array(x.lights['weights'])
size=0
assert x.lights['expressions']==list(x.ext['expressions']['custom'])==['sel'+str(j) for j in range(size)]
assert weights.shape==(96,size) and x.lights['fps']==24
mats=x.doc['materials']
ids={m['name'][3:]:i for i,m in enumerate(mats)}
toon='VRMC_materials_mtoon'
assert toon in x.doc['extensionsUsed']
expected={key for key in ids if glow(key)}
assert {key for key,i in ids.items() if toon in mats[i].get('extensions',{})}==expected
assert all(mats[ids[k]]['extensions'][toon]['specVersion']=='1.0' for k in expected)

report['lights']=dict(expressions=0,frames=96,mtoon_materials=len(expected),steady=sorted(expected))
for k in expected:
    mat=mats[ids[k]]
    assert np.allclose(np.array(mat['emissiveFactor'])*.08,mat['pbrMetallicRoughness']['baseColorFactor'][:3])
for frame in weights:
    for value in x.colors(frame):assert value.min()>=0 and value.max()<=1
class Group:
    def __init__(self,parts):
        self.bones=set(i for i,_,_ in parts)
        arrays=[t for _,t,_ in parts]
        self.v,self.f=np.unique(np.vstack(arrays).reshape(-1,3),axis=0,return_inverse=True)
        self.f=self.f.reshape(-1,3).tolist()
        self.labels=[k for _,arr,k in parts for _ in arr]
        self.cache={}
    def pose(self,m):
        key=m.tobytes()
        if key not in self.cache:
            v=transform(self.v*.001,m)*1000
            self.cache[key]=[v.min(0),v.max(0),None,m]
        return self.cache[key]
    def tree(self,p):
        if p[2] is None:
            v=transform(self.v*.001,p[3])*1000
            p[2]=BVHTree.FromPolygons(v.tolist(),self.f,all_triangles=True)
        return p[2]
g={region:Group(parts) for region,parts in regions.items()}
moving=set(g)-{'Body','Spine','Mount'}
pairs=[(a,b) for a,b in combinations(g,2) if a in moving or b in moving]
hits={}
def contact(a,b,pa,pb):
    if np.any(pa[0]>pb[1]) or np.any(pb[0]>pa[1]):return {}
    key=a,b,id(pa),id(pb)
    if key not in hits:
        hits[key]=Counter(g[a].labels[u]+' | '+g[b].labels[v] for u,v in g[a].tree(pa).overlap(g[b].tree(pb)))
    return hits[key]
def delta(mats,other):
    maximum=0
    for k,h in g.items():
        i=next(iter(h.bones));diff=mats[i]-other[i]
        if diff.any():maximum=max(maximum,float(np.linalg.norm(transform(h.v*.001,diff),axis=1).max()*1000))
    return maximum

report['motion']={}
for clip,count,suffix in [('CoreTray',205,'tray'),('ArmsCycle',96,'cycle'),('ToGatling',145,'gatling'),('ToTwin',145,'twin')]:
    side=json.loads(path(suffix+'.json').read_text())
    assert side['frames']==count and side['fps']==24 and len(side['tracks'])==len(x.anim[clip])
    track_error=0
    for ((j,prop),values),t in zip(x.anim[clip].items(),side['tracks']):
        assert t['bone']==bone(j) and t['rotation']==(prop=='rotation') and len(values)==count
        flip=[1,-1,-1,1] if t['rotation'] else [-1,1,1]
        track_error=max(track_error,float(np.max(abs((values*flip).ravel()-t['data']))))
    assert track_error<1e-8
    rig.animation_data.action=None
    for pb in rig.pose.bones:pb.matrix_basis=M.Identity(4)
    rig.animation_data.action=bpy.data.actions[clip]
    frames=[];err=0;hold=0;heights=[];floors=[]

    counts=[];worst=Counter();per_group=Counter()
    events=defaultdict(list);feet=[];margin=defaultdict(list);anchors=[]

    for f in range(1,count+1):
        s.frame_set(f)
        mats=x.matrices(clip,f)
        frames.append(mats)
        for i,m in mats.items():
            pb=rig.pose.bones[bone(i)]
            actual=np.array(pb.matrix@pb.bone.matrix_local.inverted())
            err=max(err,float(abs(m-actual).max()))
        posed={}
        for k,h in g.items():
            m=mats[next(iter(h.bones))]
            assert all(abs(mats[j]-m).max()<1e-6 for j in h.bones)
            posed[k]=h.pose(m)

        heights.append(max(float(p[1][2]) for p in posed.values()))
        floors.append(min(float(p[0][2]) for p in posed.values()))
        feet.append([round(float(posed['GunGrip'+h][0][2]),5) for h in 'RL'])
        p=transform(center*.001,posed['Core'][3])*1000
        for k,h in g.items():
            if k=='Core':continue
            margin[k].append(h.tree(posed[k]).find_nearest(p)[3]-radius)
        cnt=0;tc=0
        for a,b in pairs:
            # A positive sphere clearance excludes any core triangle overlap.
            if 'Core' in (a,b) and margin[b if a=='Core' else a][-1]>0:continue
            found=contact(a,b,posed[a],posed[b])
            if found:
                cnt+=len(found);tc+=sum(found.values())
                per_group[a+' | '+b]+=1
                for k,val in found.items():
                    events[k].append(f)
                    worst[k]=max(worst[k],val)
        counts.append([cnt,tc])
    diff=delta(frames[0],frames[-1])
    def spans(vals):
        rows=[]
        for v in vals:
            if not rows or rows[-1][-1]+1<v:rows.append([v,v])
            else:rows[-1][-1]=v
        return rows
    hits_by_part={k:spans(v) for k,v in events.items()}
    record=dict(frames=count,channels=len(side['tracks']),vrm_blend_matrix_max=err,unity_track_max=track_error,
        height_range_mm=[min(heights),max(heights)],minimum_floor_mm=min(floors),end_delta_mm=diff,
        foot_order=['R','L'],foot_min_z_mm_by_frame=feet,lowest_z_by_frame_mm=floors,
        tested_region_pairs_per_frame=len(pairs),intersections_by_frame=counts,region_pair_hit_frames=per_group,
        peak_triangles_by_part=worst,part_intervals=hits_by_part,
        core_clearance_mm={k:min(v) for k,v in margin.items()})
    if clip=='CoreTray':
        record['reverse_delta_mm']=max(delta(a,b) for a,b in zip(frames,reversed(frames)))
        record['travel_mm']=-float(posed['Core'][3][1,3]-frames[87][next(iter(g['Core'].bones))][1,3])*-1000
    if clip!='ArmsCycle':
        a,b=(88,118) if clip=='CoreTray' else (121,145)
        record['hold_delta_mm']=max(delta(frames[a-1],m) for m in frames[a-1:b])
    if clip=='ArmsCycle':
        record['barrels_peak_frame_and_stroke_mm']={bone(j):[int(np.argmax(t[:,1]))+1,float(np.ptp(t[:,1])*1000)] for (j,k),t in x.anim[clip].items()}
        assert all(abs(length-48)<.001 for _,length in record['barrels_peak_frame_and_stroke_mm'].values())
    report['motion'][clip]=record
    print(clip,err,diff,record['height_range_mm'],min(floors),min((min(v),k) for k,v in margin.items()),len(events),per_group,flush=True)
    assert err<1e-5 and min(floors)>-.001
    if not clip.startswith('To'):assert diff<.001 and np.max(np.abs(feet))<.001
    if 'hold_delta_mm' in record:assert record['hold_delta_mm']==0
    assert min(v for k,v in record['core_clearance_mm'].items() if k!='Tray')>=1
    assert record['core_clearance_mm']['Tray']>=0
    if clip.startswith('To'):
        verify(clip,frames[-1],record)
        # During axis alignment, groups sharing a rigid displacement count once.
        def moving_count(a,b,side):
            moves=[]
            for key in ('GunGrip','Shin','Belt','Hood','Latch','GunSpin'):
                j=next(iter(g[key+side].bones))
                d=b[j]@np.linalg.inv(a[j])
                if abs(d-np.eye(4)).max()<1e-5:continue
                if not any(abs(u-d).max()<1e-5 for u in moves):moves.append(d)
            return len(moves)
        record['max_distinct_moves_per_side']=max(moving_count(a,b,h) for a,b in zip(frames,frames[1:]) for h in 'RL')
        assert record['max_distinct_moves_per_side']<=4
        assert np.max(np.abs(feet[:73]))<.001
# Check fixed fittings too, including pairs bound to a shared bone.
def static_pairs():
    trees={}
    for k in shells:
        if k in coreparts:continue
        tris=np.vstack(shells[k]).reshape(-1,3)
        trees[k]=(tris.min(0),tris.max(0),BVHTree.FromPolygons(tris.tolist(),
            np.arange(len(tris)).reshape(-1,3).tolist(),all_triangles=True))
    same={};across={}
    for a,b in combinations(trees,2):
        lo,hi,ta=trees[a];lo2,hi2,tb=trees[b]
        if np.any(lo>hi2) or np.any(lo2>hi):continue
        n=len(ta.overlap(tb))
        if n:(same if owner[a]==owner[b] else across)[a+' | '+b]=n
    return dict(same_bone=same,cross_bone=across)
report['static_F1']=static_pairs()
# Check the full straight stroke. Subtract half a sample for a lower bound.
fixed=np.vstack([tri for k,parts in regions.items() if k not in ('BaseRail','SlideA','SlideB','Tray','Core')
                 for _,tri,_ in parts]).reshape(-1,3)
tree=BVHTree.FromPolygons(fixed.tolist(),np.arange(len(fixed)).reshape(-1,3).tolist(),all_triangles=True)
report['sweep']=dict(samples=881,step_mm=.5,door='none',margin_lower_mm=min(
    tree.find_nearest(center-[0,d,0])[3] for d in np.arange(881)*.5)-radius-.25,
    tray_gap_mm=float(rv[:,2].min()-g['Tray'].v[np.abs(g['Tray'].v[:,0])<75,2].max()))
assert report['sweep']['margin_lower_mm']>=1 and not report['armor_issues']

report['scope']='Per frame BVH surface overlaps [part pairs, triangle pairs], including mounting interfaces. Core sphere broad phase. No continuous or containment test.'
(dest/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
