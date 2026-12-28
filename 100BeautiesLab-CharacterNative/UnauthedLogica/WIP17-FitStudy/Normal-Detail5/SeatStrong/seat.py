"""Common inputs. Limit resources before importing any numerical library."""
import sys,os,ctypes,types,shutil,json
from pathlib import Path
OUT=Path(__file__).resolve().parent
D=OUT.parent
BASE=D/'ServiceLite'
WORK=D.parents[3]/'.cache/7274-seatstrong-1228'
WORK.mkdir(exist_ok=True,parents=True)
for name in ('MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','BLIS_NUM_THREADS','OMP_NUM_THREADS','OMP_THREAD_LIMIT','NUMEXPR_NUM_THREADS','RAYON_NUM_THREADS','TBB_NUM_THREADS'):
    os.environ[name]='1'
def idle():
    lib=ctypes.WinDLL('kernel32')
    lib.GetCurrentProcess.restype=ctypes.c_void_p
    h=ctypes.c_void_p(lib.GetCurrentProcess())
    assert lib.SetPriorityClass(h,0x40)
    assert lib.SetProcessAffinityMask(h,ctypes.c_size_t(12288))
    m,allmask=ctypes.c_size_t(),ctypes.c_size_t()
    assert lib.GetProcessAffinityMask(h,ctypes.byref(m),ctypes.byref(allmask))
    assert m.value==12288 and lib.GetPriorityClass(h)==0x40
idle()
sys.path[:0]=[str(D/x) for x in ['ServiceStrong','ServiceLite','ServiceFit']]
sys.path.append(str(D.parents[3]/'.cache/service-fit-7274/deps'))
# Keep the existing FEA library at IDLE_PRIORITY_CLASS, even during its imports.
src=D/'ServiceStrong/model.py'
code=src.read_text(encoding='utf8')
assert code.count('0x4000')==1
model=sys.modules['model']=types.ModuleType('model')
model.__file__=str(src)
exec(compile(code.replace('0x4000','0x40'),str(src),'exec'),vars(model))
from lite import Source,read,save,sha,log,table,tm,np,path,Rig,File,T,C
import fitlib,moderngl
idle()
VRM=path('30',BASE/'Models')
HASH='654c60a6e827028d6f61582ee54f121044f6ce64bd38e7c1426e860d438aad74'
assert sha(VRM)==HASH
def gpu():
    c=moderngl.create_standalone_context(require=430)
    assert '5060 Ti' in c.info['GL_RENDERER']
    return c
def unit(base=BASE):return Source('30',base)
def win(s):return 'V2_'+s+' window'
def rod(s,lv=400):return f'Rail door rod {s} {lv}'
