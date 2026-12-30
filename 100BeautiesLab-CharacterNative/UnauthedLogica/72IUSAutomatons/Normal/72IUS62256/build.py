"""Run with Blender -b --factory-startup -t 2 -P build.py -- check"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
common=D.parent/'72IUS6264'
sys.path.insert(0,str(common))
def include(file):
    src=common/file
    exec(compile(src.read_text(encoding='utf8'),str(src),'exec'),globals())
include('hardware.py')
include('archive.py')
include('animate.py')