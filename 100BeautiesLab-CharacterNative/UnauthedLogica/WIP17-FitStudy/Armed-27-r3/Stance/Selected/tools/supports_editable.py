"""Blender 5.3: -P supports_editable.py -- [--check] 07 124 14 82

Open the matching pre-support rig for each candidate. Add only the selected
support meshes and reopen the saved file to check geometry and both actions.
"""
import argparse
import json
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ports_blend import File, compare, digest, out, r3, read, renew, tag, unpack

studies = out.parent / 'Supports'
choices = {'07': 'B', '124': 'B', '14': 'B', '82': 'mix'}


def sources(n):
    """Use the actual inputs of the study, even after the Unity assets change."""
    unit = tag(n)
    if n == '07':
        model = r3 / 'Axis' / unit
        scene = r3 / 'Blender/Axis' / unit
    elif n == '82':
        model = scene = studies / '82/BaseA'
    else:
        model = scene = r3.parent / 'Armed-27-r2' / unit
    return (model / (unit + '-Armored-WIP.vrm'),
            scene / (unit + '-Armored-jointed.blend'))


def sections(n, base, model, info):
    # One appended node per material and bone. Each part needs its own
    # vertices at the contact faces so it remains independently editable.
    assert model.nodes[:len(base.nodes)] == base.nodes
    for key in ('materials', 'skins', 'animations'):
        assert model.doc[key] == base.doc[key], key
    extra = model.nodes[len(base.nodes):]
    rows = {row['name']: row for row in info['sections']}
    assert len(rows) == len(info['sections']) == len(extra) > 0
    assert set(rows) == {node['name'] for node in extra}
    spans = {}
    count = 0
    for node in extra:
        name = node['name']
        row = rows[name]
        bone, material, points = unpack(model, node)
        assert material == row['material'] and bone in base.lut, name
        first = 0
        spans[name] = []
        for size in row['triangles']:
            assert isinstance(size, int) and size > 0
            count += 1
            label = f'Support {n} {choices[n]} {count:03d} {bone} {material}'
            spans[name].append([label, first, size])
            first += size
        assert first * 3 == len(points) > 0, name
    return extra, spans


def attach(scene, rig, collection, model, extra, spans):
    col = bpy.data.collections.new(collection)
    scene.collection.children.link(col)
    col.color_tag = 'COLOR_04'
    for node in extra:
        name = node['name']
        bone, material, points = unpack(model, node)
        obj = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        assert obj.name == name and bone in rig.data.bones
        col.objects.link(obj)
        renew(obj, bone, material, points, spans[name])
        obj['mount'] = obj['area'] = bone
        obj.modifiers.new('Rigid', 'ARMATURE').object = rig
    bpy.context.view_layer.update()


def transfer(n, check):
    old, src = sources(n)
    folder = out / tag(n)
    vrm, dst = folder / old.name, folder / src.name
    proof = folder / 'blend-proof.json'
    if not check:
        for path in (dst, proof):
            if path.exists():
                raise FileExistsError(path)
    info = json.loads((folder / 'candidate.json').read_bytes())
    study = json.loads((studies / n / 'motion.json').read_bytes())
    assert digest(old) == info['source'] == study['source'], old
    assert digest(vrm) == info['output'], vrm
    assert digest(studies / n / 'design.py') == study['design']
    base, model = File(old), File(vrm)
    extra, spans = sections(n, base, model, info)
    count = sum(map(len, spans.values()))
    assert count == study['variants'][choices[n]]['added']
    added = sum(size for rows in spans.values() for _, _, size in rows)
    collection = f'Supports {tag(n)} {choices[n]}'
    scene, rig = read(src)
    before = compare(scene, rig, base)
    assert before['triangles'] + added == info['triangles'] <= 250000
    if not check:
        attach(scene, rig, collection, model, extra, spans)
        compare(scene, rig, model)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, relative_remap=True)

    scene, rig = read(dst)
    after = compare(scene, rig, model)
    assert after['actions'] == before['actions']
    assert after['triangles'] == info['triangles']
    col = bpy.data.collections[collection]
    assert {obj.name for obj in col.objects} == set(spans)
    for obj in col.objects:
        assert json.loads(obj['parts']) == spans[obj.name]
        assert obj['mount'] == obj['area'] == obj.vertex_groups[0].name
    for obj in scene.objects:
        if obj.type == 'MESH':
            assert all(len(v.groups) == 1 and v.groups[0].group == 0 and
                       v.groups[0].weight == 1 for v in obj.data.vertices), obj.name
    report = dict(model=tag(n), variant=choices[n], blender=bpy.app.version_string,
                  sourceBlend=digest(src), sourceVrm=info['source'], blend=digest(dst),
                  vrm=info['output'], addedMeshes=len(extra), addedParts=count,
                  addedTriangles=added, **after)
    if check:
        assert json.loads(proof.read_bytes()) == report, proof
    else:
        with proof.open('x', encoding='utf8') as f:
            json.dump(report, f, indent=2)
            f.write('\n')
    print('Verified', tag(n), report, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Reopen and verify only')
    parser.add_argument('ids', nargs='+', choices=choices)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    for unit in dict.fromkeys(args.ids):
        transfer(unit, args.check)
