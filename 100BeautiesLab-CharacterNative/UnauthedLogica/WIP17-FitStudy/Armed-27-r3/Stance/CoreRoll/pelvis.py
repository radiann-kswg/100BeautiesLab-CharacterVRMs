"""Sweep the proposed B pelvis lines against the lower dock and hip surfaces."""
from measure import *

def lift_test(n):
    doc,P,m,t,parts=init(n)
    rows=groups(doc)['Bkeel']
    j=[m.nodes[i]['name'] for i in m.joints].index(rows[0][0])
    reference=t[0,j]
    moving=[]
    for side in [1,-1]:
        xy=np.array([r[2:] for r in rows if (r[1]<180)==(side==1)]).reshape(-1,2,3)
        moving.append((side,xy))
    obstacles=[part for part in parts if 'dock port under' in part[0] or 'hip drive' in part[0]]
    assert len(obstacles)==6
    trials={'B':(10,0),'B_Z8':(10,8),'B_Y24':(34,0)}
    out={key:{'contact_frames':{},'count_frames':0} for key in trials}
    pivot=np.array([0.,-174.674,0.])
    for frame in range(1,89):
        alpha=min((frame-1)/11,1.)
        q=alpha**3*(10+alpha*(-15+6*alpha))
        # Test in the pelvis frame. Static geometry and every target share one unit system.
        M=t[frame-1,j]@np.linalg.inv(reference)
        frames={}
        for key,(height,forward) in trials.items():
            blades=[]
            for side,v in moving:
                a=np.deg2rad(q*side*42);c,s=np.cos(a),np.sin(a)
                rot=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
                local=(v-pivot)@rot.T+pivot+q*np.array([0,height,forward])
                blades.append(xyz((local+C)/1000,M))
            segs=np.vstack([np.stack((b[:-1],b[1:]),axis=-2).reshape(-1,2,3) for b in blades])
            frames[key]=segs
            if frame==88:
                pos=np.vstack(blades).reshape(-1,3)
                out[key]['F88_outside']=int(errors(P,pos)[:,0].sum())
        for nm,b,v,f in obstacles:
            tri=xyz(v,t[frame-1,b])[f]
            lo,hi=tri.min(axis=1),tri.max(axis=1)
            lower,upper=lo.min(0),hi.max(0)
            for key,segs in frames.items():
                if (segs.min((0,1))>upper).any() or (segs.max((0,1))<lower).any():continue
                cut=(lo<=segs.max((0,1))).all(1)&(hi>=segs.min((0,1))).all(1)
                if not cut.any():continue
                small=tri[cut]
                for p,r in segs:
                    if (np.minimum(p,r)>upper).any() or (np.maximum(p,r)<lower).any():continue
                    if crosses(p,r,small):
                        out[key]['contact_frames'].setdefault(nm,[]).append(frame)
                        break
    for k,result in out.items():
        result['count_frames']=len(set(i for lst in result['contact_frames'].values() for i in lst))
        result['dy_dz_mm']=trials[k]
        print(n,k,result['count_frames'],result['F88_outside'],[(nm,frames[0],frames[-1],len(frames)) for nm,frames in result['contact_frames'].items()])
    return out
if __name__=='__main__':
    doc={n:lift_test(n) for n in ['181','381']}
    (here/'pelvis.json').write_text(json.dumps(doc,indent=1)+'\n',encoding='utf8')
