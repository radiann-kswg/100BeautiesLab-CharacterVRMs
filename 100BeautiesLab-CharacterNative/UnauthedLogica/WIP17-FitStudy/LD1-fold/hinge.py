from sequence import *
from scipy.spatial import cKDTree
from collections import defaultdict
cloud=defaultdict(list)
for k,v,*_ in parts():
    if not k.startswith('Rail'):cloud[k].append(v)
cloud={k:np.unique(np.vstack(v).round(5),axis=0).astype(float) for k,v in cloud.items()}
def act(t,x):return x @ t[:3,:3].T+t[:3,3]

from scipy.spatial.transform import Slerp

modes=('ToGatling','ToTwin')
old={mode:pose(mode) for mode in modes}
def common_seams():
    # Pick the same two real attachment vertices in all three end poses.
    pairs=[]
    for link in links:
        a,b=link['pair']
        def stack(k):
            v=cloud[k]
            return np.column_stack([v]+[act(old[name][k][-1],v) for name in modes])
        A=stack(a); B=stack(b)
        ds,js=cKDTree(B).query(A)
        i=ds.argmin()
        pairs.append((a,b,cloud[a][i],cloud[b][js[i]]))
    return pairs
seams=common_seams()
frames=[1,36,52,67,83,105,120,145]
def ease(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)
def path(mode):
    p={k:v.copy() for k,v in old[mode].items()}
    # Keep the tray motion and the actual landing poses. Rotate each group
    # around its own centre, without the outward excursion of the r1 rails.
    for k,v in p.items():
        if k not in cloud or k in ('Core','BaseRail','SlideA','SlideB','Tray'):continue
        start,stop=next((s for prefix,s in [('Belt',(37,100)),('Shin',(38,97)),('GunGrip',(46,109)),('Hood',(44,102)),('Latch',(43,111))] if k.startswith(prefix)),(49,107))
        t=ease((np.arange(1,146)-start)/(stop-start))
        center=(cloud[k].min(0)+cloud[k].max(0))/2
        # Roll the four input ends with their parent, not as individual pieces.
        if k.startswith('Barrel'):
            group='GunSpin'+k[6]
            center=(cloud[group].min(0)+cloud[group].max(0))/2
        a,b=act(v[0],center),act(v[-1],center)
        rot=Slerp([0,1],Rotation.from_matrix(v[[0,-1],:3,:3]))(t).as_matrix()
        v[:,:3,:3]=rot
        v[:,:3,3]=a+(b-a)*t[:,None]-rot@center
    return p
def points(p,k,pt):
    return (p[k]@np.r_[pt,1])[:,:3]
def release(mode,frame,left,right):
    return float(ease((frame-120)/21)) if mode=='ToTwin' and left and right else 0.
def bridge(p,mode,f,left=True,right=True):
    # Four equal bars in each belt. A common pin until BOTH sockets confirm.
    anchors=[points(p,'Belt'+side,[s*.115,.56,.085])[f-1] for s,side in [(1,'L'),(-1,'R')]]
    center=np.mean(anchors,0)
    amount=release(mode,f,left,right)
    lines=[]
    for j,root in enumerate(anchors):
        d=center-root
        end=root+d*(1-amount)
        side='LR'[j]
        guide=p['Belt'+side][f-1,:3,:3]@np.array([0,0,-1.])
        n=unit(guide-unit(d)*np.dot(guide,unit(d)))
        h=np.linalg.norm(end-root)/4
        length=.129
        assert h<length
        elbow=n*np.sqrt(length**2-h**2)
        lines.append(np.array([root+(end-root)*i/4+(i%2)*elbow for i in range(5)]))
    return np.array(lines)
def stats(mode,p):
    rail={}
    for a,b,A,B in seams:
        d=np.linalg.norm(points(p,a,A)-points(p,b,B),axis=1)
        rail[a+'_'+b]=dict(pins_mm=np.round(np.array([A,B])*1000,3).tolist(),distance_range_mm=np.round([min(d)*1e3,max(d)*1e3],3).tolist())
    q=np.array([bridge(p,mode,f) for f in range(1,146)])
    err=np.max(np.abs(np.linalg.norm(np.diff(q,axis=2),axis=3)-.129))
    assert err<1e-7
    for flags in [(0,0),(0,1),(1,0)]:
        for f in range(120,146):
            b=bridge(p,mode,f,*flags)
            assert np.linalg.norm(b[0,-1]-b[1,-1])<1e-8
    def extent(tr):
        xs=[points(tr,k,cloud[k].mean(0))[61:73,0] for k in cloud if k.endswith(('L','R'))]
        return round(1e3*max(np.ptp(np.stack(xs),axis=0)),2)
    return dict(scope='kinematic drawing only; intersections unresolved, no VRM export',bridge_bar_mm=129,link_error_mm=float(err*1e3),
        one_or_no_hand_locked='held',common_pin_until=120 if mode=='ToTwin' else 145,old_group_span_mm=extent(old[mode]),new_group_span_mm=extent(p),hinges=rail,
        bridge_mm={str(f):np.round(q[f-1]*1e3,3).tolist() for f in frames})

def joint(study,p,a,b,A,B):
    aa,bb=points(p,a,A),points(p,b,B)
    d=bb-aa
    dist=np.linalg.norm(d,axis=1)
    length=dist.max()*.51
    u=d/dist[:,None]
    # Candidate axes for each pair of ears in the motion drawing.
    ref=np.array([1.,0,0]) if a.startswith(('Shin','GunGrip','Latch')) else np.array([0.,0,1])
    alt=np.array([0.,1,0])
    n=ref-u*(u@ref)[:,None]
    if np.min(np.linalg.norm(n,axis=1))<.1:
        n=alt-u*(u@alt)[:,None]
    n/=np.linalg.norm(n,axis=1)[:,None]
    elbow=.5*(aa+bb)+np.cross(n,u)*np.sqrt(length**2-(dist*.5)**2)[:,None]
    study['hinges'][a+'_'+b]['link_mm']=round(float(length*1e3),3)
    assert np.max(np.abs(np.linalg.norm(elbow-aa,axis=1)-length))<1e-7
    return aa,elbow,bb,n
def render(mode):
    twin=mode=='ToTwin'
    p=path(mode)
    s=stats(mode,p)
    bars=[joint(s,p,*seam) for seam in seams]
    W,H=2740,1840
    page=Image.new('RGB',(W,H),'white')
    g=ImageDraw.Draw(page)
    def text(x,y,t,size,c=ink,b=True):
        g.text((x,y),t,font=font(size,b),fill=c,anchor='lt')
    gold='#bb570c'
    text(50,38,'755IU   /   ЛД1     +     02   TWIN' if twin else '755IU   /   ЛД1     +     01   SINGLE',28,teal)
    text(50,96,'二丁へ　両手を固定してから分離' if twin else '単砲へ　腰帯の橋を固定',48)
    text(1290,54,'腰帯の橋',28,gold)
    text(1510,54,'つなぎと軸',28,teal)
    text(1760,54,'受け渡すコア',28,cool)
    text(2060,54,'動く装甲',28,'#98512d')
    text(2380,54,'イ ＋ A   /   24 fps',26)
    text(1290,112,'緑の丸は蝶番、濃紺の短線は軸の向き。橙の二重丸は中央の継手。',26,ink,False)
    steps=['腰帯の内側で左右をつなぐ','コアを使い手へ渡す','膝側から内へ畳む','隣の装甲を寄せて返す','覆いと握りを回す','左右を手の位置へ' if twin else '中央で向きをそろえる','両手を固定、中央は保持' if twin else '右手を固定、中央は保持','中央を外し、帯の裏へ戻す' if twin else '左右をつないだまま保持']
    for i,f in enumerate(frames):
        x=52+665*(i%4);y=195+750*(i//4)
        k=f-1
        fb.use()
        fb.clear(239/255,243/255,247/255,1.)
        for name,vao,col in assets:
            if name.startswith('Rail'):continue
            moving=np.max(np.abs(p[name][frames[max(0,i-1)]-1]-p[name][k]))>.0001
            if name in ('Core','BaseRail','SlideA','SlideB','Tray'):color=.44*col+[.16,.27,.52]
            elif moving:color=col*.64+[.345,.129,.044]
            else:color=col*.88+[.055,.072,.096]
            program['model'].write(p[name][k].T.astype('f').tobytes())
            program['rgb'].value=tuple(color)
            vao.render()
        ctx.copy_framebuffer(flat,fb)
        panel=Image.frombytes('RGB',flat.size,flat.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        dr=ImageDraw.Draw(panel)
        def pt(v):
            a,b=(view@np.r_[v,1])[:2]
            return round(canvas*(1+a)),round(canvas*(1-b))
        def dot(v,r,c):
            a,b=pt(v)
            dr.ellipse((a-r,b-r,a+r,b+r),fill=c,outline='white',width=3)
        def line(pts,c,w):
            dr.line([pt(v) for v in pts],'white',width=w+3)
            dr.line([pt(v) for v in pts],c,width=w)
        for a,e,b,n in bars:
            line([a[k],e[k],b[k]],teal,4)
            dot(e[k],10,teal)
            line([e[k]-.044*n[k],e[k]+.044*n[k]],ink,5)
        for h in bridge(p,mode,f):
            line(h,gold,11)
            for v in h:dot(v,11,gold)
            dot(h[-1],17,gold);dot(h[-1],8,ink)
        page.paste(panel.resize((canvas,canvas),Image.Resampling.LANCZOS),(x,y))
        text(x+16,y+17,'%02d'%(i+1),30)
        text(x+510,y+18,'F%03d'%f,26,teal)
        text(x+10,y+665,steps[i],29)
    g.line((54,1690,2687,1690),fill='#cad6e2',width=2)
    text(54,1726,'機構案',27,gold)
    text(207,1726,'実際の装甲にリンクの中心線を重ねた検討図。手と受け側は省略。青は受渡位置まで。軸受の厚み、干渉、収納先は未検証。',25,ink,False)
    text(54,1783,'WIP 17    /    '+mode+'   ·   RIGID PATH STUDY    /    145 FRAMES    /    1.88 m      +      F62–73   GROUP SPAN    %.0f → %.0f mm'%(s['old_group_span_mm'],s['new_group_span_mm']),20,teal)
    page.save(here/(mode+'-IA.png'),compress_level=4)
    return s
if __name__=='__main__':
    data={key:render(key) for key in modes}
    (here/'route-IA.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
