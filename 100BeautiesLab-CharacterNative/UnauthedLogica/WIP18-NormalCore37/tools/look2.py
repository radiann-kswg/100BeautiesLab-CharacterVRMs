"""blender -b <blend> -P look2.py -- <出力フォルダ>   開閉の全コマ (GPU) を連番で書き出す。動画は ffmpeg で作る"""
import sys, runpy, pathlib, bpy
o = sys.argv[-1]; pathlib.Path(o).mkdir(parents=True, exist_ok=True); s = bpy.context.scene
sys.argv = ["x", "--", o + "/", "88", "q", "720"]; runpy.run_path(str(pathlib.Path(__file__).with_name("look.py")))
s.camera.data.ortho_scale = .8; s.render.filepath = o + "/m"; bpy.ops.render.render(animation=True)
