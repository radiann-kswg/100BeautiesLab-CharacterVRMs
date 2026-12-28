"""書き出した VRM を読み戻して撮る。照明と読み込みは Dock90-181-182-Boom/tools/shoot.py をそのまま使い、カメラだけ替える。
blender -b --factory-startup -P shoot.py -- <LE2|LR1|LR3> <出力の頭> <幅> <高さ> <samples> <film|front|side|rear|top> <F,F,.. または a-b>"""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
i=sys.argv.index('--')+1;unit=sys.argv.pop(i);sys.argv[i]=str(Path(sys.argv[i]).resolve())
name=f'755IU-{unit}-LD1-Docked';ref=base.parent/'Dock90-181-182-Boom/tools/shoot.py'
t=ref.read_text(encoding='utf8')
def sub(a,b):
    global t
    assert t.count(a)==1,a;t=t.replace(a,b)
sub("src=Path(__file__).resolve().parent.parent/'7274IS181-182-Docked-WIP.vrm'",f"src=Path({str(base/name/(name+'-WIP.vrm'))!r})")
sub("primitive_plane_add(size=200)","primitive_plane_add(size=200,location=(0,0,-.0001))")   # 台の底と床が同じ面にならないように 0.1 mm 下げる
sub("VIEW={","VIEW={'film':None,")
sub(",'film':((1,-.62,.36),(0,.60,.78),3.3)","")
sub("dr,fo,sc=VIEW[view]","""VIEW.update(front=((.62,-1,.34),(0,-.36,.80),3.2),side=((1,-.06,.10),(0,-.36,.80),3.1),rear=((-.75,1,.42),(0,-.24,.70),3.6),top=((0,-.02,1),(0,-.42,.8),4.3))
dr,fo,sc=VIEW['front' if view=='film' else view]""")
sub("for f in fs:","""NF=max(map(len,tr.values()))
def pose(f):
    W={}
    for j in sk['joints']:
        t=tr[j,'translation'][f-1] if (j,'translation') in tr else nodes[j]['translation'];r=tr[j,'rotation'][f-1] if (j,'rotation') in tr else (0,0,0,1)
        W[j]=(W[par[j]] if j in par else M.Identity(4))@M.LocRotScale(V([float(v) for v in t]),Q((float(r[3]),*map(float,r[:3]))),None)
    return W
if view=='film':
    # 全部の部品の箱が画面に入る中心と幅を先に測り、前後 1 秒でならす。向きは受け渡しは横後ろから、握る所は前から
    corner=[]
    for o,j in obs:
        a=np.array([c[:] for c in o.bound_box]);corner.append((j,np.c_[a,np.ones(8)]))
    ks=range(1,NF+1,4);az=[];cen=[];wid=[]
    for f in ks:
        W=pose(f);pt=np.vstack([(p@np.array(C@W[j]@ib[j]@C.transposed()).T)[:,:3] for j,p in corner])
        u=min(1,max(0,(f-150)/130));u=u*u*(3-2*u);d_=V((1.0,.25-.95*u,.42-.10*u));q_=d_.to_track_quat('Z','Y')
        R=np.array(q_.to_matrix());s_=pt@R;lo,hi=s_.min(0),s_.max(0);az.append(d_);cen.append(R[:,:2]@((lo+hi)/2)[:2]);wid.append(max((hi-lo)[0],(hi-lo)[1]*s_ratio)*1.12)
    g=np.exp(-.5*(np.arange(-12,13)/5)**2);g/=g.sum();sm=lambda a:np.array([np.convolve(np.pad(np.array(a)[:,k],12,'edge'),g,'valid') for k in range(np.array(a).shape[1])]).T
    az=sm([v[:] for v in az]);cen=sm(cen);wid=sm([[w] for w in wid])[:,0]
for f in fs:
    if view=='film':
        k=(f-1)/4;at=lambda a:np.array([np.interp(k,range(len(a)),a[:,c]) for c in range(a.shape[1])])
        q=V(at(az)).to_track_quat('Z','Y');cam.location=V(at(cen))+q@V((0,0,12));cam.rotation_euler=q.to_euler();cam.data.ortho_scale=float(np.interp(k,range(len(wid)),wid))""")
sub("s.render.resolution_percentage=100","s.render.resolution_percentage=100;s_ratio=int(w)/int(h)")
exec(compile(t,str(ref),'exec'))
