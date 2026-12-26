"""Compare the existing four-bit socket and readout in the B deck on tracks."""
import sys
sys.dont_write_bytecode=True
from preview import draw, out, geometry, ctx, Image, ImageDraw, font, ink, paper, teal
import numpy as np
gl=draw.gl

def focus(v,t,el,center,span,width,height):
    """Reframe the normal GPU preview. Keep occluders, transparency and material values."""
    view=draw.basis(0,el)
    mat=np.eye(4)
    mat[:3,:3]=np.diag([2/span,2*width/height/span,-1/4200])@view
    mat[:3,3]=-mat[:3,:3]@center
    shader=draw.shader
    shader['camera'].write(mat.T.astype('f4').tobytes())
    shader['view'].write(view.T.astype('f4').tobytes())
    shader['mask'].value=0
    size=(2*width,2*height)
    fb=ctx.simple_framebuffer(size,components=4,samples=4)
    res=ctx.simple_framebuffer(size,components=4)
    fb.use();fb.clear(.91,.936,.95,1)
    ctx.enable_only(gl.DEPTH_TEST)
    buf=ctx.buffer(v)
    transparent=v[t[:,0],9]<.999
    for blend in (False,True):
        ids=t[transparent==blend]
        if blend:
            ctx.enable(gl.BLEND)
            ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
            fb.depth_mask=False
            ids=ids[np.argsort(v[ids,:3].mean(1)@view[2])]
        ib=ctx.buffer(ids.astype('u4'))
        vao=ctx.vertex_array(shader,[(buf,'3f 3f 4f 3f','pos','n','albedo','emission')],ib)
        vao.render()
        ib.release();vao.release()
    ctx.disable(gl.BLEND);fb.depth_mask=True
    ctx.copy_framebuffer(res,fb)
    im=Image.frombytes('RGB',size,res.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for item in (buf,fb,res):item.release()
    return im.resize((width,height),Image.Resampling.LANCZOS)

def compare():
    print(ctx.info['GL_RENDERER'])
    w=600
    page=Image.new('RGB',(4*w+140,1480),paper)
    d=ImageDraw.Draw(page)
    d.text((38,22),'755IU.ID1　／　数字とソケットの漏れ光',ink,font(38))
    d.text((page.width-40,48),'武装姿　　B 甲板  ＋  履帯',teal,font(26),anchor='rm')
    d.text((40,94),'上段は正面の表示管。中段は正面から 35° 見下ろしたソケット。左から 8・4・2・1 の順。',ink,font(25))
    slots=[8,4,2,1]
    for i,(fr,digit) in enumerate(((120,0),(144,5),(72,9),(192,2))):
        v,t=geometry('Track',fr)
        x=40+i*(w+20)
        assert draw.lights['weights'][fr-1][digit]==1
        values=draw.colors(fr)
        ids=[draw.names.index('Slot'+str(b)) for b in slots]
        lit=[b for b,j in zip(slots,ids) if np.max(values[j,4:])>0]
        assert sum(lit)==digit
        gas=draw.names.index('Gas'+str(digit))
        for j,b in zip(ids,slots):
            assert np.allclose(values[j,4:],values[gas,4:]*.5 if b in lit else 0)
        d.text((x+25,157),'F%d'%fr,teal,font(28))
        d.text((x+w//2,157),str(digit)+('  =  '+' + '.join(map(str,lit)) if len(lit)>1 else ''),ink,font(31),anchor='ma')
        page.paste(focus(v,t,0,[0,1010,640],815,w,581),(x,218))
        page.paste(focus(v,t,35,[0,701,753],554,w,289),(x,809))
    d.text((40,1132),'5 の点灯過程　／　4 と 1 の位置から同時に光が漏れる。百分率は既存の表情係数。',ink,font(25))
    for i,fr in enumerate(range(125,129)):
        v,t=geometry('Track',fr)
        x=40+i*(w+20)
        d.text((x+w//2,1194),'F%d     %.1f %%'%(fr,100*draw.lights['weights'][fr-1][5]),teal,font(25),anchor='ma')
        page.paste(focus(v,t,35,[0,701,753],445,w,148),(x,1244))
    d.text((40,1419),'既存の発光設定で比較。数字のガス面に対し、入力部の発光色は各成分が半分。',teal,font(25))
    page.save(out/'ID1-input.png')

if __name__=='__main__':compare()
