"""Assemble a local comparison page with no remote assets or dependencies."""
from confirmcheck import compare,root,read
import json
runs,paths=compare()
for i,r in enumerate(runs):r['idx']=i
units=read(root/'verified.json')['models']
for u in units:
    v,=[v for v in read(root/'Playback/play.json')['results']if v['id']==u['id']]
    assert v['sha']==u['sha']
    u['contour']=v['normalContourPixelsChanged']
    for key in ('F088','F163','F205'):assert (root/'Playback'/(u['id']+'-'+key+'.png')).is_file()
    del u['removed']
data=dict(runs=runs,path=paths,units=units)
txt=(root/'view.template.html').read_text(encoding='utf-8')
assert txt.count('DATAJSON')==1
(root/'index.html').write_text(txt.replace('DATAJSON',json.dumps(data,separators=(',',':'),ensure_ascii=False)),encoding='utf-8')
