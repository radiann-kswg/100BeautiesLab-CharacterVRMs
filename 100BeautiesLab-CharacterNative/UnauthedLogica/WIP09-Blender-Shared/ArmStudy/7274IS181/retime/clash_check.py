import bpy,sys,json,numpy as np,trimesh,collections
src,out=sys.argv[1],sys.argv[2];step=int(sys.argv[3]) if len(sys.argv)>3 else 3;TH=float(sys.argv[4]) if len(sys.argv)>4 else 1.0
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene
ms=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render]
def bone(o):
    if o.parent_type=='BONE' and o.parent_bone: return o.parent_bone
    g=[v.name for v in o.vertex_groups]
    return g[0] if len(g)==1 else ('|'.join(sorted(g)) if g else 'ROOT:'+o.name)
B={o.name:bone(o) for o in ms};print('bones used',len(set(B.values())),'multi',[n for n,b in B.items() if '|' in b][:5])
res=collections.defaultdict(dict)
for f in range(s.frame_start,s.frame_end+1,step):
    s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();cm=trimesh.collision.CollisionManager();n=0
    for o in ms:
        e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles()
        if not len(m.loop_triangles): e.to_mesh_clear();continue
        v=np.array([e.matrix_world@x.co for x in m.vertices])*1000;t=np.array([lt.vertices[:] for lt in m.loop_triangles]);e.to_mesh_clear()
        cm.add_object(o.name,trimesh.Trimesh(v,t,process=False))
    hit,names,data=cm.in_collision_internal(return_names=True,return_data=True)
    dep=collections.defaultdict(float)
    for c in data:
        a,b=sorted(c.names)
        if B[a]==B[b]: continue
        dep[(a,b)]=max(dep[(a,b)],c.depth)
    for k,d in dep.items():
        if d>=TH: res[k][f]=round(float(d),1)
rows=sorted(res.items(),key=lambda kv:-max(kv[1].values()))
json.dump([{'a':a,'b':b,'boneA':B[a],'boneB':B[b],'frames':fr} for (a,b),fr in rows],open(out,'w'),ensure_ascii=False,indent=0)
print('pairs',len(rows))
for (a,b),fr in rows[:45]:
    fs=sorted(fr);print(f'{max(fr.values()):6.1f}mm  {a} [{B[a]}]  x  {b} [{B[b]}]  frames {fs[0]}-{fs[-1]} ({len(fs)})')
