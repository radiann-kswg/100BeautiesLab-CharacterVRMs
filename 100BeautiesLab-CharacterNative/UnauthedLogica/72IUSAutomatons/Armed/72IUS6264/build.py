"""Build 72IUS6264 at full scale in millimetres."""
from pathlib import Path
exec((Path(__file__).resolve().parent.parent/'common.py').read_text('utf8'))
unit='6264'
H=1400
top=H-156*1.76
W=top-408
exec((D.parent/'keeper.py').read_text('utf8'))
