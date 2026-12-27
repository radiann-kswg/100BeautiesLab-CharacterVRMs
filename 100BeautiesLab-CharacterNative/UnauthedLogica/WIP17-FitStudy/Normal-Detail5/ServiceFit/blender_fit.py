"""Blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P ... -- build|reopen 11 27 30 280"""
from pathlib import Path
import sys
base=Path(__file__).resolve().parent
args=sys.argv.index('--')+1
action=sys.argv.pop(args)
tool={'build':'editor.py','reopen':'inspect_blend.py'}[action]
assert set(sys.argv[args:])<=set('11 27 30 280'.split())
# Reuse ServiceDrive's Blender 5.3 import, actions, and evaluated bounds without updating it.
src=(base.parent/'ServiceDrive'/tool).read_text(encoding='utf8')
assert src.count('.cache/service-drive/edit')==1 and src.count('-Service.blend')==1
src=src.replace('.cache/service-drive/edit','.cache/service-fit-7274/edit').replace('-Service.blend','-ServiceFit.blend')
exec(compile(src,tool,'exec'),{'__file__':str(base/tool),'__name__':'__main__'})
