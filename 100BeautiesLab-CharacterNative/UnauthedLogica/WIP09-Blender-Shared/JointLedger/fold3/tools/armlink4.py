import sys;sys.argv=['x','none'];exec(open('bl/jnt/armlink3.py').read());RB=2.5;NPH=48
c=json.load(open('bl/jnt/armlink-local.json'))[0];L=tuple(c[1]);a=np.array(c[2]);b=np.array(c[3]);FR=list(range(1,89))
r=solve(a,b,L,FR);p=r[1];print('cost %.0f'%r[2],r[3]);print(names(a,b,L,p,FR))
E={};mxr=0;st=[]
for f,j in zip(FR,p):
    X,P=world(f);A_=ap(X[pa],a);B_=ap(P['breast strip'],b);e=elbows(A_,B_,L,P['breast strip'])[j];E[f]=(np.linalg.inv(P['breast strip'])@np.r_[e,1])[:3];st.append((f,np.linalg.norm(A_-B_)));
    if f==1: print('core radius of the joints',[round(float(np.linalg.norm(x-[0,0,175.])),1) for x in(A_,B_,e)])
d=[np.linalg.norm(E[f]-E[f-1]) for f in FR[1:]];print('elbow step (wing frame) max %.1f at %d'%(max(d),int(np.argmax(d))+2),'span %.0f-%.0f of %.0f'%(min(x for _,x in st),max(x for _,x in st),sum(L)))
json.dump(dict(L=L,arm=a.tolist(),wing=b.tolist(),E={f:e.tolist() for f,e in E.items()}),open('bl/jnt/armlink.json','w'))
# short things: where hip drive and axle are closest, back rail and collar rail distance to the frame, chain stub
from scipy.spatial import cKDTree
def near(P1,P2): d,i=cKDTree(P1).query(P2);j=d.argmin();return round(float(d[j]),1),P1[i[j]].round(1),P2[j].round(1)
import pickle as pk;LP=pk.load(open('bl/jnt/leg-t.3.pkl','rb'))['parts'];print({k:(v[0],np.asarray(v[1]).min(0).round(),np.asarray(v[1]).max(0).round()) for k,v in LP.items()})
fr=trimesh.sample.sample_surface(pc['frame'],80000,seed=0)[0]
for x,z in ((18,310),(18,326),(18,342)): print('back rail',(x,z),near(fr,np.c_[np.full(30,x),np.linspace(36,68,30),np.full(30,z)]))
for y in (-12,-4,4,12,20): print('collar rail',(28,y),near(fr,np.c_[np.full(30,28),np.full(30,y),np.linspace(346,404,30)]))
X,P=world(60);ch=surf(VV['Guide014'],tri('Guide014'),20000);cs=ap(np.linalg.inv(P['frame'])@X['Guide014'],ch);print('chain tucked, in frame coords',near(fr,cs))
q1=cs[cKDTree(fr).query(cs)[0]<7.5];print(len(q1),q1.min(0).round(),q1.max(0).round())
