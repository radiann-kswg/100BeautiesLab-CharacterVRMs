# quick picture of the model itself (no .blend): qv.py <unit> <out.png> <frames> [hide,comma] ; depth-buffered points of the surfaces, flat shaded, coloured by body group
import sys,importlib;sys.path[:0]=['bl','bl/bi'];from model import *
from PIL import Image,ImageDraw
u,out,fr=sys.argv[1:4];hide=[x for x in(sys.argv[4].split(',') if len(sys.argv)>4 else []) if x];m=importlib.import_module('u'+u).U();m.members();N=440;sc=float(sys.argv[5]) if len(sys.argv)>5 else 1.05
views=[(-35,20),(0,5),(90,5),(145,25),(0,-75)];pal=np.array([[230,228,220],[70,80,100],[230,120,60],[90,190,210],[200,90,120],[120,170,90],[150,120,200],[220,190,90]],float);rng=np.random.default_rng(0);PT=[]
for b,l in m.obj.items():
    lb=m.lab.get(b,b)
    if any(h in lb for h in hide) or not l: continue
    t=np.vstack([x for _,x in l if len(x)] or [np.zeros((0,3,3))])
    if not len(t): continue
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);A=np.linalg.norm(n,axis=1);n=n/(A[:,None]+1e-9);k=max(300,int(A.sum()/2*1.6*sc*sc));i=rng.choice(len(t),k,p=A/A.sum());r=rng.random((k,2));s_=np.sqrt(r[:,:1]);p=t[i,0]*(1-s_)+t[i,1]*(s_*(1-r[:,1:]))+t[i,2]*(s_*r[:,1:]);c=pal[7] if lb.startswith(('Bar','hip beam','Ring')) else pal[1] if any(x in lb for x in('frame','Low','hip','G','cuff','shoe','collar','neck')) else pal[2] if 'alf' in lb else pal[3] if any(x in lb for x in('pod','no','Sleeve')) and 'Seat' not in lb else pal[4] if any(x in lb for x in('Cheek','Chin','Seat no')) else pal[5] if 'ack' in lb else pal[6] if any(x in lb for x in('fore','elb','pin')) else pal[0];PT.append((b,p,n[i],c))
fs=[int(x) for x in fr.split(',')];W=Image.new('RGB',(N*len(views),N*len(fs)))
for j,f in enumerate(fs):
    D=m.D(f);Q=np.vstack([ap(D[b],p) for b,p,_,_ in PT]);NN=np.vstack([n@D[b][:3,:3].T for b,_,n,_ in PT]);C=np.vstack([np.tile(c,(len(p),1)) for b,p,_,c in PT]);Q=Q-[0,0,m.Z0 if f<45 else (Q[:,2].min()+Q[:,2].max())/2]
    for i,(az,el) in enumerate(views):
        a,e=np.radians([az,el]);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]);r=np.array([np.cos(a),np.sin(a),0]);up=np.cross(d,-r)*-1;up=np.cross(d,r);x=(N/2+Q@r*sc).astype(int);y=(N/2-Q@up*sc).astype(int);z=Q@d;o=(x>=0)&(x<N)&(y>=0)&(y<N);img=np.full((N,N,3),40.);l=np.abs(NN@d)*.6+.4*np.clip(np.abs(NN@np.array([.3,-.5,.8])),0,1);k=np.argsort(z[o]);img[y[o][k],x[o][k]]=(C*l[:,None])[o][k];im=Image.fromarray(img.clip(0,255).astype('uint8'));dr=ImageDraw.Draw(im)
        if f<45: R=174*sc;dr.ellipse((N/2-R,N/2-R,N/2+R,N/2+R),outline=(255,255,0))
        dr.text((5,5),'f%d'%f,fill=(255,255,255));W.paste(im,(i*N,j*N))
W.save(out)
