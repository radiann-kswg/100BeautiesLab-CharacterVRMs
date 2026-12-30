import json,re,datetime
from units import U
from motion import M
from status import S
rd=lambda p:open(p,encoding='utf8').read()
def w(p,s):
    open('project/'+p,'w',encoding='utf8',newline='\n').write(s.strip()+'\n')
# --- 計測値
bud={};
for l in rd('../units10/budget.txt').splitlines():
    m=re.match(r'(\S+) \((\d+), (\d+).*?\)\|\((\d+), (\d+)',l)
    if m: bud[m[1].replace('7274IS','').replace('755IU-','')]=tuple(map(int,m.groups()[1:]))
hid={r['file'].split('-Armored')[0].replace('7274IS','').replace('755IU-',''):r['hidden_over_4mm2'] for r in json.load(open('../units10/hidden27.json',encoding='utf8'))}
assert len(bud)==27
# --- tokens
C=[('shell','#EBE8DF','#343B4B','外装の主。7274 は生成りの白、755IU は無彩色に寄せた藍のメタル。面積をいちばん広く取る。'),
('shell-2','#CDD4D4','#C9DFEA','外装の副。7274 は内側の板と肩の下地、755IU は氷の白銀で、殻の厚い縁・手・鋲・文字。'),
('recess','#313E4F','#0D121B','くぼみ・継ぎ目・可動部の逃げ。働く所を暗く落として見せる。'),
('rubber','#181F29','{recess}','タイヤ・履板・靴底。床に触れる所だけ。'),
('bare-metal','#90A6B3','{shell-2}','軸・油圧の筒・刃の地金。755IU は氷の白銀を兼用する。'),
('signal-in','#EDAF49','#FF7A1F','入力の線と真鍮の部品。7274 は真鍮、755IU はニキシー管の橙。'),
('heat','#F78624','{signal-in}','発熱線が光っている時の色。消えている時は signal-in の地の色。刃と放熱板だけに通す。'),
('logic','#995AD4','#B31F2A','論理が1つにまとまる所。反転環、合流点、共通の門。1機に1種類の場所だけ。'),
('signal-out','#22D1DD','#FF3F0A','目と出力の灯。7274 は水色、755IU は橙から赤。'),
('stamp','#2E3238','{shell-2}','番号・型番・ロゴの彫り込み。7274 は shell の上、755IU は shell の上で読む。'),
('stamp-edge','#9D968D','{shell-2}','7274 の彫り込みの斜面。文字の縁に細く出る削り跡。'),
('core-shell','#E9E4D6','{shell}','通常姿とコアモードの外板。'),
('core-dark','#3B4049','{recess}','通常姿の首回り・腰・足首。'),
('core-black','#16161C','{recess}','通常姿の胸の窓と顔の帯の奥。'),
('core-joint','#5C626C','{shell-2}','通常姿の関節。'),
('core-steel','#8F98A3','{shell-2}','通常姿の軸と金具。'),
('core-brass','#B98A3D','{signal-in}','通常姿の入力線と縦の管。'),
('core-amber','#FF9A3D','{signal-in}','通常姿の入力の灯。'),
('core-cyan','#35D3E6','{signal-out}','通常姿の目と出力の灯。'),
('core-petrol','#2E707C','','7274 の 14 と 124 だけ。つなぎ目の差し色で、ほかの機体へ広げない。'),
('core-navy','#38425C','','7274 の 181 と 381 だけ。胴の地。ほかの機体へ広げない。'),
('page-ground','#EEF1F3','#E3E9ED','この資料の地。モデルには使わない。'),
('page-ink','#1B222C','#1B222C','この資料の文字。page-ground の上。モデルには使わない。'),
('page-muted','#4A5563','#4A5563','この資料の補足の文字。page-ground の上。モデルには使わない。'),
('page-line','#A9B4BF','#A9B4BF','この資料の罫線。モデルには使わない。')]
fam=lambda L:{'tokens':[dict(name=a,value=b,usage=c) for a,b,c in L]}
T={'name':'7274・755IU オートマトン','version':1,
'color':{'themes':[{'id':'us7274','name':'7274（米国風）'},{'id':'iu755','name':'755IU（北方風）'}],'tokens':[dict(name=n,value={'us7274':a,**({'iu755':b} if b else {})},usage=u) for n,a,b,u in C]},
'type':{'fonts':[{'family':'Penchant Manufacture','file':'fonts/PenchantManufacture-zero-numeral.otf','weight':'400'}],
 'families':{'stamp':'"Penchant Manufacture", monospace','text':'"Hiragino Sans", "Yu Gothic UI", "Noto Sans JP", system-ui, sans-serif'},
 'groups':[{'name':'刻印','family':'stamp','styles':[
  {'name':'stamp-number','fontSize':'72px','lineHeight':1,'fontWeight':400,'sample':'181','usage':'頭頂・肩・胸の番号。0 は numeral-zero の字形。'},
  {'name':'stamp-series','fontSize':'36px','lineHeight':.95,'fontWeight':400,'sample':'72 74','usage':'番号の左に、72 を上、74 を下に組む。'},
  {'name':'stamp-model','fontSize':'24px','lineHeight':1.2,'fontWeight':400,'sample':'АМ-ЛГ 7274ИС181','usage':'武装姿の型番。機番だけを差し替える。'}]},
 {'name':'資料','family':'text','styles':[
  {'name':'doc-title','fontSize':'20px','lineHeight':1.4,'fontWeight':700,'sample':'主役は1機に1つ','usage':'この資料の見出し。'},
  {'name':'doc-body','fontSize':'14px','lineHeight':1.7,'fontWeight':400,'sample':'広い無地の面を残す。','usage':'この資料の本文。'}]}]},
'spacing':fam([('gap-1','4px','資料の図の最小のすき間。'),('gap-2','8px','図と文字の間。'),('gap-4','16px','行と行の間。'),('gap-6','24px','図のまとまりの間。')]),
'radius':fam([('radius-us','10px','資料の図で 7274 の丸めた角を表す。実寸は edge-us。'),('radius-iu','2px','資料の図で 755IU の落とした角を表す。実寸は edge-iu。')]),
'size':{'note':'モデルの実寸。作者が決めた値は「決定」、それ以外は案。',**fam([
 ('core-max','350mm','決定。コアの直径の上限。'),
 ('core-clear','181mm','コアの中心から、まわりの固定部品までの最小の距離。'),
 ('edge-us','2mm-5mm','7274 の面取り。ラフ2版で使った範囲。'),
 ('edge-iu','6mm-10mm','案。755IU の殻の縁の厚み。氷の白銀で見せる。'),
 ('bolt-us','8mm-14mm','7274 のねじの頭。面と同じ高さに沈める。ラフ2版で使った範囲。'),
 ('bolt-iu','12mm-18mm','案。755IU のボルトとリベットの頭。面から出す。'),
 ('groove','2mm-3mm','板の分割線の幅。両シリーズ共通。ラフ2版で使った範囲。'),
 ('move-clear','2mm','動く部品のまわりのすき間の目標。'),
 ('small-gap','40mm','案。小さい部品のまとまりと、次のまとまりの間に残す無地の幅。')])},
'budget':{'note':'1体あたりの上限。',**fam([('triangles-max','250000','1体の三角形の上限。'),('materials-max','40','1体の材質の上限。'),('fps','24','動きのコマ数。'),('tray-frames','205','コアの出し入れの長さ。')])}}
w('tokens.json',json.dumps(T,ensure_ascii=False,indent=1))
LOGO=re.search(r'<svg[\s\S]*</svg>',rd('LogicheskiyRomantica_Industry.svg'))[0]
paths=''.join('<path d="%s"/>'%d for d in re.findall(r'\sd="([^"]+)"',LOGO)); assert len(re.findall('<path',LOGO))==paths.count('<path')
logo=lambda s:'<svg viewBox="20 47 478 395" width="%d" aria-label="ロジケスキーロマンティカ産業のロゴ" role="img" fill="currentColor" fill-rule="evenodd">%s</svg>'%(s,paths)
CSS='''<style>*{box-sizing:border-box}body{margin:0;padding:16px;background:var(--page-ground);color:var(--page-ink);font:14px/1.7 var(--font-text)}h3{margin:0 0 8px;font-size:15px}p{margin:0}.m{color:var(--page-muted);font-size:13px}svg{display:block;max-width:100%%}.s{fill:var(--shell)}.p{fill:var(--shell-2)}.r{fill:var(--recess)}.b{fill:var(--bare-metal)}.i{fill:var(--signal-in)}.l{fill:var(--logic)}.o{fill:var(--signal-out)}.u{fill:var(--rubber)}.e{fill:none;stroke:var(--shell-2);stroke-width:7}.k{stroke:var(--page-line);stroke-width:1.5}.g{stroke:var(--recess);stroke-width:2.5;fill:none}%s</style>'''
def card(n,group,h,sub,css,body): w('components/%s/preview.html'%n,'<!-- @dsCard group="%s" height=%d subtitle="%s" -->\n<!doctype html><html lang="ja"><meta charset="utf-8">'%(group,h,sub)+CSS%css+body+'</html>')
# --- 作風の対比
hexa=lambda x,y,r:'<polygon points="%s"/>'%' '.join('%.1f,%.1f'%(x+a*r,y+b*r) for a,b in((1,0),(.5,.87),(-.5,.87),(-1,0),(-.5,-.87),(.5,-.87)))
A=[ # 外板
'<rect class="s k" x="20" y="22" width="180" height="96" rx="14"/><path class="g" d="M20 84H200M128 84V118"/>'+''.join('<circle class="r" cx="%d" cy="%d" r="3.5"/>'%c for c in((36,38),(184,38),(36,102),(184,102))),
'<circle class="r" cx="70" cy="70" r="34"/><circle class="b" cx="70" cy="70" r="24"/><circle class="i" cx="70" cy="70" r="9"/><rect class="b" x="112" y="38" width="16" height="64"/><rect class="s k" x="104" y="26" width="32" height="34" rx="5"/><rect class="r" x="108" y="100" width="24" height="12" rx="3"/>',
'<path class="s k" d="M34 34h150q12 0 12 12v52q0 12-12 12H34q-12 0-12-12V46q0-12 12-12z"/><rect class="r" x="42" y="56" width="134" height="22" rx="4"/><circle class="o" cx="109" cy="67" r="9"/><path class="g" d="M186 50v14M192 50v14"/>',
'<path class="s k" d="M50 26h74v50h58q14 0 14 14v14H50z"/><rect class="u" x="46" y="104" width="154" height="12" rx="3"/><path class="g" d="M124 90h72"/>']
B=[
'<path class="s" d="M34 22H176L200 46V94L176 118H34L20 104V36z"/><path class="e" d="M34 26H174L196 48V92L174 114H36L24 102V38z"/><path class="e" d="M24 74H196" style="stroke-width:5"/><g class="p">'+hexa(46,50,7)+hexa(110,50,7)+hexa(172,50,7)+hexa(46,95,7)+hexa(172,95,7)+'</g>',
'<g class="r">'+''.join('<rect x="%d" y="%d" width="%d" height="9" rx="4.5"/>'%(38 if k%2 else 32,26+k*12,64 if k%2 else 76) for k in range(7))+'</g><rect class="p" x="132" y="30" width="56" height="80"/><path class="s" d="M138 36h44v68h-44z"/><rect class="p" x="124" y="40" width="16" height="60" rx="8"/><circle class="l" cx="132" cy="70" r="6"/>',
'<path class="s" d="M38 92Q34 28 110 24Q186 28 182 92z"/><path class="p" d="M24 90H196L188 108H32z"/><rect class="r" x="50" y="60" width="120" height="24"/><circle class="o" cx="110" cy="72" r="9"/><path class="s" d="M30 104h22v14H34zM168 104h22l-4 14h-18z"/>',
'<path class="s" d="M66 24h60l14 40 26 40H34l24-40z"/><path class="e" d="M70 28h52l13 38 22 34H43l22-34z" style="stroke-width:5"/><path class="p" d="M34 104h26l-13 16zM84 104h30l-15 16zM140 104h26l-13 16z"/>']
L=['外板','関節','頭','足元']
TA=['角を丸めた厚い平板。ねじは面に沈める','軸と油圧の筒を見せる','一段くぼんだ横長の帯と一つ目','平らな靴、または車輪']
TB=['角を落とした殻を、白銀の厚い縁で重ねる。ボルトは面から出す','蛇腹で包み、大きな蝶番で吊る','縁の張り出した兜形。目は橙から赤','花びら形の脚と、床をつかむ短い爪']
def row(th,name,S,X): return '<section data-theme="%s"><h3>%s</h3><div class="row">%s</div></section>'%(th,name,''.join('<figure><svg viewBox="0 0 220 140" role="img" aria-label="%s">%s</svg><figcaption><b>%s</b><br>%s</figcaption></figure>'%(L[k],S[k],L[k],X[k]) for k in range(4)))
card('SeriesContrast','方向性',560,'同じ部品を、2つのシリーズでどう作り分けるか','section+section{margin-top:24px}.row{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}figure{margin:0}figcaption{margin-top:8px;font-size:13px;line-height:1.55}',
 row('us7274','7274　厚い平板の箱',A,TA)+row('iu755','755IU　縁で重ねた殻',B,TB))
w('components/SeriesContrast/README.md','''2つのシリーズを、色を抜いても見分けられるように作り分ける。

- 7274 は「箱」。大きな平板を組み、角を丸め、ねじを沈める。武装姿も本体は米国風のまま。
- 755IU は「殻」。角を落とした板や曲面を重ね、重なりの端を `shell-2` の厚い縁で見せる。ボルトは面から出す。
- 混ぜない。7274 に蛇腹や張り出したリベットを足さない。755IU に面一のねじや油圧の筒の露出を足さない。
- 図は考え方を示す略図で、部品の設計図ではない。形の割り当ては Claude の案。シリーズの「米国風」「北方風」は作者の決定。''')
# --- 3つの濃さ
panel='<rect class="s k" x="10" y="10" width="280" height="200" rx="14"/>'
bolts=lambda P:''.join('<circle class="r" cx="%d" cy="%d" r="3.5"/>'%p for p in P)
import random; random.seed(4)
bad=panel+bolts([(random.randint(24,276),random.randint(24,196)) for _ in range(46)])+''.join('<path class="g" d="M%d %dh%d"/>'%(random.randint(24,200),random.randint(26,194),random.randint(24,74)) for _ in range(16))
good=panel+'<path class="g" d="M10 150H290"/><rect class="r" x="186" y="34" width="84" height="92" rx="8"/><rect class="b" x="198" y="48" width="60" height="14"/><rect class="b" x="198" y="72" width="60" height="14"/><rect class="b" x="198" y="96" width="60" height="14"/>'+bolts([(178,30),(278,30),(178,130),(278,130)])+'<circle class="r" cx="54" cy="180" r="19"/><circle class="b" cx="54" cy="180" r="12"/><circle class="o" cx="228" cy="180" r="9"/>'
card('DetailZones','方向性',330,'全面に散らさず、働く所へ集める','.row{display:grid;grid-template-columns:repeat(2,300px) 1fr;gap:24px}table{border-collapse:collapse;width:100%}td,th{border-top:1px solid var(--page-line);padding:8px 8px 8px 0;text-align:left;vertical-align:top;font-size:13px;line-height:1.5}',
 '<div class="row"><div><h3>こうする：働く所へ集める</h3><svg viewBox="0 0 300 220" role="img" aria-label="広い無地の面と、一か所に集まった細部">%s</svg></div><div><h3>避ける：均等に散らす</h3><svg viewBox="0 0 300 220" role="img" aria-label="全面に散らばった細部">%s</svg></div><table><tr><th>濃さ<th>面の割合<th>置くもの<tr><td>静かな面<td>6〜7割<td>分割線だけ。銘板はここ<tr><td>働く面<td>3割前後<td>軸座、蓋、放熱、給弾<tr><td>主役<td>1割以下<td>IC の働きを見せる1か所。灯と logic の色</table></div>'%(good,bad))
w('components/DetailZones/README.md','''外から見える面を「静かな面・働く面・主役」の3つに分け、細部は働く面と主役にだけ足す。割合は目安で、Claude の案。

- 部品を足す前に、その部品の仕事を1つ言う。**留める・開ける・支える・逃がす・通す・回す・示す**のどれでもなければ足さない。
- 小さい部品はまとまりで置き、まとまりの間に `small-gap` 以上の無地を残す。
- 離れて見て輪郭、近づいて板の分割、さらに近づいて細部が読める順にする。黒塗りの輪郭で機番が分からなければ、細部より先に輪郭を直す。
- 作者は、細かさについて「このくらいがちょうどいいな」（ラフ2版、12/26 09:19）と答え、その後 Codex へ先行事例を調べながらのディテールアップを指示した（12/26 11:31）。2版の静かな面は残し、働く面の質を上げる。''')
# --- 銘板
from pathlib import Path
from shutil import copytree
for maker in ('ShohBai', 'Symphony', 'TeapotBerry'):
    art = Path(__file__).resolve().parents[1] / 'components/Nameplate' / maker
    target = Path('project/components/Nameplate') / maker
    if art != target.resolve():
        copytree(art, target, dirs_exist_ok=True)
card('Nameplate','刻印',735,'7274・755IU・72TS・72IUSの銘板と烙印','.row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.row .ius{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1fr);gap:12px;align-items:center}.ius img{max-width:88%;height:auto}.ius .example{background:#153567;color:#fff;gap:10px;font-size:59px}.ius .example img{filter:invert(1)}.row .ts{background:#f1efea;color:#22262b;font-size:clamp(24px,4.1vw,42px);gap:8px}.ts img{max-width:70%;height:auto}.row .ts.v{font-size:clamp(14px,2vw,21px)}.pl{background:var(--shell);color:var(--stamp);height:170px;border-radius:10px;border:1px solid var(--page-line);display:flex;align-items:center;justify-content:center;gap:12px;font-family:var(--font-stamp)}.v{flex-direction:column;gap:12px;font-size:23px;line-height:1}.x{font-size:40px;line-height:.92}.n{font-size:86px;line-height:1}[data-theme=iu755] .pl{border-radius:2px;border:7px solid var(--shell-2)}figure{margin:0}figcaption{margin-top:8px;font-size:13px}',
 '<div class="row"><figure data-theme="us7274"><div class="pl"><span class="x">72<br>74</span><span class="n">181</span></div><figcaption><b>7274　機体の右肩</b><br>72・74 の2段組みと番号</figcaption></figure><figure data-theme="us7274"><div class="pl v">%s<span>АМ-ЛГ 7274ИС181</span></div><figcaption><b>7274　機体の左肩</b><br>産業のロゴと型番</figcaption></figure><figure data-theme="iu755"><div class="pl v">%s<span>АМ-ЛГ 755ИУ.ЛЕ2</span></div><figcaption><b>755IU　番号のそば</b><br>同じロゴを白銀で彫る</figcaption></figure><figure><div class="pl ts"><img alt="照梅テクノロジー" width="72" height="72" src="ShohBai/ShohBai-stamp.svg"><span>4030</span></div><figcaption><b>72TS　通常姿・コア</b><br>照梅テクノロジーの烙印例</figcaption></figure><figure><div class="pl ts v"><img alt="シンフォニー.XVI" width="104" height="96" src="Symphony/Symphony-XVI-stamp.svg"><span>AM-LG 72TS4030</span></div><figcaption><b>72TS　武装外装</b><br>シンフォニー.XVIと型番</figcaption></figure><figure><div class="pl ts"><img alt="シンフォニー.X" width="132" height="122" src="Symphony/Symphony-X-stamp.svg"></div><figcaption><b>72IUS　武装外装</b><br>シンフォニー.X</figcaption></figure><figure class="ius"><div class="pl ts"><img width="188" height="97" src="TeapotBerry/TeapotBerry-Computing-stamp.svg" alt="ティーポットベリー・コンピューティング"></div><div class="pl v example"><span>8214</span><img width="78" height="40" src="TeapotBerry/TeapotBerry-Computing-stamp.svg" alt="白磁色の烙印"></div><figcaption><b>72IUS　通常姿・コア</b><br>ティーポットベリー・コンピューティング<br>機番の下に白磁色で彫り込む。</figcaption></figure></div>'%(logo(92),logo(84)))
w('components/Nameplate/README.md','''番号・型番・ロゴは、静かな面に彫り込みで入れる。

| 姿 | 番号 | 型番 | ロゴ |
| --- | --- | --- | --- |
| 7274 通常姿・コアモード | 頭頂に大きく | `AM-LG 7274IS<機番>` | ラストラステクニカ・インストゥルメント |
| 7274 武装姿 | 機体の右肩に `72/74` と番号 | 機体の左肩に `АМ-ЛГ 7274ИС<機番>` | ロジケスキーロマンティカ産業だけ |
| 755IU | 頭に74系の番号 | 胸にキリル文字の型番 | ロジケスキーロマンティカ産業 |
| 72TS 通常姿・コアモード | 胴の正面に小さく、コア上面に大きく | `AM-LG 72TS<機番>` | [照梅テクノロジーの烙印用SVG](ShohBai/ShohBai-stamp.svg) |
| 72TS 武装姿 | 右肩に `72/TS` と番号 | 左肩に `AM-LG 72TS<機番>` | [シンフォニー.XVI](Symphony/Symphony-XVI-stamp.svg)を型番のそばに置く。4060は左右の側面を使う |
| 72IUS 通常姿・コアモード | 天板中央の機番を保持 | 既存の表記を保持 | [ティーポットベリー・コンピューティング](TeapotBerry/TeapotBerry-Computing-stamp.svg)を機番の下へ。[試し彫りと原画](TeapotBerry/README.md) |

- 数字は `PenchantManufacture`、`0` は `numeral-zero` の字形。ニッキー（ID1）の砲台番号だけは、`5` を `2` の上下反転、`6` を `9` の180°回転、`0` を `O` で作る。
- 72TSの照梅印は黒一色で彫り、抜きは外板の地色を残す。武装外装のシンフォニー.XVIの枠とは分ける。[縮小見本・彫り込み用データ](ShohBai/README.md)を参照。
- [シンフォニー.X](Symphony/Symphony-X-stamp.svg)と.XVIは、下の曲線と右下のローマ数字で見分ける。.Xは72IUSの武装外装、.XVIは72TSの武装外装に使う。[2点の原画と縮小版](Symphony/README.md)を参照。
- ロゴは提供された図案をそのまま使う。反転、縦横の別倍率、線の太らせ、重ね書きをしない。左右どちらに置いても、外から見て同じ向き。
- 銘板の面に、ねじ・溝・蓋を重ねない。ディテールアップで銘板を動かさない。
- 国旗、国章、赤い星、実在の軍やメーカーの印は使わない。
- ラストラステクニカ・インストゥルメントのロゴは、この資料に入れていない。使うときは作者の `LustrousTechnica-Instrument.png` から取る。''')
# --- 光
step=[('入力','signal-in','線と入力の灯が点く'),('まとまる','logic','論理の集約部が応える'),('出力','signal-out','目と出力の灯が変わる'),('動く','bare-metal','砲・刃・扉が動く')]
card('Lights','動きと光',270,'光る順番。因果が見えるように、入力から動作へ流す','ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,1fr);gap:16px}li{font-size:13px;line-height:1.5}.d{height:52px;background:var(--recess);display:flex;align-items:center;justify-content:center;margin-bottom:8px}.d i{width:22px;height:22px;border-radius:50%}section+section{margin-top:16px}.d.t{height:28px}',
 ''.join('<section data-theme="%s"><h3>%s</h3><ol>%s</ol></section>'%(th,nm,''.join('<li><div class="d%s"><i style="background:var(--%s)"></i></div>%s</li>'%(' t' if j else '',c,'' if j else '<b>%d　%s</b><br>%s'%(k+1,a,t)) for k,(a,c,t) in enumerate(step))) for j,(th,nm) in enumerate((('us7274','7274'),('iu755','755IU')))))
w('components/Lights/README.md','''光には必ず意味を持たせ、入力 → まとまる → 出力 → 動く の順に点ける。

- 飾りの灯、点滅の繰り返し、全身の帯状の光は足さない。ディテールアップで新しい灯を足すのは、IC の入力か出力に対応する時だけ。
- 前の状態は先に素早く消し、次の状態を少しゆっくり点ける。2つの出力を同時に光らせない。
- 発熱線（`heat`）は刃と放熱板だけ。消えている時は地の色で、線の形が見える。
- VRM では地の色と発光が足される。光る材質は、発光だけに色を持たせて、地の色を暗くする。
- 順番はニッキーで決まった見せ方（12/25 17:16）を、ほかの機体へ広げた案。''')
# --- 機体
def r(n): return format(n,',')
def left(n,cls=''): v=250000-n; return '<td class="n%s">%s</td>'%(' over' if v<0 else ' low' if v<5000 else '','超過 '+r(-v) if v<0 else r(v))
rows=''
for k,(u,ic,hero,quiet,add) in enumerate(U):
    im=lambda f,j:'<td><div class="im %s" role="img" aria-label="%s %s" style="background-position:-%dpx -%dpx"></div></td>'%(f,u,j,k%6*112,k//6*112)
    n,nm,a,am=bud[u]
    rows+='<tr><th><b>%s</b><br><span class="m">%s</span></th>%s%s<td>%s</td><td>%s</td><td>%s</td>%s%s<td class="n">%s</td></tr>'%(u,ic,im('normal','通常姿'),im('armed','武装姿'),hero,quiet,add,left(n),left(a),'約 '+r(round(hid[u],-3)) if u in hid else '計測中')
card('Units','機体',3560,'27機の主役、静かな面、足す所、三角形の余裕','body{padding:0}table{border-collapse:collapse;width:100%;min-width:900px;font-size:13px;line-height:1.5}th,td{padding:8px;text-align:left;vertical-align:middle;border-top:1px solid var(--page-line)}thead th{position:sticky;top:0;background:var(--page-ground);vertical-align:bottom;z-index:1;border:0}tbody th{font-weight:400;min-width:104px}tbody th b{font:26px/1 var(--font-stamp)}.im{width:112px;height:112px;background-size:672px 560px}.normal{background-image:url(./normal.webp)}.armed{background-image:url(./armed.webp)}.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.over{font-weight:700;color:#9B1C1C}.low{font-weight:700}',
 '<table><thead><tr><th>機番<th>通常姿<th>武装姿<th>主役（武装姿）<th>静かに残す面<th>足すならここ<th class="n">通常姿<br>の余裕<th class="n">武装姿<br>の余裕<th class="n">武装姿で<br>見えない面</thead><tbody>'+rows+'</tbody></table>')
card('Silhouettes','輪郭',1500,'27機を黒塗りにして、似ている組を見る','body{padding:12px}h3{font-size:15px;margin:12px 0 6px}img{width:100%;min-width:900px;display:block;background:#fff}','<h3>武装姿（左が正面、右が側面）</h3><img src="armed.webp" alt="27機の武装姿の黒塗りの輪郭"><h3>通常姿</h3><img src="normal.webp" alt="27機の通常姿の黒塗りの輪郭">')
w('components/Silhouettes/README.md','''27機を黒塗りにして、背の高さと床をそろえて並べた図。2026-12-26 に配置していた版。

- 武装姿で似ている組：189／89（重なり82%）、LE2／LR1（72%）。ここから見直す。
- 通常姿は体の型を共有しているので、似た組が多い（11／93、112／89、189／273、27／280、07／82、225／30、124／14、LE2／LR1）。体躯は作者が確認済みなので、変えるときは先に絵を見せる。
- 181／381 と 182／382 は、外見を引き継ぐ姉妹機。作者の決定なので離さない。
- 重なりの数値は静止の姿だけのもので、合否ではない。武装の種類・腕と脚の数・身長は、輪郭のために変えない。''')
r2=''
for k,(u,*_) in enumerate(U):
    im='<div class="im armed" role="img" aria-label="%s 武装姿" style="background-position:-%dpx -%dpx"></div>'%(u,k%6*112,k//6*112)
    r2+='<tr><th><b>%s</b></th><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'%(u,im,*M[u],S[u])
card('Motions','動きと光',3560,'27機の、収納と武装の動きで見せること','body{padding:0}table{border-collapse:collapse;width:100%;min-width:900px;font-size:13px;line-height:1.55}th,td{padding:8px;text-align:left;vertical-align:middle;border-top:1px solid var(--page-line)}thead th{position:sticky;top:0;background:var(--page-ground);border:0}tbody th{font:26px/1 var(--font-stamp)}td:last-child{white-space:nowrap}.im{width:112px;height:112px;background-size:672px 560px;background-image:url(../Units/armed.webp)}','<table><thead><tr><th>機番<th>武装姿<th>通常姿・収納（候補）<th>武装・駆動<th>武装姿の状態</thead><tbody>'+r2+'</tbody></table>')
w('components/Motions/README.md','''27機それぞれの、収納と武装の動きで見せることの一覧。Codex が先行事例と照らし合わせてまとめた表（2026-12-26 12:28）を取り込んだ。

- 通常姿・収納の欄は**候補**で、まだモデルに入っていない。武装・駆動の欄は、多くが試作に入っている。すでにある部品に重ねて足さない。
- 状態は次の3つ。**配置済み**：Unity の再生と交差の検査に通り、`Armed` へ置いた版に入っている。**検査中**：Codex の試作が届き、Claude が確かめている。**試作**：まだ直す所がある。
- 数値は Codex の計測。機体の版が変わったら、測り直してから使う。
- 外板が半径175mm にほぼ接する 14・124・182・382 は、内側だけに足す。''')
w('mechanisms.md','''# 先行事例から取り入れる機構の考え方

Codex が調べた先行事例から、機構の**考え方だけ**を取り入れます。画像・3Dデータ・固有の外形・配色・手順は写しません。作者の決定（12/26 11:45・11:48）により、LD1 の動作の採用は Codex が先行事例と比べて決めました。ほかの項目は案です。

## 7つの考え方

| 考え方 | 先行事例 | このシリーズでの使い方 |
| --- | --- | --- |
| **外装を畳んで、中の走る部品を出す** | [SORA-Q](https://www.ihub-tansa.jaxa.jp/assets/prev/files/poster/SORA-Q.pdf)（球から、車輪・カメラ・安定板を展開する月面ロボット） | 通常姿とコアモード。球の外板を、走る時の脚や車輪の覆いとして使い切る。別の球面カバーを足さない |
| **受けてから、引き寄せ、最後に固定する** | [国際ドッキング規格（NASA）](https://ntrs.nasa.gov/api/citations/20220011643/downloads/IDSS%20IDD%20Rev%20F%20Final_07262022.pdf)（緩くつかむ → 揺れを収めて位置を合わせる → 構造として結ぶ） | LD1 の受け渡し、181＋182 の合体。案内面 → ピン → 固定爪の順に見せる |
| **固定を確かめてから、次を外す** | [GX-109 のロック](https://tamashiiweb.com/topics/detail/tn_blog_149.html?wovn=en)、[バンダイの変形模型の記事](https://bandaicandy.hateblo.jp/entry/20231119_sentai) | LD1 は、両手の固定が成り立つまで橋を外さない。固定が遅れたら、コマの進みも待つ |
| **高さを合わせる動きと、奥へ運ぶ動きを分ける** | [JAXA「きぼう」の子アーム搬出](https://iss.jaxa.jp/iss/jaxa_exp/noguchi/news/100310_status.html)、[THK の機構ユニット](https://www.thk.com/jp/ja/journal/products/article-17042024-1.html) | コアの出し入れと、使い手の後ろの部屋への受け渡し。昇降と水平送りに別の案内を付ける |
| **左右の相対位置を合わせて動かす** | [川崎重工の双腕ロボット](https://kawasakirobotics.com/jp/blog/story_8/) | LR3 が二丁を受け取る時。片側だけで引っ張らない |
| **関節の動きに、別の部材を連動させる** | [GX-77 の製品レビュー](https://tamashiiweb.com/topics/detail/t_item_120.html)（腕を回すと胸の板が、膝を曲げると腿の軸が一緒に動く） | 腕や脚の動きで外板がぶつかる所。外板を逃がす動きを、関節の角度に合わせる。形は写さない |
| **支えを当ててから、締める** | [Römheld の支持具](https://ws.roemheld.de/en/o/6JNMjLqOA3)（ばねで当て、油圧で止める方式がある） | コアの三点の受け。00 で試してから、07・11、182・382 へ広げる候補 |

先行事例は見せ方の手がかりで、このモデルの強度や安定を保証するものではありません。

## 部品にする時の決まり（案）

1. **固定側と可動側に、対になる印を付ける。** 回った角度や動いた長さは、印のずれで読ませる。文字や灯を足さない。
2. **印の数や間隔は、IC の働きに合わせる。** ÷2 は180°の対、÷8 は45°ごと、3回路は120°ごと。
3. **軸は、内側と外側の2つの部品で見せる。** 中空の受けの中で軸が回る形にする。受けと軸が同じ骨で一緒に回らないようにする。
4. **動く長さの端に、当て面を置く。** どこで止まるかが、止まる前から分かるようにする。
5. **通り道は、灯や印まで含めて空ける。** 部品だけの幅で測らない。
6. **印や受けは、静かな面へ広げない。** 軸のまわりで終える。

## 進める順番（Codex の提案）

| 順 | 内容 |
| --- | --- |
| P0 | LD1 と、受け取る3機（LE2・LR1・LR3）。橋を帯の内側に収め、使い手と一緒に再生する |
| P1 | コアの三点の受けを 00 で確かめ、07・11、182・382 へ。181＋182 の合体 |
| P2 | 残りの17機と、全機の通常姿・収納。届いている r2・r3 の直しを優先する |
| P3 | 全機の再確認。通常の変形、武装の出し入れ、武装の動き、受け渡しを、別々に再生する |
''')
over=[u for u in bud if bud[u][0]>250000]; low=[u for u in bud if 0<=250000-bud[u][2]<5000]
w('components/Units/README.md','''27機それぞれの主役、静かに残す面、部品を足す所、三角形の余裕をまとめた一覧。

- 画像は、2026-12-26 12時の `UnauthedLogica/{7274Automatons,755IUAutomatons}/{Normal,Armed}/` の VRM を Blender で撮ったもの。チェティラッシレ（LD1）の武装姿は作り直す前の版。
- 余裕は `triangles-max`（250,000）までの残り。通常姿は %d 機（%s）がすでに超えている。武装姿は %d 機（%s）が残り5,000未満。
- 「見えない面」は、武装姿を40の方向と各動作の8つの姿勢から GPU で描き、一度も画面に出なかった4mm²以上の三角形の数。**減らせる候補の上限**で、近くや下からのぞくと見えるものを含む。消す前に、その機体で見えないことを確かめる。
- 主役・静かな面・足す所は、決まった形と、Codex の機体別の候補をもとにした案。'''%(len(over),'・'.join(over),len(low),'・'.join(low)))
# --- README
w('README.md','''この資料は、7274 と 755IU のオートマトンをディテールアップするときの方向性です。**決定**は作者（ラジアン）が決めたこと、**案**は Claude の提案で、作者の確認前です。新しい設定・名前・台詞は含みません。食い違いがあれば、作者の新しい指示、次に `CharacterVRMs` の `WIP17-Units10/DESIGN.md` を優先します。

## 一言でいうと

- **7274**：生成りの白い厚板の箱。働く所だけを暗くくぼませ、真鍮の線と水色の灯で論理を見せる。
- **755IU**：藍のメタルの殻を、氷の白銀の縁で重ねる。橙は入力と熱、赤は論理のまとまる所だけ。

## 変えないこと（決定）

- 作風は、7274 が米国風、755IU が北方風。
- 7274 は通常姿も武装姿もコアモードの配色を引き継ぐ。755IU は5機で共通の配色を使う。
- 武装姿は人型にこだわらない。人の名残は、その方がそれらしい論理の機体だけに残す。武装の頭は通常姿のモチーフに合わせる。
- 変形は剛体で行う。大きなまとまりで動かし、球面カバーを使わない。コアは `core-max` 以内。
- 身長・体重は DB の値。脚の数、移動の仕方、武装の数、IC との対応は、確認済みの形のまま。
- 182・382・ID1 に腕を付けない。27・280 は床から60mm浮かせる。
- 国旗、国章、赤い星、実在の兵器やほかの作品の形は使わない。

## ディテールアップの7つの方針（案）

1. **輪郭が先。** 黒塗りにして機番が分かることを確かめてから、板、細部の順に進む。
2. **主役は1機に1つ。** IC の働きを見せる所を主役にし、ほかはそれより静かにする。主役は `Units` の表に書いた。
3. **広い無地を残す。** 見える面の6〜7割は分割線だけにする（`DetailZones`）。
4. **仕事のある部品だけ足す。** 留める・開ける・支える・逃がす・通す・回す・示す。言えない部品は足さない。
5. **足すより、作り直す。** 三角形の余裕が少ない。見えない面を減らし、浅い部品を彫りの深い部品へ置き換える。
6. **動きの理由を見せる。** 動く所には軸と受けを、止まる所には当て面を付ける。空中で止まった部品を作らない。
7. **動いた分が読める。** 固定側と可動側に対の印を付ける。詳しくは「先行事例から取り入れる機構の考え方」（`mechanisms.md`）と `Motions` の表。

## シリーズごとの作り分け（案）

| | 7274 | 755IU |
| --- | --- | --- |
| 組み方 | 厚い平板の箱 | 縁で重ねた殻 |
| 角 | `edge-us` で丸める | 角を落とし、`edge-iu` の白銀の縁を付ける |
| 留め具 | `bolt-us`。面に沈める | `bolt-iu`。面から出す |
| 関節 | 軸と油圧の筒を見せる | 蛇腹で包み、大きな蝶番で吊る |
| 頭 | くぼんだ横長の帯と一つ目 | 縁の張り出した兜形 |
| 足元 | 平らな靴、車輪 | 花びら形と短い爪、武装姿は厚い靴 |
| 光 | `signal-in` は真鍮、`signal-out` は水色 | `signal-in` は橙、`signal-out` は赤橙 |

## 姿ごとの進め方（案）

| 姿 | 方向 | 注意 |
| --- | --- | --- |
| 通常姿 | 丸い外板の間から、胸の窓と脚の線の回路が見える。武装姿より静かに | コアの半径は 175mm に対して最大で約 174.98mm。外板の外へは足せない。彫り込み・継ぎ目・内側の受けの質を上げる |
| コアモード | 頭頂の番号とロゴが主役。ほかの面は無地 | 通常姿の外板がそのまま球の面になる。片方だけを直さない |
| 武装姿 | 厚い平板と、IC の主役を見せる武器。働く面を深くする | 扉、コアの通り道、銘板には足さない |
| LD1 の武器形態 | 武装した装甲が、つながったまま武器へ畳まれる理由を蝶番で見せる | 橋は腰の帯の内側。通常形態の体は使わない |

通常姿の %d 機は、すでに `triangles-max` を超えている。上限を決め直すまで、この機体では増やした分だけ見えない面を減らす。755IU の通常姿は7万〜10万の余裕があるので、先に手を付けやすい。

## 材質の値をそろえる（案）

同じ役の材質なのに、7274 の武装姿では機体ごとに金属感と粗さが違う。並べたときに白の照りが揃わないので、直す機会があれば次の値へ寄せる。

| 材質 | いまの幅（金属感／粗さ） | そろえる値 |
| --- | --- | --- |
| Armor | 0〜0.18／0.32〜0.41 | 0／0.40 |
| Plate | 0〜0.34／0.37〜0.48 | 0／0.45 |
| Frame | 0〜0.37／0.38〜0.48 | 0／0.45 |
| Rubber | 0〜0.06／0.38〜0.72 | 0／0.70 |
| Steel | 0.50〜1.0／0.32〜0.38 | 1.0／0.33 |
| Input | 0〜1.0／0.29〜0.38 | 0.92／0.30 |

755IU は5機ともそろっている（Ivory 0.75／0.32、Graphite 0.60／0.27、Logic 0.40／0.32）。この値を保つ。材質の数は `materials-max` 以内。新しい色を足さない。

## Codex へ渡す前と、受け取った後

1. 直す前と後を、同じカメラで並べる。黒塗りの輪郭も並べる。
2. 三角形・材質・全高・コアの余裕（`core-clear`）・動く部品のすき間（`move-clear`）を数える。
3. コアの出し入れと武装の動きを全コマ調べ、部品どうしの交差を0にする。
4. 銘板、番号、ロゴ、灯の割り当てが変わっていないことを確かめる。
5. Claude が Unity（URP）で再生し、合格した機体だけを `Armed`・`Normal` へ入れ替える。

形と評価は Codex、Unity の確認・記録・置き場の入れ替えは Claude が受け持つ。同じ機体のファイルを、同時に2か所で書き換えない。

## 書体とロゴ

刻印の数字は `stamp-number`・`stamp-series`、型番は `stamp-model`。書体は PenchantManufacture（© RadianN_kswg／ラジアン（柏木主税）、CC BY 4.0）。ロゴの使い方は `Nameplate` を見る。ロゴにこの書体のライセンスは適用しない。
'''%len(over))
# --- 表紙
w('components/Cover/preview.html','''<!-- @dsCard height=300 -->
<!doctype html><html lang="ja"><meta charset="utf-8"><style>body{margin:0;width:960px;height:300px;position:relative;overflow:hidden;background:var(--page-ground);color:var(--page-ink)}svg{position:absolute;inset:0}.t{position:absolute;left:24px;bottom:24px;width:440px}.t b{display:block;font:400 104px/.95 var(--font-stamp)}.t p{margin:16px 0 0;font:14px/1.6 var(--font-text);color:var(--page-muted)}.sh{fill:var(--shell)}.re{fill:var(--recess)}.in{fill:var(--signal-in)}.ou{fill:var(--signal-out)}.lo{fill:var(--logic)}.us{rx:var(--radius-us)}.iu{rx:var(--radius-iu)}.ed{fill:var(--shell-2)}</style>
<svg viewBox="0 0 960 300" width="960" height="300" aria-hidden="true"><!-- blocks: shell / recess / signal-in（7274）と shell / shell-2 / logic（755IU）。arrangement: 左右の2枚の装甲板が突き合わさる。pattern: 4×4 の口＝89・189 の16窓、「IC の働きを見せる」から。scales: gap-4・gap-6 の間、radius-us と radius-iu -->
<g data-theme="us7274"><rect class="sh us" x="488" y="24" width="224" height="252"/><rect class="re us" x="512" y="48" width="176" height="176"/>%s<rect class="in" x="512" y="240" width="112" height="12"/></g>
<g data-theme="iu755"><path class="ed" d="M728 48L752 24H960V276H752L728 252z"/><path class="sh" d="M740 53L757 36H960V264H757L740 247z"/><rect class="lo" x="740" y="132" width="220" height="36"/>%s</g></svg>
<div class="t"><b>7274<br>755IU</b><p>箱と殻。IC の働きが見える所だけを、深く作り込む。</p></div></html>'''%(
 ''.join('<circle class="%s" cx="%d" cy="%d" r="14"/>'%('ou' if (i,j) in((1,2),) else 'sh',540+i*40,76+j*40) for i in range(4) for j in range(4)),
 ''.join('<rect class="in iu" x="%d" y="%d" width="16" height="64"/>'%(772+k*40,y) for k in range(4) for y in(52,184))))
now=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
w('design-system.json',json.dumps({'v':3,'layout':'files','createdOnFiles':{'v':1,'at':'2026-12-26T03:27:16Z'},'title':'7274・755IU オートマトン デザインシステム','namespace':'UALAutomata','libraries':[],'sections':{},'groups':[],'assetGroups':{},'blobs':{},'docs':{'readme':'project/README.md','sections':[]},'lastChange':{'by':'ラジアン扇二春','at':now,'via':'Claude Code','note':'輪郭の図を、長い機体も端まで入る幅で描き直した'}},ensure_ascii=False,indent=1))
print(len(over),over,low,sorted(set(bud)-set(hid)))
