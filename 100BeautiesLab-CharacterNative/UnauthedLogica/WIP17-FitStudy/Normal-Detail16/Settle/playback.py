"""Match each capture and motion to the exact model Unity imported."""
from scan16 import *
root=folder
from PIL import Image
import shutil, numpy as np
from scipy.ndimage import binary_fill_holes
def collect(src):
    files=root/'Playback';files.mkdir(exist_ok=True)
    r=read(src/'play.json')
    inputs=read(src/'inputs.json')
    assert inputs['script']==digest(base/'Unity/Probe/SixteenPlay.cs.txt')
    assert r['playMode'] and r['fps']==24 and r['screens']==160 and len(r['results'])==16
    assert {a['id']for a in r['results']}==set(IDS)
    for u in r['results']:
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
                a,b=rgb(dst),rgb((source(n) if source(n).name=='Locked' else prev)/'Playback'/dst.name)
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
if __name__=='__main__':collect(Path(sys.argv[1]))
