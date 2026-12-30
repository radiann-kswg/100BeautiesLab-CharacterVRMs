"""241 コマを「合体 → 逆順の分離」の 480 コマにつないで MP4 にする（24 fps・BT.709）。
py movie.py <コマのフォルダ> <出力.mp4> [ffmpeg.exe]"""
import subprocess,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:3])
ff=sys.argv[3] if len(sys.argv)>3 else 'C:/Program Files/Live2D Cubism 5.3/tools/ffmpeg/ffmpeg.exe'
order=[*range(1,242),*range(240,1,-1)];assert len(order)==480
pics=[(src/f'{i:03d}.png').read_bytes() for i in range(1,242)]
p=subprocess.Popen([ff,'-hide_banner','-loglevel','error','-y','-threads','2','-f','image2pipe','-c:v','png','-framerate','24','-i','pipe:0','-vf','scale=out_color_matrix=bt709:out_range=tv,format=nv12','-c:v','h264_mf','-hw_encoding','1','-b:v','32M','-g','24','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(dst)],stdin=subprocess.PIPE)
for i in order:p.stdin.write(pics[i-1])
p.stdin.close();assert p.wait()==0
