"""Make independent timing and visible-triangle fixtures for CheckHandover.cs.txt."""
from pathlib import Path
import hashlib
import json
import struct
import sys
import numpy as np

here = Path(__file__).resolve().parent
fit = here.parent
sys.path.insert(0, str(fit / "72TS-NormalVRM-r06"))
from verify import File

# Baseline counts are from the separately checked dock.glb minus collapsed triangles.
baseline = {
    "4030": ("9c084b01561300706b4b3e47fe82364c35dc35da6b18895342bd185e2b7221ba", 190138),
    "4052": ("25936060a08a23f18a741b5d0c749439a243e90165a8a9859483117887341dcc", 242998),
}


def write_fixture(number, dest):
    folder = fit / "72TS-BodyDock-r11" / number
    source = File(folder / f"72TS{number}-Armored-WIP.vrm")
    sha, expected = baseline[number]
    if source.sha != sha:
        raise ValueError("Baseline changed")
    core, = [i for i, n in enumerate(source.nodes) if n["name"] == "Transfer__Core"]
    subset_count = removed = kept = 0
    with (dest / f"{number}.bin").open("wb") as f:
        for node in source.nodes:
            if "mesh" not in node:
                continue
            joints = np.asarray(source.g["skins"][node["skin"]]["joints"])
            for p in source.g["meshes"][node["mesh"]]["primitives"]:
                a = p["attributes"]
                weights = source.array(a["WEIGHTS_0"])
                if not np.all(weights[:, 0] == 1) or np.any(weights[:, 1:]):
                    raise ValueError("Not a rigid skin")
                mask = joints[source.array(a["JOINTS_0"])[:, 0]] == core
                indices = source.array(p["indices"]).astype("<i4").reshape(-1, 3)
                flags = mask[indices]
                if not np.all(flags == flags[:, :1]):
                    raise ValueError("Mixed attachment triangle")
                visible = indices[~flags[:, 0]]
                f.write(struct.pack("<iii", len(mask), indices.size, visible.size))
                f.write(mask.tobytes())
                f.write(indices.tobytes())
                f.write(hashlib.sha256(visible.tobytes()).digest())
                removed += len(indices) - len(visible)
                kept += len(visible)
                subset_count += 1
    if removed != expected or kept + removed != json.loads((folder / "build.json").read_bytes())["triangles"]:
        raise ValueError("Inventory mismatch")
    print(number, "r11 primitive groups", subset_count, "closed", removed, "kept", kept)


if __name__ == "__main__":
    cache = fit.parents[2] / ".cache" / "72TS-Unity-r12" / "test"
    cache.mkdir(exist_ok=True, parents=True)
    for key in baseline:
        write_fixture(key, cache)
