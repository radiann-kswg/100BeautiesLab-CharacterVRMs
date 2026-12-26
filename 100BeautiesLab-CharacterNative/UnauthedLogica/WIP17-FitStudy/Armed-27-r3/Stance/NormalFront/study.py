"""Static surface cutaways. No GLB output or pose-dependent geometry."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'Ports'))
import render as r
from forms import File
from packet import digest

src=here.parents[5]/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/7274Automatons/Normal'
targets={'00':('V2_door1','V2_door-1'),
         '112':('Armour LF hip G055','Armour RF hip G073'),
         '273':('V2_apron1-1','V2_apron-1-1')}
def cut(tag,v):
    tri=v.reshape(-1,3,9)
    x,y,z=tri[:,:,:3].transpose(2,0,1)
    if tag=='00':s=(y-354)-(z-102)*1.22
    elif tag=='112':s=(261-y)-(z-95)*1.45
    else:s=(y-229)-(z-69)*1.36
    out=[tri[(s>=0).all(1)].reshape(-1,9)]
    for t,d in zip(tri,s):
        if np.all(d>=0) or np.all(d<0):continue
        q=[]
        for i in range(3):
            if (d[i]>=0)!=(d[i-1]>=0):q.append(t[i-1]+(t[i]-t[i-1])*d[i-1]/(d[i-1]-d[i]))
            if d[i]>=0:q.append(t[i])
        for i in range(1,len(q)-1):out.append([q[0],q[i],q[i+1]])
    return np.vstack(out)

def maps(m,frame):
    clip,=m.doc['animations']
    curves={(c['target']['node'],c['target']['path']):m.get(clip['samplers'][c['sampler']]['output'])[frame-1].astype(float)
            for c in clip['channels']}
    parents={c:i for i,n in enumerate(m.nodes) for c in n.get('children',[])}
    poses={}
    def pose(i):
        if i in poses:return poses[i]
        n=m.nodes[i]
        mat=np.eye(4)
        vec=curves.get((i,'rotation'),n.get('rotation',[0,0,0,1]))
        x,y,z,w=vec/np.linalg.norm(vec)
        mat[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                    [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                    [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
        mat[:3,3]=curves.get((i,'translation'),n.get('translation',[0,0,0]))
        if i in parents:mat=pose(parents[i])@mat
        poses[i]=mat
        return mat
    inv=m.get(m.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    return np.stack([pose(i) for i in m.joints])@inv

def read(tag):
    key='7274IS'+tag
    path=src/key/(key+'-WIP.vrm')
    m=File(path)
    folded=maps(m,1);opened=maps(m,103)
    rows=[];lengths=[]
    for n in m.nodes:
        if 'mesh' not in n:continue
        p,=m.doc['meshes'][n['mesh']]['primitives']
        a=p['attributes']
        idx=m.get(p['indices']).ravel()
        j,=np.unique(m.get(a['JOINTS_0'])[:,0])
        assert (m.get(a['WEIGHTS_0'])==[1,0,0,0]).all()
        tint=m.doc['materials'][p['material']]['pbrMetallicRoughness'].get('baseColorFactor',[1]*4)[:3]
        v=np.c_[m.get(a['POSITION'])[idx]*1000,m.get(a['NORMAL'])[idx],np.broadcast_to(tint,(len(idx),3))]
        changed=n['name'] in targets[tag]
        trial=cut(tag,v) if changed else v
        radii=[]
        for state in (v,trial):
            f=folded[j]
            q=state[:,:3]@f[:3,:3].T+f[:3,3]*1000-[0,174.7,0]
            radii.append(float(np.max(np.linalg.norm(q,axis=1))))
        lengths.append(radii)
        rows.append((n['name'],changed,j,v,trial))
    result={'source':digest(path),'edited':list(targets[tag]),'radiusMm':np.max(lengths,axis=0).tolist()}
    assert sum(q[1] for q in rows)==2 and result['radiusMm'][1]<=result['radiusMm'][0]+.0001
    data=[]
    for stage in (3,4):
        chunks=[];ids=[]
        for i,chunk in enumerate(rows):
            mat=opened[chunk[2]]
            a=chunk[stage].copy()
            a[:,:3]=a[:,:3]@mat[:3,:3].T+mat[:3,3]*1000
            a[:,3:6]=a[:,3:6]@mat[:3,:3].T
            chunks.append(a)
            ids.append(np.full(len(a)//3,i+1,'i'))
        xyz=np.vstack(chunks).astype('f')
        h=float(xyz[:,1].max()-xyz[:,1].min())
        xyz[:,1]+=772-h*.5
        data.append((xyz,np.r_[0,np.concatenate(ids)],h))
    return result,data,['']+[q[0] for q in rows]

def score(a):
    cols=np.flatnonzero(a.any(0))
    b=a[:,cols[0]:cols[-1]+1]
    return float((b&b[:,::-1]).sum()/(b|b[:,::-1]).sum())

def main():
    size=1536
    r.setup(size)
    report=dict(gpu=r.gl.info['GL_RENDERER'],px=size,squareMm=1120,displayFrame=103)
    page=Image.new('RGB',(1790,1550),'#ecf1f5')
    draw=ImageDraw.Draw(page)
    def text(x,y,s,font=20):draw.text((x,y),s,font=r.face(font),fill='#233b4c')
    text(25,20,'通常姿　前縁の切り欠き比較　　上段は配置版、下段は静止案',28)
    for c,k in enumerate(('側面　左が前','斜め前','側面の輪郭','斜め前の輪郭','前方からの拡大')):
        text([132,408,816,1088,1480][c],74,k,18)
    for i,tag in enumerate(targets):
        result,data,names=read(tag)
        report[tag]=result
        for stage,(xyz,ids,h) in enumerate(data):
            buf,vao=r.buffer(xyz)
            row=125+234*(2*i+stage)
            text(18,row+50,tag,24)
            text(18,row+90,'配置' if stage==0 else '試案',17)
            for view,eye in enumerate(((1,0,0),(.65,.19,1),(0,.08,1))):
                im,bw=r.image(vao,eye,1120)
                pixels=ids[np.frombuffer(r.mask.read(),np.int32)].reshape(size,size)[::-1]
                hit=np.isin(pixels,[names.index(s) for s in targets[tag]])
                if not stage:
                    if view==0:
                        base=[]
                        mask=np.isin(ids[1:],[names.index(s) for s in targets[tag]])
                        only,isolated=r.buffer(xyz.reshape(-1,3,9)[mask].reshape(-1,9))
                        _,shape=r.image(isolated,eye,1120)
                        hidden=pixels[(np.asarray(shape)<128)&~hit]
                        c,k=np.unique(hidden,return_counts=True)
                        result['sideOcclusion']={names[key]:int(n) for key,n in zip(c,k)}
                        isolated.release();only.release()
                    base.append((pixels,hit))
                else:
                    srcid,old=base[view]
                    bit=old&~hit
                    changed=((srcid==0)!=(pixels==0))
                    k,c=np.unique(pixels[bit],return_counts=True)
                    result[['side','oblique','front'][view]]=dict(before=int(old.sum()),after=int(hit.sum()),
                       changedOutline=int(changed.sum()),reveals={names[j] or 'background':int(v) for j,v in zip(k,c)})
                if view==0:
                    a=np.asarray(bw)<128
                    small=round(size*96/(h*size/1120))
                    result['trial' if stage else 'current']=dict(iou=score(a),
                         iou96=score(np.asarray(bw.resize((small,small),Image.Resampling.BOX))<128))
                if view==2:
                    cx=size//2;cy=round(size*(.5+(.5*h-{'00':368,'112':245,'273':251}[tag])/1120))
                    tile=im.crop((cx-207,cy-116,cx+207,cy+116)).resize((348,195),Image.Resampling.LANCZOS)
                    page.paste(tile,(1430,row+12))
                    continue
                silhouette=Image.new('RGB',bw.size,'#162d42')
                silhouette.paste('#ecf1f5',box=(0,0,size,size),mask=bw)
                for k,tile in enumerate((im,silhouette)):
                    w=260 if view==0 else 414
                    tile=tile.resize((290,290),Image.Resampling.LANCZOS)
                    left=max(0,(290-w)//2)
                    box=(left,36,290-left,264)
                    ymin,xmin=np.min(np.argwhere(pixels>0),axis=0)*290/size
                    ymax,xmax=np.max(np.argwhere(pixels>0),axis=0)*290/size
                    assert ymin>box[1] and ymax<box[3] and xmin>box[0] and xmax<box[2]
                    page.paste(tile.crop(box),((89 if view==0 else 420)+k*668,row))
            vao.release();buf.release()
        print(tag,result,flush=True)
    page.save(here/'normal.png')
    (here/'views.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':main()
