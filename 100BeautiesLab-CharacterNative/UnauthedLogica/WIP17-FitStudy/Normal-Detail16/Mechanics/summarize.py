"""Verify the recorded runs against the delivered binaries and export the offline report."""
from rigid import *
from verify import check
import csv, json
from collections import defaultdict
p=Path(__file__).resolve().parent
def table(name):
    with (p/'Physics'/name).open(encoding='utf-8-sig') as f:
        return [{k:(s if k in ('mode','sha','id') else float(s)) for k,s in row.items()}for row in csv.DictReader(f)]
def report():
    runs=table('trials.csv'); extra=table('sweep.csv'); trim=table('trim.csv')
    assert (len(runs),len(extra),len(trim))==(432,176,192)
    frames=table('traces.csv')
    assert len(frames)==16*6*85
    play={r['id']:r for r in read(p/'Playback/play.json')}
    hulls={h['id']:h for h in read(p/'Physics/hulls.json')['hulls'] if h['budget']==120}
    n_all=[];rows=[];details=[];trace=defaultdict(lambda:defaultdict(list))
    for r in frames:
        trace[r['id']][r['mode']].append([round(r[k],6)for k in ['s','x','y','z','roll','dx','dy','dz']])
    for n in IDS:
        folder=p/'Models'/n
        meta=read(folder/'model.json');v=next(folder.glob('*.vrm'))
        sha=digest(v);j=play[n];h=hulls[n]
        assert j['sha']==sha==h['sha']==meta['sha256']==check(folder)['sha256']
        assert j['motion']==meta['motion'] and j['roll']==meta['roll']
        assert j['ok'] and j['validAvatar'] and j['floorOK'] and j['rollUnder']==0 and j['restoredVertexMm']==0
        assert j['checks']==205 and j['rollChecks']==625
        for t in ('088','163','205'):assert (p/'Playback'/(n+'-F'+t+'.png')).exists()
        src=digest(next((base/n).glob('*.vrm')))
        for a in [read(folder/'audit.json'),read(p/'Fractional'/(n+'.json'))]:
            assert a['model']==sha and a['source']==src and not a['newPairs'] and not a['longer']
            assert a['candidate'][1]<a['baseline'][1] and a['unchangedNormal'] and a['identicalCoreHull']
            assert a['minChangedY']>=0
        assert meta['clearance']==read(p/'Paths'/(n+'.json'))
        b=read(p/'Survey'/(n+'.json'))
        assert b['sha']==sha and b['frames']==817 and len(b['contacts'])==b['hits']
        d={r['mode']:r for r in runs if r['id']==n}
        assert len(d)==27 and all(r['sha']==sha for r in runs+extra+trim if r['id']==n)
        assert all(d['forward'][k]==d['repeat'][k] for k in ['x','z','roll','peakX','maxZ'])
        assert d['free']['peakX']<1e-5
        r=d['forward']
        paired=r['x']>.5 and d['reverse']['x']<-.5
        rows.append(dict(id=n,sha256=sha,parts=len(a['keys']),stroke_mm=a['stroke_mm'],before=a['baseline'][0],after=a['candidate'][0],
            samplesBefore=a['baseline'][1],samplesAfter=a['candidate'][1],tested=b['checked'],detected=b['hits'],
            constant=b['always'],midOnly=b['transient'],minY_mm=j['minDuringMm'],rollAir_mm=j['rollMaxMm'],
            mass=h['mass'],phi=h['phi'],idle_m=d['idle']['x'],forward_m=r['x'],reverse_m=d['reverse']['x'],
            both=paired,maxZ_m=r['maxZ'],end_mps=r['endSpeed'],peakStroke_mm=1000*r['stroke'],
            fast_m=d['fast']['x'],coarse_m=d['coarse']['x'],ice_m=d['ice']['x'],
            supportError_mm=h['err'],outsideCooked_mm=r['cookError']*1000))
        details.append(dict(file=v.name,trace=trace[n],residual=a['after'],rule=meta['clearance']))
        n_all.append([b['checked'],b['hits'],b['always'],b['transient'],*a['baseline'],*a['candidate']])
    with (p/'results.csv').open('w',newline='',encoding='utf-8')as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    (p/'data.js').write_text('const measurements='+json.dumps([dict(a,**b)for a,b in zip(rows,details)],ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
    print('Totals',np.sum(n_all,0))
    print('Both', [r['id']for r in rows if r['both']])
    print('Worst free displacement in mm',max(a['peakX'] for a in runs if a['mode']=='free')*1000)
    print('Max stroke in mm',max(a['stroke'] for a in runs+extra+trim)*1000)
    for n in ['06','189']:
        for mass in [6,9]:
            x=[r for r in extra if r['id']==n and r['ballast']==mass]
            print(n,mass,[k for k in sorted(set(r['mode']for r in x))if min(r['direction']*r['x'] for r in x if r['mode']==k)>.5])
    print('6 kg control forward and reverse > 0.5 m at 240 and 480 Hz after trim')
    print([n for n in IDS if min(r['direction']*r['x'] for r in trim if r['id']==n and r['ballast']==6 and r['direction'])>.5])
if __name__=='__main__':report()


