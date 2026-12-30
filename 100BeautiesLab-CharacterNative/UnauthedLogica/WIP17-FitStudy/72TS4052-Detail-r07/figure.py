"""Orthographic detail plate from actual CoreDeploy box and sculpt meshes."""
from wheel import HERE, GLB, SRC, verify
import numpy as np


def unit(s):
    return s / np.linalg.norm(s)


def draw(file, part, center):
    node = next(x for x in file.nodes if x["name"] == "Wheel0__"+part)
    pad = "sole" in part
    eye = unit(np.array([.34, -.18, 1]) if pad else np.array([.39, -.87, .33]))
    side = np.array([0, 1, 0]) if pad else np.array([0, 0, 1])
    right = unit(side - eye * (eye @ side))
    basis = np.stack([right, -np.cross(eye, right), eye], axis=1)
    scale = 10 if pad else 26
    polygons = []
    for p in file.g["meshes"][node["mesh"]]["primitives"]:
        xyz = file.array(p["attributes"]["POSITION"]).astype(float) * 1000
        tri = xyz[file.array(p["indices"]).reshape(-1,3)]
        m = file.g["materials"][p["material"]]
        base = np.array(m["pbrMetallicRoughness"]["baseColorFactor"][:3])
        for face in tri:
            n = unit(np.cross(face[1]-face[0], face[2]-face[0]))
            if n @ eye <= 0:
                continue
            light = .48 + .80 * max(0, n @ unit(eye - right*.55 - basis[:,1]*.48))
            projected = face @ basis
            rgb = (255*np.clip((base * light)**(1/2.2), 0, 1)).round().astype(int)
            color = "#%02x%02x%02x" % tuple(rgb)
            points = " ".join("%.2f,%.2f" % tuple(row) for row in projected[:,:2]*scale + center)
            polygons.append((projected[:,2].mean(), f'<polygon points="{points}" fill="{color}" stroke="{color}" stroke-width=".65" stroke-linejoin="round"/>'))
    return "\n".join(p for z, p in sorted(polygons))


def figure():
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 590" width="1060" height="590">
<title>72TS4052　接地板とスポークの比較</title>
<rect width="1060" height="590" rx="14" fill="#f3f5f8"/>
<g font-family="Segoe UI,Yu Gothic UI,sans-serif" fill="#1f3145">
<text x="32" y="50" font-size="27" font-weight="700">72TS4052　車輪の部品比較</text>
<text x="1028" y="48" text-anchor="end" font-size="16">CoreDeploy　局所座標の平行投影　/　mm</text>
<path d="M30 74H1030 M30 319H1030 M530 96V540" fill="none" stroke="#c5d0d9"/>
<g font-size="17" text-anchor="middle">''']
    for file, x, label in [(SRC,265,"r06"), (GLB,795,"r07")]:
        src = verify.File(file)
        svg += [f'<text x="{x}" y="113" font-size="22" font-weight="700">{label}</text>',
                draw(src, "sole0__3", (x, 198)), draw(src, "tread0__2", (x, 428)),
                f'<text x="{x}" y="290">接地板　42 × 10.2 × 0.6</text>',
                f'<text x="{x}" y="539">伸縮部　14 × 4.6 × 2</text>']
    svg.append('''</g>
<text x="530" y="575" font-size="14" text-anchor="middle">同じ部品は左右同縮尺。GLB の三角形と材質を使用。陰影は形状確認用。</text>
</g></svg>''')
    (HERE/"detail.svg").write_text("\n".join(svg)+"\n",encoding="utf8",newline="\n")


if __name__ == "__main__":
    figure()
