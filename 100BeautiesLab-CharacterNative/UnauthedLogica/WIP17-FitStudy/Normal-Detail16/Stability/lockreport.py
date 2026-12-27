"""Review fixed-joint candidates separately. Keep both new and cleared pairs visible."""
from inspect16 import *
from PIL import Image
from scipy.ndimage import binary_fill_holes
import shutil,numpy as np
from locked import dst
def compare(n):
    p=read(root/'PairCheck'/(n+'.json'))
    old=read(parent/'Survey'/(n+'.json'))
    staged=read(root/'Survey'/(n+'.json'))
    linked=read(dst/'Survey'/(n+'.json'))
    a=read(dst/n/'audit.json')
    b=read(dst/n/'model.json')
    assert p['previous']==old['sha'] and staged['sha']==p['sha']==b['parentStability']
    assert a['sha']==linked['sha']==b['sha256']==digest(next((dst/n).glob('*.vrm')))
    assert len(p['pairs'])==len(a['pairs'])
    m=dict(id=n,sha=a['sha'],reparent=len(b['linked']),sliding=b.get('sliding',[]),restore=b['reverted'],keys=len(b['clearance']),
        peakLift=a.get('peakLift',0),objectDelta=a['deltaMm'],before=max(v[2][0] for v in p['pairs']),after=a['maxDrift'][0][0],
        driftAt=a['maxDrift'],transient=[s['transient']for s in [old,staged,linked]])
    for tag,s in [('mechanics',old),('free',staged)]:
        x=intervals(s,'contacts',4);y=intervals(linked,'contacts',4)
        m[tag]=dict(new=sorted(y.keys()-x.keys()),removed=sorted(x.keys()-y.keys()),increased=sum(len(v)>len(x[k])for k,v in y.items()if k in x),
            samples=[sum(map(len,z.values()))for z in [x,y]])
    return m
def playback(src,rows,count):
    u=read(src/'play.json')
    info=read(src/'inputs.json')
    assert u['playMode'] and u['fps']==24 and len(u['results'])==count and u['screens']==10*count
    assert info['script']==digest(parent.parent/'Unity/Probe/SixteenPlay.cs.txt')
    target=dst/'Playback';target.mkdir(exist_ok=True)
    for row in rows:
        n=row['id']
        v,=[v for v in u['results'] if v['id']==n]
        assert v['sha']==row['sha'] and v['ok'] and v['checks']==205 and v['rollChecks']==625
        for k in ['motion','roll']:assert v[k]==digest(next((dst/n).glob('*-'+k+'.json')))
        def mask(p):
            with Image.open(p)as img:a=np.asarray(img.convert('RGB'))
            return binary_fill_holes((a!=a[0,0]).any(2))
        for f in ('088','163','205'):
            shutil.copyfile(src/(v['model']+'-F'+f+'.png'),target/(n+'-F'+f+'.png'))
        nm=n+'-F088.png'
        row.update(run=src.name,low=v['minDuringMm'],returnMm=v['restoredVertexMm'],hold=v['holdDriftMm'],
            contourDelta=int(np.count_nonzero(mask(target/nm)!=mask(parent/'Playback'/nm))))
        print(n,row['contourDelta'],row['returnMm'],row['low'],row['hold'])
    u['tested']=[v['sha']for v in u['results']]
    u['results']=[v for v in u['results']if v['id'] in {row['id']for row in rows}]
    u['inputs']=info
    save(target/(src.name+'.json'),u)
if __name__=='__main__':
    rows=[compare(n)for n in '05 06 82 89 93 124 189'.split()]
    for r in rows:
        print(r['id'],r['transient'],r['before'],r['after'],len(r['mechanics']['new']),len(r['mechanics']['removed']),r['mechanics']['samples'],r['mechanics']['new'][:1])
    if len(sys.argv)>1:
        playback(Path(sys.argv[1]),[r for r in rows if r['id']in ('89','124','189')],7)
        playback(Path(sys.argv[2]),[r for r in rows if r['id']in ('05','06','82','93')],4)
        from summary import load,groups
        hulls,data=load('Locked/Drive')
        for r in rows:
            assert hulls[r['id']]['sha']==r['sha']
            r['drive']=groups([x for x in data if x['id']==r['id']])
            assert not r['mechanics']['new']
        save(dst/'Drive/metrics.json',groups(data))
        save(dst/'review.json',rows)
