"""Projected smoothing. Accept a change only after checking both links."""
from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from rays import Test
from link import *
root=Path(sys.argv[sys.argv.index("--")+1])
test=Test(root)
src=root/"routes.json"
rows=json.loads(src.read_bytes())
wheels=len(rows)==37
def clear(a,b,r,ts):
    rays=np.empty((len(a),2,4),"f")
    rays[:,0,:3]=a
    rays[:,1,:3]=b
    rays[:,0,3]=r
    rays[:,1,3]=ts
    return test(rays)==0

keys=np.arange(103)
ids=[i for i,row in enumerate(rows) if len(row["points"][0])==3]
p=np.array([rows[i]["points"] for i in ids])
r=np.array([rows[i]["radius"] for i in ids])[:,None]
a,e,b=p[:,:,0],p[:,:,1],p[:,:,2]
minA=np.minimum(norm(a-e).min(1,keepdims=True),6*r+10.)
minB=np.minimum(norm(b-e).min(1,keepdims=True),6*r+10.)
def smooth(sigma):
    weights=np.exp(-.5*((keys[:,None]-keys[None])/sigma)**2)
    weights/=weights.sum(1)[:,None]
    base=(a+b)*.5
    new=base+weights@(e-base)
    # Maintain crest and endpoint support for the indexed hold.
    for j in range(102,0,-1):
        mask=(norm(a[:,j]-a[:,j-1])+norm(b[:,j]-b[:,j-1])<1e-4)
        new[mask,j-1]=new[mask,j]
    return new
def accept(new):
    da,db=new-a,new-b
    x,y=norm(da),norm(db)
    good=(x>12.6)&(y>12.6)&(dot(da,db)<.705*x*y)&(new[:,:,2]>r+.5)
    if not wheels:
        good&=(x>=minA)&(y>=minB)
    good[:,0]&=norm(new[:,0]-[0,0,174.7])<173.-r[:,0]
    ix,j=np.where(good)
    good[ix,j]=clear(a[ix,j],new[ix,j],r[ix,0],j)&clear(b[ix,j],new[ix,j],r[ix,0],j)
    for ii,idx in enumerate(ids):
        jj=np.where(good[ii])[0]
        if not len(jj):continue
        for base in (a,b):
            if wheels:
                mm=jj[jj>=92]
                good[ii,mm]&=wheel_free(base[ii,mm],new[ii,mm],r[ii,0])
            keep=[v for m,v in enumerate(rows) if m!=idx]
            good[ii,jj]&=against(keep,jj,base[ii,jj],new[ii,jj],r[ii,0])
        e[ii,good[ii]]=new[ii,good[ii]]
        rows[idx]["points"]=p[ii].tolist()

for sigma in [5,3,2.3,1.7,1.35,1.1,1.,.85,.8,.8,.7,.7]:
    accept(smooth(sigma))
src.write_text(json.dumps(rows),"utf8")
print("curves",len(ids),"max step",norm(np.diff(e,axis=1)).max(),flush=True)
