import os,sys
os.environ["PANEL_PYTHON"]=sys.executable
import sys,subprocess,concurrent.futures as futures,pathlib
from pathlib import Path
here=Path(__file__).parent
exe=r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
action=sys.argv[2]
armor=action.startswith("a-")
root=here/sys.argv[1]
if armor:root=root/"Armored"
root.mkdir(exist_ok=True)
action=action.removeprefix("a-")
def run(num):
    name="7274IS"+num+("-Armored" if armor else "")
    path=root/name/(name+"-WIP.blend")
    args=[exe,"--background","--threads","2","--disable-autoexec","--offline-mode"]
    fast=action=="fast"
    if fast or action in ("audit","render","proof","rear","thumb"):
        args+=["--factory-startup"]
    args+=["--python-exit-code","1"]
    if action in ("render","rear","thumb"):
        args+=["--python",str(here/("render_armor.py" if armor else "render_wip.py")),"--",str(path.parent)]
        if action=="rear":args+=["--","--rear"]
        if action=="thumb":args+=["--","--thumb"]
    elif action=="proof":
        args+=["--python",str(here/"proof10.py"),"--",str(path.parent)]
    else:
        args+=["--python",str(here/("build_armored.py" if armor else "build_standard.py")),"--",num,str(here/sys.argv[1])]
    with (here/(("ar" if armor else "nr")+num+action+".log")).open("wb") as log:
        result=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT)
    print(num, action, result.returncode,flush=True)
with futures.ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(run,sys.argv[3:]))
