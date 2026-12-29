"""車両形 (bus.py) と低い車体 (sel.py・ctr.py) の作り込み。車輪・懸架・爪・頭の背面へ、既存機と同じ密度の部品を足す。床の形と動きは変えない。
彫りは元の面の内側だけ。足した部品のうち、変形の途中で当たる物は prune が外す。"""
from kit import *
import detail
def carve(o, *tools):                                  # 部品を彫る (名札と材質はそのまま)
    bm = bmesh.new(); bm.from_mesh(o.data); bm = cut(bm, *tools); me = bpy.data.meshes.new(o.name); bm.to_mesh(me); bm.free(); me.materials.append(o.data.materials[0]); me.shade_smooth(); me.set_sharp_from_angle(angle=rad(30)); o.data = me
def coil(a, b, r, w, turns, k=16, n=8):                # 軸 a-b に巻いたばね
    m, l = frame(a, b); N = int(turns * k); bm = bmesh.new(); L = []
    for i in range(N + 1):
        t = 2 * math.pi * i / k; e = V((cos(t), sin(t), 0)); L.append([bm.verts.new(e * (r + w * cos(q)) + V((0, 0, w + (l - 2 * w) * i / N + w * sin(q)))) for q in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    for p, q in zip(L, L[1:]):
        for i in range(n): j = (i + 1) % n; bm.faces.new((p[i], p[j], q[j], q[i]))
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1]); bm.transform(m); return bm
def ring(n, bm): return join(*[(lambda c: (c.transform(M.Rotation(2 * math.pi * i / n, 4, "Z")), c)[1])(bm(i)) for i in range(n)])
def dress(un, wheels, casters=()):
    by = {o.name: o for o in un.parts}; n0 = len(un.parts); add = un.add; zs = lambda r: math.sqrt(R * R - r * r)
    for nm, ax, Pv, I0, F in wheels:
        N, A = "Hub" + nm, "Arm" + nm; L = lambda bm: (bm.transform(F), bm)[1]
        carve(by["Tyre " + nm], L(ring(26, lambda i: box((87, 0, 127), (9, 8, 17), 0))), L(ring(26, lambda i: (lambda c: (c.transform(M.Rotation(math.pi / 26, 4, "Z")), c)[1])(box((87, 0, 149), (9, 8, 18), 0)))), L(tube((0, 0, zs(67) - 2.4), (0, 0, 176), 65.5, 68.5, 56, 0)))
        carve(by["Hub cap " + nm], L(tube((0, 0, zs(38) - 2.6), (0, 0, 176), 37, 39.4, 48, 0)), L(ring(6, lambda i: box((26, 0, 172), (14, 8.4, 11), 0))), L(rod((0, 0, 168), (0, 0, 180), 12.5, 0, 36)))
        add("Hub slots " + nm, ring(6, lambda i: box((26, 0, 167.3), (13.4, 7.8, 1.4), 0)), "black", N, tf=F); add("Hub nut " + nm, join(rod((0, 0, 167.9), (0, 0, 172), 7.5, .8, 6), tube((0, 0, 167.9), (0, 0, 169.8), 8.6, 12.1, 32, .4)), "steel", N, tf=F); add("Hub bolts " + nm, ring(6, lambda i: rod((21.2, 36.7 * 0 + 9.5, 169), (21.2, 9.5, zs(23.3) + .5), 2.1, .4, 6)), "brass", N, tf=F)
        add("Brake disc " + nm, join(tube((0, 0, 90), (0, 0, 95.6), 24, 52, 48, .8), ring(5, lambda i: box((20.5, 0, 92.8), (12, 8, 4), .5))), "steel", N, tf=F)
        d = I0 - Pv; u = d.normalized(); l = d.length; p = lambda t: Pv + u * t
        add("Spring " + nm, coil(p(17), p(l - 22), 14.5, 2.1, 5), "brass", A); add("Spring seats " + nm, join(tube(p(13.5), p(17), 10.1, 18, 28, .6), tube(p(l - 22), p(l - 18.5), 10.1, 18, 28, .6)), "joint", A)
    for s, c, b in casters:                            # 前の小さな輪：接地面と側面の溝、車軸のナット
        F = M.Translation(c) @ M.Rotation(rad(90), 4, "Y"); L = lambda bm: (bm.transform(F), bm)[1]
        carve(by[f"Tyre {s}F"], *[L(ring(18, lambda i, z=z, o=o: (lambda c_: (c_.transform(M.Rotation(o, 4, "Z")), c_)[1])(box((47, 0, z), (6, 7, 13), 0)))) for z, o in ((-9, 0), (9, math.pi / 18))], *[L(tube((0, 0, z - 1.6), (0, 0, z + 1.6), 33, 35.5, 40, 0)) for z in (-21, 21)])
        add("Caster nut " + s, join(*[L(rod((0, 0, z * 29.6), (0, 0, z * 33), 5.5, .6, 6)) for z in (-1, 1)]), "brass", b)
    for j in (-1, 1) if "Claw R" in by else ():        # 爪：象牙色の外殻に、紫の面をはめる
        s = "R" if j < 0 else "L"; o = by["Claw " + s]; az = 0 if j > 0 else 180; q = lambda g, a, b, w: gore(az - w, az + w, a, b, g, g, n=12)
        o.data.materials.clear(); o.data.materials.append(mat("ivory")); carve(o, patch(q(0, 97, 118, 7.5), 14, 0, r=R + 5)); add("Claw face " + s, patch(q(.7, 97, 118, 7.5), 6), "violet", "Claw" + s); add("Claw back " + s, patch(q(0, 95.5, 111, 8.6), 3, r=R - 7.2), "dark", "Claw" + s)
    H = by["Head shell"]; carve(H, box((0, 82, 113), (112, 9, 36), 0)); add("Head rear bed", box((0, 78.2, 113), (111.4, 1.6, 35.4), 0), "black", "head"); add("Head rear fins", join(*[box((x, 79.4, 113), (9, 2.6, 31), .7) for x in range(-48, 49, 12)]), "steel", "head")
    for o in un.parts:
        if o.name.startswith(("Lane", "Front", "Rear", "Deck", "Hull", "Bow", "Rack", "Window", "Heel")): o["plainface"] = 1        # 床の板は広い無地のまま。ねじは泥よけ・爪・頭だけ
        if o.name.endswith((" select", " out")): o["thin"] = 1        # 選択と出力の板は薄いまま。箱にすると灯が垂れて見える
    un.opt = un.parts[n0:]; return un
def prune(un):                                         # 足した部品が、変形の途中でほかに当たるなら外す
    import gclash; P = {f: un.D((f - 1) / 87) for f in range(1, 89)}; new = [o for o in un.opt if o in un.parts]; nm = {o.name: o for o in new}; out = set()
    for (a, b), v in gclash.clash(un, P, range(1, 89), set(new)).items(): print("dress hit", a, "|", b, sorted(v)[:3], len(v)); out |= {a if a in nm else b} if not (a in nm and b in nm) else {a}
    for k in out: un.parts.remove(nm[k]); bpy.data.objects.remove(nm[k])
    print("dress", len(new), "off", sorted(out)); return un
