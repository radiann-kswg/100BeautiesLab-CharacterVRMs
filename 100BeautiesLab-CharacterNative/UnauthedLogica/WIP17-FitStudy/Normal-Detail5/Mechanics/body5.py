"""Generate the same 80/120-point PhysX reductions as the normal-16 trials."""
from measure import *
import importlib.util
team=WORK.parents[1]/'Normal-Detail16/Mechanics'
sys.path.insert(0,str(team))
import hulls
from scipy.spatial import ConvexHull
class RigidCore:
    def __init__(self,n,root):
        self.n=n;self.path=path(n,root)
        self.rig=Rig(self.path)
        self.P=self.rig.hull(self.rig.skin({k:v[:1] for k,v in self.rig.raw.items()}),0)
    def points(self,f):assert f==1;return self.P
masses={'11':18,'273':18,'30':19,'27':18,'280':17}
def make(root,out):
    allh=[]
    for n in IDS:
        m=RigidCore(n,root)
        a=read(WORK.parent/f'support-{n}.json')
        if root!=MODELS:
            original=RigidCore(n,MODELS)
            assert np.array_equal(m.P,original.P)
        mass=masses[n]
        row=dict(phi=a['yaw'],CG=a['center'],mass=mass,maxRadius=np.linalg.norm(m.P-C,axis=1).max())
        # Retain the short oscillation's axis for the baseline. Also examine other headings.
        H=hulls.reduce(m,row)
        allh.extend(H)
        print(n,m.rig.sha[:12],row['phi'],round(H[-1]['err'],3),flush=True)
    dump(out/'hulls.json',dict(hulls=allh))
if __name__=='__main__':
    if '--base' in sys.argv:make(MODELS,TMP/'Pilot')
    else:make(WORK/'Models',WORK/'Physics')
