"""Read Unity measurements, verify against r07 inputs and publish only a complete batch."""
from pathlib import Path
import csv, sys, json, hashlib
import numpy as np
from prepare import here, src, player, read, sha, unpack, names, paths, carrier, target, world, parent_of, sample
from scipy.spatial.transform import Rotation

def color(rgb):
    return ''.join('%02X'%v for v in np.rint(np.clip(rgb,0,1)*255).astype(int))

def srgb(values):
    x=np.array(values[:3])
    return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)

def verify_lights(k,item,rows):
    file=target(k)
    packet=read(file.with_name(file.name.replace('WIP.vrm','lights.json')))
    g,_=unpack(file)
    custom=g['extensions']['VRMC_vrm']['expressions']['custom']
    n=item['grid']+item['extra']
    actual=np.array([[float(x) for x in r['weights'].split()] for r in rows])
    expected=np.zeros_like(actual)
    expected[n:-1]=packet['weights']
    assert [r['phase'] for r in rows]==['CoreDeploy']*n+['cycle']*item['cycle']+['reset']
    assert max(float(r['weightError']) for r in rows)<1e-6 and np.max(abs(actual-expected))<1e-6
    colors=np.array([r['colors'].split() for r in rows])
    result=dict(maxWeightError=float(np.max(abs(actual-expected))),materialSamples=int(colors.size))
    if k=='4052':
        choices=expected.copy()
        choices[:,0]=1-choices[:,0]
        assert np.max(choices.sum(1))==1
        assert item['materials']==['IS TS selection '+str(i+1) for i in range(4)]
        references=[]
        for key in packet['expressions'][:2]:
            m=g['materials'][custom[key]['materialColorBinds'][0]['material']]
            references.append(color(srgb(m['pbrMetallicRoughness']['baseColorFactor']))+'/'+
                              color(srgb(m['extensions']['VRMC_materials_mtoon']['shadeColorFactor'])))
        assert references[0]!=references[1]
        desired=np.where(choices>0,references[0],references[1])
        result.update(red=references[0],gold=references[1],colorMismatch=int((colors!=desired).sum()))
        blades=np.array([[float(x) for x in r['blades'].split()] for r in rows])*[1,-1,-1,1]
        travel=blades-blades[n:-1].min(0)
        selected=travel>.085
        assert np.array_equal(selected,choices.astype(bool))
        result.update(travelMM=(travel.max(0)*1000).tolist(),
                      cycleCounts=np.bincount((selected[n:-1]@np.arange(1,5)),minlength=5).tolist())
        assert np.array_equal(np.flatnonzero(choices[:,0]==0),np.flatnonzero(expected[:,0]==1))
    else:
        # Compare rendered material properties with the expression interpolation, in Unity RGB.
        mismatches=0
        for j,key in enumerate(packet['expressions']):
            bind,=custom[key]['materialColorBinds']
            assert bind['type']=='emissionColor'
            targetColor=np.array(bind['targetValue'][:3])
            base=np.asarray(g['materials'][bind['material']]['emissiveFactor'])
            expectedRGB=base+expected[:,j,None]*(targetColor-base)
            mismatches+=sum(color(rgb)!=v for rgb,v in zip(expectedRGB,colors[:,j]))
            assert len(set(colors[n:-1,j]))>1
        result.update(colorMismatch=int(mismatches))
    return result

def landmarks(item,times):
    k=item['id']
    d,b=unpack(carrier(k))
    tracks=paths(d,b)
    idx=names(d)
    parents=parent_of(d)
    cache={}
    def matrix(i):
        if i in cache:return cache[i]
        node=d['nodes'][i]
        def vals(prop,default):
            key=node['name'],prop
            if key in tracks:return sample(tracks[key],times)
            return np.tile(node.get(prop,default),(len(times),1))
        x=np.broadcast_to(np.eye(4),(len(times),4,4)).copy()
        x[:,:3,3]=vals('translation',[0,0,0])
        x[:,:3,:3]=Rotation.from_quat(vals('rotation',[0,0,0,1])).as_matrix()
        if i in parents:x=matrix(parents[i])@x
        cache[i]=x
        return x
    def height(name,z):
        return (matrix(idx[name])@np.array([0,0,z,1]))[:,1]
    marks=['Transfer__Core','Head__Plaque','Head__TS head',k+'_Door_1',k+'_Door_2','Shell__-1']
    return np.column_stack([height('Landing__pad',item['pad']),height('Study__Lift',item['lift'])]+
                           [matrix(idx[name])[:,:3,3] for name in marks])*1000

def stats(a):
    return dict(samples=len(a),mm=float(a[:,2].max()),deg=float(a[:,4].max()),mismatches=int(np.count_nonzero(a[:,6])))

def verify(p,item):
    k=item['id']
    assert sha(target(k))==item['sha'] and sha(carrier(k))==item['carrier']
    for f,h in item['files'].items():assert sha(target(k).parent/f)==h
    csvfile=p/(k+'.csv')
    lampfile=p/(k+'-lights.csv')
    a=np.loadtxt(csvfile,delimiter=',',skiprows=1)
    rows=list(csv.DictReader(lampfile.open()))
    n=item['grid']+item['extra']
    assert a.shape==(n+item['cycle']+1,27) and np.isfinite(a).all()
    assert np.array_equal(a[:,0],np.arange(len(a))) and [int(r['sample']) for r in rows]==list(range(len(a)))
    t=a[:n,1].astype('<f')
    assert hashlib.sha256(t.tobytes()).hexdigest()==item['timesSHA']
    assert np.array_equal(a[n:-1,1].astype('f'),t[:item['cycle']])
    marks=landmarks(item,t)
    err=float(abs(marks-a[:n,7:]).max())
    xyz=a[:item['grid'],7:]
    rev=float(abs(xyz-xyz[::-1]).max())
    support=float(abs(a[:n,7]-a[:n,8]).max())
    result=dict(id=k,grid=stats(a[:item['grid']]),extra=stats(a[item['grid']:n]),
                cycle=stats(a[n:-1]),reset=stats(a[-1:]),poseMM=err,supportMM=support,
                reverseMM=rev,csv=sha(csvfile),lightsCSV=sha(lampfile))
    print(result,flush=True)
    result['lights']=verify_lights(k,item,rows)
    print(result['lights'],flush=True)
    return result

def selection(p):
    from PIL import Image,ImageDraw,ImageFont
    board=Image.new('RGB',(2500,570),'#152435')
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',21)
    rows=list(csv.DictReader((p/'4052-lights.csv').open()))
    for i,f in enumerate([0,8,26,50,74]):
        j=next(int(r['sample']) for r in rows if r['phase']=='cycle' and int(r['frame'])==f)
        rgb=rows[j]['colors'].split()
        states=[str(h+1) for h,value in enumerate(rgb) if value.startswith('CB1D27/')]
        assert len(states)<=1
        label=(states[0]+'番が赤') if states else '全て金'
        img=Image.open(p/f'4052-{j}-top.png').convert('RGB')
        board.paste(img.crop((230,0,730,500)),(500*i,0))
        pen.text((500*i+28,536),f'4052    F{f:02d}    '+label,font=font,fill='#f1f6fa',anchor='lm')
    board.save(p/'4052-selection.png')
    save('4052-selection.png',(p/'4052-selection.png').read_bytes())

def save(name,content):
    path=here/name
    if path.exists():
        assert path.read_bytes()==content, str(path)+' already exists'
    else:
        with path.open('xb') as stream:stream.write(content)

def review(p,item):
    from PIL import Image,ImageDraw,ImageFont
    k=item['id']
    folder=here.parent/('72TS4060-Pivot-r07' if k=='4060' else '72TS-Check-Detail-r07')
    normal=[folder/(k+'-102'+x+'.png') for x in ['-front','','-back']]
    frames=[p/(k+'-'+s+'.png') for s in ['000-front','000-angle','000-back','150','198-close','285-close']]+normal
    board=Image.new('RGB',(2016,1764),'#152435')
    pen=ImageDraw.Draw(board)
    def label(x,y,s,size=23,bold=False,color='#f1f6fa'):
        font=ImageFont.truetype('C:/Windows/Fonts/meiryo'+('b' if bold else '')+'.ttc',size)
        pen.text((x,y),s,font=font,fill=color,anchor='lm')
    label(32,51,'72TS'+k+'    /    武装 H と通常姿',38,True)
    label(1458,53,'r07     •     Unity Play Mode     /     判定用試作',23,True,'#94e2d5')
    captions=['武装　正面','武装　斜め','武装　背面','F150　コア取り出し完了','F198　下降後の閉殻コア','F285　展開後のコア',
              '通常姿　正面','通常姿　斜め','通常姿　背面']
    for i,f in enumerate(frames):
        img=Image.open(f).convert('RGB')
        assert img.size==(960,720) and np.asarray(img).std()>5
        x,y=32+i%3*656,100+i//3*536
        board.paste(img.resize((640,480),Image.Resampling.LANCZOS),(x,y))
        label(x+4,y+506,captions[i],22,True)
    pen.line((32,1710,1984,1710),'#56717e',1)
    label(32,1737,'上・中段　統合武装VRM　／　下段　通常姿の単体試験 F102　　各画像は撮影倍率が異なります。',19,False,'#bed1dc')
    label(1690,1737,'VRM   '+item['sha'][:12],19,False,'#94e2d5')
    board.save(p/(k+'-review.png'),compress_level=4)
    return {f.relative_to(here.parent).as_posix():sha(f) for f in normal}

if __name__=='__main__':
    p=Path(sys.argv[1])
    manifest=read(p/'inputs.json')
    assert [i['id'] for i in manifest['items']]==['4030','4052','4060']
    for name,digest in manifest['scripts'].items():
        assert sha((here if name.startswith('TSArmored') else player)/name)==digest
    report=[verify(p,it) for it in manifest['items']]
    if '--save' in sys.argv:
        log=(p/'play.log').read_text(encoding='utf8',errors='replace')
        assert 'R07H COMPLETE 3' in log and 'RTX 5060 Ti Direct3D11' in log
        relay='[RelayService] Bus validation failed: TaskCanceledException: A task was canceled.'
        assert 'Shader error' not in log and 'Exception: ' not in log.replace(relay,'') and 'error CS' not in log
        print('Editor relay cancellations',log.count(relay))
        for r in report:
            assert all(r[key]['mismatches']==0 and r[key]['mm']<.01 and r[key]['deg']<.01 for key in ('grid','extra','cycle','reset'))
            assert max(r['poseMM'],r['reverseMM'],r['supportMM'])<.01 and not r['lights']['colorMismatch']
        for it,r in zip(manifest['items'],report):
            k=it['id']
            r['normalImages']=review(p,it)
            r['shots']=len(list(p.glob(k+'-[0-9]*.png')))
            for suffix in ['.csv','-lights.csv','-review.png','-000-XVI.png','-285-plate.png']:
                save(k+suffix,(p/(k+suffix)).read_bytes())
        selection(p)
        save('inputs.json',(p/'inputs.json').read_bytes())
        save('results.json',(json.dumps(report,indent=2)+'\n').encode())

