"""部品どうしの面の交差をGPU (計算シェーダー) で数える。kit.clash と同じ答えを返す。相対位置が変わらない組は一度だけ調べる。"""
import gpu, numpy as np
SRC = """
bool seg(vec3 p, vec3 q, vec3 a, vec3 b, vec3 c) {
  vec3 d = q - p, e = b - a, f = c - a, h = cross(d, f); float k = dot(e, h); if (abs(k) < 1e-9) return false;
  float i = 1.0 / k; vec3 s = p - a; float u = i * dot(s, h); if (u < 0.0 || u > 1.0) return false;
  vec3 r = cross(s, e); float v = i * dot(d, r); if (v < 0.0 || u + v > 1.0) return false;
  float t = i * dot(f, r); return t >= 0.0 && t <= 1.0; }
void main() {
  uint g = gl_WorkGroupID.x + gl_WorkGroupID.y * gl_NumWorkGroups.x; if (g >= uint(total)) return;
  uint job = uint(work[2*g]), n = uint(work[2*g+1]) + gl_LocalInvocationID.x; uint J = job * 7u;
  mat4 rel = transpose(mat4(tab[J], tab[J+1u], tab[J+2u], vec4(0, 0, 0, 1))); vec4 blo = tab[J+3u], bhi = tab[J+4u]; ivec4 rng = ivec4(tab[J+5u]); if (n >= uint(rng.y)) return;
  uint i = uint(rng.x) + n; vec3 a = (rel * vec4(tri[3*i].xyz, 1)).xyz, b = (rel * vec4(tri[3*i+1].xyz, 1)).xyz, c = (rel * vec4(tri[3*i+2].xyz, 1)).xyz;
  vec3 lo = min(a, min(b, c)), hi = max(a, max(b, c)); if (any(greaterThan(lo, bhi.xyz)) || any(lessThan(hi, blo.xyz))) return;
  uint m = 0u;
  for (int j = rng.z; j < rng.z + rng.w; j++) {
    vec3 p = tri[3*j].xyz, q = tri[3*j+1].xyz, r = tri[3*j+2].xyz;
    if (any(greaterThan(lo, max(p, max(q, r)))) || any(lessThan(hi, min(p, min(q, r))))) continue;
    if (seg(a,b,p,q,r) || seg(b,c,p,q,r) || seg(c,a,p,q,r) || seg(p,q,a,b,c) || seg(q,r,a,b,c) || seg(r,p,a,b,c)) m++; }
  if (m > 0u) atomicAdd(hit[job], m); }
"""
def clash(un, P, frames, only=None):                   # only=試す部品の集まり。ほかの部品との組だけを調べる
    gpu.init(); T, off, box, n = [], {}, {}, 0
    for o in un.parts:
        o.data.calc_loop_triangles(); v = np.array([q.co[:] for q in o.data.vertices], np.float32); f = np.array([t.vertices[:] for t in o.data.loop_triangles]); t = v[f]
        off[o] = (n, len(f)); n += len(f); T.append(np.concatenate([t, np.zeros((*t.shape[:2], 1), np.float32)], 2).reshape(-1, 4)); lo, hi = v.min(0), v.max(0)
        box[o] = (lo, hi, np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]))
    jobs, use, by = [], {}, {}; frames = list(frames)
    for o in un.parts: by.setdefault(o["bone"], []).append(o)
    M_ = {b: np.array([np.array(P[f][b]) for f in frames]) for b in by}; rank = {o: i for i, o in enumerate(un.parts)}; bs = list(by)
    for i, A in enumerate(bs):
        for B in bs[i + 1:]:
            if frozenset((A, B)) in un.links: continue
            R_, inv = np.unique(np.round(np.linalg.inv(M_[B]) @ M_[A], 4), axis=0, return_inverse=True); inv = inv.ravel(); blo, bhi = (np.array([box[b][k] for b in by[B]]) for k in (0, 1))
            for a in by[A]:
                c = np.einsum("uij,kj->uki", R_, box[a][2])[:, :, :3]; ok = ((c.min(1)[:, None] <= bhi) & (c.max(1)[:, None] >= blo)).all(2)
                if only is not None: ok &= np.array([(a in only) != (b in only) for b in by[B]])
                for u, k in zip(*np.nonzero(ok)):
                    b = by[B][k]; q = len(jobs); jobs.append((R_[u], *off[a], *off[b], box[b][0], box[b][1])); p = (a.name, b.name) if rank[a] < rank[b] else (b.name, a.name)
                    d = use.setdefault(p, {}); d.update({frames[f]: q for f in np.nonzero(inv == u)[0]})
    if not jobs: return {}
    tab = np.zeros((len(jobs), 7, 4), np.float32); work = []
    for q, (r, a0, an, b0, bn, lo, hi) in enumerate(jobs):
        tab[q, :3] = r[:3]; tab[q, 3, :3] = lo; tab[q, 4, :3] = hi; tab[q, 5] = (a0, an, b0, bn); k = np.arange(0, an, 64); work.append(np.stack([np.full(len(k), q), k], 1))      # 番号は float で 1677万まで正確
    B = lambda k, a: gpu.types.GPUStorageBuf(gpu.types.Buffer(k, a.size, a.ravel())); s = gpu.types.GPUShaderCreateInfo(); s.local_group_size(64); s.push_constant("INT", "total"); s.compute_source(SRC)
    m = (len(jobs) + 3) // 4 * 4; work = np.concatenate(work); w = work.astype(np.int32); w = np.concatenate([w, w[-1:]]) if len(w) % 2 else w
    bufs = [("tri", "vec4", B("FLOAT", np.concatenate(T).astype(np.float32))), ("hit", "uint", B("UINT", np.zeros(m, np.uint32))), ("tab", "vec4", B("FLOAT", tab)), ("work", "int", B("INT", w))]
    for q, (k, t_, _) in enumerate(bufs): s.storage_buf(q, t_, k + "[]", qualifiers={"READ", "WRITE"} if k == "hit" else {"READ"})
    sh = gpu.shader.create_from_info(s); sh.bind()
    for k, _, b in bufs: sh.storage_block(k, b)
    sh.uniform_int("total", len(work)); x = min(len(work), 60000); gpu.compute.dispatch(sh, x, -(-len(work) // x), 1); res = np.array(bufs[1][2].read(), np.uint8).ravel().view(np.uint32); out = {}
    print("gpu jobs", len(jobs), "tris", n)
    for k, v in use.items():
        d = {f: int(res[j]) for f, j in v.items() if res[j]}
        if d: out[k] = d
    return out
if __name__ == "__main__":                             # 確認: blender -b --factory-startup -P gclash.py -- 374  関節の組も数えて、CPU版と並べる
    import sys, time; sys.path.insert(0, __file__.rsplit("gclash.py")[0]); sys.dont_write_bytecode = True
    import bpy, kit, reg; bpy.ops.wm.read_factory_settings(use_empty=True); un = reg.build(sys.argv[-1]); un.links = set()
    ver = {o: np.array([v.co[:] for v in o.data.vertices]) for o in un.parts}; F = list(range(1, 89)); P = {f: kit.pose((f - 1) / 87, un, ver) for f in F}
    t = time.time(); g = clash(un, P, F); t1 = time.time(); c = kit.clash(un, P, F); t2 = time.time(); print("CHECK gpu", round(t1 - t, 2), "s cpu", round(t2 - t1, 2), "s pairs", len(g), len(c))
    G, C = ({(k, f) for k, v in x.items() for f in v} for x in (g, c)); print("CHECK both", len(G & C), "gpu only", len(G - C), [(k, g[k[0]][k[1]]) for k in list(G - C)[:6]], "cpu only", len(C - G), [(k, c[k[0]][k[1]]) for k in list(C - G)[:6]])
