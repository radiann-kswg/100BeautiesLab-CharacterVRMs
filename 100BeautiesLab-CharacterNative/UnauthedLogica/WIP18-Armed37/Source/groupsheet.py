from PIL import Image, ImageDraw, ImageFont
import sys, os
F=ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc",26); w,h=620,520
def sheet(out, cells, cols):
    R=-(-len(cells)//cols); W=Image.new("RGB",(cols*w,R*(h+44)),(222,228,236)); d=ImageDraw.Draw(W)
    for i,(p,t) in enumerate(cells):
        im=Image.open(p).convert("RGBA"); b=im.getchannel("A").getbbox(); im=im.crop(b); k=min((w-36)/im.width,(h-24)/im.height); im=im.resize((int(im.width*k),int(im.height*k)),Image.LANCZOS)
        x,y=i%cols*w,i//cols*(h+44); W.paste(im,(x+(w-im.width)//2,y+44+(h-im.height)//2),im); d.text((x+12,y+6),t,(30,36,50),F)
    W.save(out); print(out,W.size)
c=lambda us,p="7274IS",v=0:[(f"v-{u}-{v}.png",p+u) for u in us]
sheet("組1-選ぶ仲間.png",c(["138","139","238","154","156","151","153","157","257"])+[("v-153-2.png","153 コアの取り出し")],5)
sheet("組2-数える・覚える・演算する仲間.png",c(["161","191","193","393","374","573","574","74"]),4)
sheet("組3-論理と個性の仲間.png",c(["04","10","32","109","132","221","283","521"]),4)
sheet("組4-72TS.png",c(["4030","4052","4060"],"72TS")+[(f"v-{u}-2.png",f"72TS{u} 背面とコア") for u in ("4030","4052","4060")],3)
