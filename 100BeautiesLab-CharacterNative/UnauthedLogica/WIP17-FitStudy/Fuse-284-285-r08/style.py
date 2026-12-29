"""R08. All coordinates in millimetres, front -Y. Reuse R07's actual rigid trajectories and pin bores."""
import sys,runpy,bmesh,bpy,numpy as np,json,collections,math
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
base=Path(__file__).resolve().parent
prior=base.parent/'Fuse-284-285-r07'
tokens=json.loads((base.parents[1]/'DesignSystem/tokens.json').read_text(encoding='utf-8-sig'))['color']['tokens']
def linear(code):
    return tuple(((v/255+.055)/1.055)**2.4 for v in bytes.fromhex(code.lstrip('#')))
swatch={t['name']:linear(t['value']['us7274']) for t in tokens}
colors={slot:swatch[key] for slot,key in dict(Armor='shell',Frame='recess',Midnight='rubber',
    Steel='core-joint',Edge='bare-metal',Input='signal-in',Gold='core-brass',Logic='logic',
    Output='signal-out',Core='core-shell').items()}
colors.update(Porcelain=(.92,.95,.95),Glow=(.04,1,.94))
def get():
    keys,objs,vs,ts,mats,trans,worst=runpy.run_path(str(prior/'measure.py'))['get']()
    old=dict(zip(keys,trans.transpose(1,0,2,3)))
    names=[];vtx=[];tris=[];mat=[];tracks=[];counts=collections.Counter()
    def add(name,xyz,faces,material,m):
        names.append(name);vtx.append(np.array(xyz));tris.append(np.array(faces,dtype='i'))
        mat.append(SimpleNamespace(name=material,diffuse_color=(*colors[material],1.)))
        tracks.append(m)
    for i,k in enumerate(keys):
        what=k.split(' #')[0][4:]
        if k.startswith('284 ') and what in ['True head','True visor','True jaw','True eye','Crown','Crown bed','Face vent','Groove']:continue
        material=mats[i].name
        if what in ('Arm sleeve','Slide rail','Fold guard in','Arm link','Ankle step','Shin rod','Blade root'):
            material='Steel' if what!='Ankle step' or int(k.split('#')[-1])%2 else 'Armor'
        if what in ('Shell floor','Breech','Stack post','Bay wall','Cell bed','Pack inset','Shoulder out','Sole'):material='Frame'
        if what=='Lid':material='Steel'
        if what=='True neck':
            vs[i][:,1]=59+(vs[i][:,1]-6)*.21
            vs[i][:,0]*=.68
        # Trim the rim of 284's head compartment. Its slide and collar need separate stops.
        if k.startswith('284 '):
            if what in ('Shell back','Shell side'):
                vs[i][:,2]=1993+(vs[i][:,2]-1993)*.94
            if what=='Shell floor':vs[i][:,2]=1985+(vs[i][:,2]-1993)*.72
            if what=='Neck':vs[i][:,2]=1946+(vs[i][:,2]-1946)*.8
            if what=='True neck':vs[i][:,2]=2126+(vs[i][:,2]-2126)*.8
        if what=='Shutter':material='Steel'
        if what=='Boot' and k.startswith('284'):material='Edge'
        add(k,vs[i],ts[i],material,trans[:,i])
    def motion(key,delta=(0,0,0),phase=(269,294)):
        # A small captive slider follows the parent. No scaling or visibility keys.
        m=old[key].copy()
        a,b=phase
        t=np.clip((np.arange(len(m))-a)/(b-a),0,1)
        t=t*t*(3-2*t)
        m[:,:3,3]+=np.einsum('kij,j->ki',m[:,:3,:3],delta)*(1-t[:,None])
        return m
    def panel(parent,part,points,front,depth,color='Armor',bevel=3,side=1):
        # Extrude a profiled plate. Optional per-vertex depth makes a bevelled, folded front.
        obj=parent if isinstance(parent,str) else parent[0]
        tf=old[obj] if isinstance(parent,str) else parent[1]
        bm=bmesh.new()
        ys=[front]*len(points) if np.isscalar(front) else front
        a=[bm.verts.new((x*side,y,z)) for (x,z),y in zip(points,ys)]
        b=[bm.verts.new((x*side,y+depth,z)) for (x,z),y in zip(points,ys)]
        bm.faces.new(a);bm.faces.new(b[::-1])
        for i in range(len(a)):bm.faces.new([a[i-1],b[i-1],b[i],a[i]])
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bevel:
            bmesh.ops.bevel(bm,geom=list(bm.verts)+list(bm.edges),offset=min(5,bevel),segments=2,profile=.5,affect='EDGES',clamp_overlap=True)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.verts.index_update()
        assert all(e.is_manifold for e in bm.edges),part
        if part in ('Pectoral','Pectoral flank','Collar slash','Collar slot'):
            # Leave a running fit inside the 270 mm opening when the face plate is inverted.
            for vertex in bm.verts:vertex.co.x*=.815
        key=obj[:3]+' '+part;counts[key]+=1
        add(key+' #'+str(counts[key]),[tuple(v.co) for v in bm.verts],[[v.index for v in face.verts] for face in bm.faces],color,tf)
        bm.free()
    import re,xml.etree.ElementTree as ET
    from mathutils.geometry import tessellate_polygon
    font=bpy.data.fonts.load(str(base.parents[1]/'DesignSystem/fonts/PenchantManufacture-zero-numeral.otf'))
    def emblem():
        # Preserve aspect, winding and the original orientation of all seven supplied paths.
        paths=ET.parse(base.parent/'Maker-logo/LogicheskiyRomantica_Industry.svg').findall('{*}path')
        assert len(paths)==7
        tris=[]
        for path in paths:
            ps=[]
            for op,v in re.findall(r'([MLCZ])([^MLCZ]*)',path.get('d')):
                if op=='Z':continue
                pts=np.fromstring(v.strip(),sep=' ').reshape(-1,2)
                if op=='C':
                    p=ps[-1];a,b,c=pts
                    ps.extend((1-t)**3*p+3*t*(1-t)**2*a+3*t*t*(1-t)*b+t**3*c for t in np.arange(1,13)/12)
                else:ps.extend(pts)
            if np.allclose(ps[0],ps[-1]):ps.pop()
            pts=np.array(ps)*[1,-1]
            idx=tessellate_polygon([[Vector((x,z,0)) for x,z in pts]])
            tris.extend(pts[np.asarray(idx,dtype=int)])
        return np.asarray(tris)
    def letters(msg):
        curve=bpy.data.curves.new('Label','FONT')
        curve.body=msg;curve.font=font;curve.resolution_u=4;curve.size=100;curve.fill_mode='FRONT'
        obj=bpy.data.objects.new('Stamp',curve);bpy.context.scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        mesh=obj.to_mesh();mesh.calc_loop_triangles()
        polys=np.array([[tuple(mesh.vertices[j].co)[:2] for j in tri.vertices] for tri in mesh.loop_triangles])
        obj.to_mesh_clear();bpy.data.objects.remove(obj,do_unlink=True)
        assert len(polys)>0,msg
        return polys
    def mark(name,tm,rows):
        plates=[]
        for label,x,z,w,h in rows:
            poly=letters(label) if label else emblem()
            low=poly.min(axis=(0,1));hi=poly.max(axis=(0,1))
            plates.append((poly-(low+hi)*.5)*min(w/(hi[0]-low[0]),h/(hi[1]-low[1]))+[x,z])
        faces=np.concatenate(plates,axis=0)
        a,b,c=faces.transpose(1,0,2)
        signed=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
        faces[signed<0]=faces[signed<0,::-1,:]
        pts=faces[abs(signed)>.0001].reshape(-1,2)
        add('284 '+name+' #1',np.insert(pts,1,-191.55,axis=1),np.arange(len(pts)).reshape(-1,3),'Frame',tm)
    H='284 True head #1';D='284 Deck #1';B='284 Face plate #1'
    def slide(parent,offset,phase):return (parent,motion(parent,offset,phase))
    # The recessed jaw rides slightly higher while stored. Raise before sliding forward.
    old[H][:,2,3]+=np.interp(np.arange(301),[0,252,267,273,284,296],[12,12,38,38,20,0])
    mask=slide(H,(0,107,0),(272,290))
    slider=motion(H,(0,107,0),(272,290))
    slider[:,2,3]+=motion(H,(0,0,-86),(287,300))[:,2,3]-old[H][:,2,3]
    high=(H,slider)
    # Back shell, visor slot and a solid, forward-projecting jaw.
    panel(H,'Helm',[(-114,2166),(-120,2265),(-78,2309),(78,2309),(120,2265),(114,2166),(67,2119),(-67,2119)],76,14,'Armor',4)
    panel(mask,'Cheek carrier',[(-117,2267),(-84,2301),(84,2301),(117,2267),(99,2156),(55,2112),(-55,2112),(-99,2156)],-102,36,'Frame',5)
    panel(mask,'Sight',[(-111,2264),(0,2240),(111,2264),(94,2207),(0,2189),(-94,2207)],-125,30,'Midnight',4)
    panel(mask,'Lower mask',[(-70,2196),(0,2218),(70,2196),(57,2144),(27,2109),(-27,2109),(-57,2144)],-127,38,'Steel',4)
    panel(mask,'Chin',[(-32,2150),(0,2136),(32,2150),(24,2101),(0,2086),(-24,2101)],-149,41,'Frame',4)
    panel(mask,'Chin seam',[(-17,2133),(0,2126),(17,2133),(12,2108),(0,2102),(-12,2108)],-153,7,'Gold',2)
    panel(high,'Crest spine',[(-44,2287),(-22,2373),(0,2405),(22,2373),(44,2287),(0,2252)],-53,15,'Frame',3)
    panel(high,'Crest ridge',[(-29,2290),(-16,2367),(0,2386),(16,2367),(29,2290),(0,2274)],-59,8,'Porcelain',2)
    panel(high,'Crest key',[(-10,2312),(0,2356),(10,2312),(0,2297)],-63,5,'Glow',1)
    panel(mask,'Nasal bridge',[(-20,2250),(0,2267),(20,2250),(11,2203),(0,2195),(-11,2203)],-152,38,'Edge',3)
    panel(mask,'Brow lock',[(-24,2277),(0,2288),(24,2277),(9,2240),(0,2234),(-9,2240)],-160,30,'Gold',2)
    # Two surfaces of the same hinged panel become a vented chest badge after inversion.
    bib=B
    panel(bib,'Pectoral',[(-161,1936),(0,1865),(161,1936),(153,1845),(0,1760),(-153,1845)],-354,17,'Frame',4)
    panel(bib,'Sternum',[(-38,1844),(0,1863),(38,1844),(32,1794),(0,1770),(-32,1794)],-382,33,'Steel',4)
    panel(bib,'Keystone',[(-25,1839),(0,1850),(25,1839),(19,1801),(0,1787),(-19,1801)],-387,10,'Input',2)
    for sign in (-1,1):
        i=1 if sign<0 else 2
        def skin(parent,name,poly,y,dep,c='Armor',b=3):
            panel(parent,name,poly,y,dep,c,b,sign)
        def source(unit,name,num=i):return str(unit)+' '+name+' #'+str(num)
        def disc(par,n,x,z,r,y,dep,c,b=2,count=12):
            skin(par,n,[(x+r*math.cos(2*k*math.pi/count),z+r*math.sin(2*k*math.pi/count)) for k in range(count)],y,dep,c,b)
        skin(mask,'Eye lens',[(13,2223),(103,2244),(90,2219),(43,2209),(19,2212)],-131,9,'Glow',2)
        skin(mask,'Brow',[(4,2233),(5,2279),(72,2306),(116,2276),(110,2253),(75,2257) ],[-154,-154,-128,-112,-114,-129],40,'Porcelain',4)
        skin(mask,'Brow undercut',[(13,2236),(104,2260),(103,2248),(16,2227)],-142,19,'Midnight',2)
        skin(mask,'Jaw wing',[(15,2209),(61,2194),(55,2158),(22,2137),(0,2145),(0,2198)],[-150,-132,-135,-148,-157,-157],35,'Porcelain',3)
        for h in (0,1,2):
            skin(mask,'Jaw vent',[(20,2190-h*10),(46,2179-h*10),(45,2174-h*10),(20,2185-h*10)],[-151,-140,-140,-151],8,'Frame',.9)
        skin(mask,'Cheek',[(76,2207),(111,2233),(127,2220),(119,2131),(81,2108),(67,2142)],-131,44,'Armor',4)
        skin(mask,'Cheek inset',[(99,2197),(113,2209),(106,2143),(91,2131)],-135,7,'Steel',1.6)
        cheek=slide(source(284,'Shell side'),(sign*58,0,0),(272,289))
        skin(cheek,'Gorget',[(119,2097),(137,2180),(163,2184),(183,2042),(112,2012)],-122,12,'Steel',3)

        skin(cheek,'Gorget rim',[(128,2082),(156,2148),(161,2052),(112,2028)],-128,9,'Armor',2)
        crown=source(284,'Lid')
        # The wing folds backwards as one leaf, about a horizontal bearing carried by the lid.
        # Express this hinge in the closed lid coordinates, never scale the blade.
        M=old[crown]
        ref=M[230]
        hinge=np.eye(4)
        hinge[:3,3]=[sign*108,-75,2270]
        tf=[]
        for k in range(301):
            u=max(0,min(1,(k-221)/20))
            a=math.radians(-79)*(1-u*u*(3-2*u))
            v=np.eye(4)
            v[1:3,1:3]=[[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]
            tf.append(M[k]@np.linalg.inv(ref)@hinge@v@np.linalg.inv(hinge)@ref)
        wing=(crown,np.array(tf))
        skin(crown,'Fin socket',[(149,2280),(147,2351),(155,2327),(162,2283),(167,2269)],-107,154,'Frame',5)
        skin(wing,'Outer crown',[(185,2303),(209,2356),(348,2433),(310,2355),(200,2284),(185,2285)],-87,33,'Porcelain',5)
        skin(wing,'Crown shadow',[(191,2323),(311,2397),(298,2373),(194,2309)],-94,11,'Steel',2)
        skin(wing,'Crown ridge',[(186,2321),(199,2366),(336,2440),(301,2395)],-109,37,'Gold',3)
        skin(crown,'Lower crown',[(158,2254),(186,2261),(275,2282),(248,2243),(193,2238)],-60,64,'Armor',4)
        # A transverse pivot carried at the root of the long leaf. The moving sleeve
        # ends at a fixed trunnion. Its axis is X in the folded-lid frame.
        def bearing(part,x1,x2,radius,material,parent):
            ring=[]
            for x in (x1,x2):
                for j in range(16):
                    t=j*math.pi/8
                    ring.append((np.linalg.inv(ref)@[sign*x,-75+radius*math.sin(t),2270+radius*math.cos(t),1])[:3])
            bm=bmesh.new()
            verts=[bm.verts.new(p) for p in ring]
            for j in range(16):
                l=(j+1)%16
                bm.faces.new([verts[j],verts[l],verts[l+16],verts[j+16]])
            bm.faces.new(verts[:16]);bm.faces.new(verts[16:])
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.verts.index_update()
            add(source(284,part),[tuple(v.co) for v in bm.verts],[[v.index for v in face.verts] for face in bm.faces],material,parent)
            bm.free()
        mount=[np.linalg.inv(ref)@[sign*x,0,z,1] for x,z in [(130,2237),(140,2237),(140,2271),(130,2271)]]
        skin(crown,'Fin clevis',[(p[0]*sign,p[2]) for p in mount],-86,23,'Steel',2)
        bearing('Fin hinge',95,128.6,21,'Steel',wing[1])
        bearing('Fin bearing',129,141,18,'Frame',M)
        bearing('Fin stop',141,149,9,'Gold',M)
        disc(crown,'Fin cap',187,2256,14,-115,27,'Gold',1.5,6)
        # Side plates stop short of the interlocking 4-by-4 matrix.
        skin(bib,'Collar slash',[(17,1863),(159,1939),(157,1906),(27,1834)],-370,19,'Gold',3)
        skin(bib,'Pectoral flank',[(42,1828),(150,1886),(141,1856),(42,1802)],-363,13,'Edge',2)
        for q in range(3):
            x=56+28*q
            skin(bib,'Collar slot',[(x,1815+15*q),(x+13,1822+15*q),(x+18,1843+15*q),(x+5,1836+15*q)],-366,7,'Midnight',1)
        skin(D,'Collar wing',[(163,1823),(198,1933),(307,1970),(391,1918),(312,1862),(229,1816)],-215,62,'Frame',7)
        skin(D,'Collar spaulder',[(169,1825),(195,1912),(301,1951),(366,1921),(246,1855)],-235,50,'Armor',6)
        skin(D,'Collar inlay',[(203,1860),(221,1896),(292,1926),(310,1917)],-242,10,'Steel',2)
        for unit,dz in [(284,0),(285,-545)]:
            parent=str(unit)+' Front plate #1'
            skin(parent,'Flank border',[(199,1565+dz),(231,1603+dz),(231,1794+dz),(192,1823+dz)],-247,26,'Frame',3)
            for j in range(3):
                z0=1652+dz+j*37
                skin(parent,'Flank louvre',[(199,z0),(229,z0-17),(229,z0+3),(199,z0+22)],-253,10,'Edge',2)
        base285='285 Front plate #1'
        skin(base285,'Abdominal flange',[(7,963),(153,1027),(228,1061),(206,981),(64,936)],-257,52,'Frame',5)
        skin(base285,'Abdominal lip',[(24,954),(92,984),(177,1007),(140,973),(48,942)],-264,19,'Edge',3)
        for q in range(3):
            z=1080+q*74
            skin(source(285,'Shutter'),'Lamellar',[(3,z+9),(126,z+38),(126,z+69),(3,z+43)],-277,10,'Frame',2)
        # Connect shoulder mass to the four independently rotating output plates.
        armkey=source(284,'Shoulder out')
        tm=old[armkey].copy()
        tm[:,0,3]=old[D][:,0,3]+.11*(tm[:,0,3]-old[D][:,0,3])
        t=np.clip((np.arange(len(tm))-62)/9,0,1)
        u=np.clip((np.arange(len(tm))-80)/10,0,1)
        tm[:,2,3]+=108*(t*t*(3-2*t)-u*u*(3-2*u))
        arm=(armkey,tm)
        skin(arm,'Pauldron hinge',[(435,1847),(506,1932),(607,1964),(702,1916),(672,1777),(507,1781)],-160,27,'Frame',5)
        skin(arm,'Shoulder peak',[(416,1910),(479,2000),(645,2041),(723,1991),(687,1904),(547,1872)],-183,39,'Armor',7)
        skin(arm,'Shoulder facet',[(458,1950),(489,1993),(618,2002),(620,1971),(580,1950)],-191,16,'Porcelain',3)
        if sign>0:
            mark('Maker',tm,[(None,501,1971,33,32),('АМ-ЛГ 7274ИС284',566,1981,84,11),('АМ-ЛГ 7274ИС285',566,1968,84,11)])
        else:
            mark('Serial',tm,[('72',-589,1982,22,10),('74',-589,1969,22,10),('284',-551,1973,43,21),('285',-504,1973,43,21)])
        skin(arm,'Shoulder recess',[(518,1903),(621,1965),(697,1969),(668,1918),(597,1897)],-196,23,'Frame',3)
        for q in range(3):
            x=586+26*q
            skin(arm,'Shoulder vane',[(x,1917+q*5),(x+14,1922+q*5),(x+28,1947+q*5),(x+14,1944+q*5)],-201,10,'Gold' if q==0 else 'Edge',1.5)
        disc(arm,'Deltoid',562,1823,51,-175,32,'Steel',4)
        disc(arm,'Deltoid ring',562,1823,37,-181,12,'Midnight',2)
        disc(arm,'Deltoid lock',562,1823,25,-187,11,'Gold',2,6)
        skin(source(284,'Upper arm'),'Biceps trim',[(550,1742),(666,1709),(669,1654),(629,1611),(556,1640)],-89,30,'Steel',4)
        skin(source(284,'Upper arm'),'Biceps line',[(563,1728),(660,1697),(660,1679),(564,1708)],-96,11,'Edge',2)
        # Forearm cheek and recess around the parallel bores.
        for q in range(2):
            gun=source(284,'Muzzle',(i-1)*2+q+1)
            z=1231+90*q
            disc(gun,'Bore trim',612,z,38,-660,13,'Frame',1.4,24)
            disc(gun,'Hot ring',612,z,31,-663,6,'Output',1,24)
            disc(gun,'Recess',612,z,24,-665,5,'Midnight',1,24)
        gun=source(284,'Breech')
        skin(gun,'Cuff',[(541,1370),(591,1410),(693,1385),(710,1201),(650,1154),(552,1187)],-220,205,'Steel',7)
        skin(gun,'Cuff rim',[(536,1371),(598,1403),(685,1374),(697,1348),(549,1356)],-245,54,'Armor',4)
        gauntlet=source(284,'Fold guard in')
        skin(gauntlet,'Shield spine',[(709,1382),(772,1347),(790,1202),(731,1144),(711,1168)],-406,229,'Armor',6)
        skin(gauntlet,'Shield vent',[(730,1346),(763,1323),(771,1218),(742,1200)],-415,17,'Frame',3)
        for q in range(3):
            z=1226+31*q
            skin(gauntlet,'Shield grille',[(742,z),(765,z+10),(764,z+21),(741,z+12)],-420,8,'Edge',1.5)
        # Short armoured neck collar below the opening face, split at the body centre.
        skin('284 Shell floor #1','Collar rim',[(2,2010),(106,2037),(107,2000),(2,1981)],-96,45,'Frame',3)
        skin('284 Shell floor #1','Neck ring',[(4,1992),(99,2009),(102,2018),(4,2001)],-100,8,'Edge',1.5)
        # Frame and high-product rail have unique channels on either side.
        t=source(284,'Thigh')
        skin(t,'Bus ferrule',[(344,1417),(502,1417),(519,1379),(344,1379)],-85,35,'Frame',5)
        skin(t,'Bus shoe',[(343,1220),(511,1220),(492,1171),(357,1189)],-85,38,'Frame',5)
        skin(source(284,'Shin'),'Waist face',[(333,985),(523,985),(534,895),(497,835),(374,851)],-82,40,'Steel',6)
        skin(source(284,'Shin'),'Waist cheek',[(342,964),(517,972),(480,927),(374,911)],-95,25,'Armor',3)
        for q in range(3):
            z=846+q*19
            skin(source(284,'Shin'),'Waist vent',[(397,z),(488,z+11),(483,z+23),(400,z+12)],-92,18,'Frame',1.7)
        skin(source(284,'Boot'),'Sill',[(329,804),(512,804),(534,769),(511,755),(352,755)],-185,24,'Frame',4)
        skin(source(284,'Boot'),'Sill key',[(390,796),(480,796),(465,769),(403,769)],-194,15,'Input',2)
        leg=source(285,'Shin guard')
        skin(leg,'Greave rim',[(188,495),(238,551),(374,525),(453,316),(404,264),(270,287)],-149,54,'Frame',7)
        skin(leg,'Greave',[(205,485),(248,531),(365,506),(428,319),(396,292),(277,310)],[-179,-190,-163,-150,-156,-176],46,'Armor',6)
        skin(leg,'Greave bevel',[(211,483),(247,510),(331,319),(278,313)],-190,31,'Porcelain',3)
        skin(leg,'Shin recess',[(295,487),(351,471),(399,330),(353,342)],-181,26,'Steel',3)
        skin(leg,'Shin trace',[(311,468),(334,460),(366,367),(348,373)],-185,7,'Output',1.7)
        knee=source(285,'Knee')
        disc(knee,'Knee rim',272,591,67,-98,26,'Steel',3)
        disc(knee,'Knee seal',272,591,56,-104,13,'Frame',2)
        disc(knee,'Knee lock',272,591,38,-109,18,'Input',2,8)
        disc(knee,'Knee bolt',272,591,18,-114,10,'Steel',1,6)
        boot=source(285,'Boot')
        skin(boot,'Toe',[(238,132),(271,164),(441,164),(501,108),(496,57),(261,57)],-185,86,'Steel',6)
        skin(boot,'Toe plate',[(250,118),(290,143),(424,143),(475,110),(454,89),(264,90)],-194,33,'Armor',4)
        skin(boot,'Toe cleat',[(301,64),(445,64),(429,86),(317,86)],-193,22,'Gold',2)
        for q in range(3):
            x=311+37*q
            skin(boot,'Toe drain',[(x,108),(x+17,108),(x+22,130),(x+6,130)],-199,8,'Frame',1.5)
        # A fixed three-gill insert on the reverse of the old face, above the chest latch.
        for q in range(3):
            skin(bib,'Badge gill',[(2,1910+13*q),(65+15*q,1930+13*q),(64+15*q,1936+13*q),(2,1916+13*q)],-340,8,'Steel',1)
        # The four upper plates keep a signal stripe and gain a separate dark end shoe.
        for q,z in enumerate((1876,1785,1654,1483)):
            parent=source(284,'Stack',1+q+4*(i-1))
            x=730+46*q
            bottom=z-85-31*q
            skin(parent,'Register cap',[(x-20,bottom+45),(x+20,bottom+59),(x+20,bottom+8),(x+6,bottom-3),(x-20,bottom+10)],-107-7*q,90,'Steel',3)
            skin(parent,'Register notch',[(x-11,bottom+32),(x+12,bottom+39),(x+12,bottom+30),(x-11,bottom+23)],-110-7*q,5,'Gold',1)
    return names,None,vtx,tris,mat,np.array(tracks).transpose(1,0,2,3),worst
