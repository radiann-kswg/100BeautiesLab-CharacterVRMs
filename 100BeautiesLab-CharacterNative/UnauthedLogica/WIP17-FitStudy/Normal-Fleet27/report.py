"""Reconcile archived Play Mode captures with the independently evaluated VRMs."""
import csv, json, struct
from pathlib import Path
from collections import Counter
from html import escape

ROOT = Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT / name).read_bytes())

inputs = {u['id']: u for u in read('input.json')['units']}
play = read('play.json')
assert play['playMode'] and play['fps'] == 24 and play['screens'] == 81
assert len(inputs) == len(play['results']) == 27 and play['maxStepError'] < 1e-5
assert set(inputs) == {r['id'] for r in play['results']}
assert Counter(u['version'] for u in inputs.values()) == {
    'Finish-13':13, 'Normal35-I':3, 'Normal-Surface':5, 'Detail-6':6}
sources = {'Finish-13':'通常コア', 'Normal35-I':'通常コア', 'Normal-Surface':'制作', 'Detail-6':'Claude'}
notes = {
    '00':'着地後の浮きと、F55〜58の後足底板・つま先を確認。',
    '112':'丸め前の最低点に注意。着地後の浮きとF25の襟足を確認。',
    '07':'床下判定は範囲内。受けから靴底への荷重移動は別途確認。',
    '14':'窓がF38〜40で最下部。F9とF30の新規接触候補も確認。',
    '20':'入力線がF34〜36で最下部。線の保護と足の順序を確認。',
    '225':'出力支柱を維持。F52の骨盤と膝、着地時の車輪を確認。',
    '11':'三脚の支持交代は接触帯の幅で評価が変化。',
    '273':'脚から車輪への受け渡し後の横滑りは別途確認。',
    '30':'先端の保護と、膝に移る際の左右支持は別に評価。',
    '89':'35Iの仮受け。横方向の支持を確認。',
    '124':'35Iの締結部を確認。',
    '189':'35Iの22・23・25以外の退避経路を確認。',
}
cards, rows = [], []
headers = '機番 担当 版 再生 床判定 配置版最低mm 変形GPU最低mm GPU最低F 内蔵最低mm 内蔵最低F 内蔵最下部 通常全高mm 収納半径mm 最終キー差mm GPU内蔵最大差mm 色金属度対数 VRM_SHA256 Motion_SHA256'.split()
for r in play['results']:
    n, v, tag = r['id'], r['version'], r['model']
    u, a = inputs[n], read(f'readback/{n}.json')
    assert u['sha'] == a['sha'] == r['sha'] and u['model'] == tag and u['version'] == v and a['id'] == n
    assert r['channels'] == a['tracks'] and r['checks'] == 205 and a['samples'] == 4081
    assert len(r['gpuFloorMm']) == len(a['quarterMm']) == 817
    assert abs(a['minDoubleMm'] - a['minY']) < .0001
    assert a['mmDiff'] < .001 and a['quaternionDiff'] < .00001
    assert abs(r['heightMm'] - a['standHeight']) < .001 and abs(r['radiusMm'] - a['radius']) < .001
    assert r['ok'] and r['badShaders'] == 0 and a['hold'] < .001 and a['closed'] < .001
    assert r['floorOK'] == (r['minDuringMm'] >= -.001) == (not a['below'])
    assert bool(a['pbr']) == bool(r['pairedMaps'])
    gap = max(abs(x-y) for x,y in zip(a['quarterMm'],r['gpuFloorMm']))
    state = '再確認' if a['below'] else '範囲内'
    rows.append([n, sources[v], v, '通過', state, u['baseFloor'], round(r['minDuringMm'],5),
                 r['lowestFrame'], round(a['minY'],6), a['minFrame'], a['lowestPart'],
                 round(r['heightMm'],3), round(r['radiusMm'],4), round(r['lastKeyMm'],8),
                 round(gap,6), r['pairedMaps'], u['sha'], u['motion']])
    shots = []
    for f, label in [(88,'通常'), (163,'収納途中'), (205,'コア')]:
        url = f'plates/{tag}-F{f:03}.png'
        with (ROOT/url).open('rb') as stream:
            assert struct.unpack('>8s8xII', stream.read(24)) == (b'\x89PNG\r\n\x1a\n',800,800)
        shots.append(f'<a href="{url}"><img loading="lazy" width="800" height="800" src="{url}" alt="{tag} {label}"><span>F{f}　{label}</span></a>')
    hint = notes.get(n, '')
    if n in ('27','280'):
        hint = '浮上機。通常姿の床上高は %.2f mm。静止降下は別動作。' % r['floorMm']
    trouble = 'alert' if a['below'] else 'ok'
    spans = '　'.join(f'F{x:g}–{y:g}' if x!=y else f'F{x:g}' for x,y in a['below'])
    dips = f'<p>内蔵動作で −0.001 mm を下回る標本範囲<br>{spans}</p>' if spans else ''
    cards.append(f'''<article data-owner="{sources[v]}" data-status="{trouble}" id="u{n}">
<header><h2>{tag}</h2><b>{v}</b><span class="{trouble}">床 {state}</span></header>
<div class="photos">{"".join(shots)}</div>
<dl><div><dt>通常全高</dt><dd>{r["heightMm"]:.1f} mm</dd></div><div><dt>収納半径</dt><dd>{r["radiusMm"]:.3f} mm</dd></div>
<div><dt>GPU 最低点　F{r["lowestFrame"]:g}</dt><dd class="{trouble}">{r["minDuringMm"]:+.5f} mm</dd></div>
<div><dt>内蔵最低点　F{a["minFrame"]:g}</dt><dd>{a["minY"]:+.6f} mm</dd></div></dl>
<div class="note">{escape(hint)}</div>
<details><summary>測定箇所と版　{u["sha"][:12]}</summary>
<p>内蔵の最下部は {escape(a["lowestPart"])}。配置版の参考値は {u["baseFloor"]:+.6f} mm。<br>
最終キー差 {r["lastKeyMm"]:.7f} mm ／ GPUと内蔵の最大差 {gap:.6f} mm ／ 色・金属度の対 {r["pairedMaps"]} 組</p>{dips}
<p>VRM　{u["sha"]}<br>JSON　{u["motion"]}</p><a href="readback/{n}.json">内蔵動作の記録</a></details></article>''')
with (ROOT/'results.csv').open('w', encoding='utf-8-sig', newline='') as stream:
    writer = csv.writer(stream,lineterminator='\n')
    writer.writerow(headers)
    writer.writerows(rows)
fail = [r[0] for r in rows if r[4]=='再確認']
print('review',fail,'worst matched sample delta',max(r[14] for r in rows))
print('max audit radius', max(r[12] for r in rows),'max return',max(r[13] for r in rows))
template = (ROOT/'layout.html').read_text(encoding='utf8')
text = template.replace('<!-- units -->','\n'.join(cards)).replace('<!-- review -->','・'.join(fail))
(ROOT/'index.html').write_text(text,encoding='utf8',newline='\n')
