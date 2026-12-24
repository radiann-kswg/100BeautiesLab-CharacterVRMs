import sys,importlib;sys.path[:0]=['bl','bl/bi'];from model import *
u,f=sys.argv[1],int(sys.argv[2]);m=importlib.import_module('u'+u).U();m.members();D=m.D(f);co=[0,0,m.Z0];nm=lambda b:m.lab.get(b.rstrip('#'),b.rstrip('#'))[:18]
r=sorted([(round(float(np.linalg.norm(ap(D[b],t.reshape(-1,3))-co,axis=1).max()),1),nm(b),n[-14:]) for b,l in m.obj.items() for n,t in l if len(t)],reverse=True);sn={}
for a,b,n in r: sn.setdefault(b,a)
print('R>174.5:',[(b,a) for b,a in sn.items() if a>174.5])
E=np.abs(np.array([D[b]-np.eye(4) for b in m.obj])).max() if f==88 else 0;print('stand',E);m.cm();B=m.hits({b:np.eye(4) for b in m.obj},.3);h=m.hits(D,1.)
h=sorted([(round(v,1),nm(a),nm(b)) for (a,b),v in h.items() if v>B.get((a,b),0)+1],reverse=True);print(len(h),h[:int(sys.argv[3]) if len(sys.argv)>3 else 60])
