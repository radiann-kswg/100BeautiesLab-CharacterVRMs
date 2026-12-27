"""Re-evaluate the embedded glTF channels independently from the Unity JSON player."""
import json,sys,hashlib
from pathlib import Path

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'Ground-5'))
from rig import Rig,C,np,ROOT
LAB=ROOT/'.cache/pr8-core35'
RES=LAB/'FleetResults'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def ranges(mask):
    borders=np.flatnonzero(np.diff(np.r_[0,mask.astype(int),0])).reshape(-1,2)
    return [[1+i/20,1+(j-1)/20] for i,j in borders]

def unit(r):
    p=LAB/'Project'/r['file']
    m=Rig(p)
    j=RES/(r['model']+'-motion.json')
    assert m.sha==r['sha'] and digest(j)==r['motion']
    tracks=json.loads(j.read_bytes())['tracks']
    seen=set()
    trans=rot=0.
    for ch in tracks:
        q=ch['rotation']
        key=(m.ids[ch['bone']],'rotation' if q else 'translation')
        assert key not in seen
        seen.add(key)
        src=m.raw[key]
        unity=np.asarray(ch['data']).reshape(src.shape)*([1,-1,-1,1] if q else [-1,1,1])
        if q:
            rot=max(rot,np.minimum(np.linalg.norm(src-unity,axis=1),np.linalg.norm(src+unity,axis=1)).max())
        else:trans=max(trans,1000*np.linalg.norm(src-unity,axis=1).max())
    assert seen==set(m.raw)
    # A linear functional on a rigid body attains its minimum on its hull.
    # Limit host pressure to one worker and keep the secondary calculation in float64.
    times=1+np.arange(4081)/20
    low=np.concatenate([m.floor(m.skin(m.interpolate(f))) for f in np.array_split(times,16)])
    sk=m.skin({k:v[[0,87,117,204]] for k,v in m.raw.items()})
    first,opened,hold,last=[m.hull(sk,i) for i in range(4)]
    def delta(x,y):return np.linalg.norm(x-y,axis=1).max()
    mins={}
    t=m.skin(m.interpolate(times[[low.argmin()]]))
    for part in m.parts:
        y=t[part['bone']][0,1]
        mins[part['name']]=float((part['v']@(y[:3]*1000)).min()+y[3])
    hit=min(mins,key=mins.get)
    mats=m.d['materials']
    data=dict(id=r['id'],sha=m.sha,tracks=len(tracks),mmDiff=trans,quaternionDiff=rot,
              minY=float(low.min()),minFrame=float(times[low.argmin()]),lowestPart=hit,
              minDoubleMm=mins[hit],below=ranges(low<-.001),standHeight=np.ptp(opened[:,1]),
              standY=opened[:,1].min(),radius=np.linalg.norm(first-C,axis=1).max(),
              hold=delta(opened,hold),closed=delta(first,last),triangles=sum(len(p['f']) for p in m.parts),
              pbr=[ma['name'] for ma in mats if 'metallicRoughnessTexture' in ma.get('pbrMetallicRoughness',{})],
              reference='NumPy float64',step=.05,samples=len(times),quarterMm=low[::5].round(6).tolist())
    print(r['id'],round(trans,7),round(rot,7),data['minFrame'],round(data['minY'],6),hit,round(data['standHeight'],3),flush=True)
    return data

if __name__=='__main__':
    out=OUT/'readback';out.mkdir(exist_ok=True)
    for r in json.loads((RES/'input.json').read_bytes())['units']:
        if len(sys.argv)>1 and r['id'] not in sys.argv[1:]:continue
        data=unit(r)
        (out/(r['id']+'.json')).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
