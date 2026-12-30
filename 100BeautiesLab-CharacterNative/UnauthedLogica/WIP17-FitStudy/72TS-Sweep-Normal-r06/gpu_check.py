"""Run the stored 72TS STEP poses through the 15-axis box test on a Blender GPU.

The first 21 parts are a rigid head assembly verified in sweep.py.
The geometry test follows Normal-72TS-Roundtrip-r06/verify.py.
"""
from pathlib import Path
import sys
import json

import gpu
import numpy as np

SRC="""
float axisgap(vec3 axisV, vec3 d, mat3 a, vec3 ha, mat3 b, vec3 hb){
 float w=dot(axisV,axisV);
 if(w<1.e-8)return -1.e5;
 return (abs(dot(axisV,d))-dot(abs(axisV*a),ha)-dot(abs(axisV*b),hb))*inversesqrt(w);
}
void main(){
 int i=int(gl_GlobalInvocationID.x),j=int(gl_GlobalInvocationID.y),z=int(gl_GlobalInvocationID.z);
 if(j>=n||i>=j||j<21)return;
 int x=4*(n*z+i), y=4*(n*z+j);
 vec3 delta=table[y].xyz-table[x].xyz;
 if(dot(delta,delta)>pow(table[x].w+table[y].w+.001,2.))return;
 mat3 a=mat3(table[x+1].xyz,table[x+2].xyz,table[x+3].xyz);
 mat3 b=mat3(table[y+1].xyz,table[y+2].xyz,table[y+3].xyz);
 vec3 ha=vec3(table[x+1].w,table[x+2].w,table[x+3].w);
 vec3 hb=vec3(table[y+1].w,table[y+2].w,table[y+3].w);
 float g=-1.e6;
 for(int p=0;p<3;p++){
   g=max(g,axisgap(a[p],delta,a,ha,b,hb));
   g=max(g,axisgap(b[p],delta,a,ha,b,hb));
   if(g>.0003)return;
 }
 for(int p=0;p<3;p++)for(int q=0;q<3;q++){
   g=max(g,axisgap(cross(a[p],b[q]),delta,a,ha,b,hb));
   if(g>.0003)return;
 }
 uint base=uint(z*stride);
 uint index=atomicAdd(hits[base],1u)+1u;
 if(index<uint(stride))hits[base+index]=uint(i*n+j+1)|(g<-.0005 ? 0x80000000u:0u);
}
"""


def upload(a, kind):
    return gpu.types.GPUStorageBuf(gpu.types.Buffer(kind, a.size, np.ascontiguousarray(a).ravel()))


def make_shader():
    info = gpu.types.GPUShaderCreateInfo()
    info.local_group_size(8, 8, 1)
    info.push_constant("INT", "n")
    info.push_constant("INT", "stride")
    info.compute_source(SRC)
    info.storage_buf(0, "vec4", "table[]", qualifiers={"READ"})
    info.storage_buf(1, "uint", "hits[]", qualifiers={"READ", "WRITE"})
    return gpu.shader.create_from_info(info)


def collide(shader, table):
    n = table.shape[1]
    stride = 8*n
    data = upload(table, "FLOAT")
    hits = upload(np.zeros((len(table), stride), np.uint32), "UINT")
    shader.bind()
    shader.storage_block("table", data)
    shader.storage_block("hits", hits)
    shader.uniform_int("n", n)
    shader.uniform_int("stride", stride)
    gpu.compute.dispatch(shader, (n+7)//8, (n+7)//8, len(table))
    raw = np.asarray(hits.read(), dtype=np.uint8).ravel().view(np.uint32).reshape(len(table), -1).copy()
    for row in raw:
        if row[0] >= stride:
            raise ValueError("too many contacts")
        yield row[1:1+row[0]]


def check(shader):
    # All boxes except the one at index 21 belong to the excluded assembly.
    pose = np.zeros((3, 22, 4, 4), "f")
    pose[:, :, 0, 3] = np.sqrt(3.)
    pose[:, :, 1:, :3] = np.eye(3)
    pose[:, :, 1:, 3] = 1.
    pose[:, 21, 0, 0] = [2.01, 2., 1.99]
    gap, touch, overlap = collide(shader, pose)
    if (len(gap) or len(touch) != 21 or len(overlap) != 21 or
            np.any(touch >= 0x80000000) or np.any(overlap < 0x80000000)):
        raise ValueError("failed analytic tests")


def run(shader, root, k, device):
    with np.load(root / (k+".npz")) as d:
        table, names, times = d["table"], d["names"].tolist(), d["times"]
        meta = json.loads(str(d["info"]))
    n = len(names)
    if len(table) != meta["keys"] or n != meta["interior"]:
        raise ValueError("size")
    contacts = []
    suspects = {}
    for start in range(0, len(table), 16):
        for sample, row in enumerate(collide(shader, table[start:start+16]), start):
            contacts.append(len(row))
            for x in row[row >= 0x80000000]:
                i, j = divmod((int(x) & 0x7fffffff)-1, n)
                suspects.setdefault(names[i]+" / "+names[j], []).append(sample)
            if not len(row):
                raise ValueError("missing contacts")
    if contacts[0] != contacts[-1]:
        raise ValueError("endpoint mismatch")
    meta.update(gpu=device, tolerance_mm=.0005, pairs_per_key=n*(n-1)//2 - 210,
                pairs_checked=(n*(n-1)//2 - 210)*len(times), minimum_contacts=min(contacts),
                maximum_contacts=max(contacts), overlap_pairs=len(suspects), candidates=suspects)
    print("BOX", k, meta["pairs_checked"], len(suspects), list(suspects)[:5], flush=True)
    return meta


if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--")+1])
    gpu.init()
    dev = gpu.platform.renderer_get()
    if "NVIDIA" not in dev:
        raise ValueError(dev)
    sh = make_shader()
    check(sh)
    keys = ("4030", "4052") if sys.argv[-1] == "--detail" else ("4030", "4052", "4060")
    reports = {k: run(sh, folder, k, dev) for k in keys}
    for k, result in reports.items():
        root = Path(__file__).resolve().parent.parent
        if len(keys) == 2:
            data = json.loads((root / f"72TS{k}-Detail-r07" / "checks.json").read_bytes())
            expected = data.get("readback", data)["vrm"]
        else:
            expected = json.loads((root / "72TS-NormalVRM-r06" / "readback.json").read_bytes())[k]["vrm"]
        if expected != result["vrm"]:
            raise ValueError("wrong input revision")
    (folder/"sweep.json").write_text(json.dumps(reports, indent=2)+"\n", "utf8", newline="\n")
