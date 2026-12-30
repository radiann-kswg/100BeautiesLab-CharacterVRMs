"""Verify Play Mode contacts against BakeMesh and both reference studies."""
import sys
from pathlib import Path
import numpy as np
from readback import measure
from integrate import here, read, sha, normal, transfer, check, select, save, dump
EPS=.001  # Unity float32 world positions, millimetres

def table(path):
    a=np.loadtxt(path,delimiter=',',skiprows=1)
    assert np.isfinite(a).all()
    return a

def runs(t,mask):
    edges=np.diff(np.r_[False,mask,False].astype(int))
    return [[float(t[i]),float(t[min(j,len(t)-1)])] for i,j in zip(np.where(edges==1)[0],np.where(edges==-1)[0])]

def verify(trial, item, reference):
    version=item['version']
    p=trial/version
    select(version)
    result=check.verify(p,item)
    assert all(result[key]['mismatches']==0 for key in ('grid','extra','cycle','reset'))
    assert not result['lights']['colorMismatch']
    assert max(result['poseMM'],result['supportMM'],result['reverseMM'])<.01
    g=table(p/'ground.csv')
    b=table(p/'bake.csv')
    pose=table(p/'4052.csv')
    assert g.shape==(955,12) and b.shape==(13,12)
    assert np.array_equal(g[:,:2],pose[:len(g),:2])
    assert set(b[:,0])=={198,285,289,290,291,292,300,308,309,310,311,315,402}
    bakerr=float(abs(g[b[:,0].astype(int)]-b).max())
    assert bakerr<EPS and np.max(abs(g[:,-1]-pose[:len(g),8]))<EPS
    order=np.argsort(g[:,1])
    a=g[order]
    step=reference[:,0].astype('f')
    idx=np.searchsorted(a[:,1].astype('f'),step)
    assert len(step)==359 and np.array_equal(a[idx,1].astype('f'),step)
    # Distances to the platform only have a contact interpretation during docking.
    stop=a[(a[:,1]>=step.min())&(a[:,1]<=step.max())]
    y=stop[:,2:11]
    assert np.max(abs(y[:,8]))<EPS and np.min(y)>=-EPS
    wh=abs(y[:,:4])<EPS
    ft=abs(y[:,4:8])<EPS
    assert (wh==wh[:,:1]).all() and (ft==ft[:,:1]).all()
    ww,ff=wh[:,0],ft[:,0]
    t=stop[:,1].astype('f').astype(float)
    s=dict(central_mm=g[300,2:11].tolist(),bakeMaxDifferenceMM=bakerr,
           deckSamples=len(t),wheels=runs(t,ww),feet=runs(t,ff),overlap=runs(t,ww&ff),
           onlyPad=runs(t,~ww&~ff),minGapMM=float(y.min()),maxPadMM=float(abs(y[:,8]).max()),
           groundSHA=sha(p/'ground.csv'),bakeSHA=sha(p/'bake.csv'))
    actual_t,actual_y=measure(version)
    assert np.array_equal(step,actual_t)
    s['armoredReadbackMidMM']=actual_y[np.searchsorted(step,12.5,side='right')-1,:4].tolist()
    s['armoredMaxDifferenceMM']=float(abs(a[idx,2:11]-actual_y).max())
    assert s['armoredMaxDifferenceMM']<EPS
    if version=='r07':
        assert not ww.any() and np.all(abs(g[300,2:6]-.03)<EPS)
    else:
        assert ww.any() and ft.any() and len(s['overlap'])==2
        assert all(z>x for x,z in s['overlap'])
        on=np.flatnonzero(ff)
        assert (ww|ff)[on[0]:on[-1]+1].all()
        assert np.all(abs(g[300,2:6])<EPS) and np.all(g[300,6:10]>EPS)
        s['maxWheelContactMM']=float(abs(y[ww,:4]).max())
        # r08 normal CSV uses the lowest vertex per wheel, the carrier CSV a named pad.
        norm=table(normal/'ground.csv')
        assert np.max(abs(norm[:,0]+8.25-step))<2e-6
        assert norm.shape==(359,10)
        step_gaps=a[idx,2:11]
        s['normalMaxDifferenceMM']=float(abs(norm[:,1:]-step_gaps).max())
        assert np.array_equal(abs(step_gaps)<EPS,abs(norm[:,1:])<.0001)
        assert np.array_equal(abs(step_gaps[:,0])<EPS,reference[:,-2].astype(bool))
        assert np.array_equal(abs(step_gaps[:,4])<EPS,reference[:,-1].astype(bool))
        assert s['normalMaxDifferenceMM']<EPS
        info=read(transfer/'results.json')
        assert info['comparison']['r08']==item['carrier']
        for field,key in [('wheels','all_wheels_s'),('feet','all_feet_s'),('overlap','overlap_s')]:
            assert np.allclose(s[field],info['handover'][key],atol=2e-6,rtol=0)
    result.update(version=version,contact=s)
    print(version,s,flush=True)
    return result

def report(trial,write):
    meta=read(trial/'inputs.json')
    assert [x['version'] for x in meta['items']]==['r07','r08']
    for name,digest in meta['scripts'].items():assert sha(trial/name)==digest
    log=(trial/'play.log').read_text(encoding='utf8',errors='replace')
    assert 'H4052 COMPLETE 2' in log and 'RTX 5060 Ti Direct3D11' in log
    assert 'Shader error' not in log and 'error CS' not in log
    reference=table(transfer/'contact.csv')
    data=[verify(trial,x,reference) for x in meta['items']]
    assert data[0]['lightsCSV']==data[1]['lightsCSV']
    if write:
        for version in ('r07','r08'):
            for name in ('ground.csv','bake.csv','4052.csv','4052-lights.csv'):
                save(here/(version+'-'+name),(trial/version/name).read_bytes())
        for suffix in ('300-deployed','300-side','000-angle'):
            name='4052-'+suffix+'.png'
            save(here/name,(trial/'r08'/name).read_bytes())
        save(here/'inputs.json',dump(meta))
        save(here/'results.json',dump(data))

if __name__=='__main__':
    report(Path(sys.argv[1]),'--save' in sys.argv)
