# verify.py <armed.blend> <source.blend>: the gear against the doors, the tray, the body and the ground, over the whole clip
import bpy,sys,json,numpy as np,trimesh,fcl,itertools,collections
src=sys.argv[1];base=sys.argv[2]
def load(p):
    bpy.ops.wm.open_mainfile(filepath=p);arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];R={b.name:np.array(b.matrix_local) for b in arm.data.bones};O={}
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        me=o.data;me.calc_loop_triangles();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);t=np.empty(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get('vertices',t)
        O[o.name]=(o.vertex_groups[0].name,v.reshape(-1,3),t.reshape(-1,3),bool(o.get('ArmedKit')))
    P={}
    for f in range(1,206):
        bpy.context.scene.frame_set(f);P[f]={b.name:np.array(b.matrix)@np.linalg.inv(R[b.name]) for b in arm.pose.bones}
    return O,P
O,P=load(src)
ap=lambda M,v:v@M[:3,:3].T+M[:3,3]
A=np.vstack([ap(P[1][b],v) for b,v,t,n in O.values()])*1000;print('bbox f1',A.min(0).round(1),A.max(0).round(1))
tri=sum(len(t) for b,v,t,n in O.values());new=[n for n,x in O.items() if x[3]];print('triangles',tri,'new parts',len(new),'their triangles',sum(len(O[n][2]) for n in new))
lo=[min((ap(P[f][b],v)[:,2].min()*1000,n) for n,(b,v,t,x) in O.items()) for f in range(1,206,6)];print('lowest z over the clip',min(lo),max(lo))
feet=[(n,round(ap(P[1][b],v)[:,2].min()*1000,2)) for n,(b,v,t,x) in O.items() if ap(P[1][b],v)[:,2].min()*1000<1.0];print('on the floor',feet[:8])
# groups by bone
side=lambda b:'L' if b.lower().startswith('left') else 'R' if b.lower().startswith('right') else ''
def grp(b):
    if 'Fore' in b: return {'ForeUpper':'body','ForeLower':'shinF','ForePad':'footF'}[b.replace('left','').replace('right','')]+('' if 'Upper' in b else side(b))
    if b=='Third': return 'shinT'
    q=b.replace('left','').replace('right','')
    return {'LowerArm':'pod','Hand':'pod','UpperArm':'arm','Shoulder':'arm','UpperLeg':'thigh','LowerLeg':'shin','Foot':'foot'}.get(q,'tray' if b=='CoreTray' or b.startswith('Guide') else 'door' if b.startswith('Bay') else 'body')+side(b)
G={n:grp(x[0]) for n,x in O.items()};ok=lambda a,b:a!=b and not({a,b}<={'podL','armL'} or {a,b}<={'podR','armR'} or {a,b}<={'armL','body'} or {a,b}<={'armR','body'} or a[:4] in('shin','foot') and b[:4] in('shin','foot') and a[4:]==b[4:] or {a,b}<={'body','shinFL'} or {a,b}<={'body','shinFR'} or {a,b}<={'body','shinT'} or {a,b}<={'body','thighL'} or {a,b}<={'body','thighR'} or {a,b}<={'thighL','shinL'} or {a,b}<={'thighR','shinR'} or {a,b}<={'body','door'} or {a,b}<={'body','tray'} or {a,b}<={'door','tray'})
B={}
for n,(b,v,t,x) in O.items(): m=fcl.BVHModel();m.beginModel(len(v),len(t));m.addSubModel(v*1000,t);m.endModel();B[n]=m
def tf(M): return fcl.Transform(M[:3,:3],M[:3,3]*1000)
hit=collections.defaultdict(list);bb={n:(x[1].min(0),x[1].max(0)) for n,x in O.items()}
C={n:np.array(list(itertools.product(*zip(*bb[n])))) for n in O}
for f in [1,4,7,10,13,16,20,24,30,42,55,70,88,103]:
    bx={n:(lambda q:(q.min(0),q.max(0)))(ap(P[f][O[n][0]],C[n])) for n in O}
    ns=[n for n in O]
    for i,a in enumerate(ns):
        for b in ns[i+1:]:
            if not(O[a][3] or O[b][3]) or not ok(G[a],G[b]): continue
            if (bx[a][0]>bx[b][1]).any() or (bx[b][0]>bx[a][1]).any(): continue
            r=fcl.CollisionResult();
            if fcl.collide(fcl.CollisionObject(B[a],tf(P[f][O[a][0]])),fcl.CollisionObject(B[b],tf(P[f][O[b][0]])),fcl.CollisionRequest(num_max_contacts=200,enable_contact=True),r):
                pts=np.array([c.pos for c in r.contacts]);hit[(G[a],G[b],a,b)].append((f,round(float(np.ptp(pts,axis=0).max()),1)))
print('hits',len(hit))
for k,v in sorted(hit.items()): print(' ',k,v[:8])
# parts that were not touched are the same as before
O0,P0=load(base);bad=[n for n,x in O.items() if not x[3] and (n not in O0 or len(O0[n][1])!=len(x[1]) or np.abs(O0[n][1]-x[1]).max()>1e-6)];print('changed originals',bad,'core parts',sum(n.startswith('Core_') for n in O),sum(n.startswith('Core_') for n in O0))
A0=np.vstack([ap(P0[1][b],v) for b,v,t,n in O0.values()])*1000;print('height before/after',A0[:,2].max().round(1),A[:,2].max().round(1))
