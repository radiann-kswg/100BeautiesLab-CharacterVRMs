"""Run the same Blender 5.3 headless build and clean re-open as ServiceDrive, with isolated paths."""
from pathlib import Path
import sys
base=Path(__file__).resolve().parent
idx=sys.argv.index('--')+1
action=sys.argv.pop(idx)
tool={'build':'editor.py','reopen':'inspect_blend.py'}[action]
assert sys.argv[idx:] and set(sys.argv[idx:])<=set('11 30 280'.split())
src=(base.parent/'ServiceDrive'/tool).read_text(encoding='utf8')
assert src.count('.cache/service-drive/edit')==1 and src.count('-Service.blend')==1
src=src.replace('.cache/service-drive/edit','.cache/7274-lite-1228/edit').replace('-Service.blend','-ServiceLite.blend')
exec(compile(src,tool,'exec'),{'__file__':str(base/tool),'__name__':'__main__'})
