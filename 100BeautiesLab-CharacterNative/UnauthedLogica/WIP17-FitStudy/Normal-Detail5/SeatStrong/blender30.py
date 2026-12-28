"""Run with factory settings, --offline-mode and -t 2. No access to an interactive scene."""
from pathlib import Path
import sys,ctypes,bpy
k=ctypes.WinDLL('kernel32')
h=ctypes.c_void_p(-1)
assert k.SetPriorityClass(h,0x40) and k.SetProcessAffinityMask(h,ctypes.c_size_t(12288))
assert k.GetPriorityClass(h)==0x40 and bpy.app.background
root=Path(__file__).resolve().parent
idx=sys.argv.index('--')+1
mode=sys.argv.pop(idx)
assert sys.argv[idx:]==['30']
name={'build':'editor.py','reopen':'inspect_blend.py'}[mode]
code=(root.parent/'ServiceDrive'/name).read_text(encoding='utf8')
assert code.count('.cache/service-drive/edit')==code.count('-Service.blend')==1
code=code.replace('.cache/service-drive/edit','.cache/7274-seatstrong-1228/edit').replace('-Service.blend','-SeatStrong.blend')
exec(compile(code,name,'exec'),{'__name__':'__main__','__file__':str(root/name)})
