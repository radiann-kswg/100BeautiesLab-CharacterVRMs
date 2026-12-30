"""4030. Round the sole leaves and press a raised crown into each shoe."""
from pathlib import Path
import json
import os
import sys
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key] = '1'
if os.name == 'nt':
    import ctypes
    assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
import numpy as np
from scipy.spatial.transform import Rotation
HERE = Path(__file__).resolve().parent
OLD = HERE.parent / '72TS-NormalVRM-r06'
sys.path.insert(0, str(OLD))
import build
import verify
from retime import pack, unpack, digest, require

GLB = HERE/'72TS4030-CoreDeploy205-r07.glb'
VRM = HERE/'72TS4030-Normal-r07-WIP.vrm'
X, Y, H = 27., 12., 8.


def body(boot):
    # Horizontal rounded-rectangle rings. Crown and plate form a single solid.
    if boot:
        rings = [(33.6,29.6,3.6,-1.5),(34,30,4,-1.1),(34,30,4,1.1),
                 (33.6,29.6,3.6,1.5),(X,Y,8,1.5),(X-1,Y-1,7,2.5),
                 (X-2,Y-2,6,H-1),(X-3,Y-3,5,H+.45),(X-5,Y-5,4,H+1.5)]
    else:
        rings = [(33.8,14.8,6.8,-.75),(34,15,7,-.55),
                 (34,15,7,.55),(33.8,14.8,6.8,.75)]
    unit = np.arange(4)[:,None] * np.pi/2 + np.linspace(0,np.pi/2,5)
    vec = np.column_stack([np.cos(unit.ravel()), np.sin(unit.ravel())])
    signs = np.repeat([[1,1],[-1,1],[-1,-1],[1,-1]],5,axis=0)
    n = len(vec)
    v = np.vstack([np.column_stack((signs*[a-r,b-r]+r*vec, np.full(n,z)))
                   for a,b,r,z in rings])
    f = []
    for j in range(len(rings)-1):
        for i in range(n):
            a,b = j*n+i,j*n+(i+1)%n
            f.extend([(a,b,b+n),(a,b+n,a+n)])
    end = len(v)-n
    for i in range(1,n-1):
        f.extend([(0,i+1,i),(end,end+i,end+i+1)])
    faces = np.array(f)
    edges = [(a,b) for tri in faces for a,b in zip(tri,np.roll(tri,-1))]
    require(len(set(edges)) == len(edges) and set(edges) == {(b,a) for a,b in edges},'open solid')
    return v*.001,faces


def make():
    src = verify.GLB / '72TS4030-CoreDeploy205.glb'
    raw = src.read_bytes()
    old = json.loads((OLD/'readback.json').read_text('utf8'))['4030']
    require(digest(raw) == old['shell'], 'source changed')
    original = OLD/'72TS4030-Normal-r06-WIP.vrm'
    require(digest(original.read_bytes()) == old['vrm'], 'old VRM changed')
    d, buf = unpack(raw)
    dest = build.Writer(d)
    dest.buf = buf
    shapes = {}
    for flag in (True,False):
        v,f = body(flag)
        pos = dest.array(v,limits=True)
        # Finish the raised edge with the same sakura as the existing belt.
        band = np.zeros(len(f),bool)
        if flag:
            band[160:200] = True
        shapes[flag] = pos, dest.array(f[~band].reshape(-1,1),5125)
        if flag:
            accent = dict(attributes=dict(POSITION=pos),
                          indices=dest.array(f[band].reshape(-1,1),5125), material=1)
            require(d['materials'][1]['name']=='sakura','band')
    edited = []
    for n in d['nodes']:
        name = n['name']
        if name.startswith('X') and ('__toe' in name or name.endswith('__boot')):
            p, = d['meshes'][n['mesh']]['primitives']
            p['attributes']['POSITION'], p['indices'] = shapes[name.endswith('__boot')]
            if name.endswith('__boot'):
                d['meshes'][n['mesh']]['primitives'].append(accent)
            edited.append(name)
    require(len(edited)==52,'foot count')
    d['buffers'][0]['byteLength'] = len(buf)
    GLB.write_bytes(pack(d,buf))
    template = (OLD.parent/'72TS-Unity-r01/Models/72TS4030-Normal-A/72TS4030-Normal-A-WIP.vrm').read_bytes()
    require(digest(template)==old['template'],'template')
    w, bind = build.skeleton(unpack(template)[0],d,buf)
    counts = build.skinned(w,d,buf,bind)
    require(not counts['source_zero'] and not counts['bind_zero'],'degenerate')
    w.g['asset']['generator'] = '72TS4030 Normal r07 / CoreDeploy205'
    w.g['extensions']['VRMC_vrm']['meta']['version'] = 'WIP-TS350-r07'
    w.g['buffers'] = [dict(byteLength=len(w.buf))]
    VRM.write_bytes(pack(w.g,w.buf))
    return old


def readback(v):
    old = verify.File(OLD/'72TS4030-Normal-r06-WIP.vrm')
    verify.check_tracks(v,old)
    require(v.nodes==old.nodes and v.g['materials']==old.g['materials'],'nodes or materials')
    parts,_,_ = verify.geometry(v)
    base,_,_ = verify.geometry(old)
    triangles = {}
    changed = set()
    for bone, pieces in parts.items():
        name = v.nodes[bone]['name']
        tri = np.vstack([p for p,_ in pieces])*1000
        triangles[name] = tri
        before = np.vstack([p for p,_ in base[bone]])*1000
        if not np.array_equal(tri,before):
            changed.add(name)
            # The shoe crown is the sole addition outside the old box.
            keep = np.ones(len(tri),bool)
            if name.endswith('__boot'):
                keep = tri[:,:,2].max(1)<1.5001
                crown = tri[~keep]
                require(np.all(crown.min((0,1))>=[-X-.0001,-Y-.0001,1.4999]) and
                        np.all(crown.max((0,1))<=[X+.0001,Y+.0001,H+1.5001]),'crown')
            require(np.all(tri[keep].min((0,1))>=before.min((0,1))-.0001) and
                    np.all(tri[keep].max((0,1))<=before.max((0,1))+.0001),'old box')
    expected = {f'X{i}__boot' for i in range(4)} | {
        f'X{i}__toe{s}-{j}' for i in range(4) for s in (-1,1) for j in range(6)}
    require(changed==expected,'unexpected changes')
    return triangles


def reference():
    # Radial, tangent and height spans of one of the four original feet.
    source = OLD.parent/'Normal-72TS-Roundtrip-r03/4030-mesh.npz'
    sizes = {}
    with np.load(source) as archive:
        for i in (31,32,76):
            points = archive[f'v{i}']
            e = points.mean(0)
            e[2] = 0
            e /= np.linalg.norm(e)
            basis = np.stack([e,np.cross([0,0,1],e),[0,0,1]])
            sizes[str(i)] = np.ptp(points@basis.T,axis=0).round(5).tolist()
    return dict(source=digest(source.read_bytes()),radial_tangent_height_mm=sizes)


def boxes(v,triangles):
    motion = v.motion()
    clock = np.unique(np.concatenate([t for t,_ in motion.values()]))
    data = {}
    for node in v.nodes:
        name = node['name']
        if name not in triangles:
            continue
        def at(key, default):
            if (name,key) not in motion:
                return np.tile(node.get(key,default),(len(clock),1))
            t,x = motion[name,key]
            return x[np.maximum(0,np.searchsorted(t,clock,'right')-1)].astype(float)
        r = Rotation.from_quat(at('rotation',[0,0,0,1])).as_matrix()
        c = at('translation',[0,0,0])*1000
        pts = triangles[name].reshape(-1,3)
        data[name] = c,r,(pts.min(0)+pts.max(0))/2,np.ptp(pts,axis=0)/2
    return data,clock


def shell_gap(tri,origin,axes,pos,rot):
    # Project shell triangles onto the boot axes. Subdivide time only for
    # triangles with an ambiguous interval bound. Neither mesh rotates here.
    require(np.max(np.abs(rot-rot[0]))<1e-10,'shell turns')
    x = tri @ rot[0].T @ axes[0]
    low,high = x.min(1),x.max(1)
    offsets = (pos-origin) @ axes[0]
    def separate(ids,start,end):
        path = offsets[start:end]
        gaps = np.maximum(low[ids]+path.min(0)-[X,Y,H+1.5],
                          [-X,-Y,1.5]-high[ids]-path.max(0)).max(1)
        if end-start==1 or gaps.min()>2:
            return gaps.min()
        keep = gaps<=2
        mid = (start+end)//2
        return min(gaps[~keep].min(initial=np.inf),separate(ids[keep],start,mid),
                   separate(ids[keep],mid,end))
    return separate(np.arange(len(x)),0,len(pos))


def height(tri,plane,xy):
    # Intersect vertical lines with the actual saved triangles at each step.
    tri = tri[np.max(abs(tri[:,:,2]-plane),axis=1)<.0001]
    edge = tri[:,1:]-tri[:,:1]
    uv = np.einsum('tbi,bij->tbj',xy[:,None,:]-tri[:,0,:2],np.linalg.inv(edge[:,:,:2]))
    mask = np.all(uv>=-1.e-8,axis=-1) & (uv.sum(2)<=1+1.e-8)
    require(mask.any(1).all(),'missing contact triangle')
    z = tri[:,0,2]+np.einsum('tbi,bi->tb',uv,edge[:,:,2])
    return z[np.arange(len(xy)),mask.argmax(1)]


def support(j,data,triangles):
    # Project each pair's guaranteed flat rectangles onto the common XY
    # axes. A smaller rectangle avoids every chamfer and rounded corner.
    prefix = f'X{j}__'
    boot = prefix+'boot'
    origin,axes,_,_ = data[boot]
    def local(key):
        c,r,_,_ = data[key]
        require(np.max(abs(r-axes))<1e-8,'relative rotation')
        return (c-origin) @ axes[0]
    pairs = []
    for side in (-1,1):
        ankle = f'{prefix}{side}__lowerEnd'
        tip = local(ankle)
        # Check a 6 x 2 patch on the top flange, outside the raised region.
        require(np.max(abs(tip[:,:2]-[-26*side,28*side]))<.0001,'ankle support')
        z1 = height(triangles[boot],1.5,tip[:,:2])
        z2 = tip[:,2]+height(triangles[ankle],-10,tip[:,:2]*0)
        pairs.append((float(np.max(abs(z1-z2))),12.))
        prev = local(boot)
        upper = boot
        for layer in range(5,-1,-1):
            lower = f'{prefix}toe{side}-{layer}'
            c = local(lower)
            shift = abs(prev-c)
            # Every leaf and the flat bottom of the boot contain a
            # 52 x 29 mm contact rectangle at the center of each face.
            area = np.prod([52,29]-shift[:,:2],axis=1)
            require(np.all(shift[:,:2]<[52,29]),'overlap')
            delta = (c[:,:2]-prev[:,:2])*.5
            z1 = prev[:,2]+height(triangles[upper],-1.5 if layer==5 else -.75,delta)
            z2 = c[:,2]+height(triangles[lower],.75,-delta)
            pairs.append((float(np.max(abs(z1-z2))),float(np.min(area))))
            prev = c
            upper = lower
    return pairs


def sweep(v):
    triangles = readback(v)
    data,clock = boxes(v,triangles)
    bounds, shells, contacts = [], [], []
    for j in range(4):
        contacts.extend(support(j,data,triangles))
        origin,axes,_,_ = data[f'X{j}__boot']
        require(np.max(np.abs(axes-axes[0]))<1e-10,'boot turns')
        for name,(pos,rot,ctr,half) in data.items():
            if name==f'X{j}__boot':
                continue
            if name.startswith('Shell__'):
                shells.append(float(shell_gap(triangles[name],origin,axes,pos,rot)))
                continue
            relative = axes[0].T @ rot
            center = (pos-origin) @ axes[0] + relative @ ctr
            gap = np.max(abs(center-[0,0,1.5+H/2])-abs(relative)@half-[X,Y,H/2],axis=1)
            bounds.append((float(gap.min()),j,name,float(clock[gap.argmin()])))
    gap,boot,part,t = min(bounds)
    require(min(shells+[gap])>.1, f'clearance {min(shells)} {gap}')
    require(max(contacts)[0]<.0001,'contact drift')
    return dict(key_times=len(clock),new_volumes=4,other_bodies_per_volume=len(data)-1,
                unchanged_parts=len(data)-52,
                lower_bound_non_shell_mm=gap-.0002,nearest_box_pair=[boot,part],time_s=t,
                lower_bound_shell_mm=min(shells)-.0002,supports=len(contacts),
                maximum_plane_error_mm=max(contacts)[0],ankle_patch_mm2=12,
                minimum_leaf_overlap_mm2=min(a for _,a in contacts if a>12))


if __name__=='__main__':
    if '--verify' in sys.argv:
        old = json.loads((OLD/'readback.json').read_text('utf8'))['4030']
    else:
        old = make()
    verify.GLB = HERE
    report = verify.inspect(VRM,'4030')
    report['source_vrm'] = old['vrm']
    report['source_glb'] = old['shell']
    report['reference'] = reference()
    report['shoe'] = sweep(verify.File(VRM))
    print(json.dumps(report,indent=2))
    if '--verify' not in sys.argv:
        (HERE/'checks.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    else:
        saved = json.loads((HERE/'checks.json').read_text('utf8'))
        for key in ('vrm','shell','template','source_vrm','source_glb','reference'):
            require(saved[key]==report[key],'changed '+key)
        require(digest((OLD/'72TS4030-Normal-r06-WIP.vrm').read_bytes())==old['vrm'],'source VRM')
        require(digest((build.SOURCE/'72TS4030-CoreDeploy205.glb').read_bytes())==old['shell'],'source GLB')
