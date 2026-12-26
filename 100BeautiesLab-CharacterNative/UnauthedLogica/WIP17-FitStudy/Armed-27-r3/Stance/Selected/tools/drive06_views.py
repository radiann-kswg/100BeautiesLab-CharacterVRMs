"""GPU readback from the two VRMs. OpenGL 4.3, no Unity or scene edits."""
from pathlib import Path
from collections import defaultdict
import sys,json
import numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'Ports'))
sys.path.insert(0,str(root.parents[2]/'Armed-27/Tools'))
import render as r
from packet import File,digest

out=root/'7274IS06'
vrm=root.parents[1]/'Axis/7274IS06/7274IS06-Armored-WIP.vrm'
desc=json.loads((out/'drive.json').read_bytes())
assert digest(vrm)==desc['source'] and digest(out/vrm.name)==desc['output']
stations=[f'{d}Recoil{i}' for d in ('left','right') for i in range(3)]
src=File(vrm)
selected=File(out/vrm.name)
size=1280
r.setup(size)

def pieces(model):
    arrays=defaultdict(list)
    for node in model.nodes:
        if 'mesh' not in node:continue
        p,=model.doc['meshes'][node['mesh']]['primitives']
        attr=p['attributes']
        ids=model.get(p['indices']).ravel()
        k=model.nodes[model.joints[model.get(attr['JOINTS_0'])[0,0]]]['name']
        color=model.doc['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]
        arrays[k].append(np.c_[model.get(attr['POSITION'])[ids]*1000,model.get(attr['NORMAL'])[ids],
                              np.broadcast_to(color,(len(ids),3))].astype('f'))
    return {key:np.vstack(seq) for key,seq in arrays.items()}

def render(data,eye,zoom):
    b,vao=r.buffer(data)
    im,mask=r.image(vao,eye,zoom)
    vao.release();b.release()
    return im,np.asarray(mask)==0

def rolling_iou(before,after):
    clip,=[c for c in selected.doc['animations'] if c['name']=='ArmsCycle']
    channel,=[c for c in clip['channels'] if c['target']['node']==selected.lut['leftWheel0']]
    q=selected.get(clip['samplers'][channel['sampler']]['output'])
    buffers=[]
    for parts in (before,after):
        wheel=parts['leftWheel0'].copy()
        wheel[:,:3]-=np.array([490,285,598])
        b,vao=r.buffer(wheel)
        buffers.append((wheel,b,vao,np.zeros(len(wheel)//3+1,bool)))
    scores=[]
    for angle in 2*np.arctan2(q[:,0],q[:,3]):
        s,c=np.sin(angle),np.cos(angle)
        mat=np.array([[1,0,0],[0,c,s],[0,-s,c]],'f')
        masks=[]
        for wheel,b,vao,visible in buffers:
            raw=wheel.copy()
            raw[:,:3]=wheel[:,:3]@mat
            raw[:,1]+=772
            b.write(raw.tobytes())
            r.image(vao,(1,.38,.89),712,visible)
            masks.append(np.frombuffer(r.mask.read(),np.int32)>0)
        x,y=masks
        scores.append(float(np.sum(x&y)/np.sum(x|y)))
    for _,b,vao,_ in buffers:vao.release();b.release()
    return dict(frames=len(scores),minimum=min(scores),atFrame=int(np.argmin(scores))+1)

def motion(parts):
    # ArmsCycle moves only the 12 measured end bones. Validate that their
    # ancestors are stationary and sample the exported channel data directly.
    clip,=[a for a in selected.doc['animations'] if a['name']=='ArmsCycle']
    tracks={}
    for ch in clip['channels']:
        n=selected.nodes[ch['target']['node']]
        sampler=clip['samplers'][ch['sampler']]
        data=selected.get(sampler['output']).astype(float)
        assert len(data)==96 and not n.get('children')
        k=n['name']
        if 'Wheel' in k:
            assert ch['target']['path']=='rotation' and (data[:,1:3]==0).all()
            tracks[k]=2*np.arctan2(data[:,0],data[:,3])
        else:
            assert k in stations and ch['target']['path']=='translation'
            tracks[k]=(data-np.array(n['translation']))*1000
    assert len(tracks)==12
    inv=selected.get(selected.skin['inverseBindMatrices']).reshape(-1,4,4)
    pivots={k:-inv[selected.joints.index(selected.lut[k]),3,:3]*1000 for k in tracks}
    moving=np.vstack([parts[k] for k in tracks])
    fixed=np.vstack([x for k,x in parts.items() if k not in tracks])
    tags=np.r_[0,np.concatenate([np.full(len(parts[k])//3,stations.index(k)+1 if k in stations else 0,'i')
                               for k in tracks]),np.zeros(len(fixed)//3,'i')]
    buf,vao=r.buffer(np.vstack((moving,fixed)))
    result=[]
    for i in range(96):
        at=0
        for k,t in tracks.items():
            xyz=parts[k][:,:3]
            if 'Wheel' in k:
                s,c=np.sin(t[i]),np.cos(t[i])
                matrix=np.array([[1,0,0],[0,c,s],[0,-s,c]],'f')
                xyz=(xyz-pivots[k])@matrix+pivots[k]
            else: xyz=xyz+t[i]
            moving[at:at+len(xyz),:3]=xyz
            at+=len(xyz)
        buf.write(moving.tobytes())
        r.image(vao,(0,0,1),2760,np.zeros(len(tags),bool))
        ids=np.frombuffer(r.mask.read(),np.int32)
        result.append(np.bincount(tags[ids],minlength=7)[1:])
    vao.release();buf.release()
    values=np.array(result)
    assert values.min()>0
    return {k:dict(min=int(v.min()),first=int(v[0]),frame=int(v.argmin())+1) for k,v in zip(stations,values.T)}

def main():
    before,after=map(pieces,(src,selected))
    report=dict(gpu=r.gl.info['GL_RENDERER'],sizePx=size,projectionMm=2760,output=digest(out/vrm.name))
    report['stationPixelsFront96']=motion(after)
    panels=[('正面　水平',(0,0,1)),('前方　俯角20°',(0,np.tan(np.radians(20)),1)),('側面　左が前',(1,0,0))]
    sheet=Image.new('RGB',(1590,954),'#ecf1f5')
    draw=ImageDraw.Draw(sheet)
    def label(x,y,msg,size=20): draw.text((x,y),msg,font=r.face(size),fill='#233b4c')
    label(28,15,'7274IS06    /    A      六輪の位置を維持し、後列へ支点を上げる',26)
    data=np.vstack(list(after.values()))
    for i,(name,eye) in enumerate(panels):
        im,_=render(data,eye,2760)
        tile=im.resize((584,584),Image.Resampling.LANCZOS).crop((27,104,557,502))
        sheet.paste(tile,(530*i,96))
        label(530*i+26,69,name)
    masks=[]
    for i,parts in enumerate((before,after)):
        wheel=parts['leftWheel0'].copy()
        wheel[:,:3]-=np.array([490,285-772,598])
        im,m=render(wheel,(1,.38,.89),712)
        masks.append(m)
        sheet.paste(im.resize((405,405),Image.Resampling.LANCZOS),(55+477*i,538))
        label(58+477*i,510,['r3　  滑り止め1個あたり44三角形','A　    滑り止め1個あたり20三角形'][i])
    x,y=masks
    score=float(np.sum(x&y)/np.sum(x|y))
    report['frontWheelIoU']=score
    report['rollingIoU']=rolling_iou(before,after)
    label(1020,590,'前輪の外形を比較',24)
    label(1022,658,f"回転中の輪郭の重なり　最小 {report['rollingIoU']['minimum']*100:.3f} %")
    label(1022,705,'滑り止め 64個 × 6輪')
    label(1022,752,'水平正面の96コマで六基すべてを確認')
    label(1022,850,'VRM   /   '+report['gpu'].split('/')[0]+'   /   24 fps',17)
    print(report)
    sheet.save(out/'drive06.png')
    (out/'views.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':main()
