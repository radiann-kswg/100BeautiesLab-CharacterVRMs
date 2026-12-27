"""Assemble a local comparison page with no remote assets or dependencies."""
from results import compare,root,read
import json, os
from pathlib import Path
runs,paths=compare('Trials')
for i,r in enumerate(runs):r['idx']=i
units=read(root/'verified.json')['models']
for u in units:
    same=u['id'][0].isalpha()
    src='../Settle/' if same else ''
    u['play']=src+'Playback'
    u['scan']=src+'Survey'
    gpu=read(root/'GPU'/(u['id']+'.json'))
    source=root if not same else Path(os.environ.get('NORMAL16',root.parent))/'Settle'
    v,=[v for v in read(source/'Playback'/'play.json')['results']if v['id']==u['id']]
    assert v['sha']==gpu['sha']==u['sha'] and gpu['source']==u['prior']
    u['contour']=sum(a+b for k in ('1','88')for _,_,a,b in gpu[k])
    assert u['contour']==0 and len(gpu['1'])==len(gpu['88'])==61 and 'RTX 5060 Ti' in gpu['device']
    for key in ('F088','F163','F205'):assert (source/'Playback'/(u['id']+'-'+key+'.png')).is_file()
    del u['removed']
data=dict(runs=runs,path=paths,units=units)
txt=(root/'view.template.html').read_text(encoding='utf-8')
assert txt.count('DATAJSON')==1
(root/'index.html').write_text(txt.replace('DATAJSON',json.dumps(data,separators=(',',':'),ensure_ascii=False)),encoding='utf-8')
