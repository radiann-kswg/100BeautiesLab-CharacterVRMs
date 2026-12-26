"""Rear service bay for the seven WIP17 armed studies. All design coordinates are mm."""
from source import *
from export import export,lighting
from collections import defaultdict
from parts import primitives
from equipment import fit_equipment

start()
s=bpy.context.scene
s.render.fps=24
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='MILLIMETERS'
dest.mkdir(exist_ok=False,parents=True)
data=defaultdict(list)
def add(key,mat,label,v,f):
    data[key,key,mat].append((label,np.asarray(v),np.asarray(f)))
box,pin,tube,screw,turned=primitives(add)
bind={};parents={}
def joint(key,xyz,parent='chest'):
    assert key not in bind and (parent is None or parent in bind)
    bind[key]=V(xyz)*.001
    parents[key]=parent
joint('hips',(0,0,zc-237),None)
joint('spine',(0,0,zc-142),'hips')
joint('chest',center,'spine')
head={'82':(0,-123,1444),'89':(0,-111,1444),'189':(0,-111,1444),'124':(0,-244,955),
      '93':(0,-186,1230),'225':(411,-150,1255),'280':(0,-165,1122)}[unit]
joint('neck',(head[0],head[1]+40,head[2]-110))
joint('head',head,'neck')
joint('Carrier',(0,190,zc+180))
joint('Hatch',(0,185,zc+180),'Carrier')
joint('Slide',(0,0,zc-165))
joint('Tray',(0,0,zc-176))
joint('Core',center,'Tray')
for side,i in [('left',1),('right',-1)]:
    joint(side+'Shoulder',(i*232,0,zc+92))
    joint(side+'UpperArm',(i*322,0,zc+64),side+'Shoulder')
    joint(side+'LowerArm',(i*399,-60,zc-65),side+'UpperArm')
    joint(side+'Hand',(i*465,-204,zc-130),side+'LowerArm')
    joint(side+'UpperLeg',(i*158,0,zc-230),'hips')
    joint(side+'LowerLeg',(i*201,-38,(zc-230)*.53),side+'UpperLeg')
    joint(side+'Foot',(i*201,-70,135),side+'LowerLeg')

# Sliding trunnion first disengages the rebate. Door then turns on its moving shaft.
frames=[min(f,206-f) for f in range(1,206)]
tray={}
if unit=='225':
    tray['Carrier','translation']=[(Y*27*smooth(f,1,13)+Z*452*smooth(f,14,39))*.001 for f in frames]
else:
    tray['Carrier','translation']=[Y*.045*smooth(f,1,14) for f in frames]
    tray['Hatch','rotation']=[rot(X,90*smooth(f,15,39)) for f in frames]
for key,d in [('Slide',.245),('Tray',.490)]:
    tray[key,'translation']=[Y*(d*smooth(f,40,88)) for f in frames]
cycle={}
def motions():return [('CoreTray',205,tray),('ArmsCycle',96,cycle)]
palette=fit_equipment(add,box,pin,tube,screw,turned,joint,cycle,tray,frames)
palette.update({'Oxide':(.027,.032,.039,.20,.53),'Cut':(.335,.305,.265,.58,.35)})
# A narrow carriage, two sides with an independent intermediate slide.
A,D,S,B,W='Armor','Frame','Steel','Input','Plate'
box('Tray','Saddle',(0,0,zc-178),(222,306,3.5),W,.7)
for i in (-1,1):
    x=145*i
    box('chest','Fixed channel',(x,0,zc-175),(29,352,12),D,.7)
    box('Slide','Intermediate rail',(x,0,zc-164),(24,350,8),S,.8)
    box('Tray','Rail shoe',(x,0,zc-155),(21,348,8),D,.7)
    box('Tray','Runner inlay',(x,0,zc-149),(10,325,4),B,.8)
    box('Tray','Bridge',(i*119,0,zc-166),(16,306,27),W,1)
    box('Tray','Flange',(i*134,0,zc-156),(16,306,7),D,.6)
    for y in (-132,132):screw('Tray',(i*119,y,zc-152),Z,4)
    if unit!='225':
        pin('Carrier','Pivot',(i*161,185,zc+180),3.4,49,X,S)
        box('Carrier','Telescopic hinge',(i*182,157,zc+180),(9,64,8),S,.6)
        tube('Hatch','Knuckle',(i*142,185,zc+180),X*i,29,4.1,8.2,W)
        box('Hatch','Tongue',(i*156,194,zc+170),(23,11,19),W,1)
    for z in (zc-144,zc+144):
        screw('Hatch',(i*156,246,z),Y,7)
# Set three small bearing pads against the actual local F1 surface.
for name,v,f,mat in core():
    p=np.asarray((v+center)*.001,'f')
    a,b,c=p[f].transpose(1,0,2)
    keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-14
    add('Core',mat,name,v+center,f[keep])
# Machine three independent flat pads. Bisect each physical contact using the
# complete seated mesh rather than fitting all machines to a smooth sphere.
def surface(items):
    coords=[];faces=[]
    for _,v,f in items:
        faces.extend((f+len(coords)).tolist());coords.extend(v.tolist())
    return BVHTree.FromPolygons(coords,faces,all_triangles=True)
body=surface([obj for (k,_,_),lst in data.items() if k=='Core' for obj in lst])
seats=[]
for x,y in [(-75,-45),(75,-45),(0,83)]:
    lo,hi=-175.,-74.
    def touches(h):
        pin('Tray','Pad',(x,y,zc+(h-177)/2),12,177+h,Z,D,16,0)
        return bool(body.overlap(surface([data['Tray','Tray',D].pop()])))
    assert touches(hi)
    for j in range(16):
        mid=(lo+hi)*.5
        if touches(mid):hi=mid
        else:lo=mid
    top=lo-.04
    pin('Tray','Pad',(x,y,zc+(top-177)/2),12,177+top,Z,D,16,0)
    pin('Tray','Pad base',(x,y,zc-175),13,3,Z,B)
    seats.append([x,y,top,hi-top])
assert not body.overlap(surface([obj for (k,_,_),lst in data.items() if k=='Tray' for obj in lst]))
s['support_mm']=json.dumps(seats)
del body
# Stamps sit in recesses in one backing each, in mm in the local XZ plane.
marks=json.loads((scratch/'stamps.json').read_text())
for i in (1,-1):
    if unit in ('89','189','225','280'):
        x,y,z={'89':(406,0,1211),'189':(406,0,1350),'225':(378,-17,1047),'280':(392,-11,995)}[unit]
        p=(i*(x+32),y-139,z-12);q=Q();k=.91
        if unit=='280':p=(i*354,-150,966);k=.69
    elif unit=='124':
        p=(i*354,-170,938);q=Q();k=.72
    elif unit=='82':
        p=(414,-139,1150) if i==1 else (-581,0,1117)
        q=Q() if i==1 else rot(Z,-90);k=.9
    elif unit=='93':
        p=(i*98,232,1109);q=rot(Z,180);k=1.
    def project(t):return tuple(V(p)+q@(V(t)*k))
    groups=defaultdict(list)
    for idx,tri in marks[unit+str(i)]:groups[idx].append(tri)
    rect=[(-73,0,-43),(73,0,-43),(73,0,43),(-73,0,43)]
    back=[(x,8,z) for x,_,z in rect]
    for j in range(4):
        a,b,c,d=rect[j-1],back[j-1],back[j],rect[j]
        groups[0].extend([[a,b,c],[a,c,d]])
    groups[0].extend([[back[0],back[2],back[1]],[back[0],back[3],back[2]]])
    for idx,tris in groups.items():
        vs=[project(x) for tri in tris for x in tri]
        add(('Bank'+str(i)) if unit=='280' else 'chest',[A,'Oxide','Cut',B][idx],'Engraving '+str(i),vs,np.arange(len(vs)).reshape(-1,3))
