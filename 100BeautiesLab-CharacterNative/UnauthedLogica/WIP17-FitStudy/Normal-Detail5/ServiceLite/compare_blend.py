"""Validate every posed mesh bounding box against the GLB, at 21 samples."""
from lite import *
import fitlib
src=DRIVE/'shape_check.py'
code=src.read_text(encoding='utf8')
assert code.count('-Service.blend')==1
scope={'__name__':'lite_check'}
exec(compile(code.replace('-Service.blend','-ServiceLite.blend'),str(src),'exec'),scope)
scope.update(HERE=OUT,TMP=WORK)
for n in sys.argv[1:] or ['11','30','280']:
    scope['inspect'](n)
    errors=read(OUT/'Blender'/f'7274IS{n}-bounds.json')
    assert len(errors)==21 and max(errors.values())<.01
