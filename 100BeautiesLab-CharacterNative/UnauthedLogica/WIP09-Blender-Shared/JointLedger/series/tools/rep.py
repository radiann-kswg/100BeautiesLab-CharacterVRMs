# rep.py <unit>: core pose / standing pose: radius, floor, clashes that the standing pose does not have
import sys,importlib;sys.path[:0]=['bl','bl/bi'];from model import *
u=sys.argv[1];m=importlib.import_module('u'+u).U();m.members();m.cm();nm=lambda b:m.lab.get(b.rstrip('#'),b.rstrip('#'))[:15]+('#' if b[-1]=='#' else '')
D,lo=m.world(1);core=[0,0,175-m.tz];R=sorted([(round(float(np.linalg.norm(ap(D[b],t.reshape(-1,3))-core,axis=1).max()),1),nm(b),n[-14:]) for b,l in m.obj.items() for n,t in l],reverse=True)
print('core radius',R[0][0],'floor',round(float(lo+m.tz),1),'over 175.5:',[r for r in R if r[0]>175.5][:14]);print('miss',[nm(b) for b in getattr(m,'miss',[])])
B=m.hits(m.D(88),.3);per=collections.defaultdict(lambda:[0,0.,99,0]);n=int(sys.argv[2]) if len(sys.argv)>2 else 30
for f in range(1,89,3):
    h={k:v for k,v in m.hits(m.D(f),1.).items() if v>B.get(k,0)+1.}
    for (a,b),v in h.items(): q=per[tuple(sorted((nm(a),nm(b))))];q[0]+=1;q[1]=max(q[1],v);q[2]=min(q[2],f);q[3]=max(q[3],f)
for tt,sel in (('ARMOUR',lambda k:'#' not in k[0]+k[1]),('MEMBERS',lambda k:'#' in k[0]+k[1])):
    q_={k:v for k,v in per.items() if sel(k)};print(tt,'pairs',len(q_),'pair-frames',sum(q[0] for q in q_.values()))
    for k,q in sorted(q_.items(),key=lambda x:-x[1][0]*x[1][1])[:n]: print('  %-16s %-16s n%d max %.1f f%d-%d'%(*k,q[0],q[1],q[2],q[3]))
