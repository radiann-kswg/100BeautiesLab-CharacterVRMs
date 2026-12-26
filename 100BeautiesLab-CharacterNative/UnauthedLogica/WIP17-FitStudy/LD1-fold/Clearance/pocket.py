"""Carve two rear-facing bridge pockets into the existing LD1 waist halves.

Call recess(assembly.model) once before assembly.build. No clip, joint, decal,
material, plate geometry or destination path changes. Bind dimensions in mm.
Run this module separately to check a round-trip VRM in .cache/.../pocket/.
"""
from route import *
from manifold3d import Mesh, Manifold


def _cutter(s):
    # Upper mouth opens at the centre seam, retaining the lower fillet.
    # Side relief follows the original bevels. Full width for x = 45..255.
    def hull(rows):
        return Manifold.hull_points(np.array([
            (s*x, y, side*z) for y, outline in rows
            for x,z in outline for side in (-1,1)
        ], dtype=float))
    upper = [(-1,94),(45,99),(255,99),(287,69)]
    under = [(12,59),(45,94),(255,94),(287,61)]
    lip = [(12,68),(45,99),(255,99),(287,69)]
    return hull([(531,upper),(576,upper)]) + hull([(522,under),(531,lip)])


def _stock(v, normals, faces):
    # Merge only the positional seam, retaining the source's split normals.
    _, first, ids = np.unique(v, axis=0, return_index=True, return_inverse=True)
    seam = np.setdiff1d(np.arange(len(v)),first)
    weld = first[ids.ravel()[seam]]
    mesh = Mesh(np.c_[v,normals].astype('f'),faces.astype('u4'),
                seam.astype('u4'),weld.astype('u4'))
    solid = Manifold(mesh)
    assert solid.genus() == 0 and abs(solid.volume()-4892152.1) < 1
    return solid


def _cut(model, pr, s, relief=None):
    # Only the first connected ivory component is the actual band.
    # All later components in this primitive are ornaments and retain their
    # original vertices, normals, weights and triangle order.
    a = pr['attributes']
    assert set(a) == {'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
    original = {k:model.get(i) for k,i in a.items()}
    F = model.get(pr['indices']).reshape(-1,3)
    nv,nf = 480,380
    assert F[:nf].max() == nv-1 and F[nf:].min() == nv
    stock = original['POSITION'][:nv]*1000
    solid = _stock(stock,original['NORMAL'][:nv],F[:nf])
    tool = _cutter(s)
    if relief is not None:
        tool = tool + relief(s)
    result = solid - tool
    assert result.genus() == 0 and len(result.decompose()) == 1
    # Chamfer relief at the two inward lips. The outer corner and the
    # plates stay intact. All additional exits must be near the opening.
    extra = (tool-solid).to_mesh().vert_properties[:,:3]
    assert abs(extra[:,0]).max()<39 and abs(extra[:,2]).max()<99
    cut = result.to_mesh()
    tri = cut.vert_properties[cut.tri_verts].astype(float)
    xyz, normal = tri[:,:,:3], tri[:,:,3:]
    keep = {tuple(q) for q in xyz.reshape(-1,3)}
    for x,y,z in stock:
        if abs(x)<=39 and 531<=y<=576:
            continue
        if relief is not None and -1<=s*x<=38 and 515<=y<=537 and 26<=s*z<=94:
            continue
        assert (x,y,z) in keep, (x,y,z)
    # On the milling surfaces the operand has no normal attributes.
    # Keep sharp internal corners and the original exterior shading.
    blank = norm(normal) < .5
    assert np.all(blank == blank[:,:1])
    crosses = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    assert norm(crosses).min() > .01
    normal[blank[:,0]] = unit(crosses[blank[:,0]])[:,None,:]
    positions = xyz.reshape(-1,3)*.001
    count = len(positions)
    assert count > 0 and count+len(original['POSITION']) < 65535
    data = {'POSITION':positions, 'NORMAL':unit(normal.reshape(-1,3))}
    for key in ('JOINTS_0','WEIGHTS_0'):
        assert (original[key][:nv] == original[key][0]).all()
        data[key] = np.repeat(original[key][:1],count,axis=0)
    for key, value in data.items():
        typ = model.doc['accessors'][a[key]]['componentType']
        a[key] = model.put(np.vstack((value,original[key][nv:])),typ,bounds=key=='POSITION')
    idx = np.concatenate((np.arange(count),F[nf:].astype(int).ravel()-nv+count))
    typ = model.doc['accessors'][pr['indices']]['componentType']
    pr['indices'] = model.put(idx,typ)
    return dict(removed_mm3=round(solid.volume()-result.volume(),3),
                added_triangles=len(tri)-nf, inner_triangles=int(blank[:,0].sum()))


def recess(model, relief=None):
    """Open both inward ends in the existing primitives before writing the VRM."""
    report = {}
    for obj in model.nodes:
        if obj.get('name') not in ('BeltL Ivory','BeltR Ivory'):
            continue
        pr, = model.doc['meshes'][obj['mesh']]['primitives']
        joint = model.get(pr['attributes']['JOINTS_0'])[0,0]
        k = model.nodes[model.joints[joint]]['name']
        assert obj['name'] == k+' Ivory' and k not in report
        report[k] = _cut(model,pr,1 if k=='BeltL' else -1,relief)
    assert set(report) == {'BeltL','BeltR'}
    return report


if __name__ == '__main__':
    import assembly
    assembly.out = cache/'pocket'
    assembly.out.mkdir(parents=True,exist_ok=True)
    report = recess(assembly.model)
    path = assembly.out/assembly.src.name
    assembly.model.write(path)
    check = File(path)
    base = File(assembly.src)
    for field in ('animations','nodes','skins','materials','extensions'):
        assert check.doc[field] == base.doc[field]
    for obj in check.nodes:
        if 'mesh' not in obj:
            continue
        i = obj['mesh']
        if obj.get('name') not in ('BeltL Ivory','BeltR Ivory'):
            assert check.doc['meshes'][i] == base.doc['meshes'][i]
            continue
        k = obj['name'].split()[0]
        pr, = check.doc['meshes'][i]['primitives']
        a = pr['attributes']
        nf = 380+report[k]['added_triangles']
        v = check.get(a['POSITION'])*1000
        N = check.get(a['NORMAL'])
        assert np.allclose(norm(N[:3*nf]),1,atol=1e-6)
        F = check.get(pr['indices']).reshape(-1,3)
        before, = base.doc['meshes'][i]['primitives']
        for name,idx in before['attributes'].items():
            assert np.array_equal(base.get(idx)[480:],check.get(a[name])[3*nf:])
        assert np.array_equal(F[nf:]-3*nf,base.get(before['indices']).reshape(-1,3)[380:]-480)
        xyz, inv = np.unique(v[:3*nf],axis=0,return_inverse=True)
        band = Manifold(Mesh(xyz,inv.reshape(-1,3).astype('u4')))
        assert band.genus() == 0 and len(band.decompose()) == 1
        assert abs(4892152.1-band.volume()-report[k]['removed_mm3']) < 2
        assert (band ^ _cutter(1 if k=='BeltL' else -1)).volume() < 2
    print(json.dumps(report,indent=2))
