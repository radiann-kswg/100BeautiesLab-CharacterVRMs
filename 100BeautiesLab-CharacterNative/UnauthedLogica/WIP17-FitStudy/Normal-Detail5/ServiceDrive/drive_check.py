"""Audit every solver state against the F1 VRM. Use a separate input per trial, with no runtime VRM changes."""
from supports import *
from stats5 import read as rows
from collections import defaultdict
import shutil,sys
HERE=Path(__file__).resolve().parent
RUN=Path('.cache/service-drive')
def measured(test,ctx,keep=True):
    d=RUN/test;out=HERE/test
    assert 'ServiceDrive complete' in (d/'test.log').read_text(encoding='utf8',errors='replace')
    out.mkdir(exist_ok=True)
    hs={h['id']:h for h in read(d/'hulls.json')['hulls']}
    trials=rows(d/'trials.csv')
    raw=np.fromfile(d/'poses.bin',dtype='<f4').reshape(-1,9)
    assert np.isfinite(raw).all()
    sec=round((len(raw)-len(trials))/sum(t['hz'] for t in trials))
    cursor=0
    for t in trials:
        hz=int(t['hz']);t['start']=cursor;t['end']=cursor+sec*hz+1
        z=raw[t['start']:t['end']]
        # The first pose precedes beginX/Z initialization in the pilot harness.
        z[0,5:7]=0
        assert abs(t['x']-z[-1,5])<1e-5 and abs(t['z']-z[-1,6])<1e-5
        vel=np.linalg.norm(z[:,7:9],axis=1)
        t['from5']=float(np.linalg.norm(z[hz*5:,5:7]-z[hz*5,5:7],axis=1).max())
        t['finalPeak']=float(vel[-hz:].max())
        t['finalTail']=float(np.linalg.norm(np.diff(z[-hz-1:,5:7],axis=0),axis=1).sum())
        t['runX']=float(z[hz*5,5]);t['runZ']=float(z[hz*5,6]);t['maxZ8']=t['maxZ']
        t['maxZ']=float(abs(z[:5*hz+1,6]).max())
        t['tailSpeed8']=t['tailSpeed'];t['tailTravel8']=t['tailTravel']
        t['tailSpeed']=float(vel[4*hz+1:5*hz+1].max())
        t['tailTravel']=float(np.linalg.norm(np.diff(z[4*hz:5*hz+1,5:7],axis=0),axis=1).sum())
        t['x8']=t['x'];t['z8']=t['z'];t['x']=t['runX'];t['z']=t['runZ']
        t['overshoot8']=t['peakX'];t['peakX']=float(abs(z[:hz*5+1,5]).max())
        t['miss8']=t['miss'];t['miss']=abs(t['x']-t['direction']*1.04)
        t['reverse8']=t['reverse']
        t['reverse']=float(np.maximum(-np.diff(z[hz*9//4:5*hz+1,5])*t['direction'],0).sum())
        t['sec']=sec
        cursor=t['end']
    assert cursor==len(raw)
    report=dict(device=ctx.info['GL_RENDERER'],runs=len(trials),samples=len(raw),seconds=sec,models={},source=V.digest(d/'hulls.json'))
    support=np.zeros((len(raw),2),dtype='f4')
    for n in sorted({t['id'].split('_')[0] for t in trials}):
        sel=[t for t in trials if t['id'].split('_')[0]==n]
        phi=hs[sel[0]['id']]['phi']
        if test=='Pads':
            from edge_geometry import geom
            rig,P,ids=geom(n,phi)
        else:rig,P,ids=geometry(n,phi)
        report['models'][n]=rig.sha
        assert (hs[sel[0]['id']]['sourceSha'] if test=='Pads' else read(SRC/'Verified'/(n+'.json'))['sha'])==rig.sha
        for tag in set(t['id'] for t in sel):
            h=hs[tag];assert phi==h['phi'] and h['sha']==V.digest(V.path(n,V.prev))
            xyz=values(h)
            assert cKDTree(P).query(xyz)[0].max()<.001
            tr=[r for r in sel if r['id']==tag]
            I=np.concatenate([np.arange(r['start'],r['end']) for r in tr])
            seq=raw[I]
            axis=-R.from_quat(seq[:,1:5]).as_matrix()[:,1,:]
            actual,idx=sample(ctx,P,axis);proxy,_=sample(ctx,xyz,axis)
            support[I,0]=seq[:,0]*1000-actual;support[I,1]=seq[:,0]*1000-proxy
            names=np.array([p['name'] for p in rig.parts])
            off=0
            for r in tr:
                hz=int(r['hz']);count=r['end']-r['start']
                clip=support[r['start']:r['end']]
                low=clip[:,0];j=int(low.argmin())
                r.update(floor=float(-low[j]),floor5=float(-low[:5*hz+1].min()),floor24=float(-low[:5*hz+1:hz//24].min()),
                         plane=float(clip[j,1]),shape=float(clip[j,1]-low[j]),at=j/hz,part=names[ids[idx[off+j]]],
                         above2=float(np.mean(low< -2)),high=float(low.max()),top5=float(np.max(np.abs(low[:5*hz+1]))))
                off+=count
    for name in ('trials.csv','hulls.json'):shutil.copyfile(d/name,out/name)
    with (out/'scan.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,list(trials[0]));w.writeheader();w.writerows(trials)
    save(out/'audit.json',report)
    if keep:
        # Save key viewing samples and both complete reference trajectories at 360 Hz.
        # Metrics above always use all solver steps, even on rolls with a large tilt.
        with (out/'curves.csv').open('w',newline='',encoding='utf8') as f:
            writer=csv.writer(f)
            writer.writerow(['run','tick24','Xmm','Zmm','speedMmS','floorMm'])
            for j,t in enumerate(trials):
                assert int(t['hz'])%24==0
                for k,i in enumerate(range(t['start'],t['end'],int(t['hz'])//24)):
                    writer.writerow([j,k,*np.round(raw[i,5:7]*1000,3),round(float(np.linalg.norm(raw[i,7:9]))*1000,3),round(float(support[i,0]),5)])
        actual=np.fromfile(d/'origins.bin',dtype='<f4').reshape(-1,7)
        cursor=0
        stored={}
        for t in trials:
            hz=int(t['hz']);length=hz*sec+hz//4
            segment=actual[cursor:cursor+length];cursor+=length
            assert np.array_equal(segment[hz//4-1:,1:2],raw[t['start']:t['end'],:1])
            assert np.array_equal(segment[hz//4-1:,3:],raw[t['start']:t['end'],1:5])
            if hz==360 and t['friction']==.5 and t['id'].split('_')[1]=='A':
                stored[t['id']+('_f' if t['direction']==1 else '_b')]=segment
        assert len(stored)==len(hs) and cursor==len(actual)
        np.savez_compressed(out/'reference.npz',**stored)
    print(test,sec,len(trials),len(raw),round(float(-support[:,0].min()),3),report['device'],flush=True)

if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    for test in sys.argv[1:]: measured(test,ctx,test=='Pads')
    ctx.release()
