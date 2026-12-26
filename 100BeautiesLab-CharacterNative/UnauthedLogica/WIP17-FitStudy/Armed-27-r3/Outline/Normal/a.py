"""Four side-by-side normal-body silhouette studies (not production geometry).

Read the bind-pose triangles of each existing VRM. Only the inspection copy
is changed. X/Z span the ground, +Z is forward. Return flat glTF metres.
"""
import numpy as np
import re

_CAPTIONS = {
    '11': ('三脚のすねに三本の導入路を張り出す', '三入力が一組ずつ、三方向へ向く'),
    '93': ('頭の片側に分周環を置き、胸の段を深くする', '独立した二分周と、続く三段を離して見せる'),
    '112': ('左右の耳ひれの先を後ろへ広げる', '対の耳ひれを四脚の支点から見分ける'),
    '89': ('平足の先を二つに分けたまま広く取る', '胸の十六窓を保ち、開放端を受ける足裏を見せる'),
    '189': ('脚の遮断板を横帯にして案内を深くする', '四つの出力を切り離す位置が横からも見える'),
    '273': ('共通軸を覆う前掛けの中央を深くする', '八つの記憶部に共通の軸を四脚の間に通す'),
    '27': ('三つの浮上環の外縁を扇形に広げる', '三組の吸気を受ける浮上部が三葉に分かれる'),
    '280': ('三基の吸気枠を幅広の角形にする', '各三口、計九口の吸気を浮上環から分けて見せる'),
}


def _sector(axial, radial, start, end, count):
    # Two halves of a laterally supported split bearing, looking along -X.
    angles=np.linspace(np.deg2rad(start),np.deg2rad(end),count+1)
    v=np.array([(-x,544+r*np.sin(t),4+r*np.cos(t))
                for x,r in zip(axial,radial) for t in angles])
    stride=count+1
    f=[]
    for i in range(len(axial)):
        a=i*stride
        b=(i+1)%len(axial)*stride
        for j in range(count):
            f.extend([(a+j,a+j+1,b+j),(b+j,a+j+1,b+j+1)])
    for k in range(1,len(axial)-1):
        f.extend([(0,k*stride,(k+1)*stride),
                  (count,(k+1)*stride+count,k*stride+count)])
    return v[np.array(f)].reshape(-1,3)


def _rim93():
    # The stationary carrier overlaps the -X cheek. Leave the crown free.
    for a in (3,183):
        yield _sector([66,66,103,123,123,104],
                      [24,41,48,38,26,24],a,a+174,18)


def _axis(index):
    # Tripod axes in front, left-rear and right-rear order.
    return np.array([(0.,0.,1.),(.866025404,0.,-.5),(-.866025404,0.,-.5)])[index-1]


def _beam(centre,size,axis=(0,0,1)):
    # A shaped rectangular casting, bevelled along the four upright edges.
    x,y,z=np.asarray(size)*.5
    dx,dz=min(x*.35,5.),min(z*.35,5.)
    outline=[(-x+dx,-z),(x-dx,-z),(x,-z+dz),(x,z-dz),
             (x-dx,z),(-x+dx,z),(-x,z-dz),(-x,-z+dz)]
    axis=np.asarray(axis)
    side=np.cross((0,1,0),axis)
    verts=np.array([centre+side*u+axis*w+[0,h,0] for h in (-y,y) for u,w in outline])
    faces=[]
    for j in range(8):
        i=(j+1)%8
        faces.extend([(j,j+8,i),(i,j+8,i+8)])
    for j in range(1,7):
        faces.extend([(0,j,j+1),(8,9+j,8+j)])
    return verts[np.array(faces)].reshape(-1,3)


def _profile(n,label,v):
    x,y,z=v.T
    if n=='11':
        # All three channels keep their window. The inward side of the
        # tibial casting and the fork of each roller remain in place.
        m=re.search(r'gate([123]) (shin armour|input|window)',label)
        if m:
            outside=_axis(int(m[1]))
            depth=v@outside
            raise_by=np.maximum(depth-151,0)*.61
            v+=np.where(y<254,raise_by,0)[:,None]*outside
    elif n=='93' and label.startswith('93 Ripple '):
        stage=int(label[-1])
        z+=np.maximum(0,z-106)*(2.3*stage)
    elif n=='112':
        if label.startswith('V2_ear fin'):
            t=np.clip((y-570)/48,0,1)
            # Leave both the Shoe fin foot and the inboard web seated.
            web=np.clip((np.abs(x)-93)/8,0,1)
            x+=np.sign(x)*web*t*41
            z-=t*web*36
    elif n=='89' and re.match(r'Armour [LR][FH] (toe|sole)',label):
        # Flare only the toe side of the two sole plates beyond the heel.
        d=np.abs(x)+np.abs(z)
        reach=np.clip((d-227)/69,0,1)
        x+=np.sign(x)*reach*34
        z+=np.sign(z)*reach*34
    elif n=='189' and label.startswith(('189 Bit gate','189 Bit track','189 Gate edge')):
        # A broader shoe with the same central sliding rail. The rear
        # shutters mirror the front pair on the existing calf rails.
        side=np.sign(x)
        if 'track' not in label:
            x[:]=side*(105+(np.abs(x)-105)*2.25)
            y[:]=157.5+(y-157.5)*1.8
        else:
            x[:]=side*(105+(np.abs(x)-105)*1.5)
        z+=np.sign(z)*np.maximum(0,np.abs(z)-172.1)*2.8
    elif n=='273' and label.startswith('V2_apron'):
        # Form a single tapered guard from the existing apron panels,
        # pinned at the hip support. Keep both outer pivots in place.
        t=np.clip((256-y)/15,0,1)
        y-=t*31
        x*=1-.14*t
        z+=np.sign(z)*t*23
    elif n=='27':
        match=re.search(r'gate([123]) (hover|lift lamp|stator|landing pin)',label)
        if match:
            outward=_axis(int(match[1]))
            reach=np.maximum(v@outward-150,0)
            spread=np.clip((70-y)/28,0,1)
            v+=outward*(reach*spread*.54)[:,None]
    elif n=='280' and label.startswith(('280 Throat','280 Vane','280 Intake plate','V2_gate1 intake','V2_gate2 intake','V2_gate3 intake')):
        ix=1 if z.mean()>0 else (2 if x.mean()>0 else 3)
        direction=_axis(ix)
        cross=np.cross([0.,1.,0.],direction)
        # The base at the existing manifold remains seated. The three
        # throats and vanes use one transform per intake assembly.
        dist=v@direction
        v+=((v@cross)*1.38)[:,None]*cross
        y0=59 if ix==1 else 56
        y[:]=y0+(y-y0)*1.75
        v+=np.maximum(dist-176,0)[:,None]*direction*1.5
    return v


def candidate(n,model):
    allparts=[]
    for node in model.nodes:
        if 'mesh' not in node:
            continue
        for p in model.doc['meshes'][node['mesh']]['primitives']:
            v=model.get(p['attributes']['POSITION']).astype(float)*1000
            xyz=_profile(n,node['name'],v)
            allparts.append(xyz[model.get(p['indices']).ravel()])
    if n=='93':
        allparts.extend(_rim93())
    elif n=='273':
        # One lower lip ties the centre and side portions of the apron.
        for sign in (-1,1):
            allparts.append(_beam(np.array([0,202,96*sign]),[78,21,22]))
    elif n=='280':
        # Sidewalls carry each three-port face back to its own dome.
        for i in range(1,4):
            d=_axis(i)
            allparts.append(_beam(d*164+[0,56,0],[57,24,36],d))
    return np.ascontiguousarray(np.vstack(allparts)*.001,dtype=np.float32),*_CAPTIONS[n]
