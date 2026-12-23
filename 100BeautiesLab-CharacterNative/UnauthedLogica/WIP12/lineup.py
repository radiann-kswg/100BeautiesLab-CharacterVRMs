from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
import board as b
b.studio()
b.caption(-2.12,1.35,"7274    /    CORE MODE",.134,b.ink,"LEFT")
b.caption(2.12,1.341,"BODY PARTS ONLY    /    VRM 1.0    +    WIP 12",.058,b.accent,"RIGHT")
for i,n in enumerate(['00','05','06','07','11','14','20','27','30','112','181','182','273']):
    b.take(Path("series12")/("7274IS"+n))
    if i<10:
        x=(i%5-2)*.863; z=.829-(i//5)*.853
    else:
        x=(i-10-2)*.863;z=-.877
    b.pose(1,x,z,.657,23,13)
    b.caption(x,z-.385,"IS  "+n,.049,b.ink)
b.caption(.38,-.68,"13    /    13",.123,b.accent,'LEFT')
b.caption(.38,-.855,"RIGID TRANSFORMATION",.063,b.ink,'LEFT')
b.caption(.38,-.972,"FRAME   001   /   205      +      24 FPS",.047,b.ink,'LEFT')
b.caption(.38,-1.149,"UNAUTHED LOGICA    /    100BeautiesLab.",.044,b.accent,'LEFT')
b.shot(Path('7274-body-cores.png'),2850,1900,4.57)
b.studio()
b.take(Path('series12/7274IS181'))
b.caption(-1.41,.56,"7274IS181   /   LINEAR SLIDE",.086,b.ink,'LEFT')
b.caption(1.41,.56,"40 mm STROKE    /    REAR DETAIL    +    WIP 12",.041,b.accent,'RIGHT')
for i,f in enumerate((77,81,85)):
    b.pose(f,(i-1)*.954,-.012,.799,190,9,lambda k:k.startswith(('Carrier','V2_back plate')))
    b.caption((i-1)*.954,-.488,f"F{f:03d}    /    "+['UPPER STOP','IN TRANSIT','LOWER STOP'][i],.038,b.ink)
b.caption(-1.41,-.615,"ISOLATED COMPONENTS    /    52 mm AXLE CENTRES",.03,b.accent,'LEFT')
b.caption(1.41,-.615,"MIN. CLEARANCE TO BACK PLATES     1.24 mm",.03,b.accent,'RIGHT')
b.shot(Path('181-slide.png'),2100,980,3)

