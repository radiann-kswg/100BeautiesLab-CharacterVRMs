"""Check the full-support dock and the independent path without launching a renderer."""
from compare import W,Model,np,json,read,sha,here
import dock_check as d

def run(k):
    src=W/'72TS-BodyDock-r12b'/k
    record=read(src/'build.json')
    skin=read(here/'skin.json')[k]
    assert sha(src/'dock.glb')==record['glb']==skin['checks']['glb']['sha']
    vrm=src/f'72TS{k}-Armored-WIP.vrm'
    assert sha(vrm)==record['vrm']==skin['checks']['vrm']['sha']
    m=d.load(src/'dock.glb')
    v=d.load(vrm)
    diff=d.compare_model(m,v)
    p=d.timing(m,k)
    g=d.mechanisms(m,k)
    report=d.route/'Arms'/(k+'-'+record['glb'][:8]+'.json')
    r=read(report)
    assert r['glb']==record['glb'] and r['vrm']['sha']==record['vrm']
    assert r['normal_vrm']==skin['normal'] and r['ball']==skin['ball']
    assert r['normal']['sha']==record['inputs']['normalMotion']
    assert r['vrm']['core_faces']==skin['checks']['vrm']['core_faces']
    assert r['deploy']['arm_count']==skin['arms']
    assert not r['source_arm_check']['crossings']
    assert r['support']['lock']==p['locked']
    assert r['support']['min_arm_margin']>0 and len(r['support']['edge'])==8
    assert r['return_error']==0 and abs(abs(p['turn_deg'])-360)<.0001
    assert r['roll']['min_R175']>=p['bounds']['rolling_lower_bound_R175']>0
    margin=max(abs(r['continuous'][side]['continuous_'+bound]) for side in ['out','back'] for bound in ['lower','upper'])
    assert margin<.00041
    f=np.loadtxt(report.with_name(report.stem+'-deploy.csv'),delimiter=',',skiprows=1)
    assert len(f)==237 and np.abs(f[:,1]).max()<.001 and f[:,2:5].min()>0
    assert abs(f[:,2].min()-r['deploy']['arm_floor'])<.0001
    assert abs(f[:,3].min()-r['deploy']['H_axis_gap'])<.0001
    contact=read(src/'contact.json')
    assert contact['glb']==record['glb']
    trace=W/'72TS-BodyDock-r12'/(k+'-contact.csv')
    assert sha(trace)==record['inputs']['contact']
    goal=np.loadtxt(trace,delimiter=',')
    assert np.array_equal(goal[:,0],np.arange(92*128+1)/128)
    rollers={}
    for j,name in enumerate(['-1','1'],1):
        t,x=m.extra['LowerKeeper__'+name]
        times=np.r_[goal[:,0],600-goal[:,0]]
        y=1000*np.interp(np.interp(times,np.arange(601),d.base),t,x[:,2])
        err=abs(y+152.5-np.tile(goal[:,j],2))
        assert err.max()<.000344 and contact['clearance'][name]['samples']==len(y)
        rollers[name]=dict(count=len(y),max_mm=err.max())
    del p['bounds']['normal_r11_margin']
    return dict(glb=record['glb'],vrm=record['vrm'],independent=sha(report),world_diff_mm=diff,
                transfer=p,geometry=g,rollers=rollers,min_arm_dock_mm=r['support']['min_arm_margin'],
                roll_H_mm=r['roll']['min_R175'],floor_bound_mm=margin,normal_arm_floor_mm=f[:,2].min(),
                normal_H_mm=f[:,3].min(),normal_arm_H_mm=f[:,4].min())

if __name__=='__main__':
    print(json.dumps({k:run(k) for k in ('4030','4052')},indent=2))
