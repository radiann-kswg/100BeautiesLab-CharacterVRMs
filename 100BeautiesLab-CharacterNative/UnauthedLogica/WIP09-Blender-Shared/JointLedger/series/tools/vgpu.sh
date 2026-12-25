# vgpu.sh <unit> <out.mp4> <zip>...: compose the GPU frames (gpu.py zip, 900px) into the side-by-side video + a 16-frame sheet
set -e; u=$1; d=$(mktemp -d); mkdir $d/z; o=$2; shift 2; for q in "$@"; do unzip -q -o $q -d $d/z; done
v/bin/python - $d $u <<'P'
import sys;from PIL import Image,ImageDraw,ImageFont
from concurrent.futures import ThreadPoolExecutor as T
d,u=sys.argv[1:3];r=720;F=ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf',30)
def mk(f):
    W=Image.new('RGB',(r*2,r*2+56),(24,26,30))
    for i,k in enumerate('ba'):
        for j in(0,1): W.paste(Image.open('%s/z/%s-%d-%d.jpg'%(d,k,f,j)).convert('RGB').resize((r,r),Image.LANCZOS),(i*r,56+j*r))
    D=ImageDraw.Draw(W);D.text((18,12),'試作13（元の変形）',font=F,fill=(235,235,235));D.text((r+18,12),'関節版 7274IS%s'%u,font=F,fill=(235,235,235));return f,W
with T(4) as p: c=dict(p.map(mk,range(1,89)))
for i,f in enumerate([1]*18+list(range(1,89))+[88]*30+list(range(88,0,-1))+[1]*12): c[f].save('%s/s%04d.jpg'%(d,i),quality=93)
fs=[1,7,13,19,25,29,33,37,41,45,49,54,60,66,74,88];S=Image.new('RGB',(8*300,4*300+0))
for i,f in enumerate(fs):
    for j in(0,1): S.paste(Image.open('%s/z/a-%d-%d.jpg'%(d,f,j)).resize((300,300)),(i%8*300,(i//8*2+j)*300))
S.save('bl/bi/out/%s-sheet.jpg'%u,quality=90)
P
ffmpeg -y -loglevel error -framerate 24 -i $d/s%04d.jpg -c:v libx264 -pix_fmt yuv420p -crf 20 -movflags +faststart $o; rm -r $d; ls -la $o
