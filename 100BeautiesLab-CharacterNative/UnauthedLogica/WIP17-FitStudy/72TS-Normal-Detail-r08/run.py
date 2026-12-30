"""Run from Windows Python 3.12 after checking host load and coordinating the GPU."""
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BLENDER = Path("C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe")
MAIL = HERE.parents[3]/".cache/72TS-r07-split-1432"
LOCK = MAIL/"gpu-busy"
OUTPUTS = ("72TS4030-CoreDeploy205-r08.glb","72TS4030-Normal-r08-WIP.vrm","checks.json")
if not ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000):
    raise OSError("priority")
for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def run(*args):
    subprocess.run(args,check=True,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)


def blender(script,work):
    run(BLENDER,"-b","--factory-startup","--gpu-backend","opengl","-t","1",
        "--disable-autoexec","--offline-mode","--python-exit-code","1",
        "-P",HERE/script,"--",work)


def publish(work,names):
    for name in names:
        dest = HERE/name
        if dest.exists() and dest.read_bytes()!=(work/name).read_bytes():
            raise FileExistsError(dest)
    for name in names:
        dest = HERE/name
        if not dest.exists():
            with dest.open("xb") as stream:
                stream.write((work/name).read_bytes())


if __name__=="__main__":
    if not (MAIL/"main-ready.txt").is_file() or not BLENDER.is_file():
        raise RuntimeError("missing readiness or Blender")
    if sys.argv[1:] not in ([],["--plate"]):
        raise SystemExit("run.py [--plate]")
    LOCK.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=HERE,prefix="check-") as path:
            work = Path(path).resolve()
            if work.parent!=HERE:
                raise ValueError("unexpected temporary path")
            if "--plate" in sys.argv:
                (work/OUTPUTS[0]).write_bytes((HERE/OUTPUTS[0]).read_bytes())
                blender("plate.py",work)
                publish(work,["detail.png"])
            else:
                run(sys.executable,"-B",HERE/"audit.py",work)
                blender("gpu.py",work)
                publish(work,OUTPUTS)
    finally:
        LOCK.rmdir()
