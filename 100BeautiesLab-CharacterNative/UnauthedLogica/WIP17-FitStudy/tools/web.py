"""Mirror local binaries inside a JS file to support file:// without fetch or a server."""
from pathlib import Path
import base64, json, hashlib
W=Path(__file__).resolve().parents[1]
data={}
for k in 'ABCDEFG':
    d=W/'Modules'/k
    check=json.loads((d/'check.json').read_text())
    blob=(d/(k+'.glb')).read_bytes()
    assert check['sha256']==hashlib.sha256(blob).hexdigest() and not check['intersections']
    data[k]=dict(glb=base64.b64encode(blob).decode(),check=check)
(W/'clips.js').write_text('const clips='+json.dumps(data,separators=(',',':'))+';\n',encoding='utf8')
