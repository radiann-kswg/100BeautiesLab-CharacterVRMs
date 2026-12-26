"""00 only. Read r3, overlay a fixed central lip and compare full silhouettes."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'Ports'))
import render as r
from forms import File,Study,A,P,D,S
from packet import digest

vrm=here.parents[1]/'Axis/7274IS00/7274IS00-Armored-WIP.vrm'
model=File(vrm)
assert digest(vrm)=='4fc7aeb29b89c006590e3fa59f20507798a108975725d42bcd58843008f75907'

class Lip(Study):
    def __init__(self,stage):
        self.arr=[];self.hide=[];self.groups={'new':[]};self.oldcount=0
        self.palette={m['name'][3:]:m['pbrMetallicRoughness']['baseColorFactor'][:3] for m in model.doc['materials']}
        for n in model.nodes:
            if 'mesh' not in n:continue
            p,=model.doc['meshes'][n['mesh']]['primitives']
            a=p['attributes'];ix=model.get(p['indices']).ravel()
            self.push(model.get(a['POSITION'])[ix]*1000,model.get(a['NORMAL'])[ix],
                      model.doc['materials'][p['material']]['name'][3:])
        if stage!='r3':
            # Frame on the centreline spans +/-269 mm at Z=351, Y=704..786.
            end,y=(624,657) if stage=='A' else (770,606)
            h=0 if stage=='A' else 20
            self.cross(D,[(0,745,351,192,37,14),(0,739,405,191,42,15),
                          (0,y-7,end-30,140+h,31+h,13),(0,y-7,end-5,132+h,21+h,9)],axis='z')
            for d in (1,-1):
                self.cross(A,[(115,754,393,88,36,19),(111,741,451,100,47,21),
                              (76+h*.5,y+13,end-28,70+h*.5,30+h,14),(72+h*.5,y+16,end,65+h*.5,15+h,9)],d,'z')
                self.cross(P,[(175,742,394,33,34,12),(171,728,440,45,38,12),
                              (125+h,y-3,end-33,26,26+h,10),(125+h,y-3,end-23,21,19+h,9)],d,'z')
            self.cross(S,[(0,y-21-h,end-34,146+h,15,8),(0,y-18-h,end-8,140+h,13,7),
                          (0,y-14-h,end,123+h,9,4)],axis='z')
            xyz=np.vstack(self.groups['new']).reshape(-1,3)
            self.bounds=np.array([xyz.min(0),xyz.max(0)])
        self.data=np.vstack(self.arr)
        self.new=len(self.data)//3-self.oldcount
        assert len(self.data)//3<=250000

def animated_bounds():
    # For each clip and every keyed frame, bound all potentially moving geometry
    # against the new fixed parts. Children of the moving tray follow its motion.
    m=model
    parents={c:i for i,n in enumerate(m.nodes) for c in n.get('children',())}
    ib=m.get(m.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    parts={}
    for node in m.nodes:
        if 'mesh' not in node:continue
        p,=m.doc['meshes'][node['mesh']]['primitives']
        a=p['attributes']
        j,=np.unique(m.get(a['JOINTS_0'])[:,0])
        parts.setdefault(j,[]).append(m.get(a['POSITION'])*1000.)
    for clip in m.doc['animations']:
        tracks={(c['target']['node'],c['target']['path']):m.get(clip['samplers'][c['sampler']]['output']).astype(float)
                for c in clip['channels']}
        frames=len(next(iter(tracks.values())))
        world={}
        for j,n in enumerate(m.joints):
            mat=np.tile(np.eye(4),(frames,1,1))
            mat[:,:3,3]=tracks.get((n,'translation'),m.nodes[n]['translation'])
            if (n,'rotation') in tracks:
                q=tracks[n,'rotation']
                x,y,z,w=(q/np.linalg.norm(q,axis=1,keepdims=True)).T
                mat[:,:3,:3]=np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),
                                     2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),
                                     2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],axis=-1).reshape(-1,3,3)
            else:assert np.allclose(m.nodes[n].get('rotation',[0,0,0,1]),[0,0,0,1])
            if parents.get(n) in m.joints:mat=world[parents[n]]@mat
            world[n]=mat
            name=m.nodes[n]['name']
            if j not in parts or name=='chest':continue
            t=mat@ib[j].astype(float)
            vertices=np.vstack(parts[j])
            a,b=vertices.min(0),vertices.max(0)
            extent=np.abs(t[:,:3,:3])@((b-a)*.5)
            center=t[:,:3,:3]@((a+b)*.5)+1000*t[:,:3,3]
            yield clip['name'],name,center-extent,center+extent

def check(bounds,tracks):
    report={}
    for clip,name,vmin,vmax in tracks:
        clear=np.maximum(vmin-bounds[1],bounds[0]-vmax).max(1)
        c=report.setdefault(clip,dict(frames=len(clear),bones=0,overlap=[],minBoxGapMm=1e9))
        c['bones']+=1
        if clear.min()<=0:c['overlap'].append(name)
        if clear.min()<c['minBoxGapMm']:
            c.update(minBoxGapMm=round(float(clear.min()),3),closest=name)
    return report

def compare():
    r.setup(1536)
    colors=Image.new('RGB',(1640,1320),'#ecf1f5')
    masks=Image.new('RGB',colors.size,'#f6f9fb')
    report=dict(vrm=digest(vrm),gpu=r.gl.info['GL_RENDERER'],squarePx=r.sz,extentMm=2600)
    tracks=list(animated_bounds())
    for row,stage in enumerate(('r3','A','B')):
        lip=Lip(stage)
        b,vao=r.buffer(lip.data)
        record=report[stage]=dict(addedTriangles=lip.new)
        if lip.new:
            record.update(lipMm=lip.bounds.tolist(),clearance=check(lip.bounds,tracks))
        for col,eye in enumerate([(0,0,1),(1,0,0),(.72,.28,1)]):
            im,bw=r.image(vao,eye,2600)
            if col==1:
                mask=np.asarray(bw)<128
                cols=np.flatnonzero(mask.any(0))
                m=mask[:,cols[0]:cols[-1]+1]
                record['sideMirrorIoU']=float((m&m[:,::-1]).sum()/(m|m[:,::-1]).sum())
            for chart,tile in ((colors,im),(masks,bw)):
                if chart is masks:
                    tile=Image.new('RGB',bw.size,'#172a3a')
                    tile.paste('#f6f9fb',mask=bw,box=(0,0,r.sz,r.sz))
                tile=tile.resize((526,526),Image.Resampling.LANCZOS).crop((5,80,521,485))
                chart.paste(tile,(80+col*520,96+row*407))
        for sheet in [colors,masks]:
            draw=ImageDraw.Draw(sheet)
            draw.text((22,246+407*row),stage,font=r.face(27),fill='#192e40')
            draw.text((614,101+407*row),f"左右反転の重なり  {record['sideMirrorIoU']:.1%}",font=r.face(18),fill='#254960')
        vao.release();b.release()
    for sheet,file in ((colors,'00-color.png'),(masks,'00-mask.png')):
        draw=ImageDraw.Draw(sheet)
        draw.text((27,10),'7274IS00    /    中央の前縁だけを変更　　r3  現状　　A  短く　　B  長く低く',font=r.face(27),fill='#1e374c')
        for i,title in enumerate(('正面','側面　左が前','斜め前')):
            draw.text((100+520*i,59),title,font=r.face(20),fill='#16716b')
        sheet.save(here/file)
    print(report,flush=True)
    (here/'views.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':compare()
