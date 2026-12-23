"""Cut the bushing, contact stripe and wrist path pockets ONCE in the arm prototype."""
from source_parts import SourceParts,Path,np
from scipy.spatial.transform import Rotation
import sys
sys.path.insert(0,str(Path(__file__).parent/'_lib'))
from manifold3d import Mesh,Manifold
src=SourceParts('7274IS181-arm-module.glb')
clip=src.doc['animations'][0];tags=src.doc['nodes']
keys={c['target']['node']:src.fetch(clip['samplers'][c['sampler']]['output']) for c in clip['channels'] if c['target']['path']=='rotation'}
shapes={}
for i,n in enumerate(tags[:8]):
    for j,p in enumerate(src.doc['meshes'][n['mesh']]['primitives']):
        pos,t=src.part(p)
        verts,ix=np.unique(pos,axis=0,return_inverse=True)
        body=Manifold(Mesh(np.array(verts*1000,dtype='f'),np.array(ix.reshape(-1)[t],dtype='uint32')))
        assert body.num_tri()>0
        shapes[i,j]=body
def pose(i,f):
    m=np.eye(4)
    m[:3,3]=np.array(tags[i]['translation'])*1000
    m[:3,:3]=Rotation.from_quat(keys[i][f]).as_matrix()
    if i%4==0:m=pose(i+1,f)@m
    return m
def dilate(body,d):
    b=np.array(body.bounding_box()).reshape(2,-1)
    ctr=b.mean(0)
    return body.translate(-ctr).scale(1+2*d/(b[1]-b[0])).translate(ctr)
out={}
def cut(target,cutter,rect):
    i,j=target;k,l=cutter
    old=shapes[target]
    pocket=shapes[cutter].minkowski_sum(Manifold.cube((.38,.38,.38),True)) if l==0 else dilate(shapes[cutter],.21)
    for f in rect:
        a=np.eye(4) if k%4==3 else pose(k,f)
        b=np.eye(4) if i%4==3 else pose(i,f)
        m=np.linalg.inv(b)@a
        shape=pocket.transform(m[:3])
        if (shapes[target]^shape).volume()>1e-7:shapes[target]=shapes[target]-shape
    new=shapes[target]
    print(target,cutter,round(old.volume()-new.volume(),2),new.num_tri(),new.status())
    assert new.volume()>old.volume()*(.6 if j==1 else .75) and new.num_tri()>0
    obj=new.simplify(.002).to_mesh()
    out[f'p{i}_{j}']=obj.vert_properties[:,:3]/1000
    out[f'f{i}_{j}']=obj.tri_verts
for base in [0,4]:
    cut((base+2,0),(base+3,2),range(73,88))
    cut((base+2,1),(base+3,0),range(73,88))
    cut((base+3,0),(base,0),range(71,88))
    cut((base+3,1),(base,0),range(71,88))
np.savez('Skins/ArmRelief.npz',**out)
