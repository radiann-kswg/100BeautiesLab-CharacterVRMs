from pathlib import Path
import sys
import json
from scipy.spatial.transform import Rotation, Slerp
import numpy as np

out = Path(__file__).resolve().parent
root = Path.cwd()
base = root / "100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy"
sys.path.insert(0, str(base / "Armed-27-r3/Stance/PairReview"))
from pairs import Capture, ctx, Image, ImageDraw, ImageFont, digest, basis

src = dst = next((out / "755IU-LD1").glob("*.vrm"))
info = json.loads((src.parents[1] / "candidate.json").read_bytes())
assert info["candidate"] == digest(src)

c = Capture(dst, False)
m = c.m
print(ctx.info["GL_RENDERER"])
full = c.ib
joints = {m.nodes[k]["name"]: i for i, k in enumerate(m.joints)}
inv = m.get(m.skin["inverseBindMatrices"]).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)


def getclip(cname):
    an = next(a for a in m.doc["animations"] if a["name"] == cname)
    tr = {}
    suffix = "gatling" if cname == "ToGatling" else "twin"
    external = json.loads(next(src.parent.glob("*-" + suffix + ".json")).read_bytes())
    ts = {(e["bone"], e["rotation"]): np.array(e["data"]).reshape(145, -1) for e in external["tracks"]}
    err = []
    for ch in an["channels"]:
        p = ch["target"]
        i = p["node"]
        rotation = p["path"] == "rotation"
        name = m.nodes[i]["name"]
        v = m.get(an["samplers"][ch["sampler"]]["output"]).astype(float)
        if (name, rotation) in ts:
            ext = ts[name, rotation] * ([1, -1, -1, 1] if rotation else [-1, 1, 1])
            err.append(np.abs(v[:: (len(v) - 1) // 144] - ext).max())
        tr[i, rotation] = v
    print("JSON", cname, len(err), len(ts), len(tr), max(err))

    def pose(frame):
        par = {i: k for k, n in enumerate(m.nodes) for i in n.get("children", [])}

        def world(i):
            L = np.eye(4)
            q = tr.get((i, True))
            v = tr.get((i, False))
            a = q if q is not None else v
            step = 1 if a is None else (len(a) - 1) // 144
            t = (frame - 1) * step
            start = int(t)
            end = min(144 * step, start + 1)
            frac = t - start
            if q is None:
                q0 = Rotation.from_quat(m.nodes[i].get("rotation", [0, 0, 0, 1]))
            else:
                q0 = Slerp([0, 1], Rotation.from_quat(q[[start, end]]))(frac)
            L[:3, :3] = q0.as_matrix()
            if v is not None:
                t = (frame - 1) * ((len(v) - 1) // 144)
                start = int(t)
                end = min(len(v) - 1, start + 1)
                frac = t - start
            L[:3, 3] = (
                v[start] * (1 - frac) + v[end] * frac
                if v is not None
                else m.nodes[i].get("translation", [0, 0, 0])
            )
            return world(par[i]) @ L if i in par else L

        return np.stack([world(i) for i in m.joints])

    return pose


gat = getclip("ToGatling")
tw = getclip("ToTwin")


def geom(names):
    base = 0
    ids = []
    xyz = []
    for mesh in m.doc["meshes"]:
        for p in mesh["primitives"]:
            a = p["attributes"]
            j = m.get(a["JOINTS_0"])[:, 0]
            name = m.nodes[m.joints[j[0]]]["name"]
            if name in names:
                ids.append(m.get(p["indices"]).ravel() + base)
                xyz.append((j[0], m.get(a["POSITION"])))
            base += len(j)
    return ctx.buffer(np.concatenate(ids).astype("u4")), xyz


def image(world, angle, size, selected=None, area=None):
    c.ib = full
    mat = world @ inv
    if selected is not None:
        c.ib, raw = geom(selected)
    buf, xyz = c.project(mat, angle)
    if area is not None:
        center, span = area
        center = basis(*angle) @ center
    else:
        if selected is not None:
            xyz = np.vstack([(v @ mat[j, :3, :3].T + mat[j, :3, 3]) @ basis(*angle).T for j, v in raw])
        lo = xyz.min(0)
        hi = xyz.max(0)
        center = (lo + hi) * 0.5
        span = max((hi - lo)[:2] / np.array(size)) * size[0] * 1.09
    im = c.draw(1, buf, xyz, size, center, np.array(size) / size[0] * span)[0]
    if c.ib != full:
        c.ib.release()
    c.ib = full
    return im


ink = "#172e43"
blue = "#087071"
red = "#ad3920"


def label(x, y, t, size, col=ink):
    dra.text(
        (x, y), t, font=ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", size), fill=col, anchor="lt"
    )


def start(w, h, title, sub):
    global page, dra
    page = Image.new("RGB", (w, h), "#f8fafb")
    dra = ImageDraw.Draw(page)
    label(28, 21, title, 32)
    label(29, 69, sub, 18, blue)


start(
    1568,
    1052,
    "755IU.LD1    /    球面軸受けと折り畳み",
    "VRM  読み戻し     /     機構試作   "
    + info["candidate"][:12]
    + "     /     上段は単砲へ、下段は該当部の拡大",
)
for i, (fr, angle, title) in enumerate(
    [
        (1, (30, 17), "待機"),
        (69.5, (-39, 17), "すねと握り"),
        (80.5, (-33, 22), "回転部の退避"),
        (120, (-29, 21), "固定位置"),
    ]
):
    x = 28 + 382 * i
    label(x, 116, title + "     F" + str(fr), 20)
    page.paste(image(gat(fr), angle, (368, 362)), (x, 150))


def mount_image(k, frame, angle):
    a = info["mounts"][k]
    b = a["anchor"]
    link = k.split()[0] + ("_0" if k.endswith("start") else "_1")
    W = gat(frame)
    j = joints[b]
    ctr = W[j] @ inv[j] @ np.r_[np.array(a["point"]) * 0.001, 1]
    return image(W, angle, (368, 342), {link, b}, (ctr[:3], 0.034))


for i, (k, f, angle, t) in enumerate(
    [
        ("FoldR0 start", 69.5, (-69, 25), "右の握り"),
        ("FoldL0 end", 78.8, (35, 26), "左の留め具"),
        ("FoldR3 start", 80.5, (132, 19), "右の留め具"),
        ("FoldR3 end", 80.5, (-44, -13), "右の回転部"),
    ]
):
    x = 28 + 382 * i
    label(x, 552, t + "     F" + str(f), 21, blue)
    page.paste(mount_image(k, f, angle), (x, 598))
    label(x, 958, k + "   /   " + info["mounts"][k]["anchor"], 18)
label(
    28,
    1004,
    "下段は接続する2部品を同じ縮尺で表示。真鍮色の球がリンクに、黒い受け皿が外装に追従する。",
    18,
    blue,
)
page.save(out / "bearings.png")
