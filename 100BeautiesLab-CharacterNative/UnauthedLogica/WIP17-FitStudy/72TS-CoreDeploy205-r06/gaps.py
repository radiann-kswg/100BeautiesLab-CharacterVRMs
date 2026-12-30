"""Check surface gaps in the saved normal poses. Run in Blender 5.3, GPU only."""
from pathlib import Path
import json
import sys

import gpu
import numpy as np


def kernel():
    info = gpu.types.GPUShaderCreateInfo()
    info.local_group_size(128, 1, 1)
    info.push_constant("INT", "first")
    info.storage_buf(0, "vec4", "points[]", qualifiers={"READ"})
    info.storage_buf(1, "uvec4", "rows[]", qualifiers={"READ"})
    info.storage_buf(2, "uvec4", "jobs[]", qualifiers={"READ"})
    info.storage_buf(3, "uint", "metric[]", qualifiers={"READ", "WRITE"})
    info.compute_source(Path(__file__).with_name("distance.glsl").read_text("utf8"))
    return gpu.shader.create_from_info(info)


def distances(shader, xyz, pairs, offsets):
    counts = np.diff(offsets)
    tags = np.column_stack((offsets[:-1], counts))
    rows = tags[pairs].reshape(-1, 4)
    totals = rows[:, 1] * rows[:, 3]
    if not np.all((totals > 0) & (totals < 2**32)):
        raise ValueError("invalid triangle range")
    tile = 8192
    splits = (totals + tile - 1) // tile
    ids = np.repeat(np.arange(len(pairs)), splits)
    start = (np.arange(len(ids)) - np.repeat(np.cumsum(splits) - splits, splits)) * tile
    jobs = np.column_stack((ids, start, np.minimum(start + tile, totals[ids]), np.zeros_like(ids)))
    points = np.zeros((len(xyz) * 3, 4), "f")
    points[:, :3] = xyz.reshape(-1, 3)
    result = np.full((len(pairs)+3)//4 * 4, np.inf, "f").view(np.uint32)
    buffers = {}
    shader.bind()
    for name, data, dtype in (("points", points, "FLOAT"), ("rows", rows, "UINT"),
                              ("jobs", jobs, "UINT"), ("metric", result, "UINT")):
        a = np.ascontiguousarray(data, "f" if dtype == "FLOAT" else np.uint32)
        buf = gpu.types.Buffer(dtype, a.size, a.ravel())
        buffers[name] = gpu.types.GPUStorageBuf(buf)
        shader.storage_block(name, buffers[name])
    for i in range(0, len(jobs), 2048):
        shader.uniform_int("first", i)
        gpu.compute.dispatch(shader, min(2048, len(jobs) - i), 1, 1)
    read = np.asarray(buffers["metric"].read(), dtype=np.uint8).ravel()
    return np.sqrt(read.view(np.float32)[:len(pairs)].copy()), int(totals.sum())


def self_test(shader):
    base = [[0, 0, 0], [4, 0, 0], [0, 4, 0]]
    # Interior projection, piercing, coplanar, separated edges, parallel, vertex and zero area.
    cases = [
        ([[1, 1, 2], [1, 1, 3], [2, 1, 3]], 2.),
        ([[1, 1, -1], [1, 1, 1], [2, 1, 1]], 0.),
        ([[1, -1, 0], [1, 5, 0], [2, -1, 0]], 0.),
        ([[2, -3, 1.75], [2, 0.5, 1.75], [2, -1, 3]], 1.75),
        ([[1, -1, 0], [3, -1, 0], [2, -2, 0]], 1.),
        ([[7, -4, 0], [8, -4, 0], [7, -5, 0]], 5.),
        ([[1, 2, 4]] * 3, 4.),
        ([[2, -1.5, -3], [2, -1.5, 3], [2, -2, 1]], 1.5),
    ]
    xyz = np.array([base] + [t for t, _ in cases], "f")
    pairs = np.array([(0, i+1) for i in range(len(cases))])
    for order in (pairs, pairs[:, ::-1]):
        values, _ = distances(shader, xyz, order, np.arange(len(xyz)+1))
        np.testing.assert_allclose(values, [v for _, v in cases], atol=.0001)
    # Force several work groups for one pair, with the minimum on the last tile.
    repeated = np.repeat(xyz[:1], 9000, axis=0)
    repeated[:-1, :, 2] += 30
    test = np.concatenate((repeated, xyz[1:2]))
    values, _ = distances(shader, test, np.array([[0, 1]]), np.array([0, 9000, 9001]))
    np.testing.assert_allclose(values, [2.], atol=.0001)


def summarize(data, gaps, total, device):
    names = data["names"].tolist()
    pairs = data["pairs"]
    roots = list(range(len(names)))
    sizes = [1] * len(roots)

    def root(i):
        while roots[i] != i:
            i = roots[i]
        return i

    bridges = []
    for k in np.argsort(gaps, kind="stable"):
        i, j = map(int, pairs[k])
        a, b = root(i), root(j)
        if a == b:
            continue
        d = float(gaps[k])
        if d > 16.:
            break
        if d > 1.001:
            bridges.append(dict(a=names[i], b=names[j], gap_mm=round(d, 5),
                                smaller_group=min(sizes[a], sizes[b])))
        if sizes[a] < sizes[b]:
            a, b = b, a
        roots[b] = a
        sizes[a] += sizes[b]
    # One row per remaining root, including a possible isolated singleton.
    islands = [dict(size=sizes[i], example=names[i]) for i in sorted(set(map(root, roots)))]
    return dict(sha256=str(data["source"]), frame=102, gpu=device, parts=len(names),
                pairs=len(pairs), triangle_pairs=total, groups_at_1mm=len(islands)+len(bridges),
                groups_at_16mm=islands, bridges=bridges)


def main():
    dest = Path(sys.argv[sys.argv.index("--")+1])
    gpu.init()
    device = gpu.platform.renderer_get()
    if "NVIDIA" not in device:
        raise RuntimeError(device)
    sh = kernel()
    self_test(sh)
    print("PASS analytic cases", device, flush=True)
    for number in ("4030", "4052", "4060"):
        with np.load(dest / (number + ".npz")) as data:
            gaps, total = distances(sh, data["xyz"], data["pairs"], data["offsets"])
            report = summarize(data, gaps, total, device)
            np.save(dest / (number + "-distances.npy"), gaps)
            (dest / (number + "-gaps.json")).write_text(json.dumps(report, indent=2), "utf8")
            print("GAP", number, report["groups_at_1mm"], "groups", len(report["groups_at_16mm"]),
                  "over 16", report["bridges"][:3], flush=True)


if __name__ == "__main__":
    main()
