"""Rebuild the review VRMs and Unity motion, retaining the exact PhysX poses used."""
from guards import *
from stats5 import read as rows
import guard_hulls
import ride, floor_gpu
from supports import moderngl
PICK={n:tuple(new for unit,sign,old,new in read(OUT/'selection.json') if unit==n) for n in ('27','30')}

def selected(n):
    hs={h['id']:h for h in read(OUT/'Steer/hulls.json')['hulls']}
    poses={}
    for group in ['Steer','Approach']:
        f=RUN/group/'origins.bin'
        data=np.memmap(f,mode='r',dtype='<f4').reshape(-1,7)
        off=0
        for t in rows(OUT/group/'scan.csv'):
            hz=int(t['hz']);count=8*hz+hz//4
            key=t['id'];flag=t['direction']>0
            if key==n+'_A_3' and hz==360 and abs(t['friction']-.5)<1e-6 and t['profile']==PICK[n][int(not flag)]:
                poses[key+('_f' if flag else '_b')]=np.array(data[off:off+count])
            off+=count
        assert off==len(data)
    assert len(poses)==2
    np.savez_compressed(OUT/(n+'-reference.npz'),**poses)
    return hs,poses

def go():
    ctx=moderngl.create_standalone_context(require=430)


    ride.HERE=OUT
    ride.PICK.update({'27':3,'30':3})
    logs={}
    for n in ['27','30','11','273','280']:
        if n in PICK:
            hs,poses=selected(n)
        else:
            # The shared bake() expects a folder called Models under SRC.
            class Stage:
                def __truediv__(self,s):
                    assert s=='Models'
                    return OUT/'Sources'
            ride.SRC=Stage()
            ride.geometry=guard_hulls.geom
            hs={h['id']:h for h in read(OUT/'Support/hulls.json')['hulls']}
            poses=np.load(OUT/'Support/reference.npz')
        logs[n]=ride.bake(n,ctx,poses,hs)
    save(OUT/'bake.json',logs)
    ctx.release()

if __name__=='__main__':go()
