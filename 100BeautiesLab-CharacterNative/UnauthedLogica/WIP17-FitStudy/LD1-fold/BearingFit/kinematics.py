"""Closed two-link solver. World mm in glTF coordinates, Y up."""

import sys
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation, Slerp

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root.parent / "Armed-27/Tools"))
from packet import File, digest

src = root / "ClaudeClear/755IU-LD1/755IU-LD1-Armored-WIP.vrm"
assert digest(src) == "b728a65e061fa4842147e77fb2ee8c6aea2947a776402b04b2f4ccd9bb7c58b8"
path = json.loads((src.parents[1] / "paths.json").read_bytes())
path.update(
    {
        k: dict(start=dict(bone=a, point=x), end=dict(bone=b, point=y))
        for k, a, x, b, y in [
            ("FoldL0", "GunGripL", [312.5, 75.7375, -35.6773], "ShinL", [272.3896, 514.9407, -39.2505]),
            (
                "FoldR4",
                "LatchR",
                [-223.4766, 996.7149, -127.9769],
                "HoodR",
                [-176.9144, 962.0765, 131.6032],
            ),
            ("FoldL1", "ShinL", [274.6617, 504.1039, 36.3737], "BeltL", [236.8064, 570.4097, 126.6561]),
            ("FoldL2", "BeltL", [65.2014, 580.7661, 124.4976], "LatchL", [271.9736, 737.0939, 78.1516]),
            (
                "FoldR1",
                "ShinR",
                [-274.5968, 503.0065, 34.5431],
                "BeltR",
                [-310.6066, 604.3575, -75.3831],
            ),
        ]
    }
)

m = File(src)
geom = {}
inverse_bind = m.get(m.skin["inverseBindMatrices"]).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)
ib = {m.nodes[j]["name"]: a for j, a in zip(m.joints, inverse_bind)}
for b in ib.values():
    b[:3, 3] *= 1000
up = {c: i for i, n in enumerate(m.nodes) for c in n.get("children", [])}
for node in m.nodes:
    if "mesh" not in node:
        continue
    for pr in m.doc["meshes"][node["mesh"]]["primitives"]:
        a = pr["attributes"]
        js = m.get(a["JOINTS_0"])[:, 0]
        assert (js == js[0]).all()
        k = m.nodes[m.joints[js[0]]]["name"]
        v = m.get(a["POSITION"]).astype(float) * 1000
        f = m.get(pr["indices"]).astype(int).reshape(-1, 3)
        geom.setdefault(k, []).append(v[f])
geom = {k: np.concatenate(v) for k, v in geom.items()}


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Scene:
    def __init__(self, clip, N):
        self.N = N
        self.clip = clip
        a = next(a for a in m.doc["animations"] if a["name"] == clip)
        self.ts = ts = np.arange(N * 144 + 1) / N + 1
        tr = {}
        for ch in a["channels"]:
            c = ch["target"]
            s = a["samplers"][ch["sampler"]]
            v = m.get(s["output"]).astype(float)
            assert len(v) == 145 and c["path"] != "scale"
            tr[c["node"], c["path"]] = v
        W = {}

        def world(i):
            if i not in W:
                b = m.nodes[i]
                x = np.tile(np.eye(4), (len(ts), 1, 1))
                q = tr.get((i, "rotation"))
                p = tr.get((i, "translation"))
                if q is None:
                    x[:, :3, :3] = Rotation.from_quat(b.get("rotation", [0, 0, 0, 1])).as_matrix()
                else:
                    x[:, :3, :3] = Slerp(np.arange(1, 146), Rotation.from_quat(q))(ts).as_matrix()
                if p is None:
                    x[:, :3, 3] = np.array(b.get("translation", [0, 0, 0])) * 1000
                else:
                    x[:, :3, 3] = np.column_stack(
                        [np.interp(ts, np.arange(1, 146), r) * 1000 for r in p.T]
                    )
                W[i] = world(up[i]) @ x if i in up else x
            return W[i]

        self.W = W
        self.S = S = {k: world(m.lut[k]) @ ib[k] for k in geom}
        self.orig = S.copy()
        self.data = {}
        for k, s in path.items():
            u, w = [world(m.lut[k + z]) for z in ("_0", "_1")]
            x, y = [(S[s[e]["bone"]] @ np.r_[s[e]["point"], 1])[:, :3] for e in ["start", "end"]]
            l1 = np.linalg.norm(w[0, :3, 3] - u[0, :3, 3])
            l2 = np.linalg.norm(w[0, :3, 3] - y[0])
            d = np.linalg.norm(y - x, axis=1)
            assert min(d) > abs(l1 - l2) and max(d) < l1 + l2
            ax = unit(y - x)
            radial = unit(np.cross(np.cross(ax, w[:, :3, 3] - x), ax))
            sign = np.sign(np.cross(ax[0], radial[0]) @ u[0, :3, 0])
            along = (d * d + l1 * l1 - l2 * l2) / (2 * d)
            self.data[k] = (
                x,
                y,
                ax,
                radial,
                sign,
                x + ax * along[:, None],
                np.sqrt(l1 * l1 - along * along)[:, None],
                l1,
                l2,
            )
            self.pose(k, 0)

    def pose(self, k, angles, idx=slice(None), save=True):
        x, y, ax, r, sign, c, h, L1, L2 = self.data[k]
        x, y, ax, r, c, h = [a[idx] for a in [x, y, ax, r, c, h]]
        t = np.radians(angles)
        v = r * np.cos(t)[..., None] + np.cross(ax, r) * np.sin(t)[..., None]
        e = c + h * v
        n = unit(np.cross(ax, v)) * sign
        res = []
        for b, p, q in [(k + "_0", x, e), (k + "_1", e, y)]:
            z = unit(q - p)
            a = np.tile(np.eye(4), (len(p), 1, 1))
            a[:, :3, :3] = np.stack([n, np.cross(z, n), z], axis=2)
            a[:, :3, 3] = p
            if save:
                self.S[b] = a @ ib[b]
            res.append(a)
        return res


def bell(t, a, b, c, d):
    def ease(z):
        z = np.clip(z, 0, 1)
        return z * z * (3 - 2 * z)

    return ease((t - a) / (b - a)) * ease((d - t) / (d - c))


def adjust(s):
    # One rigid group clears the latch. Barrel children follow the rotor.
    if s.clip == "ToGatling":
        offset = bell(s.ts, 76, 80, 81, 85)[:, None] * [0, 250, -75]
        for b in ["GunSpinR"] + ["BarrelR" + i for i in "1234"]:
            s.S[b] = s.orig[b].copy()
            s.S[b][:, :3, 3] += offset


def route(s, k, p, q, l1, l2):
    v = path[k]
    if k == "FoldL0":
        v = {**v, "end": {"bone": "LatchL"}}
    x, y = [(s.S[v[e]["bone"]] @ np.r_[u, 1])[:, :3] for e, u in [("start", p), ("end", q)]]
    d = np.linalg.norm(y - x, axis=1)
    ax = unit(y - x)
    sign = s.data[k][4]
    al = (d * d + l1 * l1 - l2 * l2) / (2 * d)
    if min(d) <= abs(l1 - l2) or max(d) >= l1 + l2:
        raise ValueError(k, round(max(d) - l1 - l2, 3))
    ref = np.array([0.358, 0.08, 1.0])
    a = ax[:-1]
    b = ax[1:]
    t = np.cross(a, b)
    # parallel transport in minimal rotations
    cross = np.zeros((len(a), 3, 3))
    cross[:, 0, 1] = -t[:, 2]
    cross[:, 0, 2] = t[:, 1]
    cross[:, 1, 2] = -t[:, 0]
    cross -= cross.transpose(0, 2, 1).copy()
    rot = np.eye(3) + cross + cross @ cross / (1 + (a * b).sum(1)[:, None, None])
    rad = np.zeros_like(ax)
    rad[0] = unit(np.cross(ax[0], ref))
    for i, u in enumerate(rot):
        rad[i + 1] = u @ rad[i]
    s.data[k] = x, y, ax, rad, sign, x + ax * al[:, None], np.sqrt(l1 * l1 - al * al)[:, None], l1, l2
