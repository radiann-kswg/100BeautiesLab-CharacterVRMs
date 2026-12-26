"""Read-only measurement of the largest vertical flats on WIP17 A/B/C blank plates, mm."""
import bpy,sys,json,hashlib
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
out={}
for letter in 'ABC':
    src=root/('roughArmed'+letter)/('armed'+letter+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),load_ui=False,use_scripts=False)
    dg=bpy.context.evaluated_depsgraph_get()
    seen={}
    for obj in bpy.data.objects:
        if 'Blank nameplate' not in obj.name:continue
        n=obj.name.split()[0]
        o=obj.evaluated_get(dg)
        p=max((p for p in o.data.polygons if abs(p.normal.z)<.001),key=lambda p:p.area)
        pts=[o.data.vertices[k].co for k in p.vertices]
        axis=0 if abs(p.normal.y)>.5 else 1
        width=max(t[axis] for t in pts)-min(t[axis] for t in pts)
        height=max(t.z for t in pts)-min(t.z for t in pts)
        flat='rectangle' if len(pts)==4 else 'wedge'
        key=(flat,round(width,2),round(height,2))
        seen.setdefault(n,set()).add(key)
    out[letter]={'source':src.name,'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'plates':{n:sorted(v) for n,v in sorted(seen.items())}}
assert sum(len(v['plates']) for v in out.values())==18
Path(__file__).with_name('flats.json').write_text(json.dumps(out,indent=2)+'\n')
for letter,d in out.items():print(letter,d['plates'])
