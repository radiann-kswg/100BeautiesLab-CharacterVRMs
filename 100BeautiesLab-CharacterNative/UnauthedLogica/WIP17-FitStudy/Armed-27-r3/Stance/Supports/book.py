"""Write the local, script-free comparison book. Verify motion reports before building."""
from pathlib import Path
import json,hashlib
from html.parser import HTMLParser
from PIL import Image
root=Path(__file__).resolve().parent
repo=root.parents[5]
selected=root.parent/'Selected/7274IS00'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(n):
    folder=root/n
    if n=='00':
        model=sha(next(selected.glob('*.vrm')))
        rec=read(selected/'candidate.json')
        proof=read(selected/'blend-proof.json')
        pairs=read(selected/'pairs.json')
        report=read(folder/'comparison.json')
        assert model==rec['output']==pairs['sha256']==proof['vrm']==report['C']
        assert sha(next(selected.glob('*.blend')))==proof['blend']
        assert all(sha(next(selected.glob('*-'+k+'.json')))==v for k,v in rec['motion'].items())
        assert proof['contact']['joined']==6 and proof['maxVertexMm']<.001
        assert [pairs['clips'][k]['frames'] for k in ('CoreTray','ArmsCycle')]==[205,96]
        assert all(not a['hit_pairs'] for a in pairs['clips'].values())
        assert rec['addedTriangles']==344 and rec['triangles']==245370
        unity=read(selected/'Unity/play.json')
        assert unity['ok'] and unity['play'] and unity['lipMovementMm']==0
        assert (unity['trayFrames'],unity['armsFrames'])==(205,96)
        sources=read(selected/'Unity/sources.json')
        for name,expected in sources['sha256'].items():
            source,=[p/name for p in [selected,selected.parent,selected/'Unity'] if (p/name).is_file()]
            if source.suffix=='.cs':
                # Preserve the original capture hash and check C# after Git's EOL conversion.
                normalized=source.read_bytes().replace(b'\r\n',b'\n')
                assert hashlib.sha256(normalized).hexdigest()==sources['csLfSha256'][name]
            else:
                assert sha(source)==expected
        return
    views=read(folder/'views.json')
    art=read(folder/'detail.json')
    report=read(folder/'motion.json')
    assert sha(folder/'design.py')==report['design']
    model=repo/views['source']
    assert sha(model)==art['source']==report['source']
    assert report['animations']==[['CoreTray',205],['ArmsCycle',96]]
    assert set(report['variants'])==({'A','B','mix'} if n=='82' else {'A','B'})
    for k,o in views['variants'].items():
        assert o['sha256']==report['source'] and not o['removed']
        assert o['lightsSHA256']==sha(next(model.parent.glob('*-lights.json')))
        assert o['triangles']<=250000 and min(o['pixels'])>0
        if k!='base':assert report['variants'][k]['added']==o['additions']
    if n=='82':
        arms=read(folder/'arms.json')
        assert arms['source']==report['source']
        assert arms['rows'][-1]['added']==report['variants']['mix']['added']
        assert arms['rows'][-1]['triangles']<=250000
    for v in report['variants'].values():
        assert not v['movingSurfaceHits'] and not v['noStaticSurfacePath']
units={
'00':('胸の前縁と四脚','中間案 C を採用　／　2026年12月26日 17:16 JST','取付面から 346 mm、最低点 583.5 mm。前縁は胸に固定し、四隅の環と四脚を元の位置に保った。','水平45°で前縁が脚を覆う面積は A が2,182、C が3,484、B が5,769画素。上から見ると重なるため、水平15°と45°を並べた。','側面の反転一致率　A 95.1%　／　C 93.5%　／　B 91.8%'),
'07':('横一列の六つの受け','案 2 を推奨','中央は細い梁にまとめ、両端から脚の外まで支えを下ろした。六つの口と脚の間に三角の隙間が残る。','F6とF22で隣り合う筒が順番に56 mm戻る。案2は横30°・上15°で銘板が隠れるので、確認には真横か横68°・上7°を使う。','全幅　基準 1,606　／　案1 1,606　／　案2 1,918 mm'),
'124':('小さな振れを見せる肩','修正した案 2 を推奨','肩を後ろへ引いて、振れる刃のすぐ外に固定された受けを残した。刃先までの黄線が一本に見える厚みに抑えた。','左右が逆に振れるF20と同方向に振れるF44を比較。動く角度はそのまま。長さの差で案2の先端はF20に約36 mm上下する。','全幅　基準 1,373.8　／　案1 1,460　／　案2 1,694 mm'),
'14':('支点と折り畳む刃','支点なら案 1、正面の構えなら案 2','制作側は横から軸と踵輪が読める案1を推す。調査担当は肩を低くした案2を推す。案2でも正面の紫は残るが、前から見える黄線は短くなる。','後ろ斜めからF16・48・80で三対の先端を追う。両案とも249,998三角形。上限まで残り2三角形なので、新しい部品の追加には面数の調整が必要。','全幅　基準 1,344　／　案1 1,344　／　案2 1,916 mm'),
'82':('右の継手と左の一体刃','折衷案を推奨','採用済みのAを基準に、案1の前の受けと短い鍔を残して、右の後方にだけ案2の二股を足した。830 mmの刃と胸の段差は共通。','右はF7で下段が戻り、F33で継手が81 mm上がり、F40で上段が戻る。F69は左刃の動き。上下の筒との隙間の推定下限は案2が約0.73 mm、折衷は約21.84 mm。','全幅　基準 1,506.7　／　案1 1,508.7　／　案2 1,584　／　折衷 1,519.7 mm')}
def views(n):
    if n=='00':return [('C','水平からの比較'),('ArmsCycle-F001','Unity 正面'),('ArmsCycle-F006','装備 F6'),('CoreTray-F088','コア F88')]
    base=[('color','全身'),('mask','輪郭'),('motion','動作の拡大')]
    if n=='82':return [('arms','両腕と折衷'),('arms-mask','折衷の輪郭')]+base
    if n=='124':base.append(('tips','先端の変位'))
    return base
style="""*{box-sizing:border-box}body{margin:0;background:#edf2f5;color:#16364a;font-family:Meiryo,sans-serif;line-height:1.7}
main{max-width:1530px;margin:auto;padding:0 3vw}header,footer{background:#102c40;color:#f1f7fc;padding:28px 4vw}
h1,h2,p,figure{margin:0}h1{font-size:clamp(22px,3vw,38px)}h2{font-size:clamp(20px,2.4vw,30px)}strong{color:#036361}
small{font-weight:bold;color:#aee4df;letter-spacing:.11em}nav{background:#edf2f5;position:sticky;top:0;z-index:1;display:flex;gap:6px;padding:10px 0;overflow:auto}
nav a,label{padding:6px 15px;border:1px solid #aac3cd;border-radius:5px;display:inline-block;background:#fff;text-decoration:none;cursor:pointer;white-space:nowrap;font-weight:bold}
a{color:#075978;text-underline-offset:4px}footer a{color:#b9e7fa}section{scroll-margin-top:70px;background:#fff;border:1px solid #cee0e7;margin-bottom:22px;border-radius:8px;padding:clamp(12px,2.4vw,34px)}
section:target{border-color:#118586}article{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin:12px 0}p{font-size:15px}
.meta{font-size:14px;margin:12px 0;color:#39596e}figure{display:none;padding-top:12px}img{width:100%;display:block}
input{opacity:0;position:absolute}label{margin:3px 4px 3px 0;font-size:14px}input:checked+label,nav a:hover{background:#155b60;color:white;border-color:#155b60}input:focus-visible+label{outline:3px solid #cb8023}
footer p{max-width:1080px;margin:10px auto}section>p:last-child{margin-top:12px} @media(max-width:720px){article{display:block}article p+p{margin-top:10px}nav a{padding:5px 10px}}
@media print{nav,label,input{display:none}section{break-before:page}figure{display:block;break-inside:avoid}}"""
book=[]
for n,(title,vote,desc,point,width) in units.items():
    audit(n)
    buttons=[];figs=[]
    for i,(stem,caption) in enumerate(views(n)):
        key='u'+n+stem
        style+=f'#{key}:checked~.{key}{{display:block}}'
        checked=' checked' if i==0 else ''
        buttons.append(f'<input type="radio" name="v{n}" id="{key}"{checked}><label for="{key}">{caption}</label>')
        path=f'{n}/{n}-{stem}.png'
        if n=='00' and i:path='../Selected/7274IS00/Unity/00-'+stem+'.png'
        figs.append(f'<figure class="{key}"><a href="{path}"><img loading="lazy" src="{path}" alt="7274IS{n}　{title}　{caption}"></a></figure>')
    if n=='00':
        folder='../Selected/7274IS00/'
        links=[(folder+'7274IS00-Armored-WIP.vrm','試作VRM'),(folder+'7274IS00-Armored-jointed.blend','Blender原本'),(folder+'README.md','動作JSONと検査記録'),('00/comparison.json','見え方の測定')]
        links.append((folder+'Unity/README.md','Unity 301コマの検査'))
    else:links=[(n+'/motion.json','接続と交差'),(n+'/views.json','寸法と面数'),(n+'/design.py','試作の形状')]
    foot='　／　'.join(f'<a href="{path}">{label}</a>' for path,label in links)
    book.append(f'<section id="is{n}"><h2>{n}　{title}</h2><strong>{vote}</strong><article><p>{desc}</p><p>{point}</p></article><p class="meta">{width}</p>{"".join(buttons)}{"".join(figs)}<p>{foot}</p></section>')
nav=''.join(f'<a href="#is{n}">{n}</a>' for n in units)
page=f"""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>7274　武装姿の比較｜00・07・124・14・82</title><style>{style}</style>
<header><small>UNAUTHED LOGICA　 /　 7274</small><h1>武装姿の支えと構え</h1>
<p>00の中間案と、4機の追加案を比較。画像を開くと原寸で確認できるよ。</p></header>
<main><nav aria-label="機番">{nav}</nav>{''.join(book)}</main>
<footer><p>00は前縁Cの試作VRM。07・124・14・82の追加9案は、基準VRMに追加部品を仮置きし、実際の骨と動作から撮影した比較図。07・124・14は案2、82は折衷を選定し、<a href="../PairReview/index.html">新版VRMを撮影した比較帳</a>に収録。各機の図内は同じ縮尺で、拡大図の倍率は別。124の先端図ではAが案1、Bが案2。</p>
<p>全9案で格納205コマと武装96コマを調べ、追加部品と相対運動する部品の表面交差は0組。完全な内包、同一平面での接触、コマ間の連続検査、強度は対象外。<a href="README.md">検査範囲と資料</a></p></footer></html>"""
class Check(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for attr,path in attrs:
            if attr not in ('href','src') or path.startswith('#'):continue
            file=root/path
            assert file.is_file(),path
            if attr=='src':
                with Image.open(file) as img:img.verify()
Check().feed(page)
(root/'index.html').write_text(page,encoding='utf8')
print('00 C + 9 studies verified. All local links and PNGs OK.')
