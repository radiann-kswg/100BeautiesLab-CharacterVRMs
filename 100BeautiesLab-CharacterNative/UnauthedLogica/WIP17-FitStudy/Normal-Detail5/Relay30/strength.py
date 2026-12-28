"""Both travel extrema of the Relay30 upper rod and receiver."""
from pathlib import Path
import sys
D0=Path(__file__).resolve().parent
sys.path.insert(0,str(D0.parent/'ServiceStrong'))
import bending, analysis
from bending import Unit, Rig, path, T, mesh, save, read
# Reference the centre of the working 14.6 mm bore, not the backer.
# Evaluate one of the two measured axial travel extrema per invocation.
src=Path(bending.__file__).read_text(encoding='utf8')
assert src.count("z0=a.mesh(door)") == src.count("dz=a.relative(rod,sleeve)[i,2,3]")==1
src=src.replace("z0=a.mesh(door)","z0=a.mesh(sleeve)").replace("dz=a.relative(rod,sleeve)[i,2,3]","dz=a.relative(rod,sleeve)[:,2,3].min()")
if '--far' in sys.argv:src=src.replace('[:,2,3].min()', '[:,2,3].max()')
# Both lands must remain inside the actual bore through the whole stroke.
assert src.count('z0-7.')==src.count('z0+7.')==2
src=src.replace("z0-7.","a.mesh(sleeve).bounds[0,2]").replace("z0+7.","a.mesh(sleeve).bounds[1,2]")
exec(compile(src,'bearing_comparison','exec'),bending.__dict__)
def run():
    result=[]
    for edition in ['Relay30']:
        a=Unit('30','ServiceDrive')
        model_dir=Path('.cache/relay30/bearing/Models') if '--specimen' in sys.argv else D0/'Models'
        a.r=Rig(path('30',model_dir))
        a.p={p['name']:p for p in a.r.parts};a.sk=a.r.skin(a.r.interpolate(T))
        a.label['edition']=edition
        for label,factor in [('fine',1.),('coarse',1.),('refined',.70)]:
            def grid(ms,vol,*args,**kw):
                return mesh(ms,vol*factor,*args,**kw)
            for side in 'LR':
                analysis.mesh=bending.mesh=grid
                rows=bending.bending(a,side,'490',label!='coarse')
                for row in rows:
                    row.update(mesh=label,sha=a.r.sha,edition=edition)
                result.extend(rows)
                print(edition,side,label,round(max(q['peak_MPa'] for q in rows),3),flush=True)
                save(D0/('stress-far.json' if '--far' in sys.argv else 'stress.json'),dict(results=result))
if __name__=='__main__':run()
