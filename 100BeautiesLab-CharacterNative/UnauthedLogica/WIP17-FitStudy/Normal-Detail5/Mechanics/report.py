"""Export a self-contained local report using real Unity frames and trace samples."""
from score import *
p=dest/'Extra'
if len(sys.argv)>1:
    src=Path(sys.argv[1])
    assert (src/'drive.json').read_bytes()==(dest/'extra.json').read_bytes()
    p.mkdir(exist_ok=True,parents=True)
    (p/'trials.csv').write_bytes((src/'trials.csv').read_bytes().replace(b'\r\n',b'\n'))
    (p/'traces.csv.gz').write_bytes(gzip.compress((src/'traces.csv').read_bytes().replace(b'\r\n',b'\n'),compresslevel=6,mtime=0))
    sys.exit(0)
s=read(dest/'scores.json')['models']
db={r['unit']:r for r in read(here/'checked.json')}
for r in read(here/'Unity/play.json')['results']:
    n=r['model'][6:]
    db[n].update(best=[arr[0] for arr in s[n]['summary'][n]],height=r['heightMm'],drift=read(here/'drift.json')[n]['drift_max_mm'])
h={a['id']:dict(yaw=a['phi'],tilt=a.get('initialBankDeg',0),kg=a['mass']) for k in ['drive','extra'] for a in read(dest/(k+'.json'))['hulls']}
extra=list(csv.DictReader((p/'trials.csv').read_text().splitlines()))
assert len(extra)==576 and all(r['sha']==db[r['id'].split('_')[0].split('@')[0]]['sha'] for r in extra)
assert max(math.hypot(float(r['x']),float(r['z'])) for r in extra if r['mode'] in ('free','ice'))<.00005
a=read(dest/'tracks.json')['tracks']
a.update(read(dest/'extraTracks.json')['tracks'])
assert set(a)==set(h)
for n in ('27','30'):
    for phi in (['84','90'] if n=='27' else ['80.5','90']):
        both=defaultdict(list)
        for key in (n+'@'+phi,n+'_alt@'+phi):
            for r in a[key]:both[r['sign'],r['mode']].append(r)
        for sign in (1,-1):
            cand=[]
            for (d,k),rows in both.items():
                if sign!=d:continue
                z,t=[max(r[x] for r in rows) for x in ['sideMm','lastMm']]
                dist=min(r['minMm'] for r in rows)
                cand.append((z+t if dist>500 else 10000-dist,k,round(dist),round(z),round(t)))
            print(n,phi,sign,sorted(cand)[0])
for n in db:
 print(n, 'gap at baseline',[(r['mode'],r['floorMm']) for r in a[n] if any(k['mode']==r['mode'] and k['sign']==r['sign'] for k in db[n]['best'])])
for group in a.values():
    for t in group:
        for k in list(t):
            if type(t[k])==float:t[k]=round(t[k],4)
(here/'data.js').write_bytes(('const DATA='+json.dumps(dict(units=db,hull=h,track=a),ensure_ascii=False,separators=(',',':'))+';\n').encode())
