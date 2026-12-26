"""Dimension-only, flat area of 05/06, no changes to the source blockouts."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
h=Path(__file__).parent
src=ET.parse(h.parent/'Maker-logo/LogicheskiyRomantica_Industry.svg')
paths=''.join('<path d="'+p.get('d')+'"/>' for p in src.getroot().findall('{*}path'))
data=json.loads((h/'flats.json').read_text())['A']['plates']
view=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 430 325" width="1290" height="975" font-family="Yu Gothic UI, sans-serif" fill="#182b37">', '<rect width="430" height="325" fill="#f6f7f5"/>',
 '<text x="22" y="22" font-weight="bold" font-size="11">7274　武装銘板の平面に合わせた刻印幅</text>',
 '<text x="22" y="36" font-size="6.2">原版比率を維持　/　面取りを除く平面　/　単位 mm　/　配置試案</text>']
for n,y,w in [('05',105,82),('06',241,98)]:
    _,W,H=data[n][0]
    gap=(H-w*377.7/461.1)/2-.22
    assert gap>=8 and H-118*377.7/461.1-.44<0
    x=22+W-10-w/2
    view.extend([f'<rect x="22" y="{y-H/2}" width="{W}" height="{H}" fill="#ebe6dc" stroke="#65747a" stroke-width=".55"/>',
        f'<g transform="translate({x} {y}) scale({w/461.1}) translate(-258.95 -244.25)" fill="#20262a">{paths}</g>',
        f'<text x="34" y="{y-10}" font-size="11" font-weight="bold">7274IS{n}</text>',
        f'<text x="34" y="{y+4}" font-size="7.6">平面 {W:g} × {H:g}　 /　 刻印幅 {w}</text>',
        f'<text x="34" y="{y+17}" font-size="7.6">上下の余白 各 {gap:.2f}　（斜面込み）</text>'])
view.append('<text x="22" y="310" font-size="6.4">寸法比較用。文字は注釈。実際の型番配置・遮蔽・可動域は含まない。</text></svg>')
(h/'05-06-fit.svg').write_text('\n'.join(view),encoding='utf8')
