"""Audit a packed two-page Corefolder VRM and optional matching Play Mode captures.

For models built on #4 with texture_atlas.py. Measurements are not a likeness score.
"""
import argparse
import json
from pathlib import Path
import re

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from check_exported_face_rig import HERE, compare, read_rig
from check_character_export import (Glb, canonical_stats, expressions, geometry, khronos,
                                    sha, skinning, springs, textures)
from summarize_spring_clearance import read_capture


def cells(rows):
    """texture_atlas packs bottom up. glTF V starts at the top of the PNG."""
    for row in range(rows):
        for col in (0, 1):
            yield np.array([[col * 512 + 4, 1028 - (row + 1) * 1024 // rows],
                            [col * 512 + 508, 1020 - row * 1024 // rows]])


def atlas(glb, number, errors):
    doc = glb.doc
    page, = [i for i, im in enumerate(doc["images"]) if im["name"] == f"CoreFolder-{number}-2.png"]
    groups = {}
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            slot = prim["material"]
            mat = doc["materials"][slot]
            tex = mat.get("pbrMetallicRoughness", {}).get("baseColorTexture")
            if tex is None or doc["textures"][tex["index"]]["source"] != page:
                continue
            uv = glb.array(prim["attributes"]["TEXCOORD_0"])
            indices = glb.array(prim["indices"]).ravel() if "indices" in prim else np.arange(len(uv))
            groups.setdefault(slot, []).append(uv[indices.reshape(-1, 3)] * 1024)
    if not 1 <= len(groups) <= 6:
        raise ValueError("Expected a packed Corefolder auxiliary page")
    # The current packer places one source map per cell. When several materials
    # share a map their count may exceed the number of cells. Infer the actual
    # grid from occupied boundaries instead of assuming the order of materials.
    parts = {i: np.concatenate(p) for i, p in groups.items()}

    def fit(uv, rect):
        return ((uv >= rect[0] - .01) & (uv <= rect[1] + .01)).all(axis=(1, 2))

    def score(rows):
        # A one-row rectangle contains 2- and 3-row cells too. Prefer exact
        # boundary matches over merely enclosing every point.
        total = 0
        for uv in parts.values():
            box = np.array([uv.min(axis=(0, 1)), uv.max(axis=(0, 1))])
            total += max(np.isclose(box, rect, atol=.01, rtol=0).sum() for rect in cells(rows))
        return total

    rows = max((1, 2, 3), key=score)
    report = []
    for slot, uv in parts.items():
        name = doc["materials"][slot]["name"]
        rect = max(cells(rows), key=lambda r: fit(uv, r).sum())
        bad = np.flatnonzero(~fit(uv, rect))
        report.append(dict(material=name, cellPx=rect.tolist(), triangles=len(uv),
                           outside=len(bad), firstOutside=bad[:8].tolist()))
        if len(bad):
            errors.append(f"{name}: {len(bad)} triangles outside the inferred cell")
    return report


def surfaces(glb, name):
    """Rejoin positions split by normals, UVs or materials in the exported VRM."""
    doc = glb.doc
    node, = [v for v in doc["nodes"] if v["name"] == name and "mesh" in v]
    positions, slots, joints = [], [], []
    bones = np.asarray(doc["skins"][node["skin"]]["joints"])
    for p in doc["meshes"][node["mesh"]]["primitives"]:
        attr = p["attributes"]
        xyz = glb.array(attr["POSITION"])
        ix = glb.array(p["indices"]).ravel() if "indices" in p else np.arange(len(xyz))
        positions.append(xyz[ix])
        slots.extend([p["material"]] * (len(ix) // 3))
        if name == "Tail":
            weights = glb.array(attr["WEIGHTS_0"])[ix]
            joints.append(np.where(weights > 1e-6, bones[glb.array(attr["JOINTS_0"])[ix]], -1))
    xyz, welded = np.unique(np.concatenate(positions), axis=0, return_inverse=True)
    tri = welded.reshape(-1, 3)
    graph = coo_matrix((np.ones(tri.size), (tri.ravel(), tri[:, [1,2,0]].ravel())),
                       shape=(len(xyz), len(xyz)))
    count, labels = connected_components(graph, directed=False)
    for i in range(count):
        mask = labels[tri[:, 0]] == i
        materials = {doc["materials"][s]["name"] for s in np.unique(np.asarray(slots)[mask])}
        used = set(np.concatenate(joints)[mask.repeat(3)].ravel()) if joints else set()
        yield xyz[labels == i].astype(float), tri[mask], materials, used


def mirror_23(glb, errors):
    ears = [xyz for xyz, _, mats, _ in surfaces(glb, "Hair") if "23 Cream inner ear" in mats]
    if len(ears) != 2 or not any(p[:, 0].max() < 0 for p in ears) or not any(p[:, 0].min() > 0 for p in ears):
        raise ValueError("Expected two separate #23 ear shells")
    a, b = sorted(ears, key=lambda p: p[:, 0].mean())
    a[:, 0] *= -1
    distance = max(cKDTree(a).query(b)[0].max(), cKDTree(b).query(a)[0].max()) * 1000
    if distance > .01:
        errors.append(f"Check #23 mirrored ear shells ({distance:.3f} mm)")
    return dict(maxMirrorMM=float(distance), vertices=[len(a), len(b)],
                tipHeightMM=[float(p[:, 1].max()*1000) for p in (a, b)])


def check_plumes(glb, anim, source, errors):
    """Only for native_tail_profiles + one subdivision. Flags are cues to inspect tips."""
    chains = {node: g["name"] for g in anim["groups"] if g["parent"] == "hips" for node in g["nodes"]}
    expected = {b["Laterality"].split("_")[-1].lower(): b["ClusterCount"]
                for unit in source["TailsUnit"] for b in unit["Branches"]}
    result = {}
    for points, faces, _, joints in surfaces(glb, "Tail"):
        names = {chains.get(glb.doc["nodes"][j]["name"]) for j in joints if j >= 0} - {None}
        if len(names) != 1:
            raise ValueError("Expected one spring per plume")
        name, = names
        if name in result:
            raise ValueError(f"Separate islands on {name}")
        layer, = [k for k in expected if k in name.lower()]
        size = len(points), len(faces)
        profile = {(834, 1664): 1, (942, 1880): 2}.get(size)
        edges = np.vstack([faces[:, [i, (i+1)%3]] for i in range(3)])
        _, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        closed = bool(np.all(counts == 2))
        result[name] = dict(vertices=size[0], triangles=size[1], closed=closed,
                            expectedClusters=expected[layer], profileClusters=profile)
        if not closed or profile is None or profile != expected[layer]:
            errors.append(f"Inspect {name} against the {expected[layer]}-tuft profile")
    if set(result) != set(chains.values()):
        errors.append("Unmatched tail chains")
    return result


def play_mode(folder, number, path, errors):
    def load(file):
        return json.loads((folder / file).read_text(encoding="utf8"))

    report = load("unity.json")
    motion, _ = read_capture(folder, number, path)
    legs = load("legs.json")
    mouth = load("mouth/rig.json")
    gaze = load("gaze/gaze.json")
    if (report["number"] != number or not report["validHumanoid"] or not report["playMode"]
            or any(item.get("sha256") != report["sha256"] for item in (mouth, legs, gaze))
            or "Universal Render Pipeline/MToon10" not in report["shader"]):
        raise ValueError(f"Mixed or incomplete capture in {folder}")
    if sorted(s["yaw"] for s in gaze["samples"]) != [-12, 12]:
        raise ValueError("Missing gaze samples")
    if gaze["returnErrorMm"] > .1 or mouth["neutralReturnMeters"] > .0001:
        errors.append("Check eye or mouth return")
    poses = legs["poses"]
    if (len(poses) != 4 or legs["rotationDegrees"] != 15 or
            {p["joint"] for p in poses} != {"LeftUpperLeg", "RightUpperLeg", "LeftToes", "RightToes"}):
        raise ValueError("Missing leg samples")
    for p in poses:
        if p["bodyMM"] <= .1 or p["returnMM"] > .1:
            errors.append("Check deformation or neutral return on " + p["joint"])
        if number == 85 and p["outfitMM"] > .1:
            errors.append("Pendant follows " + p["joint"])
    overlap = max(max(c["max_left_eye_overlap_px"], c["max_right_eye_overlap_px"])
                  for c in motion["chains"].values())
    if overlap:
        errors.append(f"Inspect spring/eye overlap ({overlap} px)")
    if len(report["expressions"]) != 13 or report["humanoidBones"] != 53:
        errors.append("Unexpected expression or humanoid count")
    return dict(unity=report["unity"], shader=report["shader"], scale=report["orthographicSize"],
                renderPipeline=report["renderPipeline"], colorSpace=report["colorSpace"],
                springSamples=len(motion["poses"]), overlapPx=overlap, legs=poses,
                mouthReturnMM=mouth["neutralReturnMeters"] * 1000, gazeReturnMM=gaze["returnErrorMm"],
                expressions=len(report["expressions"]), humanoidBones=report["humanoidBones"])


def check(path, source, donor, args):
    n = source["Num"]
    glb = Glb(path)
    if not re.search(rf"(?:Corefolder-|NumberTales #){n}\b", glb.vrm["meta"]["title"]):
        raise ValueError(f"Wrong character in {path}")
    errors = []
    weighted, skin = skinning(glb, errors)
    if skin["max_influences"] > 4 or skin["unskinned_mesh_nodes"]:
        errors.append("Unexpected skinning layout")
    slots = {item["bone"]: item["node"] for item in glb.vrm["humanoid"]["humanBones"]}
    legs = {key: weighted.get(slots[key], {}) for key in ("leftUpperLeg", "rightUpperLeg", "leftToes", "rightToes")}
    for joint, counts in legs.items():
        if not counts.get("Body"):
            errors.append(f"Missing Body weight on {joint}")
        if n == 85 and counts.get("Outfit"):
            errors.append(f"Necklace has {joint} weights")
    anim = springs(glb, weighted, source, errors)
    face = compare(read_rig(path), donor)
    joint_error = max(j["restTranslationErrorMM"] for j in face["joints"].values())
    eye_error = max(e["maxBidirectionalDistanceMM"] for e in face["eyes"].values())
    if (max(joint_error, eye_error) > .01 or face["jawMapped"] or
            any(not j["matchesParent"] or j["maxAxisOrScaleDifference"] > 1e-5 for j in face["joints"].values())):
        errors.append("Face differs from the #4 donor")
    pages = textures(glb, errors)
    report = dict(number=n, sha256=sha(glb.data), triangles=geometry(glb)["triangles"],
                  skin=skin, legs=legs, eyeMM=eye_error, faceJointMM=joint_error,
                  expressions=len(expressions(glb, errors)), tails=anim["tail_roots_attached_to_hips"],
                  hair=anim["hair_roots_attached_to_head"], atlas=atlas(glb, n, errors),
                  images=[p["sha256"] for p in pages], findings=errors)
    if report["expressions"] != 13:
        errors.append("Unexpected bound expression count")
    if n == 23:
        report["ears"] = mirror_23(glb, errors)
    if n in (23, 57, 58, 75, 85):
        report["plumes"] = check_plumes(glb, anim, source, errors)
    if args.validator:
        result = khronos(glb.data, args.validator)
        report["validator"] = {k: result[k] for k in ("version", "errors", "warnings", "diagnostic_counts")}
        if result["errors"]:
            errors.append("glTF validation failed")
    if args.captures:
        report["playMode"] = play_mode(args.captures / f"Corefolder-{n}", n, path, errors)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sources", type=Path, required=True, help="JSON from check_official_sources.mjs")
    p.add_argument("--candidate", action="append", nargs=2, metavar=("NUMBER", "VRM"), required=True)
    p.add_argument("--validator", type=Path)
    p.add_argument("--captures", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    sources = {s["Num"]: s for s in json.loads(args.sources.read_text(encoding="utf-8-sig"))}
    refs = canonical_stats()
    donor = read_rig(HERE.parents[4] / next(r["source"] for r in refs if r["number"] == 4))
    results = [check(Path(path), sources[int(n)], donor, args) for n, path in args.candidate]
    out = dict(references=refs, sourcesSha256=sha(args.sources.read_bytes()), models=results)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with args.out.open("x", encoding="utf8") as file:
        json.dump(out, file, indent=2, ensure_ascii=False)
    for r in results:
        print(f"#{r['number']} {r['sha256'][:12]}: {len(r['findings'])} findings")
    return int(any(r["findings"] for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
