# 機体表用: 1機ずつの図（同じ背景）と三角形の数の表を 機体表用/ と zip に出す
import json, struct, pathlib, zipfile
from PIL import Image
T = pathlib.Path("D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/.cache/armed37unity/Project/Assets/Trial"); O = pathlib.Path("機体表用"); O.mkdir(exist_ok=True); [f.unlink() for f in O.glob("*")]
L = ["機番,三角形の数,高さcm,図"]; bad = []
for p in sorted(pathlib.Path("card").glob("*.png"), key=lambda p: (p.stem == "dock", int(p.stem) if p.stem.isdigit() else 0)):
    k = p.stem; name = "7274IS284-285" if k == "dock" else ("72TS" if len(k) == 4 else "7274IS") + k
    v = (T if k in ("284", "285", "dock") else pathlib.Path("vrm")) / (name + ("-Docked" if k == "dock" else "-Armored") + "-WIP.vrm"); b = v.read_bytes(); g = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]]); A = g["accessors"]; Q = [q for m in g["meshes"] for q in m["primitives"]]
    tri = sum(A[q["indices"]]["count"] for q in Q) // 3; H = max(A[q["attributes"]["POSITION"]]["max"][1] for q in Q)
    m = Image.open(p).convert("RGBA"); x = m.getchannel("A").getbbox()
    if x[0] < 5 or x[1] < 5 or x[2] > 1195 or x[3] > 1195: bad.append((k, x))
    W = Image.new("RGB", m.size, (222, 228, 236)); W.paste(m, (0, 0), m); W.save(O / f"{name}.png"); L.append(f"{name},{tri},{H * 100:.0f},{name}.png")
(O / "三角形の数.csv").write_text("\n".join(L) + "\n", encoding="utf-8-sig"); print(len(L) - 1, "clipped", bad); print("\n".join(l.rsplit(",", 1)[0] for l in L[1:]))
with zipfile.ZipFile("武装姿37機と合体_機体表用.zip", "w") as z: [z.write(f, f.name) for f in sorted(O.glob("*"))]
