"""一緒に動く骨を、代表の骨の子に付け替える(Blender 内で使う。numpy だけ)。
姿勢キーは親から見た値をコマの間で補うので、親が別々だと一体の部品がコマの間に 0.2〜0.8mm ずれる。子にすれば値が一定になり、ずれない。
人型の骨と、人型の骨を子孫に持つ骨は付け替えない。骨の名前は変えないので、再生側(名前で骨を探す)はそのまま使える。"""
import re,numpy as np
HUMAN=re.compile(r'^(hips|spine|chest|upperChest|neck|head|jaw|(left|right)[A-Z]\w*)$')
def groups(D,tol=.02,rot=5e-5):
    """互いに動かない骨の組。組の代表の番号を返す。向きの許容は単精度の原本の誤差(2e-5)より広く取る"""
    n=D.shape[1]; g=np.arange(n)
    for i in range(n):
        if g[i]!=i: continue
        r=np.linalg.inv(D[:,i])[:,None]@D; d=np.abs(r-r[:1]); same=(d[:,:,:3,:3].max((0,2,3))<rot)&(d[:,:,:3,3].max((0,2))<tol); g[same&(g==np.arange(n))]=i
    return g
def plan(bones,par,D):
    """新しい親の並びを返す。D は時刻を割り当て直す前の動き(F1〜88)"""
    n=len(bones); g=groups(D[:88]); dep=lambda i: 0 if par[i]<0 else 1+dep(par[i]); kids=[[] for _ in bones]
    for i,p in enumerate(par):
        if p>=0: kids[p].append(i)
    def humans(i): return bool(HUMAN.match(bones[i])) or any(humans(k) for k in kids[i])
    rep={c:min(np.flatnonzero(g==c),key=dep) for c in set(g)}; new=list(par)
    for i in range(n):
        r=int(rep[g[i]])
        if r!=i and par[i]!=r and not humans(i): new[i]=r
    for i in range(n):   # 輪ができていないこと
        j,k=i,0
        while j>=0: j=new[j]; k+=1; assert k<=n
    return new
def apply(m,new):
    """Model m の骨を付け替える(write の前に呼ぶ)"""
    import bpy; bpy.context.view_layer.objects.active=m.rig; bpy.ops.object.mode_set(mode='EDIT'); eb=m.rig.data.edit_bones; k=0
    for i,(a,b) in enumerate(zip(m.par,new)):
        if a!=b: eb[m.bones[i]].use_connect=False; eb[m.bones[i]].parent=eb[m.bones[b]]; k+=1
    bpy.ops.object.mode_set(mode='OBJECT'); m.par=list(new); assert all(m.par[m.ix[x.name]]==(m.ix[x.parent.name] if x.parent else -1) for x in m.rig.data.bones); print(m.n,'付け替えた骨',k,flush=True)
