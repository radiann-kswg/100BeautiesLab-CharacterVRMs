"""Analyse existing Play Mode PNGs. All pixel comparisons use original RGB values."""
from verify import U,np,json,sha,shared_frames
from PIL import Image
import argparse

def pixels(file):
    with Image.open(file) as f:
        assert f.size==(1680,1260) and f.mode=='RGB'
        return np.asarray(f)

def metrics(a,b):
    def mask(x):
        return (x[:,:,0]!=186)|(x[:,:,1]!=201)|(x[:,:,2]!=217)
    m,n=mask(a),mask(b)
    diff=np.maximum.reduce([abs(a[:,:,j].astype('i2')-b[:,:,j]) for j in range(3)])
    return dict(foreground=int((m|n).sum()),changed=int((diff>0).sum()),over16=int((diff>16).sum()),
                max_channel=int(diff.max()),mask_difference=int((m^n).sum()),
                newly_clear=int((m&~n).sum()),newly_filled=int((~m&n).sum()))

def near(a,b):
    # Fixed central box. Only the ball is inside for the four close views.
    x,y=a[520:1030,560:1120],b[520:1030,560:1120]
    stats=metrics(x,y)
    boxes=[]
    for z in (x,y):
        m=np.any(z!=[186,201,217],axis=2)
        iy,ix=np.nonzero(m)
        assert ix.min()>0 and ix.max()<m.shape[1]-1 and iy.min()>0 and iy.max()<m.shape[0]-1
        boxes.append([int(ix.min()+560),int(iy.min()+520),int(ix.max()+560),int(iy.max()+520)])
    stats['bounds']=boxes
    stats['over16_pct']=100*stats['over16']/stats['foreground']
    return stats

def run(k):
    before,after=U/'smooth',U/'lite'
    pairs=shared_frames(k)
    results={}
    for name in pairs:
        a,b=pixels(before/name),pixels(after/name)
        results[name]=metrics(a,b)
    detail={}
    for root in (before,after):
        equal={}
        for i,j in [('000','804'),('266','538'),('281','523'),('296','508'),('299-core','505-core'),('300-core','504-core'),('334','470')]:
            equal[i+'-'+j]=sha(root/f'{k}-{i}.png')==sha(root/f'{k}-{j}.png')
        detail[root.name]=dict(reverse_equal=equal,enter=near(pixels(root/f'{k}-299-core.png'),pixels(root/f'{k}-300-core.png')),
                            leave=near(pixels(root/f'{k}-504-core.png'),pixels(root/f'{k}-505-core.png')))
    for frame in ['299-core','300-core','504-core','505-core']:
        detail[frame]=near(pixels(before/f'{k}-{frame}.png'),pixels(after/f'{k}-{frame}.png'))
    return dict(detail=detail,comparison=results)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',nargs='+',default=['4030','4052'])
    print(json.dumps({k:run(k) for k in parser.parse_args().model},indent=2))
