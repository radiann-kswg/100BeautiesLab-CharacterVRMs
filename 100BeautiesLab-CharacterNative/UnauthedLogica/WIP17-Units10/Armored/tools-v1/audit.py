"""Read back the motion timing and file identities for one completed candidate."""
import sys, json, hashlib, math
from pathlib import Path
from PIL import Image
unit=sys.argv[-1]
assert unit in ('82','89','189')
base=Path(__file__).resolve().parent
tag='7274IS'+unit
folder=(base.parents[4]/'.cache/units10/armed-v1'/unit/'candidate' if 'trial' in sys.argv else base.parent)/tag
def load(file):
    return json.loads((folder/file).read_text(encoding='utf8'))
report=load('check.json')
for p in folder.glob(tag+'-Armored-*'):
    assert hashlib.sha256(p.read_bytes()).hexdigest()==report['sha256'][p.name]
assert len(list(folder.iterdir()))==7
with Image.open(folder/'preview.png') as im:
    im.load()
    assert im.size==(3556,1180)
assert report['reimport']['version']=='1.0' and report['reimport']['humanoid']==19
assert not report['sweep']['door_hit_indices'] and not report['armor_issues']
assert min(report['sweep']['radius_margin_lower_mm'].values())>=1
for clip,data in report['motion'].items():
    assert all(not p and not t for p,t in data['intersections_by_frame'])
    assert data['end_delta_mm']==data.get('hold_delta_mm',0)==data.get('reverse_delta_mm',0)==0
    assert all(max(map(abs,row))<.001 for row in data['foot_min_z_mm_by_frame'])
cycle=load(tag+'-Armored-cycle.json')
curves={}
for track in cycle['tracks']:
    v=track['data']
    stride=4 if track['rotation'] else 3
    assert len(v)==96*stride
    if stride==4:
        seq=[abs(math.degrees(2*math.atan2(v[i],v[i+3]))) for i in range(0,len(v),4)]
    else:
        seq=[1000*math.dist(v[:3],v[i:i+3]) for i in range(0,len(v),3)]
    curves[track['bone']]=seq
peaks={k:v.index(max(v))+1 for k,v in curves.items()}
if unit=='82':
    assert [peaks[k] for k in ('Low','Carry','High','leftLowerArm')]==[7,33,40,69]
if unit=='89':
    for j in range(16):
        k='Port%02d'%j
        assert peaks[k]==3+6*j and abs(max(curves[k])-15)<.001
        assert all(i//6==j for i,x in enumerate(curves[k]) if x>.001)
if unit=='189':
    for j,rest in enumerate([38,77,38,0]):
        gate=curves['Gate'+str(j)]
        # Absolute angle about Blender X from the signed Unity track.
        q=next(t['data'] for t in cycle['tracks'] if t['bone']=='Gate'+str(j))
        angle=[rest+math.degrees(2*math.atan2(q[i],q[i+3])) for i in range(0,len(q),4)]
        stroke=curves['Row'+str(j)]
        assert all(abs(a-77)<.001 for a,d in zip(angle,stroke) if d>.001)
        assert abs(max(stroke)-15)<.001 and peaks['Row'+str(j)]==24*j+8
        assert all(abs(angle[24*j+i]-a)<.001 for i,a in [(4,77),(14,38),(19,0)])
print(tag,peaks)
