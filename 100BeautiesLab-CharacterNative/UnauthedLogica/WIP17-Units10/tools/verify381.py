"""WIP14/verify14.py の突き合わせを1機分だけ行う。"""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'100BeautiesLab-CharacterNative/UnauthedLogica/WIP13'))
from capture import Capture
folder=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(folder/(folder.name+'-jointed.blend')),use_scripts=False)
s=bpy.context.scene; x=Capture(folder)
rig=next(o for o in s.objects if o.type=='ARMATURE')
objs={o.name:o for o in s.objects if o.type=='MESH'}
print('SETS','vrm',len(x.bind),'blend',len(objs),'diff',sorted(set(x.bind)^set(objs))[:10])
bad=[k for k,j in x.bind.items() if k in objs and not(len(objs[k].vertex_groups)==1 and objs[k].vertex_groups[0].name==x.nodes[j]['name'])]
print('RIGID bad',len(bad),bad[:5],'shapekeys',sum(bool(o.data.shape_keys) for o in objs.values()))
print('FRAMES',s.frame_start,s.frame_end,s.render.fps)
m=json.loads((folder/(folder.name+'-motion.json')).read_text('utf8')); print('MOTION',{k:(v if not isinstance(v,(list,dict)) else len(v)) for k,v in m.items()})
def cloud(f):
    D=x.mats(f-1); return np.concatenate([x.V[k]@D[j][:3,:3].T+D[j][:3,3] for k,j in x.bind.items()])
o=np.array([0,.1747,0])
for f in (1,88,118,205):
    c=cloud(f); print('F',f,'height',round(np.ptp(c[:,1])*1000,3),'floor',round(c[:,1].min()*1000,4),'radius',round(np.linalg.norm(c-o,axis=1).max()*1000,3))
sc=max(abs(np.linalg.norm(M[:3,:3],axis=0)-1).max() for f in range(1,206) for M in x.mats(f-1).values()); print('SCALE dev',sc)
