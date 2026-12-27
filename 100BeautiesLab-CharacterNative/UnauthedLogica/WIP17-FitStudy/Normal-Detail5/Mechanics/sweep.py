"""Explore rigid, reversible clearance strokes. Measurements include surrounding guides."""
from measure import *
def weight(f,t):
    f=np.minimum(f,206-f)
    a,b,c,d=t
    def shape(x):
        x=x.clip(0,1)
        return x**3*(10+x*(-15+x*6))
    return shape((f-a)/(b-a))*shape((d-f)/(d-c))

def subsets(n):
    both=lambda k:[[k+' '+side] for side in 'LR']
    lids=both('Lid')+[['Lid L2'],['Lid R2']]
    sides=both('Cheek')+both('Fore in')
    if n in ('27','280'):return [[f'Skirt {part} {side}' for part in ['shoe','car','arm']] for side in 'LR']+both('Skirt shoe')+both('Skirt arm')+sides+both('Chin')+[['Nape']]+lids+[['Rail mid']]
    return lids+sides+[['Nape'],['Rail mid']]+both('Hand slide')+([['Collar LH'],['Collar RH']] if n=='11' else [['Flank LF'],['Flank RF']] if n=='273' else both('Collar'))

class Sweep:
    def __init__(self,p,F):
        self.p=p;self.f=F
        self.M,self.ix,self.lo,self.hi=p.pose(F)
        self.world=p.m.world(p.m.interpolate(F))
    def near(self,moved,margin):
        self.moved=moved
        other=np.setdiff1d(np.arange(len(self.p.bones)),moved)
        a=self.lo[:,other,None,:]-self.hi[:,None,moved,:]-.001
        b=self.hi[:,other,None,:]-self.lo[:,None,moved,:]+.001
        ti,j,i=np.where(((a<=margin)&(b>=-margin)).all(axis=3))
        self.t=ti;self.i=moved[i];self.j=other[j]
        self.a=a[ti,j,i];self.b=b[ti,j,i]
        self.base=self.test(np.zeros((len(self.f),3)))
    def test(self,delta,abort=False):
        p=self.p
        hit=Counter();disp=delta[self.t]
        use=np.flatnonzero(((self.a<=disp)&(self.b>=disp)).all(axis=1))
        old=-1;cache={}
        for k in use:
            t,i,j=self.t[k],self.i[k],self.j[k]
            if old!=t:cache={};old=t
            if i not in cache:
                mat=self.M[t,self.ix[i]].copy();mat[:3,3]+=delta[t]
                cache[i]=p.at(i,mat)
            if j not in cache:cache[j]=p.at(j,self.M[t,self.ix[j]])
            if fcl.collide(cache[i],cache[j],p.req,fcl.CollisionResult()):
                hit[i,j]+=1
                if abort and hit[i,j]>self.base[i,j]:return None
        return hit
    def search(self,node,moved):
        self.near(moved,12.1)
        trans=self.world[self.p.m.parent[node]][:,:3,:3]
        if not self.base:return []
        candidates=[]
        for wd in [[1,12,65,86],[1,7,18,29],[6,20,40,58],[20,37,58,78],[3,10,32,50],[33,48,62,82],[1,5,8,15]]:
            w=weight(self.f,wd)
            for axis in range(3):
                for step in [4,-4,9,-9,1.5,-1.5]:
                    shift=step*w[:,None]*trans[:,:,axis]
                    if (self.lo[:,moved,1].min(axis=1)+shift[:,1]<-.01).any():
                        if (shift[:,1]<-.005).any():continue
                    hit=self.test(shift,True)
                    if hit is None:continue
                    gain=sum(self.base.values())-sum(hit.values())
                    elim=len(self.base)-len(hit)
                    if gain>0:
                        candidates.append((gain+5*elim,gain,elim,wd,(np.eye(3)[axis]*step).tolist()))
        return sorted(candidates,reverse=True)
def search(n):
    p=Parts(Rig(path(n,MODELS)))
    trial=Sweep(p,np.arange(1.,89.,2))
    plans=[];start=time.time()
    for names in subsets(n)+[[a+' '+s] for a in ['Gate','Fgate','Door A','Door sleeve'] for s in 'LR']:
        if not all((p.m.ids.get(name),'translation') in p.m.raw for name in names):continue
        nodes=[p.m.ids[name] for name in names]
        if len({p.m.parent[j] for j in nodes})!=1:continue
        moved=np.unique(np.concatenate([p.group(j) for j in nodes]))
        if not 0<len(moved)<=20:continue
        c=trial.search(nodes[0],moved)
        print(n,names,len(moved),len(c),c[:1],round(time.time()-start,2),flush=True)
        plans.append([names,c])
        dump(TMP/(n+'-ideas.json'),plans)
if __name__=='__main__':
    for n in sys.argv[1:] or IDS:search(n)