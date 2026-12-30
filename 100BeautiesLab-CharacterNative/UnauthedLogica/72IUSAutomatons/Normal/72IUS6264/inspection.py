"""Reopen the actual saved motion. Broad phase per object, then triangle BVHs."""
import bpy,bmesh,json,hashlib,sys
import numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
from collections import defaultdict,Counter
def check(D,quick=False):
    from steering import CORNERS, command, source, yaw, pivot, signs, HALF, TRACK
    import math
    sc=bpy.context.scene
    steering=[]
    assert sc.frame_end==271
    obs=sorted([o for o in sc.objects if o.type=='MESH'],key=lambda o:o.name)
    names=[o.name for o in obs]; parents=[o.parent.name for o in obs]; groups=sorted(set(parents))
    coords=[]; faces=[]; defects={}; count=0
    for o in obs:
        me=o.data; a=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',a)
        coords.append(a.reshape(-1,3).astype(float))
        t=np.empty(len(me.loop_triangles)*3,'i'); me.loop_triangles.foreach_get('vertices',t); faces.append(t.reshape(-1,3).tolist()); count+=len(t)//3
        bm=bmesh.new(); bm.from_mesh(me)
        bad=sum(not e.is_manifold for e in bm.edges)
        if bad or bm.calc_volume(signed=True)<=0: defects[o.name]=[bad,bm.calc_volume(signed=True)]
        bm.free()
    report=dict(blend_sha256=hashlib.sha256((D/(D.name+'.blend')).read_bytes()).hexdigest(),blender=bpy.app.version_string,units='mm',triangles=count,vertices=sum(map(len,coords)),meshes=len(obs),groups=len(groups),edge_or_volume_issues=defects)
    frames=[]; hits=defaultdict(list); fixed={}; cache={}; zeros=[]; track={}; radius={}; pose={}; inside=defaultdict(list); fixed_inside={}; ray_checks=0
    print('topology',count,len(defects),list(defects)[:10],flush=True)
    for f in ([1,4,11,19,26,32,38,44,48,52,57,63,69,77,88,271] if quick else range(1,272)):
        sc.frame_set(f)
        xf={k:np.array(sc.objects[k].matrix_world) for k in groups}
        pose[f]=np.stack(list(xf.values()))
        if not quick and f>184: continue
        if 88<=f<=184:
            turn=command(f)
            expected=math.copysign(TRACK+HALF/math.tan(math.radians(abs(turn))),turn) if turn else None
            angles=[]; errors=[]; offsets=[]
            for a in CORNERS:
                m=xf['Wheel%d'%a]
                angle=math.atan2(m[1,0],m[0,0])
                assert abs(angle-yaw(a,turn))<1e-5
                angles.append(math.degrees(angle))
                neutral=pose[88][groups.index('Wheel%d'%a)]
                delta=m@np.linalg.inv(neutral)
                p=np.array(pivot(a))
                offsets.append(float(np.linalg.norm(delta[:3,:3]@p+delta[:3,3]-p)))
                if turn:
                    errors.append(float(abs(np.dot(np.array([expected,0,26])-p,m[:3,1]))))
            assert max(offsets)<.001 and max(errors,default=0)<.01
            steering.append(dict(frame=f,inner_command_deg=turn,wheel_deg=angles,centre_x=expected,axis_error_mm=max(errors,default=0),pivot_drift_mm=max(offsets)))
        if not quick and f>88:
            assert np.array_equal(pose[f],pose[source(f)])
            if source(f)!=f: continue
        origin=xf['Drum'][:3,3].copy()
        for m in xf.values(): m[:3,3]-=origin
        if f==88: xf88=xf
        xyz=[a@xf[g][:3,:3].T+xf[g][:3,3] for a,g in zip(coords,parents)]
        low=np.stack([a.min(0) for a in xyz]); high=np.stack([a.max(0) for a in xyz])
        frame=dict(frame=f,zmin=low[:,2].min()+origin[2],height=high[:,2].max()-low[:,2].min(),width=np.ptp(np.vstack((low,high)),axis=0).tolist(),floor=[names[i] for i in np.where(low[:,2]<low[:,2].min()+.01)[0]])
        if f in [1,271]:
            rr={n:float(np.linalg.norm(a+origin-[0,0,174.7],axis=1).max()) for n,a in zip(names,xyz)}
            radius[f]=dict(max_mm=max(rr.values()),outermost=max(rr,key=rr.get),outside={n:r for n,r in rr.items() if r>175})
        trees={}
        def tree(i):
            if i not in trees: trees[i]=BVHTree.FromPolygons(xyz[i].tolist(),faces[i],all_triangles=True)
            return trees[i]
        if f==1:
            # Bound support in every direction. Nearest samples on the 0.5 degree
            # grid are at most 0.5 degree away via a meridian and a parallel.
            from mathutils.kdtree import KDTree
            labels=[o.data.name.split('.')[0] for o in obs]
            protected={D.name[5:],'Book','Control','Address','Address rim','Register','Register bezel','Request','Visor','INT','Selection bar','Twin light','Signal','Signal rim','Direction','Nave cap','Finial'}
            points=np.vstack([a for a,l in zip(xyz,labels) if l not in protected])
            dist=np.linalg.norm(points,axis=1); keep=dist>=173.35
            kd=KDTree(int(keep.sum()))
            for i,v in enumerate(points[keep]/dist[keep,None]): kd.insert(v,i)
            kd.balance()
            az=np.deg2rad(np.arange(720)*.5)
            ring=np.stack([np.cos(az),np.sin(az),np.zeros_like(az)],axis=1)
            worst=0
            for el in np.deg2rad(np.arange(-180,181)*.5):
                worst=max(worst,max(kd.find(v)[2] for v in (ring*np.cos(el)+[0,0,np.sin(el)]).tolist()))
            angle=2*np.arcsin(worst/2)+np.deg2rad(.5)+1e-5
            bound=173.35*np.cos(angle)
            outer={n:rr[n] for n,l in zip(names,labels) if l in protected}
            report['rolling']=dict(min_support_bound_mm=bound,grid_step_deg=.5,max_angle_bound_deg=np.rad2deg(angle),protected_radii=outer,clearance_lower_mm=bound-max(outer.values()))
            print('Rolling clearance',bound-max(outer.values()),max(outer,key=outer.get),flush=True)
            # Equal solid angles on the core. Label the first surface, including trim.
            p=np.vstack(xyz).tolist(); tri=[]; owner=[]
            for o,t,a in zip(obs,faces,xyz):
                tri.extend((np.asarray(t)+len(owner)).tolist())
                owner.extend([o.data.name.split('.')[0]]*len(a))
            scene_tree=BVHTree.FromPolygons(p,tri,all_triangles=True)
            tally=Counter(); rays=32000
            for q in range(rays):
                z=1-2*(q+.5)/rays; a=q*2.399963229728653; s=(1-z*z)**.5
                v=np.array([s*np.cos(a),s*np.sin(a),z])
                ix=scene_tree.ray_cast(v*180,-v,12)[2]
                tally[owner[tri[ix][0]] if ix is not None else 'seam']+=1
            blank=['Vault','Buttress','Belly','Octagram','Crown disc']
            report['plain_shell']=dict(samples=rays,first_hit=tally,plain=blank,percent=100*sum(tally[k] for k in blank)/rays)
            print('plain',report['plain_shell'],flush=True)
        pairs=np.stack(np.where(np.triu(np.all(low[:,None,:]<=high[None,:,:],axis=2)&np.all(high[:,None,:]>=low[None,:,:],axis=2),1)),axis=1)
        n=0
        for i,j in pairs:
            g,h=parents[i],parents[j]
            if g==h and f!=1: continue
            if f>88 and not quick and not (g.startswith('Wheel') or h.startswith('Wheel')):
                assert np.array_equal(xf[g],xf88[g]) and np.array_equal(xf[h],xf88[h])
                continue
            key=(i,j)
            rel=(xf[g][:3,:3].T@(xf[h][:3,:]-xf[g][:3,:])).tobytes()
            desc=names[i]+' / '+names[j]
            if key not in cache or cache[key][0]!=rel:
                c=len(tree(i).overlap(tree(j)))
                inner=''
                if not c:
                    for x,y in ((i,j),(j,i)):
                        if np.all(low[x]>=low[y]) and np.all(high[x]<=high[y]):
                            ray_checks+=1
                            votes=0
                            for direction in [(1,.357,.188),(-.18,1,.31),(.38,-.299,1)]:
                                hit,normal,idx,dist=tree(y).ray_cast(xyz[x][0],direction)
                                if hit is not None and normal.dot(direction)>0: votes+=1
                            if votes>=2: inner=names[x]; break
                cache[key]=(rel,c,inner)
            _,c,inner=cache[key]
            if inner:
                if g==h: fixed_inside[desc]=inner
                else: inside[desc].append(f)
            if not c: continue
            if g==h: fixed[desc]=c
            else: hits[desc].append([f,c]); n+=1
        frame['cross_group_pairs']=n; frames.append(frame)
        if f%10==1: print('frame',f,n,flush=True)
    if not quick:
        assert all(np.array_equal(pose[f],pose[272-f]) for f in range(1,89))
        assert all(np.array_equal(pose[f],pose[source(f)]) for f in pose)
        assert all(np.array_equal(pose[88],pose[f]) for f in range(182,185))
        assert all(abs(r['height']-590)<.001 and len(r['floor'])==4 and all('Tyre' in v for v in r['floor']) for r in frames if r['frame']>=88)
        assert all(not command(f) for f in range(182,272))
        radius[271]=radius[1]
    static={'Drum'}
    def is_seat(pair):
        return all(s.split(' • ')[0] in static for s in pair.split(' / '))
    seats={k:v[0][1] for k,v in hits.items() if is_seat(k)}
    active={k:v for k,v in hits.items() if not is_seat(k)}
    for frame in frames: frame['moving_pairs']=frame['cross_group_pairs']-len(seats)
    print('moving',len(active),list(active)[:8],'inside',list(inside)[:12],flush=True)
    report.update(static_mounts=seats,moving_hits=active,containment_tests=ray_checks,possible_containment=inside,internal_fixed_containment=fixed_inside,core=radius,opening=[r for r in frames if r["frame"]<=88],internal_fixed_overlaps=fixed,cross_group_intersections=hits,identical_reverse_and_hold=not quick,max_orthogonality_error=float(max(abs(a[:,:3,:3].transpose(0,2,1)@a[:,:3,:3]-np.eye(3)).max() for a in pose.values())))
    if not quick:
        report['tested_frames']=len(pose)
        unique={row['frame']:row for row in frames}
        report['moving_pair_counts']=[unique[source(f)]['moving_pairs'] for f in range(1,272)]
        report['source_frames']=[source(f) for f in range(1,272)]
        report['steering_poses']=[r for r in frames if r['frame']>=88]
        for r in steering:
            r['source']=source(r['frame'])
            r['moving_pairs']=unique[r['source']]['moving_pairs']
        assert len(steering)==97
        report['steering']=dict(corners=CORNERS,frames=steering,straight_before_fold=[182,183,184])
        print('STEERING',len(steering),max(r['axis_error_mm'] for r in steering),max(r['pivot_drift_mm'] for r in steering),flush=True)
    (D/('quick.json' if quick else 'inspection.json')).write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
    print('core',radius,'open',frames[-2 if quick else -1],flush=True)
    print('contacts',len(hits),Counter(tuple(k.split(' • ')[1].split('.')[0] for k in s.split(' / ')) for s in hits),flush=True)
if __name__=='__main__': check(Path(__file__).resolve().parent,'quick' in sys.argv)

