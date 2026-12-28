from build30 import *
ROOT=Path(__file__).resolve().parent
FIT=ROOT; SCR=Path('.cache/bridge30').resolve()
path=SD/'shape_check.py'
code=path.read_text(encoding='utf8')
assert code.count('-Service.blend')==1
code=code.replace('-Service.blend','-Bridge30.blend')
ns={'__name__':'fit_reopen'}
exec(compile(code,str(path),'exec'),ns)
ns.update(HERE=FIT,TMP=SCR)
for n in sys.argv[1:] or UNITS:
    ns['inspect'](n)
    errors=read(FIT/'Blender'/('7274IS'+n+'-bounds.json'))
    assert len(errors)==21 and max(errors.values())<.01
