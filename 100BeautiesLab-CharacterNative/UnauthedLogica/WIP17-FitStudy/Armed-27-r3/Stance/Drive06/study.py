"""Rigid 06 massing study on the r3 VRM. Coordinates in mm, +Z front, +Y up."""
from pathlib import Path
import sys, json
import numpy as np
from PIL import Image, ImageDraw
here = Path(__file__).resolve().parent
r3 = here.parents[1]
sys.path.insert(0,str(here.parent/'Ports'))
import render as r
from forms import Study, File, X,Y,Z, unit, A,P,D,S,O
from packet import digest
cache = r3.parents[3]/'.cache/stance-drive06'
vrm = next((r3/'Axis/7274IS06').glob('*.vrm'))
assert digest(vrm)=='f22ff6261c0475ea759ab5068116cfd9e2e305823193e29cade06ed483382a83'
src = File(vrm)
labels = json.loads((cache/'labels.json').read_bytes())
true_colors={m['name'][3:]: np.array(m['pbrMetallicRoughness']['baseColorFactor'][:3]) for m in src.doc['materials']}
views = [(0,0,1), (1,0,0), (.68,.31,1)]
stations = [f'{d}Recoil{i}' for d in ['left','right'] for i in range(3)]
# Component labels in the r3 source identify the entire fixed half of a station.
turret = {'Case','Back cover','Insulator','Top shield','Stack','Base','Inverter','Panel seam',
          'Index','Seat','Fin seat','Pivot rim','Collar','Terminal','Channel','Heat line'}
def station(bone,part,suffix):
    if bone in stations:
        return True
    return bone=='chest' and (part in turret or (part=='Vane' and 6<=suffix<=29)
            or (part=='Intake' and 2<=suffix<=7) or (part=='Hex pin' and 14<=suffix<=97))
def fender(part,n):
    return (part in {'Mudguard lip','Blank wedge','Nameplate bed','Fender reveal','Fender'}
            or part.startswith('|') or (part=='Intake' and n in (10,11,15,16))
            or (part=='Vane' and n in (*range(39,43),*range(58,62)))
            or (part=='Hex pin' and (100<=n<=105 or 111<=n<=116)))

class Drive(Study):
    def __init__(self,stage):
        self.arr=[];self.groups={'new':[],'moved':[],'treads':[]}; self.hide=[]; self.oldcount=0
        self.palette=true_colors.copy()
        self.strong=B=(stage=='B')
        self.stage=stage
        self.wide=[25,100,185] if B else [0,0,0]
        self.z=[90,0,-100] if B else [0,0,0]
        self.lift=[0,204,408] if B else [0,116,264]
        self.outer=[38,144,250] if B else [10,38,76]
        self.faces=[];self.treads=0
        self.parts={}
        self.offsets={}
        self.original()
        if stage!='r3':
            for d in (-1,1):
                for i in range(3):
                    self.pylon(d,i)
                    if not B or i==2:self.spindle(d,i)
                self.nose(d)
        assert self.treads==(384 if stage!='r3' else 0)
        self.data=np.vstack(self.arr).astype('f')
        self.raw=len(self.data)//3
        self.faces=np.r_[0, np.concatenate(self.faces),np.zeros(self.raw-sum(map(len,self.faces)),int)]
        v=self.data[:,:3]
        self.bound=np.stack([v.min(0),v.max(0)])
        assert self.raw<=250000
        if stage!='r3':
            bind=src.get(src.skin['inverseBindMatrices']).reshape(-1,4,4)
            pivots={k:np.linalg.inv(bind[src.joints.index(src.lut[k])].T)[:3,3]*1000+delta for k,delta in self.offsets.items()}
            np.savez(cache/f'parts-{stage}.npz',**{k:np.vstack(v) for k,v in self.parts.items()},
                     **{'pivot'+k:q for k,q in pivots.items()})
            np.savez(cache/f'06-{stage}.npz',**{k:np.vstack(v)*.001 for k,v in self.groups.items()})
        assert abs(self.bound[1,1]-1460.3)<.05 and abs(self.bound[0,1])<.5,self.bound
        print(stage,self.raw,self.bound,flush=True)
    def original(self):
        for node in src.nodes:
            if 'mesh' not in node:continue
            name=node['name'];p=src.doc['meshes'][node['mesh']]['primitives'][0]
            a=p['attributes'];k=src.nodes[src.joints[src.get(a['JOINTS_0'])[0,0]]]['name']
            mat=src.doc['materials'][p['material']]['name'][3:]
            ix=src.get(p['indices']).ravel()
            pos=src.get(a['POSITION'])[ix]*1000.
            normal=src.get(a['NORMAL'])[ix]
            groups=labels[name] if k!='Core' else [('Core',0,len(ix)//3)]
            assert sum(q[2] for q in groups)*3==len(pos)
            for label,j,num in groups:
                sl=slice(j*3,(j+num)*3)
                v=pos[sl].copy()
                part,_,suffix=label.removeprefix('Armor ').partition('.')
                n=int(suffix) if suffix.isnumeric() else 0
                dx=dy=dz=0
                if self.stage!='r3' and k!='Core':
                    x,y,z=v.mean(0)
                    d=1 if x>0 else -1
                    i=1 if abs(z)<299 else (0 if z>0 else 2)
                    if station(k,part,n):
                        if k in stations:i=int(k[-1])
                        dx=d*self.outer[i];dy=self.lift[i];dz=self.z[i]
                    elif 'Wheel' in k or (k.endswith(('UpperLeg','LowerLeg','Foot')) and part!='Hex pin') or (k=='chest' and fender(part,n)):
                        if 'Wheel' in k:i=int(k[-1])
                        dx=d*self.wide[i];dz=self.z[i]
                    v+=np.array([dx,dy,dz])
                if self.stage!='r3' and (k in ('Core','Tray','Slide','Hatch',*stations) or 'Wheel' in k):
                    self.parts.setdefault(k,[]).append(v.reshape(-1,3,3))
                    self.offsets[k]=[dx,dy,dz]
                if self.stage!='r3' and part=='Tread block':
                    self.tread(v,mat,self.z[i]+598*(1-i))
                    continue
                self.push(v,normal[sl],mat,'moved' if dx or dy or dz else None)
                self.faces.append(np.full(num,stations.index(k)+1 if k in stations else 0,dtype='i1'))
    def tread(self,v,mat,z):
        # Still-only LOD of the 384 tread blocks. Six existing shoulder
        # points on each end retain the tread tip and outer radius.
        u=np.unique(v,axis=0)
        assert len(u)==24
        u=u[(u[:,0]>u[:,0].min()+1.) & (u[:,0]<u[:,0].max()-1.)]
        center=np.array([0,285,z])
        radial=unit((u.mean(0)-center)*[0,1,1])
        rings=[]
        for side in [u[u[:,0]<u[:,0].mean()],u[u[:,0]>u[:,0].mean()]]:
            q=side-side.mean(0)
            a=q@radial;b=q@np.cross(radial,X)
            boundary=side[np.argsort(np.arctan2(b,a))]
            outer=(boundary-center)@radial
            # Omit just the two interior bevel samples.
            rings.append(boundary[outer>278.])
            assert rings[-1].shape==(6,3),outer
        self.solid(mat,rings)
        self.faces.append(np.zeros(20,'i1'))
        self.groups['treads'].append(self.groups['new'].pop())
        self.treads+=1
    def nose(self,d):
        b=self.strong
        # Short lower rake: lens faces and the centre service panel remain above it.
        front=1180 if b else 1094
        self.cross(A,[(239,566,750,103,72,27),(304,530,954,80,55,23),
                      (324,508,front-15,62,31,17),(324,508,front,53,23,12)],d,'z')
        self.cross(D,[(143,482,840,147,56,19),(167,492,front-36,169,18,10),
                      (169,490,front-14,157,14,8)],d,'z')
        self.cross(P,[(290,500,front-15,35,13,6),(295,502,front+3,24,10,6)],d,'z')
        self.cross(A,[(400,637,826+self.z[0],128,49,22),(377,607,964+self.z[0],89,23,11),
                      (357,535,front-32,36,16,9)],d,'z')
        # Twin prow rails, broken before the sight line of the front pair.
        self.cross(S,[(296,618,809,30,31,16),(347,576,1000,20,22,12),
                      (360,522,front-14,13,10,7)],d,'z')
    def pylon(self,d,i):
        b=self.strong
        x=490+self.wide[i];p=490+self.outer[i];z=(1-i)*598+self.z[i]
        lift=self.lift[i]
        if b:
            self.cross(D,[(272,537,z,65,143,22),(312,583,z,86,190,30),
                          (x-147,617,z,57,169,20)],d,'x')
            # Inner axle box, tucked inside the tyre.
            self.cross(S,[(x-240,364,z,59,64,14),(x-232,425,z,56,61,16),
                          (x-292,571,z,53,95,18)],d)
            if i<2:
                # Leading pairs use the inboard carrier and keep their rims clear.
                self.cross(P,[(x-218,325,z,46,47,10),(x-213,431,z-60,47,49,15),
                              (x-212,569,z-127,48,67,18)],d)
        if not i:return
        # Forks carry the dark turntable and leave a transverse open window.
        self.cross(D,[(p,668,z,145,179,25),(p,702,z,141,165,24)],d)
        self.cross(P,[(p,669+lift,z,134,133,24),(p,694+lift,z,128,128,19)],d)
        for end in (-1,1):
            self.cross(D,[(p,692,z+end*131,107,44,12),(p,683+lift,z+end*94,89,31,14)],d)
            self.cross(A,[(p+101,685,z+end*145,44,46,12),
                         (p+114,688+lift,z+end*94,36,29,13)],d)
            self.pin(S,np.array([(p+144)*d,715+lift*.28,z+end*129]),21,21,d*X)
        # Fins run up from the wheel deck, never above the moving unit.
        if b:
            # A forward foot, swept back up to the two raised mounts.
            self.cross(D,[(p+37,676,z+230,97,63,13),(p+60,684+lift,z+84,80,28,16)],d)
            self.cross(A,[(p+116,683,z+219,44,62,18),
                          (p+135,688+lift,z+47,29,30,9)],d)

    def spindle(self,d,i):
        x=490+self.wide[i];z=(1-i)*598+self.z[i]
        # Rearward-inclined external yoke with a clear gap at the moving hub.
        q=x+185
        self.cross(D,[(q,518,z-165,28,51,18),(q,613,z-196,34,52,17)],d)
        self.cross(P,[(x+133,579,z-204,43,49,13),(x+141,648,z-199,47,41,15)],d)
        self.cross(D,[(q,266,z,26,37,13),(q,374,z-64,26,38,13),
                      (q,573,z-167,28,44,13)],d)
        self.cross(A,[(q+22,280,z,17,36,10),(q+27,358,z-36,22,42,13),
                      (q+25,559,z-163,20,54,16)],d)
        for y,k,w in [(285,0,63),(563,-163,51)]:
            at=np.array([(q+57)*d,y,z+k])
            for t,mat,rad,depth in ((0,D,w,96),(5,P,w-10,11),(8,S,w-20,9),(10,O,w-32,8)):
                self.pin(mat,at+t*d*X,rad,depth,d*X,N=12)


def visibility(m,b,e,zoom):
    r.image(b,e,zoom,np.zeros(m.raw+1,bool))
    ind=np.frombuffer(r.mask.read(),np.int32)
    return np.bincount(m.faces[ind],minlength=7)[1:].tolist()

def show():
    draft='--draft' in sys.argv
    target=cache if draft else here
    size=406 if draft else 738
    r.setup(800 if draft else 1536)
    zoom=2760
    stats={'gpu':r.gl.info['GL_RENDERER'],'source_sha256':digest(vrm),'frame':1,
           'view':views,'square_mm':zoom,'pixels':r.sz,'station_order':stations}
    down=(0,np.tan(np.deg2rad(20)),1)
    stats['view']=views+[down]
    high=[]
    frames=[]
    for label in ('r3','A','B'):
        m=Drive(label)
        buf,b=r.buffer(m.data)
        rows=[r.image(b,v,zoom) for v in views]
        frames.append(rows)
        high.append(r.image(b,down,zoom)[0])
        stats[label]={'mm':m.bound.astype(float).round(2).tolist(),'tri':m.raw,
          'recoil_pixels':[visibility(m,b,e,zoom) for e in stats['view']]}
        print(stats[label])
        buf.release();b.release()
    for c,suffix in enumerate(('color','mask')):
        page=Image.new('RGB',(size*3+190,size*3+236),'white')
        dr=ImageDraw.Draw(page)
        dr.text((45,20),'7274IS06   /   六基と六輪',font=r.face(40),fill='#172c40')
        dr.text((page.width-45,31),'武装姿　　'+('色と面' if c==0 else '輪郭')+'　　　構えの検討画',font=r.face(25),fill='#376d77',anchor='rt')
        for j,caption in enumerate(['正面','側面','斜め']):
            dr.text((118+(size+16)*j+size/2,88),caption,font=r.face(24),fill='#182f46',anchor='mt')
        for i,row in enumerate(frames):
            y=126+i*(size+21)
            dr.text((56,y+24),['r3','A','B'][i],font=r.face(38),fill='#19576b',anchor='mt')
            for j,pair in enumerate(row):
                page.paste(pair[c].resize((size,size),Image.Resampling.LANCZOS),(118+(size+16)*j,y))
        dr.text((48,page.height-48),'r3　現行　　　A　車輪の位置を維持　　　B　後輪へ広がる構え',font=r.face(24),fill='#1e4157')
        page.save(target/f'06-{suffix}.png')
    page=Image.new('RGB',(size*3+120,size+232),'white')
    dr=ImageDraw.Draw(page)
    dr.text((44,20),'7274IS06   /   六基と六輪',font=r.face(40),fill='#172c40')
    dr.text((page.width-45,31),'武装姿　　正面　　俯角20°',font=r.face(26),fill='#376d77',anchor='rt')
    for i,(img,stage) in enumerate(zip(high,['r3','A','B'])):
        x=44+(size+16)*i
        dr.text((x+size/2,92),stage+'　　'+['現行','車輪の位置を維持','後輪へ広がる構え'][i],
                font=r.face(25),fill='#19576b',anchor='mt')
        page.paste(img.resize((size,size),Image.Resampling.LANCZOS),(x,145))
    dr.text((44,page.height-54),'可動端が見える数　　　俯角20°　全案で6基　　　／　　　水平正面　r3は4基、A・Bは6基',
            font=r.face(24),fill='#1e4157')
    page.save(target/'06-high.png')
    (target/'06-views.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
    show()
