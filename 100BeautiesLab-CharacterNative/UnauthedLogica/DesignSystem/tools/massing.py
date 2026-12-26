# 武装姿27機の形の単調さと構えを、GPU で描いた法線・奥行きから数にする。python massing.py <出力フォルダー>（リポジトリの一番上で）
# 静止の姿だけ。数字は見直す候補を並べる材料で、合否ではない。武器らしさそのものは測れない。
import sys,json,struct,glob,os,numpy as np,moderngl
from scipy import ndimage as nd
from scipy.spatial import ConvexHull
from PIL import Image,ImageDraw,ImageFont
S,T,H=640,1280,400; ctx=moderngl.create_standalone_context()
tex=[ctx.texture((T,S),4,dtype='f4'),ctx.texture((T,S),1,dtype='f4')]; fb=ctx.framebuffer(tex,ctx.depth_renderbuffer((T,S)))
pr=ctx.program(vertex_shader='#version 330\nin vec3 p;in vec3 q;in float g;uniform vec2 s;flat out float w;out vec3 v;void main(){v=q;w=g;gl_Position=vec4(p.xy*s,p.z,1);}',
 fragment_shader='#version 330\nflat in float w;in vec3 v;layout(location=0)out vec4 c;layout(location=1)out float d;void main(){vec3 n=normalize(cross(dFdx(v),dFdy(v)));c=vec4(n,1+w);d=v.z;}')
def load(f):
    raw=open(f,'rb').read(); n=struct.unpack_from('<I',raw,12)[0]; d=json.loads(raw[20:20+n]); o=28+n
    def get(k):
        a=d['accessors'][k]; v=d['bufferViews'][a['bufferView']]; dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]); w={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        return np.frombuffer(raw,dt,a['count']*w,o+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
    J=[d['nodes'][j]['name'] for j in d['skins'][0]['joints']]
    c=json.load(open(f.replace('-WIP.vrm','-cycle.json'),encoding='utf8')); mv=set()
    for an in d.get('animations',[]):
        if 'Arms' in an['name']: mv|={d['nodes'][c2['target']['node']]['name'] for c2 in an['channels']}
    if not mv:
        t=c.get('tracks',[]); mv={x.get('name') or x.get('bone') or x.get('node') for x in t} if isinstance(t,list) else set(t)
    mv={x for x in mv if x not in('hips','spine','chest') and 'Wheel' not in x}  # 胴ごと揺れる動きと車輪は装備に数えない
    par={d['nodes'][k]['name']:nn['name'] for nn in d['nodes'] for k in nn.get('children',[])}
    def moving(x):
        while x:
            if x in mv: return True
            x=par.get(x)
        return False
    M=np.array([moving(x) for x in J],'f4'); P=[];G=[]
    for m in d['meshes']:
        for q in m['primitives']:
            i=get(q['indices'])[:,0]; a=q['attributes']; P.append(get(a['POSITION'])[i]); jj=get(a['JOINTS_0'])[i]; ww=get(a['WEIGHTS_0'])[i]; G.append(M[jj[np.arange(len(i)),ww.argmax(1)]])
    return np.vstack(P),np.concatenate(G),float(M.mean())
def draw(P,G,yaw,pitch=0,sel=None):
    h=np.ptp(P[:,1]); P=P-[(P[:,0].max()+P[:,0].min())/2,P[:,1].min()+h/2,(P[:,2].max()+P[:,2].min())/2]; P=P/h
    a,b=np.radians([yaw,pitch]); R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]); R=np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]])@R; Q=P@R.T
    if sel is not None: Q,G=Q[sel],G[sel]
    A=np.concatenate([np.c_[Q[:,:2],-Q[:,2:]/4],Q,G[:,None]],1).astype('f4'); vb=ctx.buffer(A.tobytes()); va=ctx.vertex_array(pr,[(vb,'3f 3f 1f','p','q','g')])
    fb.use(); ctx.enable(moderngl.DEPTH_TEST); fb.clear(); pr['s'].value=(2*H/T,2*H/S); va.render(); va.release(); vb.release()
    c=np.frombuffer(tex[0].read(),'f4').reshape(S,T,4)[::-1]; d=np.frombuffer(tex[1].read(),'f4').reshape(S,T)[::-1]; return c,d
def feats(c,d):
    m=c[...,3]>0; n=c[...,:3]; A=m.sum(); assert not(m[:,0].any() or m[:,-1].any() or m[0].any() or m[-1].any()),'見切れ'
    # 同じ平面が続く画素をつなぐ。奥行きは面の傾きから見込んだ値と比べる
    e=np.zeros_like(m); nz=np.where(np.abs(n[...,2:])<.05,.05,n[...,2:])
    for ax in(0,1):
        s=[slice(None)]*2; t=[slice(None)]*2; s[ax]=slice(1,None); t[ax]=slice(None,-1); s,t=tuple(s),tuple(t)
        slope=(n[t][...,0]/-nz[t][...,0] if ax else n[t][...,1]/nz[t][...,0])/H
        bad=((n[s]*n[t]).sum(-1)<.995)|(np.abs(d[s]-d[t]-slope)>.004+np.abs(slope)); e[s]|=bad
    lab,k=nd.label(m&~e); z=np.sort(np.bincount(lab.ravel())[1:])[::-1]/A
    ys,xs=np.nonzero(m); hu=ConvexHull(np.c_[xs,ys]).volume
    g=nd.gaussian_filter(m.astype('f4'),3); gy,gx=np.gradient(g); mag=np.hypot(gx,gy); w=mag>.03; an=np.degrees(np.arctan2(np.abs(gy),np.abs(gx)))
    return dict(big=float(z[:3].sum()),mid=float(z[(z<.05)&(z>.004)].sum()),solid=float(A/hu),diag=float(mag[w&(an>20)&(an<70)].sum()/mag[w].sum()))
def main(out):
    os.makedirs(out,exist_ok=True); R={}; sh=[]
    for f in sorted(glob.glob('Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/*/Armed/*/*.vrm')):
        u=os.path.basename(os.path.dirname(f)).replace('7274IS','').replace('755IU-',''); P,G,_=load(f); F=[]
        views=[(0,0),(90,0),(35,15)]
        for v in views:
            c,d=draw(P,G,*v); F.append(feats(c,d)); sh.append((u,c.copy()))
        r={k:round(float(np.mean([x[k] for x in F])),3) for k in F[0]}
        c,_=draw(P,G,90); m=c[...,3]>0; ys,xs=np.nonzero(m); h=ys.max()-ys.min(); up=xs[ys<ys.min()+h*.5].mean(); ft=xs[ys>ys.max()-h*.08]; r['lean']=round(float((up-(ft.max()+ft.min())/2)/h),3)
        k=np.repeat(G.reshape(-1,3).max(1)<.5,3); lost=[]
        for v in views[:2]:
            a=draw(P,G,*v)[0][...,3]>0
            h0=np.ptp(P[:,1]); b=draw(P,G,*v,sel=k)[0][...,3]>0; lost.append(1-b.sum()/a.sum())
        r['arms']=round(float(np.mean(lost)),3); R[u]=r
    assert len(R)==27
    K=list(R); z=lambda k:(lambda v:(v-v.mean())/v.std())(np.array([R[u][k] for u in K]))
    I=(z('big')+z('solid')-z('diag')-z('mid'))/4
    for u,i in zip(K,I): R[u]['index']=round(float(i),2)
    json.dump(R,open(f'{out}/massing.json','w',encoding='utf8',newline='\n'),ensure_ascii=False,indent=1)
    o=sorted(K,key=lambda u:-R[u]['index'])
    for u in o: print(f"{u:4}",*(f'{k}={v:.3f}' for k,v in R[u].items()))
    w=300; im=Image.new('RGB',(w*3*3,(w//2+26)*9),'white'); dr=ImageDraw.Draw(im); ft=ImageFont.truetype('C:/Windows/Fonts/meiryo.ttc',17); L=np.array([.4,.7,.6])/np.linalg.norm([.4,.7,.6])
    for i,u in enumerate(o):
        for j,(_,c) in enumerate(x for x in sh if x[0]==u):
            g=np.where(c[...,3]>0,60+170*np.abs(c[...,:3]@L),255)[...,None].repeat(3,-1); mm=c[...,3]>1.5; g[mm]=g[mm]*[1,.62,.35]
            x,y=i%3*w*3+j*w,i//3*(w//2+26); im.paste(Image.fromarray(g.astype('u1')).resize((w,w//2)),(x,y+26))
        dr.text((i%3*w*3+6,i//3*(w//2+26)+2),f"{u}　面 {R[u]['index']:+.2f}　装備 {R[u]['arms']*100:.0f}%",font=ft,fill=0)
    im.save(f'{out}/massing.png')
if __name__=='__main__': main(sys.argv[1])
