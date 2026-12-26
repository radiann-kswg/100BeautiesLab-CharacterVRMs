# 27機×2姿の黒塗りの輪郭を正面・側面で描き、似ている組を数で出す。python silhouette.py <出力フォルダー>（リポジトリの一番上で）
# 静止の姿だけ。背の高さをそろえ、床と左右の中心を合わせて重なりの割合（IoU）を測る。数字は相談の材料で、合否ではない。
import sys,json,struct,glob,itertools,os,numpy as np,moderngl
from PIL import Image,ImageDraw,ImageFont
S=512; T=1024; H=430;  # 横は T。512 では腕や尾の長い機体が見切れる
ctx=moderngl.create_standalone_context(); fb=ctx.simple_framebuffer((T,S),4); fb.use()
pr=ctx.program(vertex_shader='#version 330\nin vec2 p;void main(){gl_Position=vec4(p,0,1);}',fragment_shader='#version 330\nout vec4 c;void main(){c=vec4(1);}')
def tris(path):
    raw=open(path,'rb').read(); n=struct.unpack_from('<I',raw,12)[0]; d=json.loads(raw[20:20+n]); o=28+n; out=[]
    def get(k):
        a=d['accessors'][k]; v=d['bufferViews'][a['bufferView']]; dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]); w={'SCALAR':1,'VEC3':3}[a['type']]
        assert v.get('byteStride',dt.itemsize*w)==dt.itemsize*w
        return np.frombuffer(raw,dt,a['count']*w,o+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
    for m in d['meshes']:
        for q in m['primitives']: out.append(get(q['attributes']['POSITION'])[get(q['indices'])[:,0]])
    return np.vstack(out)
def sil(P,ax):  # ax=0 正面、2 側面
    y=P[:,1]; u=P[:,ax]; h=y.max()-y.min(); k=2*H/S/h; c=(u.max()+u.min())/2
    fb.clear(); vb=ctx.buffer(np.stack([(u-c)*k*S/T,(y-y.min())*k-.9],1).astype('f4').tobytes()); va=ctx.vertex_array(pr,[(vb,'2f','p')]); va.render(); va.release(); vb.release()
    m=np.frombuffer(fb.read(components=1),'u1').reshape(S,T)[::-1]>0; assert not(m[:,0].any() or m[:,-1].any()),'見切れ'; return m
def selfcheck():
    q=np.array([[0,0,0],[1,0,0],[1,1,0],[0,0,0],[1,1,0],[0,1,0]],'f'); a=sil(q,0).sum(); assert abs(a-H*H)<H*4,a
if __name__=='__main__':
    selfcheck(); out=sys.argv[1]; os.makedirs(out,exist_ok=True); res={}
    for form in('Normal','Armed'):
        M={}
        for f in sorted(glob.glob(f'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/*/{form}/*/*.vrm')):
            u=os.path.basename(os.path.dirname(f)).replace('7274IS','').replace('755IU-',''); P=tris(f); M[u]=(sil(P,0),sil(P,2))
        assert len(M)==27
        iou=lambda a,b:(a&b).sum()/(a|b).sum()
        rows=sorted(((round((iou(M[a][0],M[b][0])+iou(M[a][1],M[b][1]))/2,3),round(iou(M[a][0],M[b][0]),3),round(iou(M[a][1],M[b][1]),3),a,b) for a,b in itertools.combinations(M,2)),reverse=True)
        res[form]=[dict(mean=r[0],front=r[1],side=r[2],a=r[3],b=r[4]) for r in rows]
        W=230; C=360; im=Image.new('L',(C*2*5,(W+30)*6),255); dr=ImageDraw.Draw(im); ft=ImageFont.truetype('C:/Windows/Fonts/meiryo.ttc',20)
        for i,(u,m) in enumerate(M.items()):
            x,y=i%5*C*2,i//5*(W+30)
            for j in(0,1): g=Image.fromarray(np.where(m[j],255,0).astype('u1')).resize((W*2,W)); im.paste(0,(x+j*C+C//2-W,y+30),g)
            dr.text((x+8,y+2),u+'　正面／側面',font=ft,fill=0)
        im.save(f'{out}/{form}.png')
        print(form,'平均',round(float(np.mean([r[0] for r in rows])),3)); [print(*r) for r in rows[:14]]
    json.dump(res,open(f'{out}/silhouette.json','w',encoding='utf8',newline='\n'),ensure_ascii=False,indent=0)
