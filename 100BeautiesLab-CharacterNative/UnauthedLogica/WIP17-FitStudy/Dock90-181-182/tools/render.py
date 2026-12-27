"""Render the reloaded glTF via the shared OptiX camera script."""
from pathlib import Path
import sys
base=Path(__file__).resolve().parent.parent
ref=base.parent/'Dock-181-182/tools/shoot.py'
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
out.parent.mkdir(exist_ok=True,parents=True)
sys.argv[sys.argv.index('--')+1]=str(out)
script=ref.read_text(encoding='utf8')
script=script.replace("dr,fo,sc=VIEW[view]", """VIEW.update(four=((.24,-1,.68),(0,.25,.71),2.73),
    back=((-.68,1,.41),(0,.32,.73),2.73),hero=((.69,-1,.32),(0,.22,.77),2.85),
    profile=((1,-.12,.15),(0,.28,.80),2.48),
    link=((1,.66,.02),(0,.39,.81),1.67),
    turn=((1,-.51,.29),(0,.67,.82),3.18),
    action=((1,-.57,.28),(0,.69,.83),3.55))
dr,fo,sc=VIEW[view]""")
if args[4]=='action':
    script=script.replace("for f in fs:", """for frame in fs:
    f=min(frame,205)
    if frame>205:
        f=frame-205
        tr={(c['target']['node'],c['target']['path']):get(an['samplers'][c['sampler']]['output']) for an in d['animations'][1:] for c in an['channels']}
    u=min(1,max(0,(frame-120)/145))
    u=u*u*(3-2*u)
    q=V((1-.29*u,-.57-.29*u,.27+.16*u)).to_track_quat('Z','Y')
    cam.location=V((0,.63-.30*u,.80))+q@V((0,0,9))
    cam.rotation_euler=q.to_euler()
    cam.data.ortho_scale=3.65-.43*u""").replace("{view}_{f:03d}","{view}_{frame:03d}")
exec(compile(script,str(ref),'exec'))
