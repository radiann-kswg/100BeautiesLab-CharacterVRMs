"""Independent r12 dock handoff inspection, Z up, mm. Python 3.12 + NumPy."""
from pathlib import Path
import sys, json, hashlib, argparse
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
w=here.parent
route=w/'72TS-Path-r12'
sys.path[:0]=[str(w/'Dock-References-r11/retreat'),str(route)]
import handoff
from recheck import escape,mechanism,Model,spans,read,sha,np
from controller import sample
world=handoff.world
core='Transfer__Core'
base=(np.arange(601)/24).astype('f').astype(float)


def load(path):
    m=Model(path)
    m.count=601
    m.tracks={}
    m.extra={}
    for key,s in m.keys.items():
        t=m.array(s['input'])[:,0]
        x=m.array(s['output'])
        assert len(t)==len(x) and (np.diff(t)>0).all()
        ii=np.searchsorted(t,base)
        assert np.array_equal(t[ii],base)
        assert abs(x-x[::-1]).max()<1.e-6
        m.tracks[key]=x[ii]
        if len(t)>601:
            assert key[1]=='translation' and s['interpolation']=='LINEAR'
            assert abs(t+t[::-1]-25).max()<.000004
            m.extra[key[0]]=(t,x)
    m.parent={m.g['nodes'][idx]['name']:n for n,node in m.nodes.items() for idx in node.get('children',[])}
    m.cache={}
    return m


def compare_model(m,v):
    assert set(m.extra)==set(v.extra)
    for n,(t,x) in m.extra.items():
        t1,x1=v.extra[n]
        assert np.array_equal(t,t1) and np.array_equal(x,x1)
    delta=0.
    for n in m.nodes:
        if n not in v.nodes or not n.startswith(('Ring','Transfer','Hang','Send','Lower','Upper','Rock','Belly','Shoe','Yoke')):continue
        p,r=world(m,n)
        q,s=world(v,n)
        assert abs(r-s).max()<.00001,n
        delta=max(delta,abs(p-q).max())
    assert delta<.001
    return delta


def timing(m,k):
    p,r=world(m,core)
    ring,_=world(m,'Ring')
    axis=int(k=='4052')
    direction=1-axis
    ctrl=np.loadtxt(route/f'{k}-roll.csv',delimiter=',',skiprows=1)
    t,theta,d,z=ctrl.T
    assert np.array_equal(t,np.arange(266,297))
    assert abs(p[266:297,axis]-p[266,axis]-d).max()<.001
    assert abs(p[266:297,direction]-p[266,direction]).max()<.001
    assert abs(p[266:297,2]-z).max()<.001
    turn=np.unwrap(np.arctan2(r[266:297,axis,2],r[266:297,2,2]))
    assert abs(turn-theta).max()<.00001
    assert abs(r[300]-np.eye(3)).max()<.000001
    assert abs(p-p[::-1]).max()<.001 and abs(r-r[::-1]).max()<.00001
    folded=np.ones(601,bool)
    tips=[]
    for j in range(4):
        n=f'Shoe_{j}'
        x,s=world(m,n)
        tips.append(x[:,2]+(s[:,2,:]@m.vertices(n).T).min(1))
        folded &= abs(m.rot(n)[:,1])>.707
    clear=np.min(tips,axis=0)-p[:,2]-175
    moving=np.linalg.norm(p[:,:2]-ring[:,:2],axis=1)>.001
    assert not np.any(moving&((clear<=0)|~folded))
    assert np.max(abs(p[:247]-p[::-1][:247]))<.001
    assert not np.any(moving[:267]) and not np.any(moving[334:])
    lock=(abs(p-ring).max(1)<.001)&(abs(r-np.eye(3)).max((1,2))<.00001)
    for i in range(4):lock&=abs(m.rot(f'Shoe_{i}')-[0,0,0,1]).max(1)<.00001
    assert spans(lock)==[[92,222],[378,508]]
    floor=(abs(p[:,2]-174.7)<.001)&(abs(r-np.eye(3)).max((1,2))<.00001)
    for key,x in m.tracks.items():
        if key[0]!=core:assert abs(x[266:335]-x[266]).max()<.000001,key
    # Freeze the H at F300. Evaluate the whole travel line relative to F266.
    before=m.tracks[core,'translation']
    try:
        m.tracks[core,'translation']=before.copy()
        m.tracks[core,'translation'][300]=before[266]
        bound=escape(m,axis)
    finally:
        m.tracks[core,'translation']=before
    if core in getattr(m,'extra',{}):
        times,translations=m.extra[core]
        sel=(times>=base[266])&(times<=base[334])
        start=m.tracks[core,'translation'][266]
        diff=(translations[sel]-start)*1000
        assert diff[:,axis].min()>-.00001
        assert np.diff(diff[:len(diff)//2,axis]).min()>=-.00001
        front=np.loadtxt(route/f'{k}-sub.csv',delimiter=',',skiprows=1)
        sub=np.interp(front[:,0],np.arange(601),base).astype('f')
        ix=np.searchsorted(times,sub)
        assert np.array_equal(times[ix],sub)
        movement=(translations[ix]-start)*1000
        error=np.maximum(abs(movement[:,axis]-front[:,1]),abs(movement[:,2]+174.700006843-front[:,2]))
        assert error.max()<.001
        bound['subkey_input_error_max']=error.max()
        perp=np.linalg.norm(diff[:,[2,direction]],axis=1).max()
        bound['lateral_and_height_change_max']=perp
        bound['rolling_lower_bound_R175']=bound['clearance_lower_bound_R175']-perp
    ref=read(w/'Dock-References-r11/results.json')[k]
    bound['normal_r11_margin']=d[-1]-bound['max_relative']-ref['splice']['upper_bound_radius']
    # Validate every controller frame and both sides of each switch.
    test=np.unique(np.r_[np.arange(805)/24,np.array([300,504])/24-1.e-6,np.array([300,504])/24+1.e-6])
    for sec in test:
        state=sample(sec)
        active=300<=sec*24<=504
        assert bool(state['draw_normal'])==active and state['draw_closed']!=active
        assert abs(state['dock_time']*24-(300 if active else sec*24-(204 if sec*24>504 else 0)))<1.e-6
        assert abs(state['normal_time']*24-(sec*24-300 if active else 0))<1.e-6
    return dict(locked=spans(lock),grounded_and_locked=spans(floor&lock),offset_frames=spans(moving),
                shoe_clearance_min_during_offset=clear[moving].min(),stopped_center=p[300].tolist(),
                turn_deg=float(np.rad2deg(turn[-1])),displacement=d[-1],bounds=bound,
                composed_frames=805,controller_samples=len(test))

def bounds(m,n):
    xyz=m.vertices(n)
    assert abs(m.rot(n)-[0,0,0,1]).max()<1.e-6
    return m.pos(n)+xyz.min(0),m.pos(n)+xyz.max(0)


def mechanisms(m,k):
    out={}
    for s in ('-1','1'):
        side=int(s)
        low=f'LowerKeeper__{s}'
        rock=[f'Rock__{s}_{e}' for e in (-1,1)]
        heights=[m.pos(n)[:,2] for n in rock]
        # The rods rotate about Z. Their z intervals are invariant.
        assert all(abs(m.rot(n)[:,:2]).max()<1.e-7 for n in rock)
        sep=abs(heights[0]-heights[1]).min()-sum(abs(m.vertices(n)[:,2]).max() for n in rock)
        t,x=m.extra[low]
        # The spindle traverses the arc of a nominally rigid bar. Piecewise linear
        # translation of the keeper and spherical interpolation of the bar differ.
        offsets=[]
        for n,e in zip(rock,(-1,1)):
            r=world(m,n)[1]
            arm=np.unwrap(np.arctan2(r[:,1,0],r[:,0,0]))
            z=np.interp(t,base,arm)
            c=np.cos(z)
            u=np.sin(z)
            p=m.pos(n)[0]
            tip=np.array([-82*side,5])
            dx=p[0]+tip[0]*c-tip[1]*u-1000*x[:,0]
            dy=p[1]+tip[0]*u+tip[1]*c-1000*x[:,1]-21*e
            err=np.hypot(dx,dy)
            sag=np.linalg.norm(tip)*(1-np.cos(abs(np.diff(z)).max()/2))
            offsets.append(float(err.max()+sag))
        out[s]=dict(rock_z_separation=sep,spindle_upper_bound_mm=offsets)
        if k=='4030':continue
        hang=[bounds(m,f'Hang__{s}_{i}') for i in range(5)]
        send=[bounds(m,f'Send__{s}_{i}') for i in range(5)]
        bottom,top=hang[0]
        bound=np.minimum(abs(bottom[:,0]),abs(top[:,0]))
        guard={}
        for name in ['UpperKeeper__'+s,'Ceiling__'+s]:
            lo,hi=bounds(m,name)
            guard[name]=float((bound-np.maximum(abs(lo[:,0]),abs(hi[:,0]))).min())
        # Compare the actual final cross-feed end and hanger head.
        head=m.vertices('Hang__'+s+'_0')
        # Front of the head box only. The collar below z=138 extends farther in Y.
        face=head[(abs(head[:,2]-154)<.001)&(abs(abs(head[:,0])-4.5)<.001)]
        assert len(face)>0 and abs(face[:,1].min()+3)<.001
        root=m.pos('Hang__'+s+'_0')[:,1]+face[:,1].min()-send[-1][1][:,1]
        assert np.ptp(m.pos('Hang__'+s+'_0')[:,2])<1.e-6
        assert np.max(abs(m.pos('Hang__'+s+'_4')-m.pos('Ring'))[:,1:])<.001
        ring=m.vertices('Ring')
        cap=ring[(side*ring[:,0]>178)&(abs(ring[:,1])<3.01)&(abs(ring[:,2]+66)<=3.01)]
        pin_inner=(side*cap[:,0]).min()
        out[s].update(guard_clearance_x=guard,head_contact_y_gap=[root.min(),root.max()],
                      head_x_offset_max=abs(m.pos('Hang__'+s+'_0')[:,0]-m.pos('Send__'+s+'_4')[:,0]).max(),
                      head_above_rod_center_min=(top[:,2]-m.pos('Send__'+s+'_4')[:,2]).min(),
                      vertical_overlap_min=min((b[1][:,2]-a[0][:,2]).min() for a,b in zip(hang,hang[1:])),
                      horizontal_overlap_min=min((a[1][:,1]-b[0][:,1]).min() for a,b in zip(send,send[1:])),
                      pin_to_R175=pin_inner-175)
    if k=='4030':out['belly']=mechanism(m,k)
    return out


def verify(k,root):
    src=root/k
    build=read(src/'build.json')
    check=read(src/'verify.json')
    assert build['inputs']['retreat']==sha(route/f'{k}-roll.csv')
    assert build['inputs']['rollSub']==sha(route/f'{k}-sub.csv')
    ref=w/'72TS-BodyDock-r11'/k
    old=read(ref/'build.json')
    assert all(old['inputs'][tag]==build['inputs'][tag] for tag in ('ball','H','seat'))
    assert sha(w/'72TS-ArmorCore-r11'/k/'ball.glb')==build['inputs']['ball']
    assert sha(w/'72TS-NormalVRM-r11'/k/f'72TS{k}-SeatRelease.glb')==build['inputs']['seat']
    m=load(src/'dock.glb')
    v=load(src/f'72TS{k}-Armored-WIP.vrm')
    assert hashlib.sha256(m.raw).hexdigest()==build['glb']==check['glb']
    assert hashlib.sha256(v.raw).hexdigest()==build['vrm']==check['vrm']
    summary=dict(glb=build['glb'],vrm=build['vrm'],controller=sha(route/'controller.py'),
                 normal=handoff.normal(k),max_world_error_mm=compare_model(m,v),
                 keys={n:len(t) for n,(t,x) in m.extra.items()})
    original=handoff.load_dock(ref/'dock.glb')
    for n in [core,'Ring']+[f'Shoe_{i}' for i in range(4)]:
        p,r=world(m,n)
        pp,rr=world(original,n)
        assert abs(p[:247]-pp[:247]).max()<.001 and abs(r[:247]-rr[:247]).max()<1.e-6
    summary.update(timing=timing(m,k),geometry=mechanisms(m,k),producer_contact=check['support'])
    # Independent readback against the raw GPU contact targets, including return.
    target=root/f'{k}-contact.csv'
    assert sha(target)==build['inputs']['contact']
    assert build['inputs']['original']==old['glb'] and target.read_text().startswith('# '+old['glb'])
    trace=np.loadtxt(target,delimiter=',')
    frame=trace[:,0]
    assert np.array_equal(frame,np.arange(92*128+1)/128)
    summary['roller_match']={}
    for column,n in enumerate(['LowerKeeper__-1','LowerKeeper__1'],1):
        t,xyz=m.extra[n]
        goal=trace[:,column]-152.5
        err=np.hstack([1000*np.interp(np.interp(f,np.arange(601),base),t,xyz[:,2])-goal
                       for f in (frame,600-frame)])
        assert abs(err).max()<.001
        summary['roller_match'][n]=dict(samples=len(err),max_abs=abs(err).max())
    clearance=read(src/'clearance.json')
    assert clearance['glb']==build['glb']
    assert not any(group['pairs'] for group in clearance['groups'].values())
    summary['clearance_groups']=len(clearance['groups'])
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--dock-root',type=Path,default=w/'72TS-BodyDock-r12')
    args=parser.parse_args()
    print(json.dumps({k:verify(k,args.dock_root) for k in ('4030','4052')},indent=2))
