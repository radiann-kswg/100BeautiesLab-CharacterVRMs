"""Make the offline visual review. Never overwrite a VRM or rig."""
import csv,hashlib,json
from pathlib import Path
here=Path(__file__).resolve().parent
u=here.parents[2]
v=u.parents[1]/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica'
data=json.loads((here/'Review/review.json').read_bytes())['units']
rows=list(csv.DictReader((here/'observations.tsv').read_text(encoding='utf8').splitlines(),delimiter='\t'))
assert set(data)=={r['機番'] for r in rows} and len(rows)==27
assert sum(q['frames'] for q in data.values())==2976
peer={r['機番']:r for r in csv.DictReader((here/'reviewer.tsv').read_text(encoding='utf8').splitlines(),delimiter='\t')}
assert set(peer)==set(data)
sources={
'視界':('Caterpillar','先細りの覆いと切り欠きで、隠したくないものへの視線を通す。','https://www.cat.com/en_US/articles/for-owners/get-to-know-your-cat-dozer-safety-features.html'),
'重心':('Honda Design','前部に量感を集めて、動き出す向きを視覚的に示す。','https://global.honda/en/design/project/2026cbr400rfoure-clutch/'),
'区画':('Patria','共通の土台と役割が異なる区画の境界を見せる。','https://www.patriagroup.com/newsroom/patria-magazine/tech/patria-6x6-protecting-the-eyes-and-ears-of-the-battlefield'),
'防護':('Alpinestars','防護面を関節に沿わせて、曲げる所に溝や隙間を残す。','https://www.alpinestars.com/products/bionic-plus-knee-protectors'),
'関節':('Boston Dynamics','接触を受ける外装と関節の可動域を分ける。','https://bostondynamics.com/webinars/form-function-enterprise-humanoid-design'),
'双腕':('川崎重工 duAro','左右が同じ作業をするときに必要な空間を一組で確保する。','https://kawasakirobotics.com/jp/blog/story_8/'),
'連動':('BANDAI SPIRITS','関節の回転にほかの部材を追従させる。','https://tamashiiweb.com/topics/detail/t_item_120.html'),
'識別':('Riot Games','主役を一つに絞り、進む向きと役割が読める輪郭を守る。','https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/')}
pilots={'89':'B','189':'A','LE2':'B','LR1':'A'}
priorities={'225':'帯の出口と胴の間を空ける案を先に描く。','06':'六輪の上に段差を作る案と、20°の俯瞰を比較。','00':'前後の見分けに限って比較。四隅は維持。'}
tips={'ID1':'比較用の下図は透過を省いた表示。透明度を戻した横と斜め上を優先する。','LD1':'Swivel 353624f。下図は単体の装備反復。合体後の輪郭は合同再生の記録で見る。','LR3':'この周期の骨は静止。別制御の灯と二丁を受ける動作は下図に含まれない。'}
panels=[]
for r in rows:
    n,flat,read,raw,observed,first,link=list(r.values())
    name,reason,url=sources[link]
    q=data[n]
    tag=('7274IS' if n.isnumeric() else '755IU-')+n
    model,=((here.parents[1]/'LD1-fold/Swivel/755IU-LD1').glob('*.vrm') if n=='LD1' else v.glob('*/Armed/'+tag+'/*.vrm'))
    assert q['sha256']==hashlib.sha256(model.read_bytes()).hexdigest()
    group=('4機の新案' if n in pilots else '先に比較' if n in priorities else '合体' if n=='LD1' else raw)
    b=peer[n];a=b['単調さ'].replace('なし','ない');strength=b['武装らしさ']
    peer_text=('一致' if a==flat and read==strength else f'単調さ {a} ／ 武装らしさ {strength}')
    buttons=[]
    def button(path,label):
        assert (here/path).is_file(),path
        buttons.append(f'<a href="{path}">{label} ↗</a>')
    note=priorities.get(n,'')
    if n in pilots:
        path='Ports/' if n.isnumeric() else 'Hosts/'
        note='推奨 '+pilots[n]+'　／　Aは体躯維持、Bは体躯も変更。'
        button(path+n+('-colour.png' if n.isnumeric() else '-color.png'),'2案と現状')
        button(path+n+('-mask.png' if n.isnumeric() else '-silhouette.png'),'新案の黒塗り')
    if n in ('ID1','06','27','280','LR3'):button('angles.png','角度の比較')
    if n in ('LD1','LR3','LE2','LR1'):button('../../LD1-fold/Swivel/index.html','合同再生')
    if n in ('225','06','00','82'):button('priorities.png','前後と左右')
    image='Review/'+n+'.png'
    button(image,'原寸')
    panel=f'''<article data-group="{group}" data-unit="{n}" data-strength="{read}">
    <div class="words">
    <div class="id"><span>{group}</span> &nbsp; {tag}</div>
    <h2>{n} <small>単調さ　{flat}　 / 　武装らしさ　{read}</small></h2>
    <p>{observed}</p>
    <p class="peer">調査担当　{peer_text}　·　{b['着眼点']}</p>
    <h3>最初に見るところ</h3><p>{first}</p>
    <p class="source"><a href="{url}" target="_blank" rel="noopener">{name} ↗</a>　{reason}</p>
    <p class="tip">{note} {tips.get(n,'')}</p>
    <nav>{' '.join(buttons)}</nav>
    </div>
    <figure><a href="{image}"><img width="1108" height="1060" src="{image}" loading="lazy" alt="{tag}の正面・斜め・側面とシルエット"></a>
    <figcaption>{q['clip']}　全{q['frames']}コマ　／　正面・斜め・側面　／　黒塗りはF1</figcaption></figure></article>'''
    panels.append(({'225':0,'ID1':1,'06':2,'00':3,'89':4,'189':5,'LE2':6,'LR1':7,'LD1':8}.get(n,10),panel))
prefix="""<!DOCTYPE html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>武装姿の比較　7274・755IU</title>
<style>
*{box-sizing:border-box}body{font:16px/1.7 system-ui,"Meiryo",sans-serif;background:#edf1f2;color:#142a3b;margin:0}header{background:#122a3a;color:white}main,.inner{max-width:1190px;margin:auto;padding:22px 28px}header .inner{padding-block:34px}h1{font-size:clamp(25px,4vw,44px);line-height:1.24;margin:.35em 0}.eyebrow{letter-spacing:.15em;color:#99ded2;font-size:13px;font-weight:bold}p{margin:.4em 0 1em}header p{max-width:55em;color:#d3e1ec}nav,.bar{display:flex;flex-wrap:wrap;gap:8px}a{color:#00675c;text-underline-offset:3px}nav a,button{background:#e5f2f0;color:#15574f;padding:7px 12px;border:0;border-radius:5px;font:inherit;font-size:14px;font-weight:bold;text-decoration:none}button{cursor:pointer;background:#fff}button[aria-pressed=true],button:hover{background:#09655b;color:white}a:focus-visible,button:focus-visible{outline:3px solid #ea9337}.bar{align-items:center;margin:0 0 15px}output{margin-left:auto;font-weight:bold}.help{font-size:14px;color:#485965}article{display:grid;grid-template-columns:43% 57%;border-radius:10px;background:white;align-items:center;padding:15px;margin:16px 0;break-inside:avoid}article[hidden]{display:none}.words{padding:0 20px 0 10px}h2{display:flex;align-items:center;flex-wrap:wrap;gap:12px;font-size:38px;line-height:1.2;margin:14px 0}h2 small,.source,figcaption{font-size:14px;line-height:1.6}h3{font-size:15px;color:#00675c;margin:1.1em 0 0}.id{font-size:13px;font-weight:700;letter-spacing:.09em}.id span{color:#00675c;border-left:4px solid #15897e;padding-left:.55em}.peer{font-size:14px;color:#415d71;background:#f0f4f6;padding:6px 10px}.source{padding-top:12px;border-top:1px solid #dce4e8;color:#365064}.tip{color:#903d14;font-weight:bold;font-size:14px}figure{margin:0}img{width:100%;height:auto;display:block}figcaption{color:#475f70;margin:5px 0}summary{cursor:pointer;font-weight:bold}details{margin:12px 0}details p{max-width:65em;font-size:14px}@media(max-width:820px){article{display:block}main,.inner{padding:14px}.words{padding:5px}figure{margin-top:10px}}@media print{.bar{display:none}article[hidden]{display:grid}}
</style>
<header><div class="inner"><div class="eyebrow">UNAUTHED LOGICA　 /　 WIP 17　 /　 7274 ＋ 755IU</div><h1>武装した姿から、役割が読めるか</h1>
<p>全27機のVRMを同じ3方向から見比べた。次の検討順は225の帯の出口、06の前輪上、00の前後の見分け。ID1はまず透明度を確かめる。89・189・LE2・LR1は現状と2案を並べた。</p>
<nav><a href="priorities.png">次の3機と82 ↗</a><a href="angles.png">角度と透明度の比較 ↗</a><a href="../../LD1-fold/Swivel/index.html">合体の8場面 ↗</a></nav></div></header>
<main><div class="bar"><button aria-pressed="true">全機</button><button>先に比較</button><button>4機の新案</button><button>比較</button><button>維持</button><button>合体</button><button>薄い・少し薄い</button><output aria-live="polite">27機</output></div>
<p class="help">調査担当とは単調さ・武装らしさで各21機、両方で17機が一致。機番の横は制作側の一次評価、青灰色の欄は調査担当の評価。優先順にはClaudeの測定も加味した。</p>
<p class="help">画像の上から基準姿勢、装備動作の比較コマ、基準姿勢の黒塗り。LD1はSwivel試作、ほかは配置中の武装姿。画像を押すと拡大できる。</p>
<details><summary>判定と撮影の条件</summary><p>単調さは胴と脚に同じ箱や平行線が続くか、武装らしさは装備の向きと支えが読めるかを私が目で評価した。比較は形や画角を再検討する候補。維持は意図した共通形や機構の見え方を優先する。先行事例のリンク先からは形を考える原則だけを参照した。</p>
<p>RTX 5060 Tiで2,976コマを3方向から比較。各機内でカメラと縮尺を固定し、正面、横37°・上14°、真横を投影した。240角で基準と色の差が30/255を超える画素の割合を計算し、3方向の平均が最大のコマを元のVRMから再描画。分母は2姿勢の輪郭内の和集合。変化量はコマの選定専用。機体間の実寸比較には使えない。</p>
<p>基礎色と簡易照明を使った比較。Unityのシェーダー、灯の時間変化、物理的な重心や強度は評価外。ID1の透明材質は角度比較図で別に確認した。4機の新案は静止画の段階で、本体の差し替えはしていない。</p></details>
"""
suffix="""</main><script>
const all=[...document.querySelectorAll('article')],buttons=[...document.querySelectorAll('button')];
for(const b of buttons)b.addEventListener('click',()=>{
  const s=b.textContent;
  for(const t of buttons)t.setAttribute('aria-pressed',t===b?'true':'false');
  for(const e of all)e.hidden=!(s==='全機'||e.dataset.group===s||(s==='薄い・少し薄い'&&e.dataset.strength!=='足りる'));
  document.querySelector('output').textContent=all.filter(e=>!e.hidden).length+'機';
});
</script></html>"""
(here/'index.html').write_text(prefix+'\n'.join(p for _,p in sorted(panels,key=lambda x:x[0]))+suffix,encoding='utf8',newline='\n')
print(len(rows),'models,',sum(r['frames'] for r in data.values()),'frames')
