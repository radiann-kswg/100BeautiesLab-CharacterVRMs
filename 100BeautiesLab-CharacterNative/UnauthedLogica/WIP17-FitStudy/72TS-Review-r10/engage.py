"""Fit two feet on each shoe against the actual triangulated armour, then replay."""
from fit import *
from copy import deepcopy

def pad(obj,depth,y0,y1):
    # The brass shoe reaches the R175 envelope. These dark shims take up the
    # small radial distance from the envelope to the actual face at z=-90.
    xy=[(-LENGTH-depth,y0),(-LENGTH,y0),(-LENGTH,y1),(-LENGTH-depth,y1)]
    lo=[(x,y,.15) for x,y in xy];hi=[(x,y,TH) for x,y in xy]
    obj.face(DARK,*lo[::-1]);obj.face(DARK,*hi)
    for j in range(4):obj.face(DARK,lo[j-1],lo[j],hi[j],hi[j-1])

def analysis(f,contacts):
    g,b=h.unpack(f);world=h.world(g)
    parts=[]
    for i,m in enumerate(g['nodes'][1:],1):
        for v,idx,_ in h.mesh(g,b,m):
            p=(v@world[i,:3,:3].T+world[i,:3,3])*1000
            p=np.column_stack((p[:,0],-p[:,2],p[:,1]-174.7))
            parts.append(p[idx])
    t=np.vstack(parts)
    gaps=[];check=[]
    for c in contacts:
        for s in c['surfaces'][1:]:
            x=s['tip_xyz_mm'][0];y0,y1=s['range_mm']
            # A separating plane common to every angle of the downward fold.
            # The tip sweeps down faster than it advances radially.
            selected=t[(t[:,:,1].max(1)>=y0)&(t[:,:,1].min(1)<=y1)&
                       (t[:,:,2].min(1)<=-90)&(t[:,:,0].max(1)>115)]
            a=TH/(X-x)
            plane=[]
            for tri in selected:
                poly=cut(cut(cut(tri,1,y0,1),1,y1,-1),2,-90,-1)
                plane.extend(p[0]-a*(p[2]+90) for p in poly)
            margin=x-max(plane)
            assert abs(margin)<.00001,margin
            gaps.append(margin)
            check.append([c['direction'],s['part'],x,y0,y1])
        t=t[:,:,[1,0,2]]*[1,-1,1]
    return check,gaps

def make(k, *, src=None, fit=None, out=ROOT):
    if src is None:
        src=ROOT.parent/'72TS-ArmorCore-r10'/k/'ball.glb'
    if fit is None:
        fit=h.read(ROOT/'fit.json')[k]
    assert h.sha(src)==fit['sha']
    hits,margins=analysis(src,fit['contacts'])
    # Single hierarchy under the original Z-up to Y-up transform. The housing
    # isn't present. This clip shows just the last 60 mm of the hand-off.
    ball,bb=h.unpack(src)
    stand,sb=h.unpack(ROOT/'72TS-Fork-r10.glb')
    assert not ball.get('animations') and not ball.get('skins')
    w=object.__new__(h.Writer);w.b=bytearray(bb);w.g=ball
    names=h.names(ball)
    node=ball['nodes'];family=node[0]['children']
    carrier=len(node);node.append(dict(name='Payload',children=family,translation=[0,0,.06]))
    node[0]['children']=[carrier]
    base=len(node)
    for n in stand['nodes'][1:]:
        part=deepcopy(n);part.pop('mesh',None)
        if 'children' in part:part['children']=[base+i-1 for i in part['children']]
        node.append(part)
    node[0]['children'].append(base)
    node[base]['translation']=[0,0,.2347]
    offset=len(ball['materials']);ball['materials'].extend(stand['materials'])
    hoop=Shape();hoop.hoop();node[base]['mesh']=hoop.mesh(w,'Hoop')
    yoke=Shape();yoke.guided();mesh=yoke.mesh(w,'Bearing')
    for i,c in enumerate(fit['contacts']):
        node[base+2*i+1]['mesh']=mesh
        shoe=Shape();shoe.shoe()
        for s in c['surfaces'][1:]:pad(shoe,s['inset_mm'],*s['range_mm'])
        node[base+2*i+2]['mesh']=shoe.mesh(w,'Shoe'+str(i))
    for m in ball['meshes'][node[base]['mesh']:]:
        for p in m['primitives']:p['material']+=offset
    anim=dict(name='SeatRelease',channels=[],samplers=[])
    ball['animations']=[anim]
    def keys(i,prop,t,v):
        anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=i,path=prop)))
        anim['samplers'].append(dict(input=w.acc(np.array(t)[:,None],bounds=True),output=w.acc(v),interpolation='LINEAR'))
    keys(carrier,'translation',[0,1,8,9],[[0,0,z]for z in [.06,0,0,.06]])
    keys(base,'translation',[0,1,2,4,5,7,8,9],[[0,0,z] for z in [.2347,.1747,.1747,.4797,.4797,.1747,.1747,.2347]])
    for j in range(4):
        keys(base+2*j+2,'rotation',[0,1,2,7,8,9],[[0,-sin(a),0,cos(a)] for a in [0,0,pi/4,pi/4,0,0]])
    dst=out/('72TS'+k+'-SeatRelease.glb')
    targets(ball)
    save(dst,h.pack(ball,w.b))
    g,b=h.unpack(dst)
    p=h.paths(g,b); t=np.arange(865)/96
    assert len(p)==6
    for key,(u,values,kind) in p.items():
        assert np.array_equal(values,values[::-1]) and (u+u[::-1]==9).all()
    def z(n):
        u,v,_=p[n,'translation']
        return 1000*np.interp(t,u,v[:,2])
    d=z('Ring')-z('Payload')-174.7
    assert abs(d.min())<.00005 and abs(d.max()-305)<.00005
    assert np.max(abs(d[(t<=2)|(t>=7)]))<.00005 and np.min(z('Payload'))==0.
    # Saved positions of both top inside edges. Re-check all eight after float32 storage.
    errors=[]
    for j in range(4):
        n=g['nodes'][base+2*j+2]
        o=np.array(n['translation'])*1000
        v=next(v for v,i,m in h.mesh(g,b,n) if m['material']==offset+DARK)
        pts=v.astype(float)*1000+o
        for direction,name,x,y0,y1 in hits[2*j:2*j+2]:
            side=pts[(pts[:,1]>y0-1e-4)&(pts[:,1]<y1+1e-4)]
            errors.append(max(abs(side[:,0].min()-x),abs(side[:,2].max()+90)))
    assert max(errors)<.00001
    report=dict(model=dst.name,sha=h.sha(dst),ball=h.sha(src),samples_96fps=len(t),
                max_foot_shape_error_mm=max(errors),folding_plane_gap_mm=margins,pads=hits,
                yoke_clearance_over_ball_mm=177-1.65-fit['radius_mm'],
                lower_tip_above_floor_mm=174.7+Z-max(hypot(X-t[2],TH)for t in hits),
                still_to_check=['support reactions','actuation','top restraint','shell opening','H assembly'])
    save(out/(k+'-seat.json'),(json.dumps(report,indent=2)+'\n').encode())
    print(k,report['sha'],report['max_foot_shape_error_mm'],report['lower_tip_above_floor_mm'])

if __name__=='__main__':
    for k in ['4030','4052']:make(k)
