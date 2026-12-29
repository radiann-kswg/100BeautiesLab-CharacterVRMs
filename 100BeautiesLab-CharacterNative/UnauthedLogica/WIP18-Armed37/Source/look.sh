# bash look.sh <出力> <機番 機番>   右前・左前・背面の三方から描く
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; o=$1; shift
sed -e 's/radians(32), radians(16)/radians(150), radians(16)/' -e 's#f"{U}.png"#f"{U}-B.png"#; s#card/{U}.png#card/{U}-B.png#' card.py > cardB.py
for s in card.py cardL.py cardB.py; do nice -n 10 "$B" -b -t 2 --factory-startup -P $s -- "$@" > /dev/null 2>&1; done
"/c/Users/s-chi/AppData/Local/Programs/Python/Python312/python.exe" - $o "$@" <<'P'
import sys
from PIL import Image
o,*U=sys.argv[1:]; W=Image.new("RGB",(3000,len(U)*1000),(222,228,236))
for r,u in enumerate(U):
    M=[Image.open(f"card/{u}{t}.png").convert("RGBA") for t in ("","-L","-B")]; b=[m.getbbox() for m in M]; b=(min(x[0] for x in b),min(x[1] for x in b),max(x[2] for x in b),max(x[3] for x in b)); k=960/max(b[2]-b[0],b[3]-b[1])
    for c,m in enumerate(M): m=m.crop(b).resize((int((b[2]-b[0])*k),int((b[3]-b[1])*k)),Image.LANCZOS); W.paste(m,(c*1000+(1000-m.width)//2,r*1000+(1000-m.height)//2),m)
W.save(o)
P
