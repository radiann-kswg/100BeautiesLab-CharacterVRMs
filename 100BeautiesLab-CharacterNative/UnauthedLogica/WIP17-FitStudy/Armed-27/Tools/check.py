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
            [study,corefile,units10/'logo/LogicheskiyRomantica_Industry.svg',study.with_suffix('.py'),*dest.glob(model+'-*')]})
assert s.render.fps==24 and len(rig.data.bones)==len(x.keys)
import source
source.ratio=s['ratio']
driven={bone(i) for clip in x.anim.values() for i,_ in clip}
def region_of(area):
    if area in driven:return area
    if area in ('Tray','Slide','Core','Carry','High','Low','leftDoor','rightDoor') or area.startswith(('Port','Gate','Row')):return area
    if unit=='82' and area in ('leftLowerArm','leftHand'):return 'Blade'
    return 'Body'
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
    region=region_of(area)
    assert np.allclose(np.linalg.norm(normals,axis=1),1,atol=1e-5)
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
def distance(a,b):
    tree=BVHTree.FromPolygons(b.reshape(-1,3).tolist(),np.arange(b.size//3).reshape(-1,3).tolist(),all_triangles=True)
    pts=np.vstack([np.unique(a.reshape(-1,3),axis=0),a.mean(1)])
    return max(tree.find_nearest(p)[3] for p in pts)
for label,v,f,_ in normal:
    tri=coreparts[label]-center
    if reduced(label,len(f)):
        internal[label]=dict(original=len(f),final=len(tri),sampled_max_mm=max(distance(v[f],tri),distance(tri,v[f])))
    else:
        a,b,c=np.asarray((v+center)*.001,'f')[f].transpose(1,0,2)
        keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-14
        removed+=int(sum(~keep))
        error=max(error,float(np.linalg.norm(tri-v[f[keep]],axis=-1).max()))
print("radius",radius,flush=True)
assert radius<175 and error<.001
assert len([k for k in coreparts if 'LTI' in k])>0
assert not any('LTI' in k for k in shells if k not in coreparts)
report['core']=dict(center_mm=center.tolist(),radius_mm=radius,diameter_mm=radius*2,kept_parts=len(coreparts),
    source_parts=len(normal),lti_parts=[k for k in coreparts if 'LTI' in k],unchanged_parts_F1_max_mm=error,removed_tiny_triangles=removed,internal=internal,
    source_radius_mm=float(max(np.linalg.norm(v,axis=1).max() for _,v,_,_ in normal)))
print('core',radius,error,len(internal),flush=True)
plate={}
for label,arrays in shells.items():
    if not label.startswith('Armor | '):continue
    pts=np.vstack(arrays)
    plate[label]=dict(triangles=len(pts),left=bool(pts.mean((0,1))[0]>0))
for label,row in plate.items():
    assert ('7274' in label)==row['left']
assert len(plate)==2 and 'Armor | АМ-ЛГ 7274ИС'+unit in plate
report['plates']=plate
print('triangles',report['triangles'],flush=True)
assert set(x.anim)=={'CoreTray','ArmsCycle'}
assert all(not fc.data_path.endswith('scale') for action in bpy.data.actions for layer in action.layers
           for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves)
weights=np.array(x.lights['weights'])
size=len(lamp_keys())
assert x.lights['expressions']==list(x.ext['expressions']['custom'])==lamp_keys()
assert weights.shape==(96,size) and x.lights['fps']==24
mats=x.doc['materials']
ids={m['name'][3:]:i for i,m in enumerate(mats)}
toon='VRMC_materials_mtoon'
assert toon in x.doc['extensionsUsed']
expected={key for key in ids if glow(key)}
assert {key for key,i in ids.items() if toon in mats[i].get('extensions',{})}==expected
assert all(mats[ids[k]]['extensions'][toon]['specVersion']=='1.0' for k in expected)
if 'Heat' in ids:assert np.allclose(mats[ids['Heat']]['emissiveFactor'],[.93,.24,.018])
assert np.allclose(mats[ids['Output']]['emissiveFactor'],[.016,.64,.72])
def peak(samples):
    high=0
    for w in samples:
        rgba,rgb=x.colors(w)
        assert np.all((rgba>=0)&(rgba<=1)) and np.all((rgb>=0)&(rgb<=1))
        high=max(high,float(rgb.max()))
    return high
pairs=list(combinations(np.eye(size),2))
report['lights']=dict(expressions=size,frames=96,output_lamps=size,keys=lamp_keys(),active_frames=weights.sum(0).tolist(),max_sum=float(weights.sum(1).max()),
    end_delta=float(abs(weights[0]-weights[-1]).max()) if size else 0,
    mtoon_materials=len(expected),pair_count=len(pairs),peak_linear=peak(weights),
    peak_pair_crossfade=peak((a+b)*.5 for a,b in pairs),peak_pair_full=peak(a+b for a,b in pairs))
# Aggregate fixed regions, retaining the part label for every triangle.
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
        hits[key]=dict(Counter(g[a].labels[u]+' | '+g[b].labels[v] for u,v in g[a].tree(pa).overlap(g[b].tree(pb))))
    return hits[key]
def delta(mats,other):
    maximum=0
    for k,h in g.items():
        i=next(iter(h.bones));diff=mats[i]-other[i]
        if diff.any():maximum=max(maximum,float(np.linalg.norm(transform(h.v*.001,diff),axis=1).max()*1000))
    return maximum

# Index fixed part pairs separately. A mounting overlap never exempts a moving pair.
fixed_parts=defaultdict(list)
for b,tri,label in regions['Body']:fixed_parts[label].append(tri)
catalog=[]
fixed_pairs=[]
for label,arrays in fixed_parts.items():
    flat=np.vstack(arrays).reshape(-1,3)
    lo,hi=flat.min(0),flat.max(0)
    tree=BVHTree.FromPolygons(flat.tolist(),np.arange(len(flat)).reshape(-1,3).tolist(),all_triangles=True)
    for other,a,b,t in catalog:
        if np.all(hi>=a) and np.all(b>=lo) and tree.overlap(t):fixed_pairs.append([other,label])
    catalog.append((label,lo,hi,tree))
report['fixed_body_surface_pairs']=fixed_pairs
report['motion']={}
for clip,count,suffix in [('CoreTray',205,'tray'),('ArmsCycle',96,'cycle')]:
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


    feet=[k for k in ('leftFoot','rightFoot','leftWheel','rightWheel') if any(bone(b)==k for b,v,*_ in x.parts.values())]
    if not feet:feet=['chest']
    foot_vertices={key:(next(j for j in x.keys if bone(j)==key),np.vstack([v for b,v,*_ in x.parts.values() if bone(b)==key])) for key in feet}
    wheel_samples=[]
    if unit=='189':
        wheels=[(label,b,tri.reshape(-1,3)) for b,tri,label in regions['Body'] if label.startswith('Armor Tyre')]
        assert len(wheels)==8
    ground=[]
    counts=[];worst=Counter();per_group=Counter()
    categories=Counter()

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
        if f==1 and clip=='CoreTray':
            gap=min(g[k].tree(posed[k]).find_nearest(V(center))[3] for k in (['Body','Hatch'] if series==4 else ['Body','leftDoor','rightDoor']))
            report['core'].update(nearest_wall_mm=gap,wall_margin_mm=gap-radius,bed_gap_mm=float(rv[:,2].min()-max(t[:,:,2].max() for _,t,k in regions['Tray'] if k.startswith('Bed '))))
        if clip=='CoreTray' and 88<=f<=118:hold=max(hold,delta(mats,frames[87]))
        floors.append(float(min(p[0][2] for p in posed.values())))
        heights.append(float(max(p[1][2] for p in posed.values()))-floors[-1])
        sole=[]
        for key in feet:
            j,v=foot_vertices[key]
            sole.append(float(transform(v,mats[j])[:,2].min()*1000))
        ground.append(sole)
        if unit=='189':
            wheel_samples.append([float(transform(v*.001,mats[j])[:,2].min()*1000) for _,j,v in wheels])
        pairs_hit=0;tris_hit=0
        for a,b in pairs:
            found=contact(a,b,posed[a],posed[b])
            if found:
                pairs_hit+=len(found);tris_hit+=sum(found.values())
                per_group[a+' | '+b]+=1

                for label in found:
                    categories[a+' | '+b]+=1
                for label,val in found.items():worst[label]=max(worst[label],val)
        counts.append([pairs_hit,tris_hit])
    diff=delta(frames[0],frames[-1])
    record=dict(frames=count,channels=len(side['tracks']),vrm_blend_matrix_max=err,unity_track_max=track_error,
        height_range_mm=[min(heights),max(heights)],floor_abs_max_mm=max(map(abs,floors)),end_delta_mm=diff,
        tested_region_pairs_per_frame=len(pairs),intersections_by_frame=counts,region_pair_hit_frames=per_group,
        peak_triangles_by_part=worst)
    if clip=='CoreTray':
        record['hold_delta_mm']=hold
        record['reverse_delta_mm']=max(delta(a,b) for a,b in zip(frames,reversed(frames)))
        coreid=next(iter(g['Core'].bones))
        record['travel_mm']=float(np.dot((frames[87][coreid]-frames[0][coreid])[:3,3],direction)*1000)
        doorid=next(iter(g['Hatch' if series==4 else 'leftDoor'].bones))
        record['open_angle_deg']=math.degrees(math.atan2(frames[32][doorid][0,1],frames[32][doorid][1,1]))
        if series==4:record['open_angle_deg']=math.degrees(math.atan2(frames[32][doorid][1,2],frames[32][doorid][1,1]))
        assert abs(record['travel_mm']-travel)<.001
    else:
        angles={};stroke={}
        for (j,prop),v in x.anim[clip].items():
            if prop=='rotation':
                vals=np.degrees(2*np.arctan2(np.linalg.norm(v[:,:3],axis=1),v[:,3]))
                angles[bone(j)]=float(vals.max())
            else:stroke[bone(j)]=float(np.linalg.norm(v-v[0],axis=1).max()*1000)
        record.update(twist_peak_deg=angles,stroke_mm=stroke)
        wheel_steps={}
        for (j,prop),values in x.anim[clip].items():
            if 'Wheel' not in bone(j):continue
            angle=np.unwrap(2*np.arctan2(values[:,0],values[:,3]))
            assert np.allclose(np.diff(angle),-4*pi/95,atol=.00001)
            wheel_steps[bone(j)]=float((angle[-1]-angle[0])/(2*pi))
        record['wheel_turns']=wheel_steps
    h=np.array(ground)
    record.update(foot_order=feet,foot_min_z_mm_by_frame=ground,peak_lift_mm=h.max(0).tolist(),
                  lowest_mm=float(h.min()),minimum_contacts=int((abs(h)<.001).sum(1).min()))
    print('feet',h.min(),h.max(0),record['minimum_contacts'],flush=True)
    record['floor_range']=[min(floors),max(floors)]
    if unit=='189':
        assert np.max(np.abs(wheel_samples))<.001 and np.min(wheel_samples)>=0
        record.update(tyres=[label for label,_,_ in wheels],tyre_min_z_mm_by_frame=wheel_samples)
    record['part_pair_frames']=categories

    record['moving_vs_central_housing_hits']=sum(n for k,n in per_group.items() if 'Body' in k)
    record['door_core_tray_slide_hits']=sum(n for k,n in per_group.items() if any(t in k for t in ('Door','Core','Tray','Slide')))

    report['motion'][clip]=record
    print(clip,err,diff,record['height_range_mm'],per_group,worst.most_common(30),flush=True)
    assert err<1e-5 and hold<.001
# Sweep the hinge on the actual rigid geometry including the seat, hinges and runners.
def bvh(a):
    return BVHTree.FromPolygons(a.reshape(-1,3).tolist(),np.arange(a.size//3).reshape(-1,3).tolist(),all_triangles=True)
doors=['Hatch'] if series==4 else ['leftDoor','rightDoor']
def at(k):
    m=x.matrices('CoreTray',88)[next(iter(g[k].bones))]
    return np.vstack([transform(t*.001,m)*1000 for _,t,_ in regions[k]])
static=np.vstack([at(k) for k in g if k not in (*doors,'Tray','Slide','Core')])
fixedtree=bvh(static)
trees=[bvh(at(k)) for k in doors]
# Hinge contacts are reported per frame above. This sweep tests the core path.
guides={'Slide':bvh(np.vstack([t for _,t,_ in regions['Slide']])),
        'Tray':bvh(np.vstack([t for _,t,k in regions['Tray'] if not k.startswith('Pad ')]))}
alltrees=dict(fixed=fixedtree,**dict(zip(doors,trees)),**guides)
nearest={k:1e6 for k in alltrees}
for d in np.arange(2*travel+1)*.5:
    for k,t in alltrees.items():
        p=center+np.array(direction)*d*dict(Tray=0,Slide=.5).get(k,1)
        nearest[k]=min(nearest[k],t.find_nearest(p)[3])
report['sweep']=dict(door_samples=205,path_samples=2*travel+1,minimum_center_mm=nearest,
    support_xyz_gap_mm=json.loads(s['support_mm']),
    radius_margin_lower_mm={k:d-radius-dict(Tray=0,Slide=.125).get(k,.25) for k,d in nearest.items()})
print('sweep',nearest,flush=True)
report['scope']='Per frame [part pairs, triangle pairs]. BVH surface overlap between regions, with fixed body pairs listed separately. Includes mounting interfaces. No continuous or containment test.'
(dest/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

assert min(report['sweep']['radius_margin_lower_mm'].values())>=1
assert not report['armor_issues']
assert report['triangles']<=250000 and report['materials']<=40
assert all(not a['region_pair_hit_frames'] for a in report['motion'].values())
