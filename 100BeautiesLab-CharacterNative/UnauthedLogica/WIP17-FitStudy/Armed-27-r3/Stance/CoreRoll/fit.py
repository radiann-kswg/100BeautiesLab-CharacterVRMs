"""Endpoint tests for unbuilt rim crests. Standalone, does not change a model."""
from contacts import *
from collections import defaultdict
views=[(a,e) for e in [0,-30,30] for a in range(0,360,30)]+[(0,-90),(0,90)]
origin=np.array([0.,290.,0.])
span=800
size=1600
depthProgram=ctx.program(vertex_shader="""#version 430
in vec4 place;
uniform vec3 center;
void main(){
    vec3 v=place.xyz-center;
    gl_Position=vec4(v.xy*2.5,-v.z,1.);
}""", fragment_shader="""#version 430
out float D;
void main(){ D=(.5-gl_FragCoord.z)*2000.; }""")

def zbuffer(capture,t):
    tex=ctx.texture((size,size),1,dtype='f4')
    z=ctx.depth_renderbuffer((size,size))
    b=ctx.framebuffer([tex],z)
    P=[]
    for az,el in views:
        B=basis(az,el)
        buf,v=capture.project(t,(az,el))
        o=B@origin
        assert abs(v*1000-o).max()<span/2
        b.use();b.clear(-1000,0,0,1,depth=1.)
        ctx.enable_only(gl.DEPTH_TEST)
        depthProgram['center'].value=tuple(o/1000)
        vao=ctx.vertex_array(depthProgram,[(buf,'4f 16x','place')],capture.ib)
        vao.render()
        P.append(np.frombuffer(tex.read(),'f4').reshape(size,size))
        vao.release();buf.release()
    for x in [b,z,tex]:x.release()
    return P

def groups(doc):
    pieces=defaultdict(list)
    for k in 'AB':
        for nm,g,theta,x,y,z in doc[k]:
            name='crown' if 'helmet' in nm else 'keel' if 'pelvis' in nm else (('toe' if y<0 else 'heel') if 'tyre' in nm else 'cap')+('L' if x>0 else 'R')
            pieces[k+name].append((g,theta,x,y,z))
    return pieces

def deploy(piece,t,m):
    g,=set(row[0] for row in piece)
    j=[m.nodes[i]['name'] for i in m.joints].index(g)
    coord=np.array([r[2:] for r in piece])+C
    xform=t[87,j]@np.linalg.inv(t[0,j])
    return xyz(coord/1000,xform)

def errors(P,p):
    counts=[]
    for (a,e),z in zip(views,P):
        v=(p-origin)@basis(a,e).T
        x,y=((v[:,:2]/span+.5)*size).astype(int).T
        d=z[y,x]
        counts.append(((d<-900).sum(),(v[:,2]>d).sum(),(v[:,2]-d).max()))
    return np.array(counts)
def init(n):
    doc=json.loads((here/(n+'.json')).read_bytes())
    m,t,p=unit(n)
    c=Capture(repo/doc['source']['source'],False)
    P=zbuffer(c,t[87])
    for b in [c.raw,c.skin,c.ib]:b.release()
    return doc,P,m,t,p

def home(piece,name):
    # A single rigid translation or a hinged turn for each independent piece.
    if name=='crown':return np.eye(3),np.array([0,-15.5,0])
    if name.startswith('cap'):return np.eye(3),np.array([-11.25 if name[-1]=='L' else 11.25,0,0])
    if name.startswith('toe'):return np.eye(3),np.array([0,18.,0])
    assert name.startswith('keel')
    a=np.deg2rad(42 if name[-1]=='L' else -42)
    co,si=np.cos(a),np.sin(a)
    rot=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
    pivot=np.array([0.,-174.674,0.])
    return rot,pivot-rot@pivot+np.array([0,10.,0])

def trial(n):
    doc,P,m,t,parts=init(n)
    g=groups(doc)
    data={'sourceSHA256':doc['source']['sha256'],'gpu':ctx.info['GL_RENDERER'],
          'angles_deg':views,'mm_per_pixel':span/size,'frame':88,
          'mm':'world XYZ mm in glTF for F88. For F1 use xyz from source JSON + C.',
          'limits':'Endpoints of crest points only. No parts, thickness, movement, interference or strength checks.'}
    for k in 'AB':
        pieces={}
        direct=[];retracted=[]
        for key,rows in g.items():
            if key[0]!=k:continue
            name=key[1:]
            if name=='keel':
                pieces['keelL']=[r for r in rows if r[1]<180]
                pieces['keelR']=[r for r in rows if r[1]>180]
            else:pieces[name]=rows
        results={}
        for name,rows in pieces.items():
            rot,delta=home(rows,name)
            assert np.allclose(rot.T@rot,np.eye(3)) and abs(np.linalg.det(rot)-1)<1e-8
            xyz0=np.array([r[2:] for r in rows])
            parked=xyz0@rot.T+delta
            u=deploy(rows,t,m)
            v=deploy([[g,a,*p] for (g,a,*_),p in zip(rows,parked)],t,m)
            assert abs(np.linalg.norm(v-v[0],axis=1)-np.linalg.norm(xyz0-xyz0[0],axis=1)).max()<.001
            direct.extend(u);retracted.extend(v)
            results[name]={'bone':rows[0][0],'R_relative_F1':rot.round(9).tolist(),
                   't_relative_F1_mm':delta.round(6).tolist(),'F88_theta_xyz_mm':[[r[1],*q.round(5)] for r,q in zip(rows,v)]}
        out={'pieces':results}
        for typ,pos in [('direct',np.array(direct)),('parked',np.array(retracted))]:
            e=errors(P,pos)
            out[typ]={'lowest_mm':round(float(pos[:,1].min()),4),'highest_mm':round(float(pos[:,1].max()),4),
                      'points':len(pos),'rays':len(pos)*len(views),'outside_silhouette':int(e[:,0].sum()),
                      'unoccluded_within_silhouette':int(e[:,1].sum()-e[:,0].sum()),
                      'outside_by_view':e[:,0].astype(int).tolist()}
            print(n,k,typ,out[typ]['lowest_mm'],out[typ]['highest_mm'],out[typ]['outside_silhouette'],out[typ]['unoccluded_within_silhouette'])
        data[k]=out
    (here/(n+'-F88.json')).write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf8')
    return data
if __name__=='__main__':
    for n in ['181','381']:trial(n)
