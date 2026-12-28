"""Door load probes. Force-preserving transfer to opposed patches in seated bores."""
from analysis import *

def centred(x,w,axes,target):
    # Match centres of pressure exactly (equal force AND moment on both meshes).
    ids=np.where(w>0)[0]
    B=np.vstack([np.ones(len(ids)),(x[ids][:,axes]-target).T])
    b=np.r_[1.,np.zeros(len(axes))]
    weights=w[ids]/w.sum()
    while len(ids)>=len(b):
        M=B*weights
        sol=weights+M.T@np.linalg.lstsq(M@B.T,b-B@weights,rcond=None)[0]
        if np.min(sol)>=-1.e-10 and np.max(abs(B@sol-b))<1.e-8:
            out=np.zeros(len(x));out[ids]=sol
            return out
        if np.min(sol)>=0:break
        good=sol>=-1.e-10
        ids=ids[good];B=B[:,good];weights=weights[good]
    raise ValueError('patch centre outside support')

def contact(x,area,o,axis,sign,z,half,rod):
    other=1-axis
    c=x[:,:2]-o[:2]
    r=np.linalg.norm(c,axis=1)
    projection=c[:,axis]*sign
    face=(r>2.65)&(r<(2.85 if rod else 3.06))
    for widen in [0.,.12,.28,.48]:
        keep=face&(projection>1.75)&(abs(x[:,2]-z)<=half*(1+widen))
        try:
            w=centred(x,area*keep,[other,2],[o[other],z])
            return w,area[keep].sum(),widen
        except ValueError:pass
    raise ValueError(('insufficient contact nodes',axis,sign,z,half,rod))

def end(x,area,o,axis,z):
    for dz in [.001,.3,.7,1.2]:
        w=area*(abs(x[:,2]-z)<dz)
        try:return centred(x,w,[1-axis],[o[1-axis]])
        except ValueError:pass
    raise ValueError('rod end')

def bending(a,s,group,fine):
    tag=s+' '+group
    rod='Rail door rod '+tag
    sleeve='Shoe rod sleeve '+tag
    door='Shoe door sleeve '+tag
    with (HERE/'bearings.csv').open(encoding='utf-8-sig') as f:
        b=next(r for r in csv.DictReader(f) if r['unit']==a.n and r['edition']==a.ed and r['side']==s and r['level']==group)
    F=float(b['B_N'])
    isolated=a.n=='30'
    rkeys=[rod] if isolated else [rod,'Shoe hinge arm '+tag,'Shoe hinge riser '+tag]
    skeys=[sleeve,door]
    bar=a.mesh(rod)
    o=bar.bounds.mean(0)
    zmin,zmax=bar.bounds[:,2]
    z0=a.mesh(door).bounds[:,2].mean()
    low,high=max(zmin,z0-7.),min(zmax,z0+7.)
    L=high-low
    if isolated:
        # Place the rod at the actual shortest sample (sub-micron change).
        i=np.searchsorted(T,float(b['minF']))
        dz=a.relative(rod,sleeve)[i,2,3]
        bar=bar.copy().apply_translation([0,0,dz])
        zmin,zmax=bar.bounds[:,2]
        low,high=max(zmin,z0-7.),min(zmax,z0+7.)
        L=high-low
        rmesh=(*mesh([bar],.094 if fine else .23),[bar])
    else:
        assert float(b['min_all_mm'])==0
        rmesh=get_mesh(a,s,group,rkeys,fine,.12 if fine else .26)
    smesh=get_mesh(a,s,group,skeys,fine,.155 if fine else .36)
    x,t,_,_=rmesh
    y,et,_,_=smesh
    aw=seats(x,t);bw=seats(y,et)
    sf=(abs(y[:,0])<abs(o[0])-10.5)
    rf=np.zeros(len(x),bool) if isolated else x[:,2]<(x[:,2].min()+3.)
    load=[];reaction=[];names=[];seats_info=[]
    for axis in range(2):
        direction=np.eye(3)[axis]*(-1 if axis==0 and s=='R' else 1)
        ax='XY'[axis]
        if isolated:
            # External transverse force at either axial end. The unknown normal
            # reactions are statically determinate for two prescribed bearing lands.
            for loc,tip in [('rear',zmin),('tip',zmax)]:
                w=end(x,aw,o,axis,tip)
                applied=w@x[:,2]
                st=np.array([low+L*.25,low+L*.75])
                shares=np.linalg.solve(np.stack([np.ones(2),st]),[1.,applied])
                f=w[:,None]*direction*F
                g=np.zeros_like(y)
                rec=[]
                for z,alpha in zip(st,shares):
                    sign=direction[axis]*np.sign(alpha)
                    u,S,wu=contact(x,aw,o,axis,sign,z,L/4,True)
                    v,H,wv=contact(y,bw,o,axis,sign,z,L/4,False)
                    f-=u[:,None]*direction*alpha*F
                    g+=v[:,None]*direction*alpha*F
                    rec.append((u,v,alpha*F,z,abs(alpha*F)/H,max(wu,wv)))
                assert np.linalg.norm(np.cross(x,f).sum(0))<1.e-5
                names.append('B_'+loc+'_'+ax)
                load.append(f);reaction.append(g);seats_info.append((axis,rec))
        else:
            # No axial overlap at minF. Only a hinge-clamped free tip is solvable.
            w=weighted(aw,x[:,2]>=zmax-.001)
            load.append(w[:,None]*F*direction)
            names.append('B_free_'+ax)
            # F1 secondary test: unit load path from rod into the available jaw.
            # This is a prescribed seated bearing load, not a zero-clearance bond.
            m=(low+high)/2
            def land(q,A,isrod):
                c=q[:,:2]-o[:2];r=np.linalg.norm(c,axis=1)
                face=(r>2.62)&(r<(2.85 if isrod else 3.08))&(q[:,2]>=low-.001)&(q[:,2]<=high+.001)
                face&=(c[:,axis]*direction[axis]>(1.8 if axis==0 else 1.65))
                # The C-shaped jaw has no inner half. Use the same projected sector.
                if axis==1:face&=(c[:,0]*(1 if s=='L' else -1)>1.48)
                if not isrod and axis==1 and np.count_nonzero(A*face)<3:
                    # The original cutaway leaves only the sloping outer lip.
                    face=(r>2.62)&(r<3.40)&(q[:,2]>=low-.001)&(q[:,2]<=high+.001)
                    face&=(c[:,1]>1.5)&(c[:,0]*(1 if s=='L' else -1)>1.48)
                return weighted(A,face),A[face].sum()
            u,S=land(x,aw,True)
            v,H=land(y,bw,False)
            load.append(-u[:,None]*F*direction)
            reaction.append(v[:,None]*F*direction)
            names.append('F1_seat_'+ax)
            seats_info.append((axis,[(u,v,F,m,F/H,0.)]))
    snames=names if isolated else names[1::2]
    def rex(c,i):
        if isolated:
            tip=zmin if 'rear' in names[i] else zmax
            return abs(c[:,2]-tip)<1.4
        return (c[:,2]<x[:,2].min()+5)|((c[:,2]>zmax-1.4) if 'free' in names[i] else False)
    def sex(c,i):return abs(c[:,0])<abs(o[0])-9.5
    er,ur=stats(a,s,group,rkeys,fine,rmesh,rf,np.stack(load,axis=2),names,rex,dict(B_N=F))
    es,us=stats(a,s,group,skeys,fine,smesh,sf,np.stack(reaction,axis=2),snames,sex,dict(B_N=F))
    for j,(axis,rec) in enumerate(seats_info):
        for row in er+es:
            if row['case']!=snames[j]:continue
            row.update(land_forces_N=[round(r[2],5) for r in rec],patch_mean_max_MPa=max(r[4] for r in rec),
                       patch_enlargement=max(r[5] for r in rec))
            if isolated:
                # Elastic slope needed to fit the two mean translations. Rigid play is separate.
                delta=[v@us[:,axis,j]-u@ur[:,axis,j] for u,v,*_ in rec]
                slope=(delta[1]-delta[0])/(rec[1][3]-rec[0][3])
                row['elastic_alignment_deg']=float(np.degrees(np.arctan(abs(slope))))
    return er+es
