"""Local, offline viewer. Keep the shot IDs from the five-model Unity harness."""
from review import *
base=(ROOT.parent/'GuardDrive/index.html').read_text(encoding='utf8')
scores=summarize()
(ROOT/'summary.json').write_text(json.dumps(scores,indent=2)+'\n',encoding='utf8')
notes={
'11':'左右の蝶番腕と扉棒の先端を一つの受けで覆ったよ。閉じた姿の右下段を拡大。',
'280':'蝶番腕の下段は外面から4 mmまでを受けに変更。表示台の動きと浮上は維持したよ。',
'273':'4つの目をそのままに、上下の縁を2 mmだけ前へ。F1からF5で引き込むよ。',
'27':'前進の行き過ぎを抑えた案。手前で止まりやすく、前進の最大横ずれは23 mm増えたよ。',
'30':'扉棒の先端1.25 mmを交換用の受けに分けたよ。F001-Slideで右上段を確認できるよ。'}
base=base[:base.index('const notes=')]+'const notes='+json.dumps(notes,ensure_ascii=False)+'\n'+base[base.index('const $=id'):]
base=base.replace('試作 GuardDrive','試作 EdgeDrive').replace('接地部の収納と制動の比較','接地保護と制動の比較')
base=base.replace('<footer>', '<div id="panel"></div><footer>').replace('</style>',"""
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;background:white}
th,td{text-align:right;padding:.55em;border-bottom:1px solid #d5dfe5;white-space:nowrap}th:first-child,td:first-child{text-align:left}
#panel{overflow-x:auto;margin:24px 0 32px}thead{background:#dbe8ec}svg{background:white;display:block;margin:16px 0;width:100%;max-width:900px}
</style>""")
paths={}
with (ROOT/'Pads/curves.csv').open(encoding='utf8') as stream:
    trials=csvrows('Pads')
    for p in csv.DictReader(stream):
        t=trials[int(p['run'])]
        if '_A_' not in t['id'] or float(t['hz'])!=360:continue
        unit=t['id'].split('_')[0]
        positive=float(t['direction'])>0
        paths.setdefault(unit+('F' if positive else 'R'),[]).append([round(float(p['Xmm'])*(1 if positive else -1),1),round(float(p['Zmm']),1)])
assert len(paths)==10 and all(len(p)==193 for p in paths.values())
base=base.replace('const $=id', 'const paths='+json.dumps(paths,separators=(',',':'))+'\nconst stats='+json.dumps(scores['selected'])+'\nconst $=id')
base=base.replace(' $("note").textContent=notes[n]', ''' $("note").textContent=notes[n]
 let html='<b>代表走行の軌跡　｜　8秒間</b><p>前進は青、後退は橙。進行方向を右に揃え、上下は横ずれ。丸は終点、破線は目標 1,040 mm。形状A、摩擦0.50、360 Hzの実測だよ。</p>'
 html+='<svg viewBox="0 0 780 310" role="img" aria-label="進行距離と横ずれ"><path d="M60 155H750 M60 25V285" stroke="#afc3ca"/><path d="M580 18V285" stroke="#476673" stroke-dasharray="5 4"/><g font-size="14" fill="#34545e"><text x="14" y="59">+200</text><text x="14" y="260">−200</text><text x="57" y="301">0</text><text x="298" y="301">500</text><text x="551" y="301">1,040 mm</text></g>'
 for(let [s,color] of [["F","#006f89"],["R","#c45c13"]]){
   let points=paths[n+s].map(([x,z])=>[60+.5*x,155-.5*z])
   let end=points.at(-1)
   html+='<polyline fill="none" stroke="'+color+'" stroke-width="2.4" points="'+points.join(' ')+'"/><circle r="5" fill="'+color+'" cx="'+end[0]+'" cy="'+end[1]+'"/>'
 }
 html+='</svg>'
 if(stats[n+'F']){
   html+='<b>36条件の比較　｜　距離は mm</b><table><thead><tr><th>条件</th><th>最大横ずれ</th><th>最大行き過ぎ</th><th>平均終点誤差</th><th>最終1秒の低速</th></tr></thead><tbody>'
   for(let code of ["F","R"])for(let mode of ["old","new"]){
     let s=stats[n+code][mode]
     html+='<tr><td>'+(code=='F'?'前進':'後退')+(mode=='old'?'・基準':'・試作')+'</td><td>'+s.worst.toFixed(1)+'</td><td>'+s.over.toFixed(1)+'</td><td>'+s.error.toFixed(1)+'</td><td>'+s.quiet+'/36</td></tr>'
   }
   html+='</tbody></table><p>行き過ぎは開始5秒まで、終点は8秒時点の平面距離。低速は最後の1秒を通じて30 mm/s以下の走行数だよ。</p>'
 }
 $("panel").innerHTML=html''')
base=base.replace('<figure>', '<button hidden id="relief"></button><figure>')
base=base.replace('let n,i','let n,i,trim=true').replace('function pick(k){','''function folder(){return n=="273" && trim ? "Relief273/" : ""}
function pick(k){''').replace('dir="Models/"','dir=folder()+"Models/"').replace('path="Unity/','path=folder()+"Unity/')
base=base.replace(' $("note").textContent=notes[n]', ''' $("relief").hidden=n!="273"
 $("relief").textContent=trim?"裏面を調整する前の273を見る":"裏面を調整した273を見る"
 $("relief").onclick=()=>{const j=i;trim=!trim;pick(n);show(j)}
 $("note").textContent=notes[n]+(n=="273"?(trim?"　裏面調整後。兜との交差は検出なし。":"　調整前。兜との交差が4組あるよ。"):"")''')
assert 'id="relief"' in base and 'path=folder()' in base
base=base.replace('全108枚は','基本108枚と273の別版は')
(ROOT/'index.html').write_text(base.rstrip()+'\n',encoding='utf8')
