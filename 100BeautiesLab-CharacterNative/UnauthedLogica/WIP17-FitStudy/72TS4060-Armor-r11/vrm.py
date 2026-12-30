"""GLB → VRM 1.0（r06 の書き出しと検査を使う）"""
from rig import *
import json
from retime import pack,digest,unpack
O=Path(__file__).resolve().parent; blob=(O/"72TS4060-Armor-r11.glb").read_bytes(); d,b=unpack(blob); a="72TS4060-Normal-A"
t=(F/"72TS-Unity-r01"/"Models"/a/(a+"-WIP.vrm")).read_bytes(); assert digest(t)==build.TEMPLATES["4060"]
w,bind=build.skeleton(unpack(t)[0],d,b); n=build.skinned(w,d,b,bind); w.g["extensions"]["VRMC_vrm"]["meta"]["version"]="WIP-TS350-r11"; w.g["asset"]["generator"]="72TS4060 r11 / CoreDeploy205"; w.g["buffers"]=[dict(byteLength=len(w.buf))]
raw=pack(w.g,w.buf); p=O/"72TS4060-Normal-r11-WIP.vrm"; p.write_bytes(raw)
r=verify.inspect(p,"4060",source=O/"72TS4060-Armor-r11.glb",serial_nodes=("Armor__Coil07",)); r["glb"]=digest(blob); r["vrm"]=digest(raw); (O/"readback.json").write_text(json.dumps(r,indent=2,default=str)); print(json.dumps(r,default=str)[:900],len(raw)//1024,"KB")
