"""Verify the six study inputs and make a local comparison of the GPU captures."""
import base64, hashlib, html, json, os, struct, sys
from pathlib import Path

here=Path(__file__).resolve().parent
fit=here.parent
serial=fit/"72TS-Unity-r13"/"serial"
def read(p):
    return json.loads(p.read_bytes())
def sha(b):
    return hashlib.sha256(b).hexdigest()
inputs=read(serial/"inputs.json")["items"]+read(here/"join"/"inputs.json")["items"]
assert len(inputs)==6
units={k["id"]:k for k in inputs}
assert set(units)=={"4030","4052","4060","4030N","4052N","4060N"}
for k in inputs:
    f=fit/k["file"]
    if k["id"]=="4060N" and (not f.exists() or sha(f.read_bytes())!=k["sha"]):
        f=Path(os.environ["TS4060_FIT"])/k["file"]
    b=f.read_bytes()
    assert sha(b)==k["sha"]
    g=json.loads(b[20:20+struct.unpack_from("<I",b,12)[0]])
    assert k["tri"]==sum(g["accessors"][p["indices"]]["count"]//3 for m in g["meshes"] for p in m["primitives"])
    assert k["tri"]<= (300000 if k["id"].endswith("N") else 250000)

portable=len(sys.argv)>1
pictures={}
def picture(unit,link,label):
    file=(here/link).resolve()
    raw=file.read_bytes()
    assert sha(raw)==read(file.parent/"delivery.json")["files"][file.name]
    assert raw[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",raw[16:24])==(1680,1260)
    pictures[link]=sha(raw)
    src="data:image/png;base64,"+base64.b64encode(raw).decode() if portable else link
    return f'<figure><button type="button" aria-label="{unit} {label}を拡大"><img src="{src}" width="1680" height="1260" alt="{unit} {label}"></button><figcaption><b>{unit}</b> {label}</figcaption></figure>'
parts=["""<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>72TS ｜ 武装姿とドック</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1560px;background:#111922;color:#e9f1f6;font:16px/1.7 system-ui,sans-serif;padding:clamp(12px,3vw,48px)}header,section{margin-bottom:2.5rem}
header{border-bottom:1px solid #42616c;padding-bottom:1.5rem}h1,h2,p{margin:0 0 .6rem}h1{font-size:clamp(1.9rem,4vw,3.6rem);line-height:1.25}h2{font-size:1.32rem}p,figcaption{color:#ccdae3}p{max-width:72ch}small,.tag,b{font-family:ui-monospace,monospace;color:#7ae3dc}small,.tag{letter-spacing:.1em}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
figure{margin:0}button{cursor:zoom-in;border:0;padding:0;display:block;width:100%;background:none}button:focus-visible,a:focus-visible{outline:3px solid #fcbd5b;outline-offset:3px}button:hover img{outline:2px solid #79dacc}img{display:block;width:100%;height:auto;border-radius:6px}figcaption{padding:.45rem 0;font-size:.93rem}b{margin-right:.5em}a{color:#80e1da;text-underline-offset:.22em}
nav{display:flex;gap:.8rem 1.6rem;flex-wrap:wrap}dialog{border:0;border-radius:8px;padding:.7rem;max-width:97vw;max-height:98dvh;background:#16212e;color:white}dialog::backdrop{background:#060b10ec}dialog button{cursor:zoom-out}dialog img{max-height:87dvh;width:auto;max-width:93vw;margin:auto}dialog p{margin:0 auto;text-align:center}.row{display:flex;flex-wrap:wrap;gap:.3rem 1.4rem;align-items:baseline;padding:.4rem 0;border-bottom:1px solid #42616c}code{color:#d7e1e5;overflow-wrap:anywhere;font-size:.85rem}.note{border-left:3px solid #fcbd5b;padding-left:1rem}summary{cursor:pointer}label{display:inline-flex;align-items:center;gap:8px;cursor:pointer;padding:.45em .7em;border:1px solid #42616c;margin:.1rem 0 .9rem;border-radius:5px}input{accent-color:#7ae3dc;width:1.15rem;height:1.15rem}#mark:has(input:checked) figure:last-child img,dialog .aligned{transform:rotate(180deg)}summary:focus-visible{outline:2px solid #fcbd5b}@media(max-width:760px){.grid{grid-template-columns:1fr;gap:.8rem}body{font-size:15px}dialog img{max-width:87vw}}
</style>
<header><span class="tag">72TS　 /　 UNITY PLAY MODE　 /　 2026.12.31</span>
<h1>武装姿とドック</h1><p>4030・4052・4060の制作版を、格納、送り出し、展開の順に比較できます。画像を選ぶと拡大します。撮影角度と表示倍率は機体によって異なります。</p>
<nav><a href="#armed">武装姿</a><a href="#dock">ドック</a><a href="#out">取り出し</a><a href="#body">通常姿</a><a href="#test">4060の退避試験</a><a href="#source">使用したVRM</a></nav></header>"""]
def section(anchor,title,caption,group):
    tool='<label><input type="checkbox" checked>各機の正面を手前にそろえる</label>' if anchor=="mark" else ""
    parts.append(f'<section id="{anchor}"><h2>{title}</h2><p>{caption}</p>{tool}<div class="grid">')
    for u,f,label in group:
        parts.append(picture(u,f,label))
    parts.append("</div></section>")
def trio(frame,label,new,desc):
    return [(u,"../72TS-Unity-r13/serial/"+u+"-"+frame+".png",label) for u in ("4030","4052")]+[("4060",new+".png",desc)]
section("armed","01　格納時の武装姿","各機とも移送用の軽量球を含めて249,500三角形。",trio("000","武装姿　F0","join/4060-000-armed","武装姿　F0"))
section("dock","02　ドックの支持部","4060の断面表示では、機体の外装を一時的に隠しています。",trio("155-dock","球と支持部　F155","view/4060-151-section","送りと桟の受け渡し　F151"))
section("out","03　取り出し","閉球のままドックを離れ、通常姿に切り替わる手前までを示します。",trio("266-dock","ドック出口　F266","feed/4060-265-feed","接地側の桟　F265"))
section("mark","04　展開直前の機番","4060はドックを背にして反対向きに展開します。下の切り替えで4060の上面写真だけを画面上で半回転できます。元のPNGと機番の面はそのままです。",trio("300-number","通常姿へ切り替え　F300","join/4060-300-number","通常姿へ切り替え　F300"))
section("body","05　通常姿","支持腕を展開しきった通常姿のF102です。4030・4052の通し再生ではF402、4060ではF450にあたります。",trio("402-supported","展開完了　F402","support/4060N-102-body","展開完了　通常F102"))
def seq(rows):
    return [("4060",f"join/4060-{f:03}-{suffix}.png",title+f"　F{f}") for f,suffix,title in rows]
section("test","06　4060の退避試験","着地点で直ちに開くと、通常F34で装甲とドックの扉が交差します。閉球をその場に残し、武装本体とドックだけを300 mm退避させてから開きます。",seq([(300,"ramp","退避前"),(348,"ramp","退避後"),(382,"ramp","通常F34の位置")]))
section("return","07　4060の復帰","再び球が閉じたところで武装本体が元の位置に戻り、再格納します。",seq([(450,"route","展開"),(552,"route","再閉球"),(900,"route","再格納")]))
section("inspect","08　4060のドック内部","確認用に外装を隠した画像です。最後の画像では球も隠し、ローラーを示しています。",[("4060","view/4060-120-section.png","送り出し　F120"),("4060","view/4060-202-section.png","桟の上　F202"),("4060","view/4060-151-roller.png","ローラー　F151")])
section("elbow","09　4060の甲板3付近","肘の移動量が最も大きい通常F10からF11と、その直後です。支点の変更で、1コマの最大移動量が64.20 mmから44.27 mmになりました。",[("4060",f"support/4060N-{f:03}-deck3.png",f"甲板3付近　通常F{f}") for f in (10,11,12)])
parts.append("""<p class="note">退避はUnityの検査用制御で行いました。武装VRM単独では退避しません。移動の駆動方法と実機荷重は未確認です。4060の床とのずれは保存キー間で最大約0.043 mmです。</p>
<section id="source"><h2>使用したVRM</h2><p>制作版6本と照合した1680 × 1260 pxの画像です。番号を開くと原本のパスとSHA-256を確認できます。</p>""")
for u in ("4030","4052","4060"):
    for k,label in ((u,"武装"),(u+"N","通常")):
        m=units[k]
        parts.append(f'<details class="row"><summary><b>{u} {label}</b> {m["tri"]:,} 三角形　<code>{m["sha"][:12]}</code></summary><code>{html.escape(m["file"])}<br>{m["sha"]}</code></details>')
parts.append("""</section><dialog><button type="button" aria-label="拡大を閉じる"><img alt=""></button><p></p></dialog>
<script>
const panel=document.querySelector("dialog"), image=panel.querySelector("img");
document.querySelectorAll("figure button").forEach(button=>button.onclick=()=>{
 const source=button.querySelector("img");
 image.classList.toggle("aligned",!!button.closest("#mark figure:last-child") && document.querySelector("#mark input").checked);
 image.src=source.src; image.alt=source.alt;
 panel.querySelector("p").textContent=source.alt+"　｜　クリックまたは Esc で閉じる";
 panel.showModal()
});
panel.onclick=()=>panel.close()
</script></html>""")
assert len(pictures)==27
target=Path(sys.argv[1]) if portable else here/"index.html"
target.write_text("\n".join(parts)+"\n",encoding="utf8",newline="\n")
if not portable:
    (here/"fleet.json").write_text(json.dumps(dict(inputs=inputs,captures=pictures),indent=2)+"\n",encoding="utf8",newline="\n")
print(target.name,len(inputs),len(pictures),sha(target.read_bytes())[:12])
