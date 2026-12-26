"""Matched-camera comparison for removable fittings. No modifications to the saved scene."""
from mathutils import Vector as V
import bpy

def shoot(sc,out,n,target,span,unit,details,extra=False):
    for o in sc.objects:
        if o.type not in ('MESH','CURVE'):o.hide_render=True
    cam=bpy.data.objects.new('Review',bpy.data.cameras.new('Review'))
    sc.collection.objects.link(cam);sc.camera=cam;cam.hide_render=False
    cam.data.type='ORTHO'
    cam.data.clip_start=.001/unit*.001;cam.data.clip_end=20000*unit
    sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading
    sh.light='STUDIO';sh.studio_light='paint.sl'
    sh.color_type='MATERIAL';sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.1;sh.curvature_valley_factor=1.35
    sh.show_specular_highlight=True;sh.show_object_outline=False;sh.show_shadows=False
    sc.display.render_aa='16'
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
    sc.view_settings.exposure=0;sc.view_settings.gamma=1
    sc.render.resolution_percentage=100
    sc.render.resolution_x=900;sc.render.resolution_y=720
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.use_nodes=False
    def view(t,w,ray):
        ray=V(ray).normalized()
        p=V(t)*unit
        cam.location=p+ray*(4800*unit)
        cam.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=unit*w
    def render(k):
        sc.render.filepath=str(out/(k+'.png'));bpy.ops.render.render(write_still=True)
    ray=(1,-.46,.28) if n in ('181','381','06','ID1','14','182','382','112','189','225','280','124','20','30','273') else (.56,-1,.42)
    if n=='124':ray=(1,.65,.29)
    if n=='LD1':ray=(.28,-1,.15)
    if n in ('LR3','LR1'):ray=(1,-.9,.34)
    view(target,span,ray)
    for k in (('A','B') if details else ()):
        for o in details:o.hide_render=k=='A'
        render(k)
    if extra:
        import numpy as np
        ray=V((.58,-1,.37) if n!='ID1' else (.61,-1,.71)).normalized()
        rot=(-ray).to_track_quat('-Z','Y')
        pts=[]
        dg=bpy.context.evaluated_depsgraph_get()
        for ob in sc.objects:
            if ob.type not in ('MESH','CURVE') or ob.hide_render:continue
            ob=ob.evaluated_get(dg)
            pts.extend([tuple(rot.inverted()@(ob.matrix_world@V(c))) for c in ob.bound_box])
        pts=np.array(pts)/unit
        width,height,_=np.ptp(pts,axis=0)
        center=rot@V((pts.min(0)+pts.max(0))/2)
        view(center,max(width,height*1.25)*1.065,ray)
        sc.render.resolution_x=1100;sc.render.resolution_y=880
        render('Full')
if __name__=='__main__':
    from pathlib import Path
    import sys
    root=Path(sys.argv[-1]).resolve()
    for file in sorted(root.glob('*/*-service.blend')):
        bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
        n=file.parent.name
        sc=bpy.context.scene;sc.frame_set(1)
        shoot(sc,file.parent,n,(0,0,750),2200,sc.unit_settings.scale_length**-1*.001,[],True)
