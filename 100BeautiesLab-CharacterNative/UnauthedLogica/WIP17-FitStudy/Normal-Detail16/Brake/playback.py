"""Match each capture and motion to the exact model Unity imported."""
from scan16 import *
root=folder
from PIL import Image
import shutil, numpy as np
from scipy.ndimage import binary_fill_holes
def collect(paths):
    files=root/'Playback';files.mkdir(exist_ok=True)
    inputs={'rows':[]}
    r={'results':[],'screens':0}
    byId={}
    for src in paths:
        a=read(src/'inputs.json')
        b=read(src/'play.json')
        assert a['script']==digest(base/'Unity/Probe/SixteenPlay.cs.txt')
        assert b['playMode'] and b['fps']==24 and b['screens']==10*len(a['rows'])
        assert {x['id']for x in b['results']}=={x['id']for x in a['rows']}
        for key in ('unity','device','graphics','fps','playMode'):
            assert r.setdefault(key,b[key])==b[key]
        for key in ('script','driver','rollDriver','floor'):
            assert inputs.setdefault(key,a[key])==a[key]
        r['results']+=b['results'];r['screens']+=b['screens']
        inputs['rows']+=a['rows']
        for u in b['results']:
            assert u['id']not in byId
            byId[u['id']]=src
    assert set(byId)=={n for n in IDS if not n[0].isalpha()}
    for u in r['results']:
        src=byId[u['id']]
        n=u['id'];folder=current(n)/n
        assert u['minDuringMm']>=-.001 and u['ok'] and u['checks']==205 and u['rollChecks']==625
        assert u['holdDriftMm']==0 and u['restoredVertexMm']==0
        model=read(folder/'model.json')
        for k,s in [('sha','*.vrm'),('motion','*-motion.json'),('roll','*-roll.json')]:
            assert u[k]==digest(next(folder.glob(s)))==model['sha256' if k=='sha' else k]
        for f in ['F088','F163','F205']:
            dst=files/(n+'-'+f+'.png')
            shutil.copyfile(src/(u['model']+'-'+f+'.png'),dst)
            if f=='F088':
                def rgb(path):
                    with Image.open(path) as img:return np.array(img.convert('RGB'))
                a,b=rgb(dst),rgb(before/'Playback'/dst.name)
                u['normalPixelsChanged']=int(np.count_nonzero((a!=b).any(axis=2)))
                u['normalPixels']=int(a.shape[0]*a.shape[1])
                def outer(img):
                    assert np.all(img[0,0]==img[-1,-1])
                    return binary_fill_holes((img!=img[0,0]).any(axis=2))
                u['normalContourPixelsChanged']=int(np.count_nonzero(outer(a)!=outer(b)))
                assert u['normalContourPixelsChanged']==0
                print(n,u['normalPixelsChanged'])
    for k in ['minDuringMm','rollMinMm','rollMaxMm','restoredVertexMm','holdDriftMm','radiusMm','maxBakeDeltaMm','rollUnder','rollOver']:
        print(k,min(u[k] for u in r['results']),max(u[k]for u in r['results']))
    save(files/'play.json',r)
    save(files/'inputs.json',inputs)
if __name__=='__main__':collect([Path(p) for p in sys.argv[1:]])
