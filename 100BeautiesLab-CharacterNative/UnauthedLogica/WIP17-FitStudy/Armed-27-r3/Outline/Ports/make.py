"""Rigid 89 / 189 study. Extract r3 scenes and keep animation and materials verbatim."""
from pathlib import Path
import bpy, importlib.util, sys, hashlib, json, shutil
import numpy as np
from math import sin, cos, radians, pi
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
r3=here.parents[1]
tmp=r3.parents[3]/'.cache/wip17/detail27/ports'
# Use the same VRM-to-Blender checks as the r3 edit copies.
spec=importlib.util.spec_from_file_location('editor',r3/'Blender/Axis/make.py')
editor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(editor)
from packet import File,tag,digest

# glTF coordinates throughout, in mm.
def xyz(v):return np.asarray(v)[:,[0,2,1]] * [1000,1000,-1000]
def lathe(rings):
    v=np.vstack(rings)
    n=len(rings[0]); f=[]
    for i in range(len(rings)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            f.extend([(a,b,b+n),(a,b+n,a+n)])
    b=n*(len(rings)-1)
    for i in range(1,n-1):
        f.extend([(0,i+1,i),(b,b+i,b+i+1)])
    f=np.array(f)
    a,b,c=(v-v.mean(0))[f].transpose(1,0,2)
    d=np.sum(np.cross(a,b)*c)
    assert abs(d)>1
    return v,(f if d>0 else f[:,::-1])


def rect(a,b,r):
    return [(-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r)]


def replace(ob,records):
    v=[];f=[];parts=[]
    for part,w,ix in records:
        parts.append([part,len(f),len(ix)])
        f.extend((np.array(ix)+len(v)).tolist())
        v.extend(w)
    me=ob.data
    key=ob.vertex_groups[0].name
    me.clear_geometry()
    me.from_pydata(editor.to_blender(np.array(v)*.001).tolist(),[],f)
    me.update()
    assert not me.validate(clean_customdata=False)
    ob['parts']=json.dumps(parts,ensure_ascii=False,separators=(',',':'))
    if not ob.vertex_groups:ob.vertex_groups.new(name=key)
    ob.vertex_groups[0].add(range(len(v)),1.,'REPLACE')


def rawparts(o):
    me=o.data
    data=json.loads(o['parts'])
    vert=np.empty(3*len(me.vertices),'f')
    ix=np.empty(len(me.loops),'i')
    me.vertices.foreach_get('co',vert)
    me.loops.foreach_get('vertex_index',ix)
    for label,i,num in data:
        uv,ind=np.unique(ix[i*3:(i+num)*3],return_inverse=True)
        yield label,xyz(vert.reshape(-1,3)[uv]),ind.reshape(-1,3),uv


def writegeo(vrm,o):
    key=o.vertex_groups[0].name
    name=o.data.materials[0].name
    me=o.data
    p=np.empty(3*len(me.vertices),'f')
    me.vertices.foreach_get('co',p)
    norm=np.empty(3*len(me.loops),'f')
    me.corner_normals.foreach_get('vector',norm)
    assert np.min(np.linalg.norm(norm.reshape(-1,3),axis=1))>.99
    ix=np.empty(len(me.loops),'i')
    me.loops.foreach_get('vertex_index',ix)
    p=xyz(p.reshape(-1,3)[ix])*.001
    norm=xyz(norm.reshape(-1,3))*.001
    prev=next((v for v in vrm.nodes if v['name']==o.name),None)
    if prev is None:
        vrm.add(key,name,p,norm,np.arange(len(ix)))
        vrm.nodes[-1]['name']=vrm.doc['meshes'][-1]['name']=o.name
    else:
        before,mat,_=editor.unpack(vrm,prev)
        assert (before,mat)==(key,name)
        prim,=vrm.doc['meshes'][prev['mesh']]['primitives']
        assert set(prim['attributes'])=={'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
        j=vrm.joints.index(vrm.lut[key]);cnt=len(ix)
        prim['attributes']=dict(POSITION=vrm.put(p,bounds=True),NORMAL=vrm.put(norm),
            JOINTS_0=vrm.put(np.tile([j,0,0,0],(cnt,1)),5123),
            WEIGHTS_0=vrm.put(np.tile([1,0,0,0],(cnt,1))))
        prim['indices']=vrm.put(np.arange(cnt),5125)


def build(n):
    src=r3/'Axis'/tag(n)
    source=next(src.glob('*.vrm'))
    original=next((r3/'Blender/Axis'/tag(n)).glob('*.blend'))
    dest=tmp/tag(n)
    dest.mkdir(exist_ok=True,parents=True)
    vrm=File(source)
    scene,rig=editor.read(original)
    pre=editor.compare(scene,rig,vrm)
    collection=bpy.data.collections.new('Outline '+tag(n))
    scene.collection.children.link(collection)
    changed=set()
    def add(key,material,label,w,ix):
        name='Outline '+label
        ob=bpy.data.objects.new(name,bpy.data.meshes.new(name))
        ob.data.materials.append(bpy.data.materials['IS '+material])
        ob['mount']=ob['area']=key
        collection.objects.link(ob)
        ob.vertex_groups.new(name=key)
        ob.modifiers.new('Rigid','ARMATURE').object=rig
        replace(ob,[(label,w,ix)])
        changed.add(ob.name)

    if n=='89':
        # The original mouth, collar and open contact follow each independent
        # recoil carrier. The dark well and the 15 mm socket stroke stay put.
        depth=(8,22,36,50)
        for ob in list(scene.objects):
            if ob.type!='MESH':continue
            key=ob.vertex_groups[0].name
            if not key.startswith('Port'): continue
            extra=depth[int(key[4:])//4]
            for part,v,f,idx in rawparts(ob):
                label=part.partition('.')[0]
                if label=='Armor Muzzle':
                    v[v[:,2]>445,2]+=extra
                elif label=='Armor Bore liner':
                    v[v[:,2]>432,2]+=extra*.57
                elif label=='Armor Contact' or ob.name.startswith('Service Port'):
                    v[:,2]+=extra
                else:continue
                for j,p in zip(idx,editor.to_blender(v)*.001):ob.data.vertices[int(j)].co=p
                ob.data.update()
                changed.add(ob.name)
        for i in range(16):
            j,k=divmod(i,4)
            center=np.array([k*140-210.,1170.-140*j,454.+depth[j]])
            # Interrupted outer collar, open below the glowing contact.
            rings=[]
            for angle in np.linspace(-54,234,17):
                a=radians(angle)
                rings.append([center+[cos(a)*r,sin(a)*r,z] for r,z in
                    [(51.5,-11),(61.,-11),(61.,4),(57.,10),(51.5,10)]])
            add('Port%02d'%i,'Plate','Split collar %02d'%i,*lathe(rings))
        # One continuous return on each side; daylight between rail and jamb.
        for d in (-1,1):
            # Return the outer spine behind the open terminal bank. The top
            # bend stays below the engraved plate in the side elevation.
            rail=np.array([(539,722,397),(568,722,332),(604,733,236),
                (606,735,-270),(606,764,-372),(606,814,-421),
                (606,991,-421),(606,1046,-363),(606,1056,223),
                (601,1068,292),(578,1132,349),(546,1219,387)],float)
            delta=np.diff(rail[:,1:],axis=0)
            delta=delta/np.linalg.norm(delta,axis=1)[:,None]
            bends=np.vstack([delta[0],delta[:-1]+delta[1:],delta[-1]])
            bends=bends/np.linalg.norm(bends,axis=1)[:,None]
            for mat,off,w,h,ch in [('Armor',0,31,37,9),('Frame',31,4,10,2)]:
                rings=[]
                for (x,y,z),(uy,uz) in zip(rail,bends):
                    rings.append([[d*(x+off+dx),y-uz*dz,z+uy*dz] for dx,dz in rect(w,h,ch)])
                add('chest',mat,'Open rail '+mat+str(d),*lathe(rings))
            for y in (722,1202):
                add('chest','Frame','Rail mount %d %d'%(d,y),*lathe(
                    [[[d*x,y+dy,z+dz] for dy,dz in rect(h,w,7)]
                     for x,z,h,w in [(318,368,31,31),(397,370,30,29),(552,376,27,26)]]))
                add('chest','Frame','Terminal %d %d'%(d,y),*lathe(
                    [[[d*x,y+38*cos(a),376+38*sin(a)] for a in np.arange(8)*pi/4]
                     for x in (510,603)]))
                add('chest','Input','Terminal index %d %d'%(d,y),*lathe(
                    [[[d*x,y+r*cos(a),376+r*sin(a)] for x,r in
                      [(601,19),(601,27),(606,27),(606,19)]]
                     for a in np.linspace(radians(38),radians(322),11)]))
    else:
        # Recover the budget from the eight fixed journal shells; keep the
        # original steel pivot, shaft radius, journal root and gate positions.
        spans=(688,652,616,580)
        yrows=(1170,1030,890,750)
        ob=scene.objects['chest Frame']
        items=[]
        for part,v,f,idx in rawparts(ob):
            if part.partition('.')[0]=='Armor Journal':
                y=min(yrows,key=lambda y:abs(y-v[:,1].mean()))
                d=int(np.sign(v[:,0].mean()))
                length=spans[yrows.index(y)]
                v,f=lathe([[[d*x,y+r*cos(a),530+r*sin(a)] for a in np.arange(14)*2*pi/14]
                           for x,r in [(303,24),(305,26),(length-2,26),(length,24)]])
            items.append((part,v,f))
        replace(ob,items)
        changed.add(ob.name)
        for ob in list(scene.objects):
            if not ob.name.startswith('Service chest '):continue
            for part,v,f,idx in rawparts(ob):
                y=min(yrows,key=lambda y:abs(y-v[:,1].mean()))
                v[:,0]+=spans[yrows.index(y)]-335
                for j,p in zip(idx,editor.to_blender(v)*.001):ob.data.vertices[int(j)].co=p
            changed.add(ob.name)
            ob.data.update()
        for d in (-1,1):
            for j,(y,span) in enumerate(zip(yrows,spans)):
                def cover(mat,label,rows):
                    add('chest',mat,label+' %d %d'%(d,j),*lathe(
                        [[[d*x,y+dy,z+dz] for dy,dz in rect(h,w,b)]
                         for x,z,h,w,b in rows]))
                cover('Armor','Shutter end',[(315,458,53,112,12),(347,462,55,119,13),
                    (span-69,494,53,87,12),(span-19,513,43,55,8)])
                cover('Steel','Return ledge',[(341,566,12,16,6),
                    (span-85,573,12,13,5),(span-37,565,8,9,3)])
    bpy.context.view_layer.update()
    for name in sorted(changed):writegeo(vrm,scene.objects[name])
    vrm.write(dest/source.name)
    for f in src.glob('*-Armored-*.json'):shutil.copyfile(f,dest/f.name)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/original.name),compress=True,relative_remap=True)
    nextvrm=File(dest/source.name)
    scene,rig=editor.read(dest/original.name)
    post=editor.compare(scene,rig,nextvrm)
    old=File(source)
    for attr in ('animations','skins','extensions','materials','images'):
        assert nextvrm.doc.get(attr)==old.doc.get(attr)
    assert old.nodes==nextvrm.nodes[:len(old.nodes)]
    assert post['triangles']<=250000 and pre['actions']==post['actions'],post
    def extent(obj):
        p=np.vstack([obj.get(pr['attributes']['POSITION']) for m in obj.doc['meshes'] for pr in m['primitives']])
        return np.stack([p.min(0),p.max(0)]).astype(float)*1000
    oldbox,newbox=extent(old),extent(nextvrm)
    assert np.max(abs(oldbox-newbox))<.001,(oldbox,newbox)
    report=dict(sourceVRM=digest(source),sourceBlend=digest(original),vrm=digest(dest/source.name),
                blend=digest(dest/original.name),boundMm=newbox.round(4).tolist(),modified=sorted(changed),
                sourceTriangles=pre['triangles'],materials=len(vrm.doc['materials']),**post)
    (dest/'check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(n,report['boundMm'],post['triangles'],flush=True)


if __name__=='__main__':
    for n in sys.argv[sys.argv.index('--')+1:] or ['89','189']:build(n)
