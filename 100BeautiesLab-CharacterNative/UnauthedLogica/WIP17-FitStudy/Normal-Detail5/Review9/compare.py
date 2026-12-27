import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json,shutil
import numpy as np
from PIL import Image
from common5 import OUT,BUILD,digest,read,ROOT
lab=ROOT/'.cache/pr8-core35'
stage=lab/'FuseResults'
target=Path(sys.argv[1])/'Review9'
target.mkdir(exist_ok=True,parents=True)
report=read(stage/'play.json')
rows=report['results']
assert len(rows)==9 and report['playMode'] and report['screens']==27 and report['fps']==24 and report['maxStepError']<1e-5
more=read(stage/'relative.json');units=read(stage/'input.json')['units']
rec=[]
lines=['# Claude 733a14f の通常姿9機を独立再検査','',
'Unity '+report['unity']+' Play Mode、'+report['device']+'、'+report['graphics']+'、24 fps。VRMは試作段階。判定は再生と床の検査に限る。','',
'GPUは1/4コマで各817時点、内蔵は1/20コマで各4,081時点。床の下限は−0.001 mm。固定部は配置版の整数キーで相対回転行列の差が0.00001未満、相対位置差が0.02 mm未満の組。表の変位はその同一組を比較した1/4コマ刻みの最大値。対象の拾い方がClaudeの検査と異なる。数値はmm。','',
'| 機番 | SHA-256先頭 | Unity | GPU最低 | 内蔵最低 | 共通時刻の最大差 | 固定組 | 従来の変位 | 更新後 |',
'|---|---|---|---:|---:|---:|---:|---:|---:|']
for row,r,meta in zip(rows,more,units):
    n=row['id']
    result=read(stage/(n+'.json'))
    assert row['sha']==result['sha']==r['trial']['sha']==meta['sha']==digest(lab/'Project'/meta['file'])
    assert row['model']==meta['model'] and digest(stage/(row['model']+'-motion.json'))==meta['motion']
    gpu=np.array(row['gpuFloorMm'])
    assert len(gpu)==817 and row['checks']==205 and result['samples']==4081
    err=abs(gpu-np.array(result['quarterMm'])).max()
    ok=row['validAvatar'] and row['ok'] and row['floorOK'] and result['minY']>=-.001
    s='| {} | {} | {} | {:.6f} | {:.6f} | {:.6f} | {} | {:.6f} | {:.6f} |'.format(n,row['sha'][:12],'合格' if ok else '要照合',gpu.min(),result['minY'],err,r['pairs'],r['before']['quarter']['mm'],r['trial']['quarter']['mm'])
    print(n,ok,err);lines.append(s)
    rec.append(dict(id=n,ok=ok,maxDeltaMm=float(err),groupPair=r['trial']['quarter']['pair']))
    shutil.copyfile(stage/(n+'.json'),target/(n+'.json'))
    for frame in [88,163,205]:
        p=stage/(row['model']+f'-F{frame:03d}.png')
        with Image.open(p) as im:im.verify()
        shutil.copyfile(p,target/p.name)
for f in ['play.json','input.json','relative.json']:shutil.copyfile(stage/f,target/f)
lines+=['','以上はClaudeの原試作の検査。接地板と短い往復を追加した280の再生は別記。浮上機の280については通常の浮上を許容。支持力や全接触の解消を判定していない。','', '## Unityでの撮影','']
for r in rows:
    lines+=['### '+r['model'],'',' '.join(f'[{f}コマ目]('+r['model']+f'-F{f:03d}.png)' for f in [88,163,205]),'']
(target/'README.md').write_text('\n'.join(lines),encoding='utf-8')
(target/'compare.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
print('OK',sum(r['ok'] for r in rec),'worstDelta',max(r['maxDeltaMm'] for r in rec))
