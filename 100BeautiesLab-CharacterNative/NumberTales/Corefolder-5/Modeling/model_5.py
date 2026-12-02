"""Build Izu from the shared expression rig, official art and five-tail atlas."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[1]
ROOT = HERE.parents[3]
WORK = ROOT / ".cache/corefolder-trial-20261202"
sys.path[:0] = [str(NATIVE / "Corefolder-Training"), str(NATIVE / "Corefolder-49/Modeling")]

from atlas_tail_sculpt import fit_outline
from corefolder_springs import add_collider_group, add_spring_chain, save_character
from crown_surface import make_crown
from face_articulation import PROFILES
from model_49 import Sculpt, catmull, independent_iris_uv
from modeling_draft import bind
from native_tail_profiles import load_tail, make_plume
from refine_models import linear, toon
from torso_profile import add_cranial_base

TEAL = "#61DAAC"
MINT = "#7FE2C5"
CYAN = "#4CD9E8"


def material(name, color, *, texture=None, mask=False, outline=.00075):
    mat = toon("5 " + name, color, outline)
    p = mat.vrm_addon_extension.mtoon1
    p.double_sided = True
    p.alpha_mode = "MASK" if mask else "OPAQUE"
    p.alpha_cutoff = .47
    shade = p.extensions.vrmc_materials_mtoon
    shade.outline_color_factor = linear("#2A6156")
    shade.outline_lighting_mix_factor = .10
    shade.shade_color_factor = tuple(c * (.95 if texture else .86) for c in linear(color))
    if texture:
        image = bpy.data.images.load(str(texture), check_existing=True)
        p.pbr_metallic_roughness.base_color_texture.index.source = image
        shade.shade_multiply_texture.index.source = image
    return mat


class Izu(Sculpt):
    def __init__(self, arm, body, face, maps):
        self.arm, self.collection = arm, body.users_collection[0]
        self.items = [body, face]
        self.fur = material("teal base", TEAL)
        self.mint = material("mint hair highlight", MINT)
        self.cyan = material("cyan hair accent", CYAN, outline=.00045)
        self.cream = material("ear lining", "#FFFCEF", outline=0)
        self.wrap = material("pale linen", "#E6F2F1", outline=.00052)
        self.fold = material("linen overlap", "#B7D0CC", outline=0)
        self.belly = material("white bib and left 5", "#FFFFFF", texture=maps / "5-body.png")
        self.skin = material("white face, separate right and left irises", "#FFFFFF",
                             texture=maps / "5-face.png", mask=True, outline=0)

    def chest_number(self, body):
        # The official number is painted directly on the left white area.
        body.data.uv_layers.active.name = "Cylindrical white bib and left-chest 5"

    def head(self, face):
        face.data.materials.clear()
        face.data.materials.append(self.skin)
        for polygon in face.data.polygons:
            polygon.material_index = 0
            polygon.use_smooth = True
        independent_iris_uv(face)
        cranial = add_cranial_base(self.arm, face, 49, self.collection)
        cranial.data.materials.clear()
        cranial_skin = material("cranial skin", TEAL, outline=0)
        cranial_skin.name = "Corefolder Cranial Base #5"
        cranial.data.materials.append(cranial_skin)
        self.items.append(cranial)

        angles = [-math.pi + math.tau * i / 80 for i in range(80)]
        cuts = [-math.pi, -2.2, -1.65, -1.2, -.72, -.25, .25, .72, 1.2, 1.65, 2.2, math.pi]
        hems = [.766, .756, .748, .771, .875, .982, .975, .875, .782, .749, .755, .766]

        def surface(angle, fraction):
            sweep = math.acos((np.interp(angle, cuts, hems) - .861) / .225) * fraction
            radial = math.sin(sweep)
            return Vector((.278 * radial * math.sin(angle),
                           -.060 - .294 * radial * math.cos(angle),
                           .861 + .225 * math.cos(sweep)))

        make_crown(self, "Hair | swept teal scalp", angles, 20, surface, self.fur, self.mint)
        for sign, label in ((-1, "right"), (1, "left")):
            self.ear(sign, label)

        locks = [
            ("mint center fork", [(.012,-.301,1.027),(.035,-.354,.990),(.065,-.374,.942),(.061,-.386,.882)],
             [.044,.047,.036,.001], [.022,.024,.019,.001], self.mint),
            ("mint swept underlock", [(-.026,-.321,1.018),(-.090,-.351,.973),(-.083,-.370,.924),(-.046,-.389,.908)],
             [.041,.043,.025,.001], [.019,.021,.014,.001], self.mint),
            ("cyan forelock accent", [(-.059,-.340,.993),(-.107,-.372,.958),(-.103,-.387,.926),(-.067,-.401,.900)],
             [.015,.018,.013,.001], [.009,.011,.008,.001], self.cyan),
            ("mint left temple", [(.146,-.282,1.012),(.197,-.312,.945),(.223,-.278,.881),(.234,-.270,.811),(.202,-.292,.773)],
             [.034,.059,.059,.044,.001], [.018,.024,.028,.019,.001], self.mint),
            ("teal right temple", [(-.145,-.279,1.014),(-.196,-.285,.963),(-.237,-.242,.880),(-.240,-.246,.809),(-.215,-.285,.762)],
             [.044,.061,.065,.044,.001], [.024,.025,.026,.018,.001], self.fur),
        ]
        for label, path, width, thickness, mat in locks:
            ob = self.tube("Hair | " + label, path, width, thickness, (1,0,0), mat)
            bind(ob, self.arm)

    def ear(self, sign, label):
        outline = [( .111,-.133,1.006),(.142,-.127,1.092),(.206,-.061,1.213),
                   (.221,-.039,1.198),(.278,.014,1.084),(.309,.023,.978),(.274,-.058,.926),
                   (.200,-.116,.916),(.148,-.159,.947)]
        rim = [catmull([(sign*x,y,z) for x,y,z in outline], i/44, True) for i in range(44)]
        c = Vector((sign*.216,-.089,1.017))
        rings = [rim, [c.lerp(p,.83) + Vector((0,-.007,0)) for p in rim],
                 [c.lerp(p,.37) + Vector((0,.012,0)) for p in rim]]
        verts = [p for ring in rings for p in ring] + [c+Vector((0,.020,0)), c+Vector((0,.050,0))]
        n = len(rim)
        polygons = []
        for i in range(n):
            j = (i + 1) % n
            polygons.extend([(i,j,n+j,n+i),(n+i,n+j,2*n+j,2*n+i),(2*n+i,2*n+j,3*n),(j,i,3*n+1)])
        ear = self.mesh("Hair | pointed fox ear " + label, verts, polygons, self.fur)
        ear.data.materials.append(self.cream)
        ear.data.materials.append(self.mint)
        for i, poly in enumerate(ear.data.polygons):
            poly.material_index = (0,1,2,0)[i % 4]
        bind(ear, self.arm)

    def band(self, name, path, widths, *, around=False, mat=None):
        # Flattened loft with a fabric edge. Each strip stays independently editable.
        ob = self.tube("Bandage | " + name, path, widths, [.0055] * len(path),
                       (0,0,1) if around else (0,.08,1), mat or self.wrap)
        ob["corefolder_layer"] = "Outfit"
        return ob

    def head_wrap(self):
        ribbons = [
            ("top pass", [(-.264,-.125,.907),(-.244,-.290,.929),(-.132,-.369,.979),
                          (.006,-.385,1.025),(.143,-.335,1.020),(.253,-.248,.994),
                          (.283,-.098,.966),(.227,.139,.945),(.000,.237,.940),
                          (-.200,.156,.919),(-.263,-.096,.903)],
             [.020,.026,.029,.027,.028,.026,.024,.022,.021,.020,.019]),
            ("diagonal pass over right eye", [(-.267,-.128,.849),(-.227,-.262,.833),
                                             (-.155,-.379,.870),(-.054,-.403,.926),
                                             (.048,-.386,.984),(.165,-.337,.999),(.268,-.176,.968)],
             [.027,.036,.052,.045,.035,.028,.023]),
            ("lower right-eye pass", [(-.263,-.152,.845),(-.222,-.271,.823),(-.160,-.374,.821),
                                      (-.106,-.416,.833),(-.059,-.425,.865),(-.015,-.407,.925),(.060,-.380,.979)],
             [.023,.038,.060,.065,.049,.032,.007]),
            ("tie at left temple", [(.248,-.233,.963),(.284,-.211,.979),(.314,-.192,.962),(.294,-.197,.940)],
             [.013,.028,.024,.008]),
            ("loose short end", [(.264,-.216,.944),(.303,-.184,.915),(.362,-.141,.885),(.392,-.070,.839)],
             [.011,.020,.024,.010]),
        ]
        for label, path, widths in ribbons:
            ob = self.band(label, path, widths, around=True)
            bind(ob, self.arm)

    def ponytail(self, depth_scale):
        # In the Studio side view the wrapped ponytail bulges behind the
        # ear and narrows toward the low end beyond the cheek.
        guide = [(-.046,.143,1.013),(-.172,.239,1.023),(-.299,.284,.950),(-.401,.266,.813),
                 (-.465,.224,.685),(-.501,.141,.567),(-.499,.041,.455),(-.444,-.015,.411)]
        path = [(x, .141 + (y-.141)*depth_scale, z) for x,y,z in guide]
        coat = self.tube("Hair | long teal ponytail", path, [.031,.060,.093,.108,.122,.111,.078,.002],
                         [.030,.067,.089,.095,.099,.096,.064,.002], (1,.25,0), self.fur)
        streaks = [
            ("mint upper ribbon", [(-.202,.251,.995),(-.318,.225,.947),(-.413,.196,.824),(-.472,.163,.690),
                                   (-.502,.087,.563),(-.485,-.022,.459)], self.mint),
            ("cyan lower ribbon", [(-.298,.216,.938),(-.391,.186,.817),(-.458,.133,.683),
                                   (-.482,.049,.557),(-.473,-.029,.475),(-.447,-.046,.431)], self.cyan),
        ]
        parts = [coat]
        for label, points, tone in streaks:
            points = [(x,.141+(y-.141)*depth_scale,z) for x,y,z in points]
            parts.append(self.tube("Hair | ponytail " + label, points, [.012,.024,.036,.038,.023,.001],
                                   [.009,.012,.018,.017,.011,.001], (1,.28,0), tone))
        # Three overlapping short cloth turns and two hanging ends share the ponytail's weights.
        for index in range(3):
            center = Vector(catmull(path, .39 + index*.043))
            ring = [(center.x+.103*math.cos(a), center.y+.093*math.sin(a), center.z+.069*math.cos(a))
                    for a in np.linspace(0,math.tau-.035,31)]
            parts.append(self.band(f"ponytail turn {index + 1}", ring, [.016] * len(ring),
                                   mat=(self.wrap if index != 1 else self.fold)))
        for index, points in enumerate([
            [(-.465,.130,.801),(-.494,.088,.804),(-.515,.057,.766),(-.523,.026,.706)],
            [(-.463,.146,.814),(-.484,.136,.766),(-.479,.108,.726),(-.454,.071,.675)],
        ]):
            points = [(x,.141+(y-.141)*depth_scale,z) for x,y,z in points]
            parts.append(self.band(f"ponytail loose end {index + 1}", points, [.012,.016,.018,.007]))
        group = add_collider_group(self.arm, "5 ponytail shoulder", "head",
                                   [((0,.02,.75),.185),((-.21,.100,.59),.17)])
        add_spring_chain(self.arm, parts, "Hair5_ponytail", path[1:], parent="head", kind="hair",
                         radius=.016, colliders=[group])

    def tails(self, depth_scale):
        atlas = json.loads((HERE/"Tails-5.json").read_text(encoding="utf-8"))
        w,h = atlas["size"]
        sx,sz = 1.36 / (w-12), 1.071 / (h-12)
        source = load_tail()
        mat = material("five native tail maps", "#FFFFFF", texture=HERE / "Tails-5.png")
        collider = add_collider_group(self.arm, "5 rump", "hips", [((0,.013,.362),.259)])
        # The side view shows the lower pair curving forward along the
        # flank. The official rear atlas supplies the five separate contours.
        layout = [(.425,.568,.526,.218),(.381,.401,.230,.225),(.381,.401,.230,.225),
                  (.315,.321,.017,.229),(.315,.321,.017,.229)]

        def position(pixel, depth):
            return np.array(((pixel[0]-(w-1)/2)*sx, depth, .029+(h-7-pixel[1])*sz))

        for rec, (root_z, bulb_depth, tip_depth, width) in zip(atlas["plumes"],layout,strict=True):
            name = "Tail5_" + rec["name"]
            bulb = position(rec["center"], .235 + (bulb_depth-.235)*depth_scale)
            tip = position(rec["visibleDistalLandmarks"][0], .235+(tip_depth-.235)*depth_scale)
            root = np.array((bulb[0]*.32,.235,root_z))
            xyz, faces, guide = make_plume(source,root,bulb,tip,width,width*.78,.086)
            distance = np.empty(len(xyz))
            for ids,fraction,*_ in source[0]:
                distance[ids]=fraction
            outline = np.array([position(p,0)[[0,2]] for p in rec["outline"]])
            xyz[:,[0,2]] += fit_outline(xyz,faces,distance,bulb[[0,2]],outline)
            ob = self.mesh("Tail | " + rec["name"],xyz.tolist(),faces,mat)
            ob["atlas_plume"] = rec["name"]
            x0,y0,x1,y1 = rec["crop"]
            tx,ty = rec["tile"]
            px = xyz[:,0]/sx+(w-1)/2
            py = h-7-(xyz[:,2]-.029)/sz
            u = (tx+.5+251*np.clip((px-x0)/(x1-x0),0,1))/1024
            v = 1-(ty+.5+251*np.clip((py-y0)/(y1-y0),0,1))/1024
            layer = ob.data.uv_layers.new(name="Official tail atlas")
            for loop in ob.data.loops:
                layer.data[loop.index].uv = (u[loop.vertex_index],v[loop.vertex_index])
            modifier = ob.modifiers.new("Native tail smoothing","SUBSURF")
            modifier.levels = 1
            with bpy.context.temp_override(object=ob,active_object=ob):
                bpy.ops.object.modifier_apply(modifier=modifier.name)
            add_spring_chain(self.arm,ob,name,guide,radius=.015,colliders=[collider])


def build(starter, maps, output, tail_depth, pony_depth):
    bpy.ops.wm.open_mainfile(filepath=str(starter.resolve()), load_ui=False, use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    arm, body, face = (bpy.data.objects[name] for name in ("Armature","Body","Face"))
    if len(face.data.vertices) != 926 or not face.data.shape_keys:
        raise ValueError("Expected the documented #4 expression starter")
    sculpt = Izu(arm,body,face,maps)
    sculpt.body(body)
    sculpt.head(face)
    sculpt.head_wrap()
    sculpt.ponytail(pony_depth)
    sculpt.tails(tail_depth)
    PROFILES[5] = (16,.98,.71)
    bpy.context.scene.name = "Corefolder 5 - Izu"
    print(json.dumps(save_character(arm,sculpt.items,output/"Corefolder-5.blend",output/"Corefolder-5.vrm",
                                    title="Corefolder-5 Izu",version="0.1",character_number=5)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--starter",type=Path,default=WORK/"starters/Corefolder-5/Corefolder-5-Starter.blend")
    parser.add_argument("--maps",type=Path,default=WORK/"model5")
    parser.add_argument("--out",type=Path,default=HERE)
    parser.add_argument("--tail-depth",type=float,default=1.)
    parser.add_argument("--ponytail-depth",type=float,default=1.)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    build(args.starter,args.maps,args.out,args.tail_depth,args.ponytail_depth)
