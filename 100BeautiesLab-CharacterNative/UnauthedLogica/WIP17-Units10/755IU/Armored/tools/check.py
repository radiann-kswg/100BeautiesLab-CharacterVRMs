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
            [study,corefile,units10/'logo/LogicheskiyRomantica_Industry.svg',*dest.glob(model+'-*')]})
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
    region=area if area.startswith(('Rocker','Hatch','Core','Tray','Slide','Spine','Mount')) else 'Body'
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
for label,arrays in shells.items():volume(label,arrays)
print('shells',stats,len(issues),list(issues.items())[:15],flush=True)
report['shells']={k:stats[k] for k in ('positive','negative','zero','open')}
report['shell_issues']=issues
normal=list(core())
error=0
for label,v,f,_ in normal:
    if label in coreparts:
        error=max(error,float(np.linalg.norm(coreparts[label]-center-v[f],axis=-1).max()))
assert set(coreparts)==keep_core(normal)
rv=np.vstack(list(coreparts.values())).reshape(-1,3)
radius=float(np.linalg.norm(rv-center,axis=1).max())
assert radius<=175 and error<.001
assert len([k for k in coreparts if k.startswith('head logo')])==7
assert len([k for k in shells if k.startswith('Spine crest')])==7
assert 'Hull mark АМ-ЛГ 755ИУ.ИД1' in shells
report['core']=dict(center_mm=center.tolist(),radius_mm=radius,diameter_mm=radius*2,kept_parts=len(coreparts),
    source_parts=len(normal),source_F1_max_mm=error,source_radius_mm=float(max(np.linalg.norm(v,axis=1).max() for _,v,_,_ in normal)))
print('core',report['core'],flush=True)
if 'shells' in sys.argv:sys.exit(0)
assert not issues
assert report['triangles']<=250000 and report['materials']<=40
assert set(x.anim)=={'CoreTray','TurretCycle'}
assert all(not fc.data_path.endswith('scale') for action in bpy.data.actions for layer in action.layers
           for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves)
assert len(x.ext['expressions']['custom'])==10
weights=np.array(x.lights['weights'])
assert weights.shape==(480,10) and x.lights['fps']==24 and weights.min()>=0 and weights.sum(1).max()<=1
mats=x.doc['materials']
ids={m['name'][4:]:i for i,m in enumerate(mats)}
toon='VRMC_materials_mtoon'
assert toon in x.doc['extensionsUsed']
digits={p+str(i) for p in ('Wire','Gas') for i in range(10)}
slots={'Slot'+str(k) for k in leaks}
glass={'Glass','Bulb'}
expected=digits|slots|glass
assert {key for key,i in ids.items() if toon in mats[i].get('extensions',{})}==expected
off,dark=x.colors([0]*10)
assert not dark.any()
for key in expected:
    i=ids[key]
    m=mats[i]
    t=m['extensions'][toon]
    assert t['specVersion']=='1.0' and not t['transparentWithZWrite']
    assert t['renderQueueOffsetNumber']==(-order.index(int(key[-1])) if key in digits else 0)
    if key in slots:
        assert m['emissiveTexture']=={'index':0} and m.get('alphaMode','OPAQUE')=='OPAQUE'
    else:
        assert m['alphaMode']=='BLEND' and not m['doubleSided'] and 0<off[i,3]<=.16
        if key in glass:assert off[i,3]<.06
        else:assert t['shadeColorFactor']==[0,0,0]
assert x.lights['expressions']==['digit'+str(i) for i in range(10)]
for f in range(480):
    digits,guns,_,_=state(f)
    assert np.allclose(digits,weights[f])
    for i in range(10):
        key=next(j for j in x.keys if bone(j)=='Rocker'+str(i))
        q=x.anim['TurretCycle'][key,'rotation'][f]
        assert np.linalg.norm(q-[sin(rad(-37*guns[i])),0,0,cos(rad(-37*guns[i]))])<1e-6
for n in range(10):
    expr=x.ext['expressions']['custom']['digit'+str(n)]
    assert not expr['isBinary'] and set(expr)=={'isBinary','materialColorBinds'}
    binds=expr['materialColorBinds']
    active={ids[p+str(n)] for p in ('Wire','Gas')}
    lit=active|{ids['Slot'+str(k)] for k in leaks if n&k}
    assert Counter((b['material'],b['type']) for b in binds)==Counter(
        [(i,'color') for i in active]+[(i,'emissionColor') for i in lit])
    assert all(len(b['targetValue'])==4 and all(0<=v<=1 for v in b['targetValue']) for b in binds)
    rgba,rgb=x.colors(np.eye(10)[n])
    assert set(np.flatnonzero(np.any(rgba!=off,axis=1)))==active
    assert np.array_equal(rgba[ids['Wire'+str(n)]],[0,0,0,1])
    assert np.isclose(rgba[ids['Gas'+str(n)],3],.34)
    for i in lit:
        color=rgb[i]*(2 if i not in active else 1)
        srgb=np.rint(255*(1.055*color**(1/2.4)-.055))
        assert np.array_equal(srgb,[255,138,51] if i==ids['Wire'+str(n)] else [255,106,26])
    areas={objs[name]['area'] for name,(_,_,_,mat,_,_) in x.parts.items() if rgb[mat].any()}
    assert areas=={'Digit'+str(n),'Console'+str(n),'Rocker'+str(n)}|{'Slot'+str(k) for k in leaks if n&k}
def peak(samples):
    high=0
    for w in samples:
        rgba,rgb=x.colors(w)
        assert np.all((rgba>=0)&(rgba<=1)) and np.all((rgb>=0)&(rgb<=1))
        high=max(high,float(rgb.max()))
    return high
pairs=list(combinations(np.eye(10),2))
report['lights']=dict(expressions=10,frames=480,max_sum=float(weights.sum(1).max()),end_delta=float(abs(weights[0]-weights[-1]).max()),
    mtoon_materials=len(expected),pair_count=len(pairs),wire_srgb='#FF8A33',gas_srgb='#FF6A1A',
    alpha_off_on={p:[round(float(off[ids[p+'5'],3]),4),alpha] for p,alpha in [('Wire',1),('Gas',.34)]},
    glass_alpha={p:round(float(off[ids[p],3]),4) for p in sorted(glass)},
    peak_linear=peak(weights),peak_pair_crossfade=peak((a+b)*.5 for a,b in pairs),all_off=True,
    peak_pair_full=peak(a+b for a,b in pairs))
assert report['lights']['peak_pair_full']<=1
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

report['motion']={}
for clip,count,suffix in [('CoreTray',205,'tray'),('TurretCycle',480,'cycle')]:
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
    well_hits=Counter()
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
            gap=min(g[k].tree(posed[k]).find_nearest(V(center))[3] for k in ['Body','HatchL','HatchR','Spine'])
            report['core'].update(nearest_wall_mm=gap,wall_margin_mm=gap-radius,bed_gap_mm=float(rv[:,2].min()-693.1))
        if clip=='CoreTray' and 88<=f<=118:hold=max(hold,delta(mats,frames[87]))
        floors.append(float(min(p[0][2] for p in posed.values())))
        heights.append(float(max(p[1][2] for p in posed.values()))-floors[-1])
        pairs_hit=0;tris_hit=0
        for a,b in pairs:
            found=contact(a,b,posed[a],posed[b])
            if found:
                pairs_hit+=len(found);tris_hit+=sum(found.values())
                per_group[a+' | '+b]+=1

                for label in found:
                    if 'Hull well' in label:well_hits[label]+=1
                    categories['well' if 'Hull well' in label else 'pin' if 'Hull pin' in label else
                               'block' if 'Hull hinge block' in label else 'other']+=1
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
        record['travel_mm']=float((frames[87][coreid]-frames[0][coreid])[1,3]*1000)
        assert abs(record['travel_mm']-584)<.001
    record['part_pair_frames']=categories
    record['well_hit_frames']=well_hits
    record['moving_vs_central_housing_hits']=sum(n for k,n in per_group.items() if 'Spine' in k)
    record['door_core_tray_slide_hits']=sum(n for k,n in per_group.items() if any(t in k for t in ('Hatch','Core','Tray','Slide')))
    assert record['moving_vs_central_housing_hits']==record['door_core_tray_slide_hits']==0
    report['motion'][clip]=record
    print(clip,err,diff,record['height_range_mm'],per_group,worst.most_common(10),flush=True)
    assert err<1e-5 and max(abs(np.array(heights)-1510))<.01 and max(map(abs,floors))<.01 and max(hold,diff)<.001
report['scope']='Per frame [part pairs, triangle pairs]. BVH surface overlap between regions, excluding fixed-fixed pairs. Includes mounting interfaces. No continuous or containment test.'
(dest/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
