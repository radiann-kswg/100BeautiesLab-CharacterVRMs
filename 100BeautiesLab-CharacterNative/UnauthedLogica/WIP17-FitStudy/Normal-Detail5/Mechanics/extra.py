"""Follow-up with direction refitted to both hull reductions, 27 and 30 only."""
from drive import *
import hulls
def oriented(n,phi,tilt):
    m=RigidCore(n,WORK/'Models')
    a=read(WORK.parent/f'support-{n}.json')
    h=hulls.reduce(m,dict(phi=phi,CG=a['center'],mass=masses[n],maxRadius=np.linalg.norm(m.P-C,axis=1).max()))[-1]
    b=alternate(m,h)
    for model in (h,b):
        model['id']+=f'@{phi}'
        model['initialBankDeg']=tilt
        if tilt:
            for key in ('cg','xyz'):
                model[key]=R.from_euler('x',tilt,degrees=True).apply(np.reshape(model[key],(-1,3))).ravel().tolist()
    return [h,b]
if __name__=='__main__':
    out=oriented('27',84,0)+oriented('27',90,0)+oriented('30',80.5,.8)+oriented('30',90,0)
    dump(WORK/'Physics/extra.json',dict(hulls=out))
