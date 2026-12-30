"""Check the 15 support revisions against the tracked motion and delivered VRMs."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
FRAMES = 205
FPS = 24


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load_vrm(data):
    tag, version, length, n, chunk = struct.unpack_from("<4sIII4s", data)
    require((tag, version, length, chunk) == (b"glTF", 2, len(data), b"JSON"), "GLB")
    doc = json.loads(data[20:20 + n])
    size, kind = struct.unpack_from("<I4s", data, 20 + n)
    require(kind == b"BIN\0" and 28 + n + size == length, "binary chunk")
    require(doc["extensions"]["VRMC_vrm"]["specVersion"] == "1.0", "VRM version")
    return doc, memoryview(data)[28+n:]


def triangles(doc):
    total = 0
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            count = doc["accessors"][primitive["indices"]]["count"]
            require(primitive.get("mode", 4) == 4 and count % 3 == 0, "triangles")
            total += count // 3
    return total


def verify_motion(doc, binary, motion):
    def read(index, width):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        require(a["type"] == {1: "SCALAR", 3: "VEC3", 4: "VEC4"}[width]
                and a["componentType"] == 5126 and a["count"] == FRAMES, "key format")
        require(view["buffer"] == 0 and view.get("byteStride", 4*width) == 4*width
                and "sparse" not in a, "non-packed export")
        start = a.get("byteOffset", 0)
        require(start + 4*width*FRAMES <= view["byteLength"], "truncated keys")
        return struct.unpack_from(f"<{width*FRAMES}f", binary, view.get("byteOffset", 0) + start)

    clip, = doc["animations"]
    require(clip["name"] == "CoreDeploy", "clip")
    require((motion["frames"], motion["fps"]) == (FRAMES, FPS), "source timing")
    tracks = {(t["bone"], "rotation" if t["rotation"] else "translation"): t["data"]
              for t in motion["tracks"]}
    require(len(tracks) == len(motion["tracks"]) > 0, "duplicate or empty tracks")
    joints = {idx for skin in doc["skins"] for idx in skin["joints"]}
    for channel in clip["channels"]:
        target = channel["target"]
        require(target["node"] in joints, "non-joint target")
        key = (doc["nodes"][target["node"]]["name"], target["path"])
        sampler = clip["samplers"][channel["sampler"]]
        require(sampler.get("interpolation", "LINEAR") == "LINEAR", key)
        times = read(sampler["input"], 1)
        require(all(abs(t - i / FPS) < 0.000001 for i, t in enumerate(times)), key)
        # The sidecar stores Unity's X-reflected coordinates. Round once to glTF float32.
        signs = (1, -1, -1, 1) if key[1] == "rotation" else (-1, 1, 1)
        w = len(signs)
        source = tracks.pop(key)
        require(len(source) == FRAMES * w, key)
        expected = struct.pack(f"<{len(source)}f", *(v * signs[i % w] for i, v in enumerate(source)))
        values = read(sampler["output"], w)
        require(values == struct.unpack(f"<{len(values)}f", expected), key)
        frames = [values[i:i+w] for i in range(0, len(values), w)]
        require(frames == frames[::-1], key)
    require(not tracks, "missing tracks")
    return len(clip["channels"])


def measure(name, exported):
    def data(folder, suffix):
        return (folder / name / (name + suffix)).read_bytes()

    raw = data(exported, "-WIP.vrm")
    lite = data(exported, "-core-lite.vrm")
    motion_bytes = data(OUT, "-motion.json").replace(b"\r\n", b"\n")
    motion = json.loads(motion_bytes)
    require(motion["model"] == name, "model")
    normal, binary = load_vrm(raw)
    parked, _ = load_vrm(lite)
    require(not parked.get("animations"), "animated lite export")
    full_n, lite_n = triangles(normal), triangles(parked)
    require(0 < lite_n < full_n, "no triangle reduction")
    return {
        "tracks": verify_motion(normal, binary, motion),
        "triangles": [full_n, lite_n],
        "bytes": [len(raw), len(lite)],
        "sha256": {
            "-WIP.vrm": hashlib.sha256(raw).hexdigest(),
            "-core-lite.vrm": hashlib.sha256(lite).hexdigest(),
        },
    }


def sources(name):
    hashes = {}
    for suffix in ("-jointed.blend", "-core-lite.blend", "-motion.json"):
        content = (OUT / name / (name + suffix)).read_bytes()
        if suffix.endswith(".json"):
            content = content.replace(b"\r\n", b"\n")
        else:
            require(not content.startswith(b"version https://git-lfs"), "missing LFS object")
        hashes[suffix] = hashlib.sha256(content).hexdigest()
    return hashes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path, nargs="?", default=OUT)
    parser.add_argument("--sources-only", action="store_true", help="check tracked inputs without exports")
    args = parser.parse_args()
    records = json.loads((HERE / "pairs.json").read_text(encoding="utf8"))
    require(len(records) == 15, "expected 15 models")
    for name, ref in records.items():
        require(sources(name) == ref["source_sha256"], name + " source revision")
        if args.sources_only:
            print(name, "source OK")
            continue
        result = measure(name, args.exports)
        require(result == ref["measurements"], name)
        print(name, result["tracks"], result["triangles"], result["bytes"])
