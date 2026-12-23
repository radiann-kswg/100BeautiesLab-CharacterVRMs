from pathlib import Path
import json,hashlib
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
rows=[]
lines=['# 7274　脚の外板6枚と支持レール','',
'通常機のうち、独立した下側外板を持つ12機が対象。181は腕と車輪の機構が異なるため除外。','',
'1〜88コマを1コマずつ検査。左が試作09、右が試作10。三角形の交差をフレームと異なるボーンの組で重複排除した延べ件数。レールを含む組はすべてレール列に計上した。','',
'|機番|脚外板どうし|脚外板と他部品（レール以外）|レール関連|',
'|---|---:|---:|---:|']
for f in sorted(Path("verified").glob("*.json"),key=lambda p:int(p.stem)):
    a=read(Path("baseline")/f.name)
    b=read(f)
    assert a["model"]==b["model"]=="7274IS"+f.stem
    assert not any(any(part.startswith(("Rguard","Calf","Fastener10","Rshoe")) for part in key.split(' / ')) for key in b["contacts"])
    def counts(r):return [r['counts'][k] for k in ("leaves","leg","rail")]
    rows.append(counts(a)+counts(b))
    lines.append('|'+f.stem+'|'+'|'.join(f'{x} → {y}' for x,y in zip(counts(a),counts(b)))+'|')
assert len(rows)==12
total=list(map(sum,zip(*rows)))
print(total)
lines+=['|合計|'+'|'.join(f'{x} → {y}' for x,y in zip(total[:3],total[3:]))+'|','',
'試作10では脚外板とレールとの組も0件。別の部位では胴内レールが外板やフレームと交差する。取付部の接触も検出されうる。脚外板が移動する間の案内具はボーンで表現しており、実体のリンクは未作成。接触ゼロを全身、連続時間、物理製造に拡張して解釈しない。','',
'判定は0.01 mm超の3軸境界箱重複とBlenderの三角形BVH。閉鎖両端の全身検査は clearance.md に別記。']
Path("guards.md").write_text("\n".join(lines)+"\n",encoding="utf8")
