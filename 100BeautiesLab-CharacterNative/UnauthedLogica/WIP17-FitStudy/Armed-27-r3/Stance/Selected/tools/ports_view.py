"""Check the full silhouette against the untrimmed approved study on the GPU."""
from ports import choices, forms, out, tag, File
from PIL import Image
import sys
import render
import numpy as np
import json

def check_paths(n, vrm):
    # The shared playback module starts its own GL context. Finish the GPU
    # captures before importing it so that render.py retains its context.
    from review import poses
    old = File(next((forms.r3/'Axis'/tag(n)).glob('*.vrm')))
    shift = np.array([0.,0.,210. if n=='89' else 0.])
    def pivots(m,clip):
        invbind = m.get(m.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        return (poses(m,clip)@np.linalg.inv(invbind))[:,:,:3,3]*1000.
    ids = [idx for idx,j in enumerate(old.joints)
           if old.nodes[j]['name'] in ('chest','Core','Tray','Slide','leftDoor','rightDoor')
           or old.nodes[j]['name'].startswith(('Port','Gate','Row'))]
    assert len(ids) == (22 if n=='89' else 14)
    errors = {}
    for a,b in zip(old.doc['animations'],vrm.doc['animations']):
        delta = pivots(vrm,b)[:,ids]-pivots(old,a)[:,ids]-shift
        assert np.max(abs(delta)) < .001
        errors[a['name']] = float(np.max(abs(delta)))
    return errors


render.setup(1260)
results = {}
for n,choice in choices.items():
    dst = out/tag(n)
    ref = forms.Study(n,choice)
    vrm = File(next(dst.glob('*.vrm')))
    blocks = []
    for mesh in vrm.doc['meshes']:
        pr, = mesh['primitives']
        attr = pr['attributes']
        ix = vrm.get(pr['indices']).ravel()
        v = vrm.get(attr['POSITION'])[ix]*1000
        normal = vrm.get(attr['NORMAL'])[ix]
        mat = vrm.doc['materials'][pr['material']]['name'][3:]
        blocks.append(np.c_[v,normal,np.broadcast_to(ref.palette[mat],v.shape)])
    vbo, va = render.buffer(np.vstack(blocks))
    ref_vbo, ref_va = render.buffer(ref.data)
    page = Image.new('RGB',(3*630,630))
    stats = {}
    for i,(view,eye) in enumerate([('front',(0,0,1)),('side',(1,0,0)),('angled',(.645,.265,1))]):
        image,mask = render.image(va,eye,2490)
        _,original = render.image(ref_va,eye,2490)
        a,b = [np.asarray(im)==0 for im in (mask,original)]
        stats[view] = round(float((a&b).sum()/(a|b).sum()),6)
        page.paste(image.resize((630,630),Image.Resampling.LANCZOS),(630*i,0))
    page.save(dst/'ports.png')
    results[n] = (vrm,dict(
        gpu=render.gl.info['GL_RENDERER'],imagePx=1260,spanMm=2490,
        reference='full static study '+choice,maskIoU=stats))
    print(n,stats)
    va.release()
    vbo.release()
    ref_va.release()
    ref_vbo.release()

sys.path.insert(0,str(out.parent))
for n,(vrm,info) in results.items():
    info['maxMechanismPathErrorMm'] = check_paths(n,vrm)
    (out/tag(n)/'view.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
