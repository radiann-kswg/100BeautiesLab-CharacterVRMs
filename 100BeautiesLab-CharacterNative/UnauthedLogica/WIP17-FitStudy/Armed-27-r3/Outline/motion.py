"""Rigid skin matrices on the GPU. Same orthographic scale and camera through all 96 poses."""
from compare import ctx,fb,assets,here,File,np,score,json,hashlib,Image,ImageDraw,ImageFont,drawview
from scipy.spatial.transform import Rotation
program=ctx.program(vertex_shader='''#version 430
layout(std430,binding=0) readonly buffer Bones {mat4 pose[];};
uniform vec2 axis;
in vec4 xyzj;
void main(){
    vec3 w=(pose[int(xyzj.w)]*vec4(xyzj.xyz,1.)).xyz;
    gl_Position=vec4(dot(axis,w.xz)*(860./(1024.*1.60)), w.y*(860./(512.*1.60))-.9,0.,1.);
}''',fragment_shader='#version 430\nout vec4 color;void main(){color=vec4(1);}')
def poses(m):
    clip,=[c for c in m.doc['animations'] if c['name']=='ArmsCycle']
    parent={c:i for i,node in enumerate(m.nodes) for c in node.get('children',[])}
    tr={}
    for channel in clip['channels']:
        target=channel['target']
        s=clip['samplers'][channel['sampler']]
        tr[target['node'],target['path']]=m.get(s['output'])
    world={}
    for i in m.joints:
        o=m.nodes[i]
        v=np.tile(np.eye(4),(96,1,1))
        v[:,:3,3]=tr.get((i,'translation'),o.get('translation',[0]*3))
        r=tr.get((i,'rotation'),o.get('rotation',[0,0,0,1]))
        v[:,:3,:3]=Rotation.from_quat(r).as_matrix()
        world[i]=world[parent[i]]@v if i in parent else v
    return np.stack([world[j] for j in m.joints],1)@m.get(m.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)

def render(path):
    m=File(path);x=poses(m)
    data=[];idx=[];start=0
    for mesh in m.doc['meshes']:
        for p in mesh['primitives']:
            a=p['attributes'];v=m.get(a['POSITION'])
            assert np.allclose(m.get(a['WEIGHTS_0'])[:,0],1)
            data.append(np.c_[v,m.get(a['JOINTS_0'])[:,0]])
            idx.append(m.get(p['indices']).ravel()+np.uint32(start));start+=len(v)
    bones=ctx.buffer(reserve=x.shape[1]*64);bones.bind_to_storage_buffer(0)
    vb=ctx.buffer(np.vstack(data).astype('f4'));ib=ctx.buffer(np.concatenate(idx).astype('u4'))
    vao=ctx.vertex_array(program,[(vb,'4f','xyzj')],ib)
    samples=[]
    for pose in x:
        bones.write(pose.transpose(0,2,1).astype('f4').tobytes())
        masks=[]
        for a in ((1,0),(0,1),(.70710678,.70710678)):
            program['axis'].value=a;fb.clear();vao.render()
            mask=np.frombuffer(fb.read(components=1),'u1').reshape(512,1024)[::-1]>0
            assert not(mask[0].any() or mask[-1].any() or mask[:,0].any() or mask[:,-1].any())
            masks.append(np.packbits(mask))
        samples.append(masks)
    for buf in (vao,vb,ib,bones):buf.release()
    return np.stack(samples)
def unpack(q):return np.unpackbits(q).reshape(512,1024).astype(bool)
pcount=np.unpackbits(np.arange(256,dtype='u1')[:,None],axis=1).sum(axis=1).astype('u1')
def iou(p,q):return (pcount[p&q].sum(-1)/pcount[p|q].sum(-1)).round(6)
def main():
    out={'scale':'430 px / 1600 mm','device':ctx.info['GL_RENDERER'],'axes':['front','side','45deg']}
    rows=['189','89','LE2','LR1']
    im=Image.new('RGB',(2048,1340),'#f5f8f9');draw=ImageDraw.Draw(im)
    font=lambda n: ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',n)
    ink='#1c2c3a';green='#007c70'
    draw.text((30,16),'武装姿　／　装備の動きと輪郭の差　　　同一縮尺  430 px = 1,600 mm',fill=ink,font=font(34))
    for i,label in enumerate(['現状 F1','案 F1','現状 作動時','案 作動時']):
        draw.text((273+i*455,82),label,font=font(25),fill=green if i%2 else ink)
    for j,n in enumerate(rows):
        tag=('7274IS' if n.isdigit() else '755IU-')+n
        p,=assets.glob('*/Armed/'+tag+'/*.vrm');q,=here.glob('*/'+tag+'/*.vrm')
        before,after=render(p),render(q)
        delta=1-iou(before[0],before)
        axis,f={'89':(1,48),'189':(1,48),'LE2':(1,69),'LR1':(0,49)}[n]
        if n.isdigit():axis=2
        y=144+299*j;draw.line((28,y,2010,y),fill='#a0b5bf',width=2)
        for i,(data,t) in enumerate([(before,0),(after,0),(before,f-1),(after,f-1)]):
            drawview(im,unpack(data[t,axis]),205+455*i,y+7,.44)
        draw.text((30,y+44),n,font=font(42),fill=ink)
        draw.text((30,y+120),['正面','側面','斜め45°'][axis]+'  F'+str(f),font=font(22),fill=ink)
        overlap=iou(before,after)
        out[n]=dict(oldSha=hashlib.sha256(p.read_bytes()).hexdigest(),newSha=hashlib.sha256(q.read_bytes()).hexdigest(),
                    maxChangeFromF1=(delta.max(0)).round(6).tolist(),peakFrame=(delta.argmax(0)+1).tolist(),
                    candidateChangeFromF1=(1-iou(after[0],after)).max(0).round(6).tolist(),
                    overlapByFrame=overlap.tolist())
        draw.text((236,y+242),'96コマ中、現状と案の輪郭差が最小のコマでも　正面 %.2f %%　　側面 %.2f %%　　斜め %.2f %%'%tuple(100*(1-overlap.max(0))),font=font(23),fill=green)
        print(n,'original max vs F1',delta.max(0),'min change',1-overlap.max(0),flush=True)
        if j%2==0:other=(before,after,n)
        else:
            out[other[2]+' / '+n]=dict(current=iou(before,other[0]).tolist(),trial=iou(after,other[1]).tolist())
    im.save(here/'Cycle.png')
    (here/'Cycle.json').write_text(json.dumps(out,indent=1)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':main()
