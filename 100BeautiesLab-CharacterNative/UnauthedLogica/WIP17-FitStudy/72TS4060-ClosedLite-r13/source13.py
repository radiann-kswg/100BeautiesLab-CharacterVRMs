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
SOURCE={"4060":"a7aff8ad4c3bbba44f6580d516616c26a22efb0ddbf666820f5477916c2698fc"}
VRM="1b6301af1ce6fd657f32d63aa960c84493087d4dc7bff4cfca937abf701c8310"
ROOT=Path(os.environ.get("TS4060_FIT",str(D.parent)))
if not (ROOT/"72TS4060-Armor-r12"/"72TS4060-Armor-r12.glb").exists():
    ROOT=Path("D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy")
UNIT=ROOT/"72TS4060-Armor-r12"
PATH=UNIT/"72TS4060-Armor-r12.glb"
BUDGET=103518
def source():
    model=verify.File(PATH)
    assert model.sha==SOURCE["4060"] and digest((UNIT/"72TS4060-Normal-r12-WIP.vrm").read_bytes())==VRM
    return model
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
