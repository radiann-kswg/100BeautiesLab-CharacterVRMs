"""Typeset six Unity views per machine. Run after the two Play Mode passes."""
from pathlib import Path
import hashlib
import json
import sys

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent
old = root.parent / "72TS-Unity-Normal-r11"
run = Path(sys.argv[1])
fonts = Path("C:/Windows/Fonts")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def manifest(folder):
    return {r["id"]: r for r in json.loads((folder/"inputs.json").read_bytes())["items"]}


for unit in ("4030", "4052", "4060"):
    latest = unit=="4060"
    normal = run if latest else old
    normalid = "4060N" if latest else unit
    n, a = manifest(normal)[normalid], manifest(run)[unit]
    data = [(normal,normalid,"102","通常姿"),(normal,normalid,"000","コアモード"),
            (normal,normalid,"056","外装の展開途中"),(run,unit,"000-front","武装姿"),
            (run,unit,"202","機内ドックからの移載"),
            (run,unit,"202-rear" if latest else "300-dock","左右の踏面" if latest else "接地後の受け輪")]
    ink = "#122336"
    muted = "#426178"
    img = Image.new("RGB",(2016,1556),"#eff4f7")
    draw = ImageDraw.Draw(img)

    def put(x,y,value,size,color=ink,face="YuGothB.ttc",anchor="lm"):
        font = ImageFont.truetype(str(fonts/face),size)
        draw.text((x,y),value,font=font,fill=color,anchor=anchor)

    draw.rectangle((0,0,2016,170),fill=ink)
    draw.rectangle((42,42,50,130),fill="#ef685f")
    put(83,83,"72TS"+unit,85,"white","segoeuib.ttf")
    put(555,88,"外装と機内ドック",49,"#f0f5fa")
    put(1970,60,"UNITY  /  PLAY MODE     24 FPS",30,"#afd0de","segoeuib.ttf","rm")
    put(1970,114,"制作途中    通常 r11    武装 "+("r11e" if latest else "r11"),30,"white",anchor="rm")
    for i,(base,number,take,caption) in enumerate(data):
        path = base/f"{number}-{take}.png"
        x = 42+(i%3)*650
        y = 202+(i//3)*579
        draw.rectangle((x,y,x+631,y+551),fill="white")
        with Image.open(path) as original:
            assert original.size == (1680,1260)
            img.paste(original.resize((632,474),Image.Resampling.LANCZOS),(x,y))
        put(x+22,y+515,caption,31)
        put(x+606,y+515,"F"+take[:3],27,muted,"segoeuib.ttf","rm")
    put(44,1386,"通常  "+n["sha"][:12]+f'    {n["tri"]:,} 面      /      武装  '+a["sha"][:12]+f'    {a["tri"]:,} 面',28,muted)
    note = {"4030":"姿勢変更中の下ローラーの保持と、接地後に閉球を退避させる動作は未解決。",
            "4052":"降下腕の接続と干渉、姿勢変更中の保持、接地後の閉球退避は未解決。",
            "4060":"支持区間の左右踏面を各6,294時点で検査。球面とのずれは0.00035 mm以内。荷重と送りローラーの隙間は別途検討。"}[unit]
    put(44,1451,note,28)
    put(44,1506,"上段と下段は別のクリップ。展開中の外装を支える機構は未実装。各画角の縮尺は異なります。",26,muted)
    dest=run/f"72TS{unit}-compare.png"
    img.save(dest,compress_level=3)
    print(dest.name,sha(dest))
