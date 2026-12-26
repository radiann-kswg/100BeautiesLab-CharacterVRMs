"""Read exported prototype C and compare against Front00's two original studies."""
from pathlib import Path
import sys,json,hashlib
here=Path(__file__).resolve().parent
st=here.parents[1]
sys.path.insert(0,str(st/'Front00'))
from study import Lip,r,model,vrm,Image,ImageDraw,np,File,digest

def read_back():
    path=st/'Selected/7274IS00'/vrm.name
    desc=json.loads((path.parent/'candidate.json').read_bytes())
    assert digest(path)==desc['output'] and digest(vrm)==desc['source']
    obj=Lip('r3')
    m=File(path)
    assert m.nodes[:len(model.nodes)]==model.nodes
    for node in m.nodes[len(model.nodes):]:
        p,=m.doc['meshes'][node['mesh']]['primitives']
        a=p['attributes'];ix=m.get(p['indices']).ravel()
        obj.push(m.get(a['POSITION'])[ix]*1000,m.get(a['NORMAL'])[ix],
                 m.doc['materials'][p['material']]['name'][3:],'new')
    obj.data=np.vstack(obj.arr)
    obj.new=len(obj.data)//3-obj.oldcount
    assert obj.new==344
    return obj,desc

def main():
    c,desc=read_back()
    r.setup(1536)
    page=Image.new('RGB',(2090,1540),'#f7fafc')
    d=ImageDraw.Draw(page)
    def label(x,y,msg,sz=22,col='#1b3d50',anchor='lt'):
        d.text((x,y),msg,font=r.face(sz),fill=col,anchor=anchor)
    label(22,20,'7274IS00　／　胸の前縁と四脚',34)
    label(2060,30,'中間案 C は書き出した VRM を再読込　　同一縮尺・水平',22,'#056864','rt')
    angles=[15,45,90]
    names=['正面寄り 15°','斜め 45°','側面 90°','側面の輪郭']
    for k,t in enumerate(names):label(401+k*480,86,t,23,anchor='mt')
    bones=['']
    for node in model.nodes:
        if 'mesh' not in node:continue
        p,=model.doc['meshes'][node['mesh']]['primitives']
        j,=np.unique(model.get(p['attributes']['JOINTS_0'])[:,0])
        bones.extend([model.nodes[model.joints[j]]['name']]*(len(model.get(p['indices']))//3))
    legs=np.array([key.startswith(('left','right')) and not key.endswith('Hatch') for key in bones])
    output=dict(source=desc['source'],C=desc['output'],gpu=r.gl.info['GL_RENDERER'],
        spanMm=2600,square=r.sz,profiles={})
    base={}
    for idx,(key,lip) in enumerate([('r3',Lip('r3')),('A',Lip('A')),('C',c),('B',Lip('B'))]):
        b,vao=r.buffer(lip.data)
        assert len(bones)==lip.oldcount+1
        prof=output['profiles'][key]={}
        y=116+idx*350
        if key=='C':d.rectangle((0,y-4,page.width,y+345),'#d4edec')
        for col,angle in enumerate(angles):
            a=np.radians(angle)
            im,bw=r.image(vao,(np.sin(a),0.,np.cos(a)) if angle!=90 else (1,0,0),2600)
            ids=np.frombuffer(r.mask.read(),np.int32).reshape(r.sz,r.sz)[::-1]
            mask=np.asarray(bw)<128
            if key=='r3':base[angle]=ids.copy()
            else:
                shown=ids>lip.oldcount
                prof[str(angle)]=dict(visiblePixels=int(shown.sum()),legPixelsCovered=int((shown&legs[base[angle]]).sum()))
            if angle==90:
                columns=np.flatnonzero(mask.any(0))
                m=mask[:,columns[0]:columns[-1]+1]
                prof['mirrorIoU']=float((m&m[:,::-1]).sum()/(m|m[:,::-1]).sum())
                solid=Image.new('RGB',bw.size,'#142d3d')
                solid.paste('#ecf1f5',mask=bw,box=(0,0,r.sz,r.sz))
            assert not mask[:220].any() and not mask[-220:].any() and not mask[:,[0,-1]].any()
            for k,tile in ([(col,im),(3,solid)] if col==2 else [(col,im)]):
                tile=tile.resize((474,474),Image.Resampling.LANCZOS)
                page.paste(tile.crop((0,67,474,407)),(164+480*k,y))
        label(20,y+105,key,38,'#03696b' if key=='C' else '#18394b')
        if idx:label(20,y+162,['','273 mm','346 mm','419 mm'][idx],21)
        label(20,y+206,'%.1f %%'%(100*prof['mirrorIoU']),20)
        b.release();vao.release()
    label(20,1518,'左欄は追加部の前方長と、側面を前後に反転したときの輪郭の重なり。',18,anchor='lb')
    page.save(here/'00-C.png')
    (here/'comparison.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8')
    print(output)

if __name__=='__main__':main()
