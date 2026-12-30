"""R12 search and rigid support geometry. Local millimetres, Z up."""
from pathlib import Path
import sys, os, tempfile, json
sys.dont_write_bytecode = True
D = Path(__file__).resolve().parent
R11 = D.parent/"72TS-ArmorCore-r11"
sys.path.insert(0,str(R11))
from finish import host,verify,build,np,C,require,digest,pack,save,deepcopy
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
SHA = {"4030":"b6a3d9e8fc45708c31229526e53c0be99067770436730e5216b1503b306f762c",
       "4052":"eaaf4da056890498ff2fe29797bfb8d563b1db6769dd9b608498cd623f7ee838"}
clock = np.arange(103)/24

def norm(x):
    return np.linalg.norm(x,axis=-1)
def unit(x):
    return x/norm(x)[...,None]

class Model:
    def __init__(self,k,source=None):
        self.k=k
        self.v=v=verify.File(source or R11/k/"CoreDeploy.glb")
        require(source or v.sha==SHA[k],"revision")
        motion = v.motion()
        self.names = [n["name"] for n in v.nodes[1:]]
        self.names0 = [n for n in self.names if n.startswith("Armor__")]
        pos,rot,parts,mesh=[],[],[],[]
        for i,n in enumerate(v.nodes[1:]):
            name = self.names[i]
            def get(tag,default):
                if (name,tag) not in motion:
                    return np.tile(n.get(tag,default),(len(clock),1))
                t,x=motion[name,tag]
                return x[np.maximum(0,np.searchsorted(t,clock,"right")-1)]
            r=Rotation.from_quat(get("rotation",[0,0,0,1])).as_matrix()
            p=get("translation",[0,0,0]).astype(float)*1000
            batch=[]
            for pr in v.g["meshes"][n["mesh"]]["primitives"]:
                x=v.array(pr["attributes"]["POSITION"]).astype(float)*1000
                f=v.array(pr["indices"]).reshape(-1,3)
                batch.append(x[f])
            tris=np.vstack(batch)
            parts.extend([i]*len(tris))
            pos.append(p)
            rot.append(r)
            mesh.append(tris)
        self.p=np.stack(pos,axis=1)
        self.r=np.stack(rot,axis=1)
        self.parts=np.array(parts,dtype=int)
        self.mesh=mesh
        self.local=np.vstack(mesh)
        a,b,c=self.local.transpose(1,0,2)
        self.center=self.local.mean(1)
        cr=np.cross(b-a,c-a)
        self.area=norm(cr)
        self.n=cr/np.maximum(self.area[:,None],1.e-16)
        self.index={n:i for i,n in enumerate(self.names)}
        self.offset=np.r_[0,np.cumsum([len(x) for x in mesh])]
        self.skin=self.offset[self.index[self.names0[0]]]
    def world(self,f,ii=None):
        if ii is None:ii=np.arange(len(self.parts))
        s=self.parts[ii]
        return np.einsum("...ij,...j->...i",self.r[f,s],self.center[ii])+self.p[f,s]
    def normal(self,f,ii):
        return np.einsum("...ij,...j->...i",self.r[f,self.parts[ii]],self.n[ii])
    def prepare(self,folder):
        # BLAS stored in preorder, with a skip index on each box.
        parts=[]
        tri=[]
        starts=[]
        end=0
        for x in self.mesh:
            starts.append(end)
            m=len(x)
            count=1<<max(0,((m+5)//6-1).bit_length())
            center=x.mean(1)
            idx=np.arange(m)
            # median splits across the longest local axis at every level
            ids=np.pad(idx,(0,(-m)%count),mode="edge")[None,:]
            length=2*count-1
            for level in range(count.bit_length()-1):
                p=center[ids]
                d=np.ptp(p,axis=1).argmax(1)
                sel=p[np.arange(len(ids)),:,d]
                cut=ids.shape[1]//2
                ids=np.take_along_axis(ids,np.argpartition(sel,cut,axis=1),1).reshape(len(ids)*2,-1)
            leaves=x[ids]
            tri.append(leaves.reshape(-1,3,3))
            n=ids.shape[1]
            box=np.empty((length,2,4),"f")
            index=np.zeros(1,int)
            for depth in range(count.bit_length()):
                size=(count>>depth)*2-1
                box[index,1,3]=end+index+size
                box[index,0,3]=-1
                if size==1:break
                index=np.stack((index+1,index+1+size//2),1).ravel()
            xyz=leaves.reshape(count,-1,3)
            box[index,0,:3]=xyz.min(1)
            box[index,1,:3]=xyz.max(1)
            box[index,0,3]=sum(len(t) for t in tri[:-1])+np.arange(count)*n
            for depth in reversed(range(count.bit_length()-1)):
                index=index[::2]-1
                right=index+(count>>depth)
                box[index,0,:3]=np.minimum(box[index+1,0,:3],box[right,0,:3])
                box[index,1,:3]=np.maximum(box[index+1,1,:3],box[right,1,:3])
            parts.append(box)
            end+=length
        data=np.vstack(tri)
        raw=np.empty((len(data),3,4),"f")
        raw[:,:,:3]=data
        raw[:,:,3]=0
        off=0
        for q,x in zip(parts,tri):
            n=len(x)//((len(q)+1)//2)
            raw[off:off+len(x),0,3]=n
            off+=len(x)
        boxes=np.vstack(parts)
        starts=np.array(starts)
        # Object bounding boxes in world space, world-to-local transforms.
        low=boxes[starts,0,:3]
        high=boxes[starts,1,:3]
        u=self.p+(self.r@((low+high)*.5)[...,None])[...,0]
        h=(abs(self.r)@((high-low)*.5)[...,None])[...,0]
        obj=np.empty((*self.p.shape[:2],5,4),"f")
        obj[:,:,0,:3]=u-h
        obj[:,:,1,:3]=u+h
        obj[:,:,0,3]=starts
        obj[:,:,1,3]=boxes[starts,1,3]
        obj[:,:,2:,:3]=self.r
        obj[:,:,2:,3]=self.p
        np.savez(folder/"bvh.npz",tri=raw,boxes=boxes,obj=obj)

def execute(job):
    require((host.MAIL/"main-ready.txt").is_file(),"ready")
    host.LOCK.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=D,prefix="working-") as tmp:
            job(Path(tmp))
    finally:
        host.LOCK.rmdir()
