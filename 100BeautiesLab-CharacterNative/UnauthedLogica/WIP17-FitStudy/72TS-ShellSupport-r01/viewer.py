"""Pack the verified GLBs into a local-only WebGL2 viewer."""
from pathlib import Path
import base64,hashlib,json,zlib,math
D=Path(__file__).resolve().parent
def read(name):return json.loads((D/name).read_text('utf8'))
def down(v):return f'{math.floor(v*1000)/1000:.3f}'
def up(v):return f'{math.ceil(v*1000)/1000:.3f}'
def build():
    src={}
    for m,g,s in zip(read('reload.json'),read('readback.json'),read('intervals.json')['results'],strict=True):
        k=m['key'];assert k==s['key']==g['key']
        audit=read(k+'-audit.json')
        data=(D/('72TS'+k+'-ShellSupport.glb')).read_bytes()
        assert hashlib.sha256(data).hexdigest()==m['glb_sha256']==g['glb_sha256']
        assert g['triangles']==m['triangles']
        assert max(r.get('return_error',0) for r in m['measurements_mm'].values())<.0005
        src[k]=dict(glb=base64.b64encode(zlib.compress(data,1)).decode('ascii'),metrics=[
          up(audit['diameter_bound']),str(int(audit['stroke'])),down(s['open_halfspace']['gap']),
          down(audit['closure_clearance']),f"{audit['post_clearance']:.2f}",down(audit['bearing_lap'])])
    html=(D/'viewer.template').read_text('utf8').replace('DATA_PLACEHOLDER',json.dumps(src,separators=(',',':')))
    (D/'index.html').write_text(html,'utf8')
    print('Offline WebGL',list(src),len(html))
if __name__=='__main__':build()
