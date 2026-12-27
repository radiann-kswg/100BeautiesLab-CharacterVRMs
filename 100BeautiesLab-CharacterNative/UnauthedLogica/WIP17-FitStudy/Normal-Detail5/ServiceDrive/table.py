from pathlib import Path
import json,csv,math,statistics
D=Path(__file__).resolve().parent
def read(s):return json.loads((D/s).read_bytes())
def stats(s,code):
    with (D/s/'scan.csv').open() as f:rows=[r for r in csv.DictReader(f) if float(r['profile'])==code]
    assert rows
    def vals(k):return [float(r[k])*1000 for r in rows]
    dist=list(map(abs,vals('x')))
    errors=[math.hypot(1040-abs(x),z) for x,z in zip(vals('x8'),vals('z8'))]
    return dict(code=code,n=len(rows),reach=sum(v>=500 for v in dist),short=min(dist),maxSide=max(vals('maxZ8')),
        overshoot=max(0,max(vals('peakX'))-1040),mean=statistics.mean(errors),worst=max(errors),
        slow=sum(x<=30 for x in vals('finalPeak')),drift=max(vals('from5')),floor=max(vals('floor'))/1000)
def inventory():
    result={}
    for n in ['11','27','30','273','280']:
        after='After' if n!='273' else 'Before'
        a,b=[read(group+'/'+n+'.json') for group in ['Before',after]]
        assert a['names']==b['names'] and a['steps']==b['steps']==817
        def hits(d):
            return {(i,j):{frame for x,y in spans for frame in range(round(x*4),round(y*4)+1)} for i,j,spans in d['hits']}
        pre,post=hits(a),hits(b)
        val=read('Receivers/'+n+'-summary.json')
        def only(h):return sum(not x.intersection([4,352,472,820]) for x in h.values())
        result[n]=dict(target=[sum(t[i]>0 for t in val.values()) for i in [0,1]],all=[len(pre),len(post)],
            moving=[only(pre),only(post)],added=len(post.keys()-pre.keys()),increased=sum(len(y)>len(pre.get(k,[])) for k,y in post.items()),
            freshSamples=sum(len(y-pre.get(k,set())) for k,y in post.items()))
    return result
if __name__=='__main__':print(inventory())
