"""Record native world transforms after reopening the saved collections for comparison with GLB."""
import bpy, numpy as np, sys
from pathlib import Path
W=Path(__file__).resolve().parents[1]
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
for k in 'ABCDEFG':
    path=W/f'Modules/{k}/{k}.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
    s=bpy.context.scene
    assert (s.frame_start,s.frame_end,s.render.fps)==(1,205,24)
    members=[x for x in s.objects if x.parent is None or x.animation_data]
    assert all(o.type=='EMPTY' and tuple(o.scale)==(1,1,1) for o in members)
    C=np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]],float)
    frames=[1,5,16,21,24,38,42,51,68,74,88,97,118,151,194,205]
    data=[]
    for f in frames:
        s.frame_set(f);bpy.context.view_layer.update()
        data.append([C@np.asarray(o.matrix_world)@C.T for o in members])
    np.savez(out/f'{k}.npz',frames=frames,names=[x.name for x in members],data=data)
    print('NATIVE',k,len(members),flush=True)
