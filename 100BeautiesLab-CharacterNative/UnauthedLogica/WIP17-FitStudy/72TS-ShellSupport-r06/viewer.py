"""Create an offline WebGL2 presentation using only roundtripped binaries."""
from assemble import HERE,SOURCES,files,read,sha
from base64 import b64encode
import zlib,json,math
def down(x):return f'{math.floor(x*1000)/1000:.3f}'
src={}
for tag,r in zip(SOURCES,read(HERE/'results.json'),strict=True):
    f=files(tag)[2]
    assert sha(f)==r['sha256']
    k=tag[:4]
    meta=src[k]['metrics'] if tag.endswith('-drive') else [
        f"{math.ceil(r['closed_radius']*2000)/1000:.3f}",dict(zip(SOURCES,['252','272','320']))[k],
        down(r['minimum_open_gap']),down(r['closed_margin']),down(r['guide_gap']),down(r['min_guide_lap'])]
    src[tag]=dict(glb=b64encode(zlib.compress(f.read_bytes(),1)).decode(),metrics=meta)
html=(HERE/'viewer.template').read_text('utf8').replace('DATA_PLACEHOLDER',json.dumps(src,separators=(',',':')))
(HERE/'index.html').write_bytes(html.encode('utf-8'))
print('WebGL',list(src),len(html))
