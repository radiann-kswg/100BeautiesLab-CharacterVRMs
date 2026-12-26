"""B, ten independent r3 poses. Each station is shown just once at its maximum."""
from draw import *
data=json.loads((here/'ID1-check.json').read_bytes())
assert data['sha256']==sha
frames=data['checks']['B']['stationPixels']['frames']
im=Image.new('RGB',(2144,1630),'#fcfdfe')
pen=ImageDraw.Draw(im)
pen.text((24,17),'755IU.ID1   /   B      10台の起立と点灯',font=font(35),fill='#152c42')
pen.text((2114,25),'横 15° ・ 上 20°　　 各台の最大角 74°',anchor='ra',font=font(27),fill='#15636d')
for digit,frame in enumerate(frames):
    assert lights['weights'][frame-1][digit]==1 and sum(lights['weights'][frame-1])==1
    placed=geometry('B',frame)
    image=shot(*placed,15,20,'color')
    angle=np.degrees(np.arccos(clips['TurretCycle'][frame-1,bones.index('Rocker'+str(digit)),1,1]))
    assert abs(angle-74)<.001
    # Pairs run down the page on the left. The final two rows are paired on the right.
    row=(digit%6)//2; col=digit%2+2*(digit//6)
    x=24+col*526;y=86+row*505
    pen.text((x,y),str(digit)+'   ／   F'+str(frame),font=font(26),fill='#152c42')
    im.paste(image.resize((516,337),Image.Resampling.LANCZOS),(x,y+48))
    pen.text((x,y+400),('右列' if digit%2==0 else '左列')+'　前から'+str(1+digit//2)+'台目',font=font(23),fill='#15636d')
for i,line in enumerate(['配置は機体から見た左右。各図は別のコマ。','中央の管と同じ番号の台が起きる。','透過と発光はVRMの材質と点灯係数を使った近似。','実行時の描画順と発光の広がりは含まない。']):
    pen.text((1110,1220+i*65),line,font=font(27),fill='#254459')
im.save(here/'ID1-stations.png')
