"""Read the seven closed cubic contours, in original image coordinates."""
from pathlib import Path
import re,sys,xml.etree.ElementTree as ET
import numpy as np
root = Path(__file__).resolve().parent
master = root / 'LogicheskiyRomantica_Industry.svg'
# No reflected or rescaled variant. Use this same outline for every size.
sys.path.insert(0, str(root.parents[3]/'.cache/7274-design10/_lib'))
import shapely as sh

def read(path):
    for el in ET.parse(path).getroot().findall('{*}path'):
        commands = re.findall(r'([MLCZ])([^MLCZ]*)',el.get('d'))
        assert commands[0][0]=='M' and commands[-1][0]=='Z'
        yield el.get('id'),[(code,np.fromstring(values.strip(),sep=' ').reshape(-1,2)) for code,values in commands[:-1]]

def polygon(commands, tol=.22):
    path=[]
    def bez(a,b,c,d):
        # Distance of each handle to the chord. Bound the subdivision error.
        s=d-a
        l=np.linalg.norm(s)
        if l and max(abs((v-a)@[-s[1],s[0]]) for v in (b,c)) <= tol*l:
            path.append(d)
            return
        p,q,r=(a+b)/2,(b+c)/2,(c+d)/2
        x,y=(p+q)/2,(q+r)/2
        m=(x+y)/2
        bez(a,p,x,m)
        bez(m,y,r,d)
    for op,pts in commands:
        if op=='C':
            bez(path[-1],*pts)
        else:
            path.append(pts[0])
    g=sh.Polygon(path)
    assert g.is_valid,sh.is_valid_reason(g)
    return g
def contours(path,tol=.22):
    g=sh.MultiPolygon([polygon(c,tol) for name,c in read(path)])
    assert len(g.geoms)==7 and g.is_valid
    return g

if __name__=='__main__':
    import hashlib,json
    from PIL import Image
    import scipy.ndimage as nd
    src=Path(sys.argv[1])
    a=np.asarray(Image.open(src))[:,:,3]
    ink=a>=128
    assert nd.label(ink)[1]==7 and nd.label(~ink)[1]==1
    p=np.pad(ink.astype(int),1)
    edges=int(np.abs(np.diff(p,axis=0)).sum()+np.abs(np.diff(p,axis=1)).sum())
    y,x=np.mgrid[:512,:512]+.5
    results={'source':src.name,'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),
        'alpha_cutoff':128,'pixel_perimeter_steps':edges,'files':{}}
    for file in [master]:
        assert file.is_file()
        g=contours(file,.015)
        mask=sh.contains_xy(g,x,y)
        assert nd.label(mask)[1]==7 and nd.label(~mask)[1]==1
        iou=(ink&mask).sum()/(ink|mask).sum()
        gap=min(a.distance(b) for j,a in enumerate(g.geoms) for b in list(g.geoms)[:j])
        results['files'][file.name]=dict(loops=len(g.geoms),
           anchors=sum(len(c)-int(np.array_equal(c[-1][1][-1],c[0][1][0])) for _,c in read(file)),
           IoU=round(float(iou),6),area_ratio=round(float(mask.sum()/ink.sum()),5),
           min_gap_px=round(gap,3),width_px=round(g.bounds[2]-g.bounds[0],3))
    txt=json.dumps(results,indent=2)
    print(txt)
    (root/'vector-check.json').write_text(txt+'\n',encoding='utf8')
