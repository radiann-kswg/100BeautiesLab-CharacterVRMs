import numpy as np,struct,json
from pathlib import Path
import sys
p=Path(sys.argv[1])
with p.open('rb') as f:
 f.seek(12);n=struct.unpack('<I',f.read(4))[0];f.read(4);d=json.loads(f.read(n));f.read(8);raw=f.read()
def read(i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
 return np.frombuffer(raw,{5123:'<u2',5126:'<f4',5125:'<u4',5121:'u1'}[a['componentType']],count=a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
bones=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
import hashlib, fcl
from scipy.spatial.transform import Rotation
J=d['skins'][0]['joints']
rest=read(d['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
an=d['animations'][0]
tr={(c['target']['node'],c['target']['path']):read(an['samplers'][c['sampler']]['output']) for c in an['channels']}
size=len(next(iter(tr.values())))
parent={c:i for i,x in enumerate(d['nodes']) for c in x.get('children',[])}
W={};skin={}
for i,j in enumerate(J):
 node=d['nodes'][j];a=np.tile(np.eye(4),(size,1,1))
 a[:,:3,3]=tr.get((j,'translation'),node.get('translation',[0]*3))
 a[:,:3,:3]=Rotation.from_quat(tr.get((j,'rotation'),node.get('rotation',[0,0,0,1]))).as_matrix()
 W[j]=W[parent[j]]@a if j in parent else a
 skin[bones[i]]=W[j]@rest[i]
geo={}
for m in d['meshes']:
 pr=m['primitives'][0];a=pr['attributes'];b=bones[read(a['JOINTS_0'])[0,0]]
 if not b.startswith('LD1_'):
  v=read(a['POSITION']).astype(float)*1000;faces=read(pr['indices']).reshape(-1,3).astype('i4')
  geo.setdefault(b,[]).append((v,faces))
def obj(b):
 vs=[];fs=[];n=0
 for v,f in geo[b]:
  vs.append(v);fs.append(f+n);n+=len(v)
 m=fcl.BVHModel();m.beginModel(sum(map(len,fs)),n);m.addSubModel(np.vstack(vs),np.vstack(fs));m.endModel()
 return fcl.CollisionObject(m)
def gap(a,b):
 x,y=obj(a),obj(b);mats=np.linalg.inv(skin[a])@skin[b];samples=[]
 for M in mats:
  y.setTransform(fcl.Transform(M[:3,:3].copy(),M[:3,3]*1000))
  samples.append(max(0.,fcl.distance(x,y,fcl.DistanceRequest(),fcl.DistanceResult())))
 return dict(minMm=round(min(samples),5),maxMm=round(max(samples),5),peakFrame=int(np.argmax(samples))+1)
def closest(name,allowed):
 x=obj(name)
 minima=np.full(size,1.e6)
 who=['']*size
 for b in allowed:
  y=obj(b)
  for f,M in enumerate(np.linalg.inv(skin[name])@skin[b]):
   y.setTransform(fcl.Transform(M[:3,:3].copy(),M[:3,3]*1000))
   value=max(0.,fcl.distance(x,y,fcl.DistanceRequest(),fcl.DistanceResult()))
   if value<minima[f]:
    minima[f]=value;who[f]=b
 return dict(nearest=sorted(set(who)),minMm=float(minima.min()),maxMm=float(minima.max()),peakFrame=int(minima.argmax()+1))
report=dict(sha=hashlib.sha256(p.read_bytes()).hexdigest(),count=size,pairs={})
for i,s in enumerate(['right','left']):
 k='Fit_Lift'+str(i);c='Fit_Cross'+str(i);w='Fit_Wrist'+str(i);r='Fit_Collar'+str(i)
 for a,b in [(s+'Hand',w),(w,k+'4'),(w,k+'0'),(k+'0',r),(k+'4',r),(c,r),(c,s+'LowerArm')]+[(k+str(j),k+str(j+1)) for j in range(4)]:
  report['pairs'][a+' / '+b]=gap(a,b)
report['nearestHost']={n:closest(n,[b for b in geo if not b.startswith('Fit_')]) for n in ['Fit_Wrist0','Fit_Wrist1','Fit_Cross0','Fit_Cross1']}
report['axialOverlap']={}
for i in ['0','1']:
 for j in range(4):
  def interval(b):
   pts=geo[b][0][0]
   axis=skin['Fit_Lift'+i+'0'][:,:3,1]
   dot=np.einsum('ij,tkj,tk->ti',pts,skin[b][:,:3,:3],axis)+np.sum(skin[b][:,:3,3]*axis,axis=1)[:,None]*1000
   return dot.min(1),dot.max(1)
  a,b=interval('Fit_Lift'+i+str(j));c,e=interval('Fit_Lift'+i+str(j+1))
  report['axialOverlap'][i+str(j)]=float((np.minimum(b,e)-np.maximum(a,c)).min())
print(report['nearestHost'],report['axialOverlap'])
Path(sys.argv[2]).write_text(json.dumps(report,indent=1)+'\n')
