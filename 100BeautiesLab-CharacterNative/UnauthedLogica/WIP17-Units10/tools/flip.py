"""面の裏返りを数える。閉じた殻は符号つき体積、開いた殻は一覧だけ出す"""
import bpy,bmesh,sys,glob
f=glob.glob(sys.argv[sys.argv.index('--')+1]+'/*.blend')[0]
bpy.ops.wm.open_mainfile(filepath=f); bpy.context.scene.frame_set(1)
neg=[];opn=[];n=0
for ob in bpy.data.objects:
    if ob.type!='MESH' or ob.hide_render: continue
    bm=bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    seen=set()
    for f0 in bm.faces:
        if f0 in seen: continue
        st=[f0];seen.add(f0);isl=[]
        while st:
            x=st.pop();isl.append(x)
            for e in x.edges:
                for y in e.link_faces:
                    if y not in seen: seen.add(y);st.append(y)
        n+=1
        closed=all(len(e.link_faces)==2 for x in isl for e in x.edges)
        c=sum((v.co for x in isl for v in x.verts),isl[0].verts[0].co*0)/sum(len(x.verts) for x in isl)
        vol=0
        for x in isl:
            vs=[v.co-c for v in x.verts]
            for i in range(1,len(vs)-1): vol+=vs[0].dot(vs[i].cross(vs[i+1]))/6
        cull=[m.use_backface_culling for m in ob.data.materials if m]
        if closed and vol<0: neg.append((ob.name,round(vol*1e9)))
        if not closed: opn.append((ob.name,len(isl),cull[:1]))
    bm.free()
print('FLIP',f[-22:],'shells',n,'negative',len(neg),neg[:12]); print('OPEN',len(opn),sorted(set((a.split('.')[0],b[0] if b else None) for a,_,b in opn))[:25])
