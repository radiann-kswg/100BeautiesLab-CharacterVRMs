"""Audit the Unity CSV and assemble a compact index of Play Mode captures."""
from pathlib import Path
import sys,json,hashlib,csv
import numpy as np
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parent
p=Path(sys.argv[1]);src=Path((p/'location.txt').read_text(encoding='utf8'))
report=[];manifest=(p/'inputs.json').read_bytes()
shots=[(0,'STOWED'),(102,'TRAY'),(150,'TRANSFER'),(198,'LOWER'),(217,'OPEN'),(245,'DEPLOY'),(285,'NORMAL'),(383,'FOLD'),(402,'CLOSE'),(450,'LIFT'),(498,'RETURN'),(600,'STOWED')]
def read(f):return np.loadtxt(f,delimiter=',',skiprows=1)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def stats(a):
    return dict(samples=len(a),mm=float(a[:,2].max()),deg=float(a[:,4].max()),mismatches=int(sum(a[:,6]!=0)))
for it in json.loads(manifest)['items']:
    k=it['id'];f=p/(k+'.csv')
    assert sha(src/it['file'])==it['sha']
    a=read(f);ref=read(src/(k+'-poses.csv'))
    assert a.shape==(601+it['extra'],20) and np.isfinite(a).all()
    assert np.array_equal(a[:,0],np.arange(len(a)))
    assert np.max(abs(a[:601,1]-np.arange(601)/24))<.000005
    xyz=a[:601,7:]
    err=float(abs(xyz-ref[:,2:15]).max())
    rev=float(abs(xyz-xyz[::-1]).max())
    seat=float(abs(a[:,8]-a[:,9]).max())
    result=dict(id=k,grid=stats(a[:601]),extra=stats(a[601:]),pose_mm=err,support_mm=seat,reverse_mm=rev,csv=sha(f))
    print(k,result,flush=True)
    report.append(result)
    if len(sys.argv)>2 and sys.argv[2]=='--native':continue
    board=Image.new('RGB',(1440,3*300),(24,31,44));d=ImageDraw.Draw(board)
    for i,(j,title) in enumerate(shots):
        x=(i%4)*360;y=(i//4)*300
        img=Image.open(p/f'{k}-{j:03d}.png').convert('RGB')
        assert img.size==(960,720) and np.asarray(img).std()>7
        board.paste(img.resize((358,268),Image.Resampling.LANCZOS),(x,y))
        d.text((x+9,y+275),f'72TS{k}   F{j:03d}   {title}',font=ImageFont.load_default(size=15),fill=(232,238,242))
    board.save(p/(k+'-sequence.jpg'),quality=93,subsampling=0)
    if any(a[:,6]):
        for row in sorted(a,key=lambda x:(-x[4],-x[2]))[:3]:print(row[:7])
    if len(sys.argv)>2 and sys.argv[2]=='--save':
        assert not any(a[:,6]) and max(rev,seat,err)<.01
        (out/(k+'.csv')).write_bytes(f.read_bytes())
        (out/(k+'-sequence.jpg')).write_bytes((p/(k+'-sequence.jpg')).read_bytes())
if len(sys.argv)>2 and sys.argv[2]=='--native':
    (out/'native.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
if len(sys.argv)>2 and sys.argv[2]=='--save':
    (out/'inputs.json').write_bytes(manifest)
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
