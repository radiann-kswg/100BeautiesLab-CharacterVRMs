from table import *
import hashlib,re,sys
import numpy as np
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def verify():
    shots=read('Unity/play.json')
    assert shots['playMode'] and len(shots['results'])==5 and shots['screens']==108
    for info in shots['results']:
        tag=info['model'];n=tag[6:]
        folder=D/'Models'/tag
        sha=digest(folder/(tag+'-WIP.vrm'))
        assert info['ok'] and info['sha']==sha==read(n+'-support.json')['sha']
        source=read(n+'-route.json')['sha']
        if n in ('27','30'):
            b=read(n+'-bake.json')
            assert b['trial']==sha and b['shapeSource']==source
        else:assert sha==source
        assert source==read(('After/' if n!='273' else 'Before/')+n+'.json')['sha']
        assert source==read('Receivers/'+n+'-pairs.json')['sha']
        b=read('Blender/'+tag+'.json')
        assert b['sha']==sha and b['blend']==digest(D/'Blender'/(tag+'-Service.blend'))
        assert max(read('Blender/'+tag+'-bounds.json').values())<.01
        assert all(read(p.relative_to(D)).get('trial',sha)==sha for p in folder.glob('*.json'))
        assert info['checks']==205 and info['rideChecks']==398
        print(n,sha[:12],flush=True)

def render():
    pairs=inventory()
    for x in pairs.values():assert x['increased']==0 and x['freshSamples']==0
    stages=['Tune','Confirm','Restart','Lip','Cross','Calibrate']
    trials={k:[read(k+'/audit.json')[a] for a in ('runs','samples')] for k in stages}
    tests={}
    base=json.loads((D.parent/'EdgeDrive/index.html').read_text(encoding='utf8').split('const list=')[1].splitlines()[0].rstrip(';'))
    assert {'7274IS'+n+'-F'+s+'.png' for n in base for s in base[n]}=={p.name for p in (D/'Unity').glob('*.png')}
    notes={}
    for n,s in pairs.items():
        text=lambda k:' → '.join(map(str,s[k]))
        notes[n]='接地保護の検査対象　'+text('target')+'組　／　全身の変形途中のみ　'+text('moving')+'組'
        if n=='273':notes[n]+='　前回の裏面調整版を維持。'
    for n,f0,r0 in [('27',16030208,8420021),('30',12920305,16350305)]:
        b=read(n+'-bake.json')
        for direction,prior,trial,stage in [('F',f0,b['forward'],'Confirm'),('R',r0,b['reverse'],b['reverseSet'])]:
            if stage!='Confirm':prior=116350305
            tests[n+direction]=dict(stage=stage,old=stats(stage,prior),new=stats(stage,trial))
    report=dict(pairs=pairs,stages=trials,controls=tests)
    (D/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    template=(D.parent/'EdgeDrive/index.html').read_text(encoding='utf8')
    paths=json.loads(template.split('const paths=')[1].splitlines()[0].rstrip(';'))
    for n in ('27','30'):
        b=read(n+'-bake.json')
        for label,key,stage in [('F','forward','Confirm'),('R','reverse',b['reverseSet'])]:
            track=D/(n+label+'-track.json')
            pose=D.parents[4]/'.cache'/'service-drive'/stage/'poses.bin'
            if pose.exists():
                raw=np.memmap(pose,dtype='<f4',mode='r').reshape(-1,9)
                with (D/stage/'scan.csv').open() as stream:
                    sel=[t for t in csv.DictReader(stream) if t['id']==n+'_A_3' and float(t['hz'])==360 and abs(float(t['friction'])-.5)<1e-5 and float(t['profile'])==b[key]]
                assert len(sel)==1
                t=sel[0]
                v=raw[int(t['start']):int(t['end']):15,5:7].copy()
                v[0]=0
                assert len(v)==193
                x=np.round(v*[1000 if label=='F' else -1000,1000],3).tolist()
                track.write_text(json.dumps(x)+'\n')
            paths[n+label]=read(track.name)
    data=json.dumps
    html=template.split('<button hidden id="relief"')[0].replace('接地保護と制動の比較','扉の収納と走行検査')+'<figure>'+template.split('<figure>')[1].split('<div id="panel"')[0]
    html+='''<footer><a id="model">試作VRM</a><a id="edit">編集用 Blender</a><a id="ride">走行データ</a><a href="README.md">検査条件と制約</a><a href="Unity/play.json">Unity記録</a></footer>
<div id="panel"></div>
<p>108枚は今回のVRMからUnityで撮影。再生用の上下位置は外装に合わせているよ。走行の数値は補正前の物理試験から集計したよ。</p>
<script>
'''
    html+='const list='+data(base)+'\nconst notes='+data(notes,ensure_ascii=False)+'\nconst stats='+data(tests)+'\n'
    html+='const paths='+data(paths)+'\nconst $=id'+template.split('const $=id')[1]
    html=html[:html.index('function folder()')]+'''function folder(){return ""}
'''+html[html.index('function pick(k)'):]
    html=html[:html.index(' $("relief")')]+''' $("edit").href="Blender/"+tag+"-Service.blend"
 $("note").textContent=notes[n]
'''+html[html.index(' let html='):]
    html=html.replace('36条件','60条件').replace('/36','/60').replace('s.worst.toFixed','s.maxSide.toFixed').replace('s.over.toFixed','s.overshoot.toFixed').replace('s.error.toFixed','s.mean.toFixed')
    html=html.replace('<th>最大横ずれ','<th>500 mm到達</th><th>最大横ずれ').replace("+'</td><td>'+s.maxSide","+'</td><td>'+s.reach+'/60</td><td>'+s.maxSide")
    html=html.replace("s.quiet","s.slow").replace("60条件の比較","条件別の比較").replace("+'/60</td>","+'/'+s.n+'</td>")
    html=html.replace('行き過ぎは開始5秒まで','30の前進は基準を維持。後退は形状別に調整した102条件。ほかは各60条件。行き過ぎは開始5秒まで')
    assert 's.quiet' not in html and '/60</td>' not in html
    (D/'index.html').write_text(html.rstrip()+'\n',encoding='utf8')
if __name__=='__main__':
    verify()
    render()
