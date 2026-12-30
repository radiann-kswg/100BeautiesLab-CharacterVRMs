"""Read back movie metadata and verify that all full-resolution stills are non-empty."""
import bpy,hashlib,json,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
clip=bpy.data.movieclips.load(str(D/'transform.mp4'))
out=dict(size=list(clip.size),frames=clip.frame_duration,fps=clip.fps)
print('VIDEO',out,flush=True)
assert out['frames']==271 and out['size']==[800,800] and abs(out['fps']-24)<.01
out['png']={}
for stage in ['core','mid','open']:
    for view in ['angle','front','rear']+(['top'] if stage=='core' else ['under'] if stage=='open' else []):
        path=D/(stage+'-'+view+'.png')
        im=bpy.data.images.load(str(path))
        assert tuple(im.size)==(1200,1200)
        a=np.empty(len(im.pixels),'f'); im.pixels.foreach_get(a)
        std=float(np.std(a.reshape(-1,4)[:,:3]))
        assert std>.05
        out['png'][path.name]=dict(std=std,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        bpy.data.images.remove(im)
out['sha256']=hashlib.sha256((D/'transform.mp4').read_bytes()).hexdigest()
(D/'media.json').write_text(json.dumps(out,indent=2),encoding='utf8')

