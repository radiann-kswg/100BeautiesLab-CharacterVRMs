"""Rebuild ID1 with its axle carried by each rocker and two separate bearing cheeks."""
import sys,runpy
from pathlib import Path
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parents[2]
tools=base/'WIP17-Units10/755IU/Armored/tools'
sys.path.insert(0,str(tools))
mode=sys.argv[-1]
sys.argv[-1]="ID1"
import source as src
src.dest=base.parents[1]/'.cache/wip17/detail27/round2/755IU-ID1'
src.dest.mkdir(parents=True,exist_ok=True)
if mode=='build':
    def change(a,b):
        assert src.src.count(a)==1
        src.src=src.src.replace(a,b)
    # Axis unchanged. The shaft is keyed to the rocker and ends at ±109 mm.
    # Keep the outer face of each bearing block, relieve its inner cheek.
    change("h.pin('pin',center,33,280,D,X)","")
    change("gun.box('cradle',", "gun.pin('pin',O,33,218,D,X)\n    gun.box('cradle',")
    change("x+k*124,hinge,level+58),(51,100,123)","x+k*130.5,hinge,level+58),(38,100,123)")
    # Four deeper sit-down pockets on the inward side of the wells.
    change("h.box('well',(x,y,level+8),(313,346,24),A,10)", "h.box('well',(x,y,level-2),(313,346,4),A,1) if i in (0,2,5,6) else h.box('well',(x,y,level+8),(313,346,24),A,10)")
    import export
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'Armed-27/Tools'))
    from packet import File, packet
    lighting=export.lighting
    def preserve(data):
        old=File(packet("ID1"))
        count=0
        for ob in old.nodes:
            if not ob.get('name','').startswith('Service '):continue
            for pr in old.doc['meshes'][ob['mesh']]['primitives']:
                a=pr['attributes']
                key=old.nodes[old.joints[old.get(a['JOINTS_0'])[0,0]]]['name']
                v=old.get(a['POSITION'])[:,[0,2,1]]*[1000,-1000,1000]
                f=old.get(pr['indices']).reshape(-1,3)
                mat=old.doc['materials'][pr['material']]['name'].removeprefix("ID1 ")
                data[key,"Service",mat].append((ob['name'],v,f))
                count+=1
        assert count==8
        return lighting(data)
    export.lighting=preserve
    runpy.run_path(str(tools/'build.py'))
else:
    assert mode=='check'
    runpy.run_path(str(tools/'check.py'))
