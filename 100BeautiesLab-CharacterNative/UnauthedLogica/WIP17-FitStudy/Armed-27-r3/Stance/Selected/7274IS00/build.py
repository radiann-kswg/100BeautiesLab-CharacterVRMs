"""00 C study, built in place from the r3 packet, not from the Unity asset."""
from pathlib import Path
from collections import defaultdict
import json,sys
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Front00'))
import study as front
from packet import File,digest

class Profile(front.Lip):
    def __init__(self,letter):
        self.surfaces=[]
        super().__init__(letter)
    def push(self,xyz,norm,mat,what=None,can_hide=False):
        if what=='new':self.surfaces.append((mat,xyz))
        super().push(xyz,norm,mat,what,can_hide)

def generate():
    # Front00 uses the same ordering for both profiles. Every vertex depends
    # affinely on end, y and h, so interpolate the coordinates but not normals.
    params=(np.array([624,657,0.])+np.array([770,606,20.]))*.5
    assert tuple(params)==(697,631.5,10)
    a,b=Profile('A'),Profile('B')
    assert a.new==b.new==344 and len(a.surfaces)==len(b.surfaces)==6
    components=defaultdict(list)
    for (mat,first),(second,last) in zip(a.surfaces,b.surfaces):
        assert mat==second and first.shape==last.shape
        xyz=((first+last)*.5).reshape(-1,3,3)
        normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        size=np.linalg.norm(normal,axis=1)
        volume=np.einsum('ij,ij->',xyz[:,0],normal)/6
        assert size.min()>1.e-6 and volume>0
        components[mat].append((xyz.reshape(-1,3),np.repeat(normal/size[:,None],3,axis=0)))
    original=File(front.vrm)
    path=here/front.vrm.name
    desc=dict(model='7274IS00',variant='C',source=digest(front.vrm),
              endMm=float(params[0]),yMm=float(params[1]),hMm=float(params[2]),
              sections=[],motion={})
    for name,parts in components.items():
        xyz=np.vstack([v for v,n in parts])
        normal=np.vstack([n for v,n in parts])
        original.add('chest','IS '+name,xyz*.001,normal,np.arange(len(xyz)).reshape(-1,1))
        desc['sections'].append(dict(name=original.nodes[-1]['name'],material='IS '+name,
                                     triangles=[len(v)//3 for v,n in parts]))
    original.write(path)
    for kind in ('cycle','lights','tray'):
        source,=front.vrm.parent.glob('*-Armored-'+kind+'.json')
        (here/source.name).write_bytes(source.read_bytes())
        desc['motion'][kind]=digest(here/source.name)
    final=File(path)
    r3=front.model
    for field in ('animations','materials','extensions','skins','textures','images'):
        assert r3.doc.get(field)==final.doc.get(field)
    assert final.nodes[:len(r3.nodes)]==r3.nodes
    assert final.doc['meshes'][:len(r3.doc['meshes'])]==r3.doc['meshes']
    assert final.bin[:len(r3.bin)]==r3.bin
    added=[];points=[]
    for j,node in enumerate(final.nodes):
        if 'mesh' not in node:continue
        p,=final.doc['meshes'][node['mesh']]['primitives']
        attrs=p['attributes']
        assert np.all(final.get(attrs['WEIGHTS_0'])==[1,0,0,0])
        ix=final.get(p['indices']).ravel()
        positions=final.get(attrs['POSITION'])[ix].astype(float)*1000
        points.append(positions)
        if j<len(r3.nodes):continue
        assert np.all(final.get(attrs['JOINTS_0'])[:,0]==final.joints.index(final.lut['chest']))
        assert np.max(np.abs(np.linalg.norm(final.get(attrs['NORMAL']),axis=1)-1))<1.e-6
        added.append(positions)
    def box(parts):
        v=np.vstack(parts)
        return np.array([v.min(0),v.max(0)]).round(3)
    low,high=box(added)
    assert tuple(low)==(-216,583.5,351) and tuple(high)==(216,790,697)
    assert np.array_equal(box(points),box(points[:-len(added)]))
    count=len(np.vstack(points))//3
    assert len(np.vstack(added))//3==344 and count==245370 and count<250000
    desc.update(output=digest(path),triangles=count,addedTriangles=344,
                boundsMm=box(points).tolist(),lipBoundsMm=[low.tolist(),high.tolist()],
                forwardMm=float(high[2]-low[2]),bones=len(final.joints),materials=len(final.doc['materials']),
                boxChecks=front.check((low,high),list(front.animated_bounds())))
    assert all(not v['overlap'] for v in desc['boxChecks'].values())
    (here/'candidate.json').write_text(json.dumps(desc,indent=2)+'\n',encoding='utf8')
    print(desc['output'],count,low,high,flush=True)
if __name__=='__main__':generate()
