"""Read-only baseline of current UnauthedLogica production, with paths relative to each checkout."""
import csv, json, struct, re, os, sys, time
from pathlib import Path
from collections import Counter
home=Path(__file__).resolve().parent
repo=home.parents[3]
native=home.parents[1].relative_to(repo)
other=Path(os.environ.get('VRM_PEER', 'D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs'))
refs=repo/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica'
units=json.loads((home.parent/'Armed37-Check-r07/result.json').read_text('utf-8-sig'))['results']
assert len(units)==37
def describe(p,group,source,top):
    row={'group':group,'tree':source,'path':p.relative_to(top).as_posix(),'unit':p.name.removesuffix('-WIP.vrm').removesuffix('-Armored').removesuffix('-Docked') if group.startswith('参照') else p.name.split('-')[0]}
    with p.open('rb') as f:
        magic,ver,total,n,kind=struct.unpack('<4sIII4s',f.read(20))
        if magic!=b'glTF' or ver!=2 or total!=p.stat().st_size or kind!=b'JSON' or n>16000000:raise ValueError(p.name)
        d=json.loads(f.read(n))
    vr=d['extensions']['VRMC_vrm']
    pr=[b for m in d['meshes'] for b in m['primitives']]
    mats=d['materials']
    skin=all(set(['NORMAL','WEIGHTS_0','JOINTS_0'])<=set(r['attributes']) for r in pr)
    anim=[a.get('name','?') for a in d.get('animations',[])]
    nodes={n.get('name') for n in d['nodes']}
    clips=[];checks=[]
    for file in p.parent.glob(p.name[:-8]+'*.json'):
        if file.suffix!='.json' or not re.search('-(motion|cycle|lights|tray|dock|blades|deploy).json$',file.name):continue
        clip=json.loads(file.read_text('utf-8-sig'))
        count=clip.get('frames',0)
        clips.append(file.stem.split('-')[-1]+'='+str(count))
        if clip.get('fps')!=24 or not count:checks.append(file.stem+'/fps')
        if not p.stem.startswith(str(clip.get('model','?'))):checks.append(file.stem+'/name')
        for t in clip.get('tracks',[]):
            if t.get('bone') not in nodes or len(t.get('data',[]))!=count*(4 if t.get('rotation') else 3):checks.append(file.stem+'/track');break
    if not clips:checks.append('JSON別置き確認' if '合体' in group else 'sidecar')
    if not skin:checks.append('skin')
    hb=len(vr['humanoid']['humanBones'])
    if hb!=19:checks.append('humanoid')
    row.update(vrm=vr['specVersion'],human=hb,skinned=int(skin),joints=len(d['skins'][0]['joints']),meshes=len(d['meshes']),
        triangles=sum(d['accessors'][r['indices']]['count']//3 for r in pr),
        materials=len(mats),mtoon=sum('VRMC_materials_mtoon' in m.get('extensions',{}) for m in mats),
        images=len(d.get('images',[])),expressions=sum(len(v) for v in vr.get('expressions',{}).values()),
        animations=' '.join(anim),sidecars=' '.join(sorted(clips)),review=' '.join(checks))
    return row
rows=[]
for p in sorted(refs.rglob('*.vrm')):
    role='合体' if 'Docked' in p.name else ('武装' if 'Armored' in p.name else '通常')
    rows.append(describe(p,'参照'+role,'Codex',repo))
for label,top in [('Codex',repo),('Claude',other)]:
    for name in ('WIP18-NormalCore37','WIP18-Armed37'):
        folder=top/native/name
        for p in sorted(folder.rglob('*.vrm')):
            if p.name.split('-')[0] in units:
                rows.append(describe(p,'通常' if 'Normal' in name else '武装',label,top))
for name in ['Normal-284-285-r3','Armed-284-285-r07','Fuse-284-285-r08','72TS-Unity-r01/Models']:
    for p in sorted((home.parent/name).rglob('*.vrm')):
        role='合体' if 'Fuse' in p.name else '武装' if 'Armored' in p.name else '通常'
        if p.name.startswith('72TS'):role+='試作'
        rows.append(describe(p,role,'Codex',repo))
def table(name,items):
    with (home/name).open('w',encoding='utf-8-sig',newline='') as f:
        csvout=csv.DictWriter(f,fieldnames=items[0].keys())
        csvout.writeheader();csvout.writerows(items)
table('architecture.csv',rows)
status=[]
for k,u in units.items():
    unit=dict(unit=k,normalKey=u['normal'],armedKey=u['armed']['key'],normalCm=u['normal_cm'],armedCm='/'.join(map(str,u['armed_cm'].values())))
    for key,g in [('normal','通常'),('armed','武装')]:
        found=[r for r in rows if r['unit']==k and r['group'].startswith(g)]
        unit[key]=' / '.join(r['tree']+' '+r['group']+' '+Path(r['path']).stem for r in found) or '対象フォルダに未検出'
    status.append(unit)
table('units37.csv',status)
summary={'asof':time.strftime('%Y-%m-%d %H:%M:%S %z'),'units':len(units),'groups':dict(Counter(x['group'] for x in rows)),'review':sum(bool(x['review']) for x in rows)}
for k in ('normal','armed'):summary[k]=sum('未検出' not in x[k] for x in status)
(home/'inventory.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n','utf8')
print(summary)
