"""Compare two check.py reports with the same conservative joint whitelist."""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path


def intended(pair):
    # check.py emits either order. Keep .001 on a clevis (distal ear).
    for a,b in (pair, pair[::-1]):
        u, first = a.split(' ',1)
        v, second = b.split(' ',1)
        x,y = (re.sub(r'\.\d+$','',p) for p in (first,second))
        if u == 'head' and v == 'neck' and x == 'crown' and y == 'canopy pillar':
            return '天板の支柱取付'
        if u == 'neck' and v == 'Mast0' and (x,y) == ('mast socket','tube'):
            return '首の上端受け'
        if u == 'chest':
            if x == 'collar seat' and v.startswith('Collar') and y == 'hinge':
                return '襟の蝶番'
            if x == 'hip socket' and v.endswith('Drive0') and y == 'slide':
                return '脚の駆動筒の付け根'
            if x == 'mast guide' and v == 'Mast3' and y in ('tube','lip'):
                return '首の下端案内'
            if x == 'guide' and v in ('Breast','SpineCase') and y == 'slider':
                return '胸背の案内レール'
            if x == 'trunnion' and v.startswith('Flank') and y == 'lateral rail':
                return '脇の案内軸'
            if x == 'shoulder seat' and v in ('Yokeleft0','Yokeright0') and second == 'clevis':
                return '肩受けの基端耳'
        if (u,v) in (('Breast','Bib'),('SpineCase','Cowl')) and (x,y)==('hinge seat','hinge'):
            return '襟の蝶番'
        if u.startswith('Mast') and v.startswith('Mast') and int(v[-1]) == int(u[-1])+1:
            if x == 'tube' and y in ('tube','lip'):
                return '隣接する首の筒と端環'
        if re.fullmatch(r'(?:Yoke(?:left|right)|(?:left|right)(?:Rear)?Tie[0-5])0',u):
            if v == u[:-1]+'1' and (first,second)==('clevis.001','clevis'):
                return '同じ二節リンクの肘耳'
        for side in ('left','right','leftRear','rightRear'):
            if u == 'Yoke'+side+'1' and v == side+'Shoulder' and first == 'clevis.001' and y == 'knuckle':
                return '肩側の末端耳'
            if not (u.startswith(side) and v.startswith(side)):
                continue
            i,j = u[len(side):],v[len(side):]
            if (i,j)==('Shoulder','UpperArm') and (x,y)==('knuckle','sleeve'):
                return '上腕の回転受け'
            if (i,j)==('Hand','LowerArm') and x=='wrist' and y in ('piston','socket'):
                return '手首のピン受け'
            if (i,j)==('UpperLeg','Drive2') and x=='coupling' and y=='slide':
                return '脚の駆動筒の末端'
            if (i,j)==('UpperLeg','Slide0') and x=='bearing' and y in ('thigh','runner'):
                return '脚柱の上端受け'
            if (i,j)==('LowerLeg','Slide3') and x=='carrier' and y in ('runner','shoulder'):
                return '脚柱の下端受け'
            if (i,j)==('LowerLeg','Foot') and (x,y)==('carrier','ankle'):
                return '足首の案内軸'
            if re.fullmatch('Tie[0-5]0',i) and j=='LowerLeg' and first=='clevis' and y=='carrier':
                return '脚側の基端耳'
            if re.fullmatch('Tie[0-5]1',i) and j=='Leaf'+i[3] and first=='clevis.001' and y in ('hinge','lug'):
                return '同じ花びらの末端耳'


def interference(pair):
    u,v = (p.split()[0] for p in pair)
    if any('Tie' in k or 'Yoke' in k for k in (u,v)):
        return 'リンクの棒・端環または対応する軸受以外への食い込み'
    if any('Leaf' in k for k in (u,v)):
        return '花びらの回転域に隣の板・足先・胴などが入る'
    if any(k in ('Bib','Cowl') for k in (u,v)):
        return '襟の倒れ込みまたは縁の厚みが相手の面に達する'
    if any(k.endswith(('Arm','Shoulder','Hand')) for k in (u,v)):
        return '腕または肩の収納・移動域が取付範囲を超える'
    if any('Slide' in k or k.endswith(('Leg','Foot')) for k in (u,v)):
        return '脚の圧縮・摺動域に別の壁や金具が残る'
    if any(k in ('neck','head') or k.startswith('Mast') for k in (u,v)):
        return '頭・首の収納域または合わせ目で取付範囲を超える'
    return '胴の板・案内金具が摺動相手以外に重なる'


def compare(before,after):
    rows = []
    model = '755IU-'+after.parent.name
    for stage,path in [('修正前',before),('修正後',after)]:
        report = json.loads(path.read_text(encoding='utf8'))
        assert report['model']==model
        for f in ('1','43','88'):
            entry = report['overlap'][f]
            counts = Counter()
            for key,count in sorted(entry['by_part'].items()):
                pair = key.split(' | ')
                reason = intended(pair)
                kind = 'a' if reason else 'b'
                counts[kind] += 1
                rows.append((stage,f,kind,*pair,count,reason or interference(pair)))
            assert sum(counts.values())==entry['part_pairs']
            print(stage,f,dict(counts))
    with (after.parent/'clearance.csv').open('w',newline='',encoding='utf-8-sig') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(['版','F','区分','部品1','部品2','三角形ペア','判定理由'])
        writer.writerows(rows)


if __name__=='__main__':
    unit = sys.argv[2] if len(sys.argv)>2 else 'ID1'
    compare(Path(sys.argv[1]),Path(__file__).resolve().parents[1]/unit/'check.json')

