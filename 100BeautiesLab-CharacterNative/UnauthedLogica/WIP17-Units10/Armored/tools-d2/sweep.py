"""Densely sample travel, independent of 24 fps. Use mm for the BVHs."""
from source import *

def sweeps(g,rv,gv,radius,guest_radius):
    def tree(v,f):
        return BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
    def build(keys):
        return [tree(g[k].v,g[k].f) for k in keys]
    def overlaps(k,v,obstacles):
        t=tree(v,g[k].f)
        return any(t.overlap(ob) for ob in obstacles)
    def path(start,r,delta,obstacles):
        count=int(abs(delta)*2)+1
        mm=min(t.find_nearest(start+[0,y,0])[3] for y in np.linspace(0,delta,count) for t in obstacles)
        return dict(samples=count,step_mm=.5,margin_lower_mm=mm-r-.25)
    out={}
    front={'Hatch','Shutter'}&set(g)
    rear={'DoorL','DoorR'}
    for back in (False,True):
        moving=rear if back else front|{'HatchGuide'}
        fixed=set(g)-moving
        fixed_trees=build(fixed)
        bad=[]
        if not back:
            p=np.array([0,-266,1136])
            shift=[0,-116,0]
            for u in range(117):
                if any(overlaps(k,g[k].v-[0,u,0],fixed_trees) for k in moving):bad.append(['slide',u])
            guide=tree(g['HatchGuide'].v+shift,g['HatchGuide'].f)
            obstacles=fixed_trees+[guide]
            for j in range(361):
                q=np.array(M.Rotation(rad(-j*.25),3,'X'))
                turned={k:(g[k].v-p)@q.T+p+shift for k in front}
                if any(overlaps(k,v,obstacles) for k,v in turned.items()):bad.append(['angle',j*.25])
            opened=[tree(v,g[k].f) for k,v in turned.items()]+[guide]
            start,r,travel=center,radius,-552
            label='front'
            points=rv
            seat='Tray'
            samples=477
        else:
            for j in range(269):
                doors={k:g[k].v+[i*max(0,j-69),min(j,69),0] for i,k in [(-1,'DoorR'),(1,'DoorL')]}
                if any(overlaps(k,v,fixed_trees) for k,v in doors.items()):bad.append(['travel',j])
                assert doors['DoorR'][:,0].max()<doors['DoorL'][:,0].min()
            opened=[tree(v,g[k].f) for k,v in doors.items()]
            start,r,travel=guest,guest_radius,534
            label='rear'
            points=gv+[0,430,125]
            seat='GuestTray'
            samples=269
        obs=build(fixed-({seat,'GuestSlideA','GuestSlideB'} if back else {seat,'SlideA','SlideB','Core'}))+opened
        result=path(start,r,travel,obs)
        result.update(door_samples=samples,door_hits=bad,
            seat_gap_mm=float(points[:,2].min()-build([seat])[0].ray_cast(start,(0,0,-1))[0].z))
        out[label]=result
        print(label,result,flush=True)
    return out