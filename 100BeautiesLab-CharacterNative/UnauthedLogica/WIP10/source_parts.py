"""Data only. Read the two GLBs supplied by Claude. Numerals by RadianN_kswg, CC BY 4.0."""
import numpy as np
import json,struct
from pathlib import Path
class SourceParts:
    def __init__(self,name):
        self.raw=(Path(__file__).parent/'Source'/name).read_bytes()
        n=struct.unpack_from('<I',self.raw,12)[0]
        self.doc=json.loads(self.raw[20:20+n]);self.start=28+n
    def fetch(self,i):
        a=self.doc['accessors'][i]; v=self.doc['bufferViews'][a['bufferView']]
        w={'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
        assert not v.get('byteStride') and not a.get('sparse')
        return np.frombuffer(self.raw,{5125:'<u4',5123:'<u2',5126:'<f4'}[a['componentType']],a['count']*w,self.start+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
    def part(self,p):
        a=self.fetch(p['attributes']['POSITION']).astype('float64')
        return a,self.fetch(p['indices']).reshape(-1,3)
def hallmark(num):
    src=SourceParts('7274-brand-numerals-penchant.glb')
    obj=next(m for m in src.doc['meshes'] if m['name']=='brand'+num)
    a,f=src.part(obj['primitives'][0])
    a=a[:,[0,2,1]]*[1000,-1000,1000]
    v,indices=np.unique(a,axis=0,return_inverse=True)
    return v-(v.min(0)+v.max(0))/2,indices.reshape(-1)[f]
def fit_brand(num,original):
    v,faces=hallmark(num)
    for key,(src,f,material) in list(original.items()):
        if not (key.startswith('no ') or key in ['L no','R no'] or key.startswith('temple no')):continue
        points=v
        if key.startswith('temple'):
            points=points[:,[1,0,2]]*np.array([-1,1,1])*np.array([1,1,1] if src[:,0].mean()>0 else [-1,-1,1])
        # Size at build time only. Preserve each original recess and its contact plane.
        original[key]=(points*np.ptp(src,axis=0)/np.ptp(points,axis=0)+(src.min(0)+src.max(0))/2,faces,material)

