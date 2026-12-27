"""Join the two independent Unity Play Mode exports, and score fixed profiles across hulls."""
from pathlib import Path
from collections import defaultdict,Counter
import csv,json,hashlib,io,sys,gzip,math
here=Path(__file__).resolve().parent
dest=here/'Physics'
def read(f):return json.loads(f.read_bytes())
def save(f,value):f.write_bytes((json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n').encode())
def combine(source):
    def join(name):
        blocks=[]
        for k in ['Final','Reserve']:
            assert (dest/'drive.json').read_bytes()==(source/k/'drive.json').read_bytes()
            lines=(source/k/(name+'.csv')).read_bytes().splitlines()
            if blocks:assert blocks[0]==lines.pop(0)
            blocks+=lines
        return b'\n'.join(blocks)+b'\n'
    (dest/'trials.csv').write_bytes(join('trials'))
    (dest/'traces.csv.gz').write_bytes(gzip.compress(join('traces'),compresslevel=6,mtime=0))
def stats(rows,sign):
    first=rows[0]
    assert len(rows)==3*len(set(r['id'] for r in rows))
    return dict(mode=first['mode'],sign=sign,minMm=min(sign*r['x'] for r in rows)*1000,
                maxMm=max(sign*r['x'] for r in rows)*1000,
                sideMm=max(r['maxZ'] for r in rows)*1000,
                lastMm=max(r['tailTravel'] for r in rows)*1000,
                endMmS=max(r['endSpeed'] for r in rows)*1000,
                strokeMm=max(r['stroke'] for r in rows)*1000,
                reverseSlip=max(r['slip'] for r in rows),n=len(rows))
def calculate():
    cases={r['id']:r for r in read(dest/'drive.json')['hulls']}
    models={r['unit']:r['sha'] for r in read(here/'checked.json')}
    run=read(here/'Unity/play.json')
    assert run['screens']==69 and run['playMode'] and all(r['ok'] and r['sha']==models[r['model'][6:]] for r in run['results'])
    db=[];seen=set()
    for r in csv.DictReader((dest/'trials.csv').read_text().splitlines()):
        n=r['id'].split('_')[0]
        assert r['sha']==cases[r['id']]['sha']==models[n]
        row={k:v if k in ('id','mode','sha') else float(v) for k,v in r.items()}
        assert row['ballast']==6 and row['vertices']==120 and row['force']<550.01
        assert all(math.isfinite(v) for v in row.values() if isinstance(v,float))
        key=(r['id'],r['mode'],r['direction'],r['hz'])
        assert key not in seen
        seen.add(key);db.append(row)
    assert len(db)==792+336
    def norm(r):return math.hypot(r['x'],r['z'])*1000
    tests={k:max(norm(r) for r in db if r['mode']==k) for k in ['free','ice']}
    assert max(tests.values())<.05
    sim={}
    for n in models:
        names=[k for k in cases if k.split('_')[0]==n]
        query=[r for r in db if r['id'] in names]
        sim[n]=dict(mass=cases[n]['mass'],yaw=cases[n]['phi'],name=names,summary={},holdMaxMm=max(norm(r) for r in query if r['mode']=='hold'))
        for key in names+['all']:
            directions=[]
            for sign in [1,-1]:
                groups=defaultdict(list)
                for r in query:
                    if r['direction']==sign and r['mode'] not in ('free','ice') and (r['id']==key or key=='all'):
                        groups[r['mode']].append(r)
                results=[stats(v,sign) for v in groups.values()]
                # Compare on worst-case signed displacement. Among sufficient runs, favour low lateral/terminal travel.
                results.sort(key=lambda t:(t['minMm']<=500,t['sideMm']+t['lastMm'] if t['minMm']>500 else -t['minMm']))
                directions.append(results)
            sim[n]['summary'][key]=directions
            print(n,key,*[(x[0]['mode'],*[round(x[0][k]) for k in ('minMm','sideMm','lastMm')]) for x in directions])
    print('controls',tests)
    save(dest/'scores.json',dict(total=len(db),controlsMm=tests,models=sim))
if __name__=='__main__':
    if len(sys.argv)>1:combine(Path(sys.argv[1]))
    calculate()