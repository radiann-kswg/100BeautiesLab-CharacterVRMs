"""Reference part naming, coordinates and timings of the supported closed shells."""
from pathlib import Path
import sys,os,json,tempfile,shutil,itertools,io
from collections import Counter
from copy import deepcopy
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
R12=D.parent/"72TS-ArmorCore-r12"
R11=D.parent/"72TS-ArmorCore-r11"
sys.path.insert(0,str(R11))
from finish import host,verify,build,np,C,require,digest,pack,save,detail,layouts,OLD
sys.path.insert(0,str(D.parent/"72TS-Review-r10"))
import engage
from scipy.spatial import ConvexHull
SOURCE={"4030":"216346a9ddaa1bb488dc1af7f91b408568268d9e41f01e96ed5fb2aef10718e9",
        "4052":"34bff9b4a1e657017a0f785f216b364c7ffa5a070c6f908b768e145192f1853d"}
BUDGET={"4030":89587,"4052":100122}

def geometry(src,n):
    for p in src.g["meshes"][n["mesh"]]["primitives"]:
        uv=p["attributes"].get("TEXCOORD_0")
        yield p["material"],src.array(p["attributes"]["POSITION"]).astype(float)*1000,src.array(p["indices"]).reshape(-1,3),src.array(uv) if uv is not None else None

def execute(fn):
    require((host.MAIL/"main-ready.txt").is_file(),"ready")
    host.LOCK.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=D,prefix="test-") as tmp:fn(Path(tmp))
    finally:host.LOCK.rmdir()
