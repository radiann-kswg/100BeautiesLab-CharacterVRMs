"""Build 72IUS62256 at full scale in millimetres."""
from pathlib import Path
exec((Path(__file__).resolve().parent.parent/'common.py').read_text('utf8'))
unit='62256'
H=1440
top=H-156*1.76
W=top-408
exec((D.parent/'keeper.py').read_text('utf8'))
