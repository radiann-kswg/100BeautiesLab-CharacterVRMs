"""Check final OptiX images and inputs. Copy only the six reviewed stills and their manifest."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageStat

here=Path(__file__).resolve().parent
root=here.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def save(f,data):
    if f.exists():
        if f.read_bytes()!=data:raise FileExistsError(f)
    else:
        with f.open('xb') as out:out.write(data)
def record(folder):
    assert folder.parent.resolve()==(root/'.cache/72ts-bodydock-r10').resolve()
    assert folder.name.startswith('final-')
    log=(folder/'render.log').read_text(encoding='utf8',errors='replace')
    assert 'DOCK COMPLETE' in log and '5060 Ti' in log and 'GPU ONLY' in log
    source=Path((folder.parent/'source.txt').read_text(encoding='utf-8-sig').strip())
    info={'blender':log.splitlines()[0],'files':{}}
    pending={}
    for k in ('4030','4052'):
        model=read(source/k/'h.json')
        original=here.parent/model['source']
        ball=here.parent/'72TS-ArmorCore-r10'/k/'ball.glb'
        assert sha(original)==model['sha']
        assert sha(ball)==read(ball.with_suffix('.json'))['sha256']
        images=[]
        for j in (7,8,9):
            base=folder/k/f'{j:02d}'
            meta=read(base.with_suffix('.json'))
            assert meta['id']==k and meta['view']==j
            assert meta['H']==sha(original) and meta['ball']==sha(ball)
            assert meta['lights']>=3 and len(meta['objects'])>120
            assert meta['gpu'] in ('OPTIX','CUDA') and meta['denoiser']=='OPTIX'
            assert meta['samples']>=28 and base.with_suffix('.blend').stat().st_size>100000
            png=base.with_suffix('.png')
            with Image.open(png) as image:
                assert image.size==(1680,1400) and min(ImageStat.Stat(image).stddev)>15
            images.append(dict(view=j,sha256=sha(png),centre_mm=meta['centre'],H_mm=meta['height'],
                          objects=len(meta['objects']),device=meta['gpu'],samples=meta['samples'],
                          denoiser=meta['denoiser'],camera=meta['camera']))
            pending[here/k/png.name]=png
        assert len({i['sha256'] for i in images})==3
        info['files'][k]=dict(armor=model['source'],armor_sha256=sha(original),
            core=str(ball.relative_to(here.parent)),core_sha256=sha(ball),renders=images)
    for dest,png in pending.items():
        print(dest.name,sha(png))
        if '--save' in sys.argv:
            dest.parent.mkdir(exist_ok=True)
            save(dest,png.read_bytes())
    if '--save' in sys.argv:save(here/'review.json',(json.dumps(info,indent=2)+'\n').encode())

if __name__=='__main__':record(Path(sys.argv[1]))
