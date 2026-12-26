"""Three rigid seats for the armed VRMs. Only cached trial VRMs are written."""
import json
import sys
from pathlib import Path
import numpy as np
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Armed-27/Tools'))
from packet import File, digest, tag, cache

work = cache/'Tray'
heights = {'00':(29.91,30.09,66.76), '07':(29.59,29.65,44.76),
           '11':(21.94,22.06,62.83), '182':(20.90,20.82,51.52),
           '382':(20.90,20.82,51.52)}
# Blender X,Y,Z -> VRM X,Z,-Y
centres = [(-75,45),(75,45),(0,-83)]


def source(n):
    return here.parent/('Axis' if len(n)==2 else 'Paired')/tag(n)/(tag(n)+'-Armored-WIP.vrm')


def iterparts(d):
    for o in d.nodes:
        if 'mesh' not in o: continue
        for p in d.doc['meshes'][o['mesh']]['primitives']:
            a=p['attributes']
            key=d.nodes[d.joints[d.get(a['JOINTS_0'])[0,0]]]['name']
            yield o['name'],key,d.doc['materials'][p['material']]['name'],d.get(a['POSITION']).astype(float)*1000,d.get(p['indices']).reshape(-1,3)


def boundary(x,z):
    t = np.arange(16)*np.pi/8
    return np.stack([x+12*np.cos(t), z+12*np.sin(t)],axis=1)

def clip(tri, outline, polygons=False):
    # Prune projected AABBs and clip each remaining 3D triangle by 16
    # vertical half-spaces, including edges that straddle a post corner.
    v = tri[:,:,[0,2]]
    mask = ((v.min(1) <= outline.max(0)) & (v.max(1) >= outline.min(0))).all(1)
    result = []
    for t in tri[mask]:
        q = t
        for a,b in zip(outline,np.roll(outline,-1,axis=0)):
            u,v = b - a
            d = (q[:,2]-a[1])*u - (q[:,0]-a[0])*v
            if d.min() >= -1e-10: continue
            if d.max() < -1e-10:
                q = []
                break
            out = []
            for i,r in enumerate(q):
                if (d[i] < -1e-10) != (d[i-1] < -1e-10):
                    out.append(r+(q[i-1]-r)*d[i]/(d[i]-d[i-1]))
                if d[i] >= -1e-10: out.append(r)
            q = np.array(out)
        if len(q): result.append(q)
    return result if polygons else np.vstack(result)


def post(x,z,base,h,materials):
    # A 0.35 mm press-in foot, an undercut turning and a full-diameter seat.
    # These surfaces form one closed volume, shared across two material groups.
    outline = boundary(x,z)
    profile = [(-.35,12),(1.8,12),(3,10.8),(3,9.25),
               (h-4,9.25),(h-4,10.8),(h-2.8,12),(h,12)]
    points = np.array([[x+(a-x)*r/12,base+y,z+(b-z)*r/12]
                      for y,r in profile for a,b in outline])
    top = 16*(len(profile)-1)
    parts = {'IS Frame':[], 'IS Steel':[]}
    for i in range(len(profile)-1):
        f = parts['IS Steel' if i==3 else 'IS Frame']
        for j in range(16):
            a,b = i*16+j,i*16+(j+1)%16
            f.extend([(a,a+16,b+16),(a,b+16,b)])
    for j in range(1,15):
        parts['IS Frame'].extend([(0,j,j+1),(top,top+j+1,top+j)])
    allfaces=np.vstack(list(parts.values()))
    edges=np.c_[allfaces.ravel(),np.roll(allfaces,1,axis=1).ravel()]
    assert len(np.unique(edges,axis=0))==len(edges)
    assert np.all(np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1]==2)
    for k, faces in parts.items():
        materials[k].append(points[np.array(faces)])


def triangles(d):
    return sum(d.doc['accessors'][p['indices']]['count']//3 for m in d.doc['meshes'] for p in m['primitives'])


def generate(n):
    src=source(n)
    assert digest(src)==json.loads((src.parent/'pairs.json').read_bytes())['sha256']
    base=File(src)
    dst=work/tag(n)/src.name
    dst.parent.mkdir(parents=True,exist_ok=True)
    trays=[]
    cores=[]
    for name,k,mat,v,f in iterparts(base):
        if k=='Tray': trays.append(v[f])
        if k=='Core': cores.append(v[f])
    tray,core=np.concatenate(trays),np.concatenate(cores)
    posts=[]
    materials={'IS Frame':[],'IS Steel':[]}
    for (x,z),h in zip(centres,heights[n]):
        plate=clip(tray,boundary(x,z))[:,1].max()
        low=clip(core,boundary(x,z))[:,1].min()
        assert .0399 < low-plate-h < .0501
        post(x,z,plate,h,materials)
        posts.append(dict(x=x,z=z,height=h,plate=plate,core_bottom=low))
    d=File(src)
    for mat,rows in materials.items():
        v=np.concatenate(rows)*.001
        N=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        N/=np.linalg.norm(N,axis=1)[:,None]
        d.add('Tray',mat,v.reshape(-1,3),N.repeat(3,axis=0),np.arange(v.size//3))
    d.write(dst)
    obj=File(dst)
    assert obj.bin[:len(base.bin)] == base.bin
    for section in ['animations','skins','materials','images','extensions']:
        assert base.doc.get(section)==obj.doc.get(section)
    for section in ['nodes','meshes','accessors','bufferViews']:
        assert base.doc[section]==obj.doc[section][:len(base.doc[section])]
    assert triangles(obj)<=250000 and len(obj.doc['materials'])<=40
    sides={}
    for kind in ('tray','cycle','lights'):
        file=src.parent/(tag(n)+'-Armored-'+kind+'.json')
        (dst.parent/file.name).write_bytes(file.read_bytes())
        sides[kind]=digest(file)
    note=dict(source=digest(src),result=digest(dst),sidecars=sides,
              before=triangles(base),triangles=triangles(obj),materials=len(obj.doc['materials']),
              seats=posts)
    (dst.parent/'posts.json').write_text(json.dumps(note,indent=2)+'\n',encoding='utf8')
    print(n,note['triangles'],[round(p['core_bottom']-p['plate']-p['height'],5) for p in posts],flush=True)


if __name__=='__main__':
    for number in sys.argv[1:] or heights:
        generate(number)
