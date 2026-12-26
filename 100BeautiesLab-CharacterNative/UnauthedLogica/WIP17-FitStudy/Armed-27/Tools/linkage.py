"""LD1. Fit nested rails between the actual moving armour plates.
Hinge centre coordinates come from the original vertices, in glTF metres.
A link has uniform-length sections with decreasing radius; no animated scale.
"""
import numpy as np,json
from math import pi
from scipy.spatial.transform import Rotation
def attach(m,dst):
    skin=m.skin
    rest=m.get(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    irest=np.linalg.inv(rest)
    root=m.lut['hips']
    frames=[]
    geometries={}
    for ob in m.nodes:
        if 'mesh' not in ob:continue
        pr=m.doc['meshes'][ob['mesh']]['primitives'][0]['attributes']
        j=m.get(pr['JOINTS_0'])[0,0]
        k=m.nodes[m.joints[j]]['name']
        geometries.setdefault(k,[]).append(m.get(pr['POSITION']))
    geo={k:np.vstack(v) for k,v in geometries.items()}
    parent={c:i for i,n in enumerate(m.nodes) for c in n.get('children',[])}
    for a,name in zip(m.doc['animations'],['tray','cycle','gatling','twin']):
        f=next(dst.glob('*-'+name+'.json'))
        side=json.loads(f.read_bytes())
        count=side['frames']
        mat={}
        for j in m.joints:
            node=m.nodes[j]
            w=np.tile(np.eye(4),(count,1,1))
            w[:,:3,3]=node.get('translation',[0]*3)
            for t in a['channels']:
                if t['target']['node']!=j:continue
                x=m.get(a['samplers'][t['sampler']]['output'])
                if t['target']['path']=='rotation':w[:,:3,:3]=Rotation.from_quat(x).as_matrix()
                else:w[:,:3,3]=x
            mat[j]=mat.get(parent.get(j),np.eye(4))@w
        frames.append((a,f,side,{k:mat[j]@rest[m.joints.index(j)] for k,j in m.lut.items()}))
    def anchor(k,i,t):
        v=geo[k]
        b=(v.min(0)+v.max(0))*.5
        b[0]=v[:,0].max() if i>0 else v[:,0].min()
        b[1]=np.quantile(v[:,1],t)
        return v[np.linalg.norm(v-b,axis=1).argmin()]
    def posed(x,p):return x[:,:3,:3]@p+x[:,:3,3]
    ib=list(rest.transpose(0,2,1).reshape(-1,16))
    links=[]
    for hand,i in [('L',1),('R',-1)]:
        for index,(a,b) in enumerate([('GunGrip','Shin'),('Shin','Belt'),('Belt','Latch'),('Latch','GunSpin'),('Latch','Hood')]):
            a+=hand;b+=hand
            p=anchor(a,i,.73);q=anchor(b,i,.32)
            clips=[]
            for _,_,_,mat in frames:
                start=posed(mat[a],p);end=posed(mat[b],q)
                line=end-start
                dist=np.linalg.norm(line,axis=1)
                direction=line/dist[:,None]
                first=np.cross(np.broadcast_to([i,0,0],line.shape),direction)
                first/=np.linalg.norm(first,axis=1,keepdims=True)
                basis=np.stack([first,np.cross(direction,first),direction],axis=-1)
                clips.append((start,end,dist,basis))
            maximum=max(d.max() for _,_,d,_ in clips)
            minimum=min(d.min() for _,_,d,_ in clips)
            count=max(3,min(15,int(np.ceil(maximum/max(.095,minimum*.85)))))
            length=maximum/count*1.075
            links.append(dict(pair=[a,b],anchors=[p.tolist(),q.tolist()],stages=count,stroke_m=[minimum,maximum],length_m=length))
            def deploy(key,shapes,positions):
                j=len(m.nodes)
                m.joints.append(j);m.lut[key]=j
                m.nodes[root]['children'].append(j)
                ib.append(np.eye(4).reshape(-1))
                for it,((action,_,side,_),points) in enumerate(zip(frames,positions)):
                    r=Rotation.from_matrix(points[:,:3,:3]).as_quat()
                    for h in range(1,len(r)):
                        if np.dot(r[h],r[h-1])<0:r[h]*=-1
                    pos=points[:,:3,3]-irest[0,:3,3]
                    if it==0:m.nodes.append(dict(name=key,translation=pos[0].tolist(),rotation=r[0].tolist()))
                    for prop,arr,flip in [('translation',pos,[-1,1,1]),('rotation',r,[1,-1,-1,1])]:
                        action['channels'].append(dict(sampler=len(action['samplers']),target=dict(node=j,path=prop)))
                        action['samplers'].append(dict(input=action['samplers'][0]['input'],output=m.put(arr),interpolation='LINEAR'))
                        side['tracks'].append(dict(bone=key,rotation=prop=='rotation',data=(arr.astype('f')*flip).round(8).ravel().tolist()))
                for mat,v,n,f in shapes:m.add(key,mat,v,n,f)
            def mesh(r,h,taper,mat,off=0):
                vs=[];fs=[];ns=[]
                layers=[(-h*.5,r), (h*.5,r),(h*.5,r*taper),(-h*.5,r*taper)]
                for z,r in layers:
                    for k in range(8):
                        a=2*pi*k/8
                        vs.append([r*np.cos(a),r*np.sin(a),z+off])
                for j in range(4):
                    for k in range(8):
                        l=(k+1)%8;u=(j+1)%4
                        fs.extend([[8*j+k,8*j+l,8*u+l],[8*j+k,8*u+l,8*u+k]])
                tri=np.array(vs)[fs]
                nor=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                nor/=np.linalg.norm(nor,axis=1,keepdims=True)
                v=tri.reshape(-1,3)
                return mat,v,nor.repeat(3,axis=0),np.arange(len(v))
            for j in range(count):
                radius=.012*(.91**j)
                poses=[]
                for start,end,dist,basis in clips:
                    t=np.tile(np.eye(4),(len(start),1,1))
                    t[:,:3,:3]=basis
                    t[:,:3,3]=start+basis[:,:,2]*(length/2+(dist[:,None]-length)*j/(count-1))
                    poses.append(t)
                parts=[mesh(radius,length,.925,'IS Graphite' if j%2==0 else 'IS Ivory')]
                if j==0:parts.append(mesh(radius*1.29,.011,.70,'IS Brass',-length*.5))
                if j+1==count:parts.append(mesh(radius*1.3,.011,.70,'IS Brass',length*.5))
                deploy('Rail'+hand+str(index)+'_'+str(j),parts,poses)
    skin['inverseBindMatrices']=m.put(ib)
    for _,p,s,_ in frames:p.write_text(json.dumps(s,separators=(',',':'))+'\n')
    return links
