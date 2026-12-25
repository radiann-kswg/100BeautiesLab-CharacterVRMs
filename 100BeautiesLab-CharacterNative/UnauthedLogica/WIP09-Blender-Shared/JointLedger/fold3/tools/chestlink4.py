import sys
src=open('bl/jnt/chestlink.py').read().split("if __name__=='__main__':")[0];sys.argv=['x','none'];exec(src);NPH=48
c=json.load(open('bl/jnt/chestlink-local.json'))[0];L=tuple(c[1]);a=np.array(c[2]);b=np.array(c[3]);FR=list(range(1,89));r=solve2(a,b,L,FR);p=r[1];print('cost %.0f'%r[2],r[3]);E={};
for f,j in zip(FR,p):
    X,P=world(f);A_=ap(P['breast'],a);B_=ap(P['frame'],b);e=elbows(A_,B_,L,P['frame'])[j];E[f]=(np.linalg.inv(P['frame'])@np.r_[e,1])[:3]
    if f==1: print('core radius of the joints',[round(float(np.linalg.norm(x-[0,0,175.])),1) for x in(A_,B_,e)])
d=[np.linalg.norm(E[f]-E[f-1]) for f in FR[1:]];print('elbow step max %.1f at %d'%(max(d),int(np.argmax(d))+2))
json.dump(dict(L=L,arm=a.tolist(),base=b.tolist(),E={f:e.tolist() for f,e in E.items()}),open('bl/jnt/chestlink.json','w'))
