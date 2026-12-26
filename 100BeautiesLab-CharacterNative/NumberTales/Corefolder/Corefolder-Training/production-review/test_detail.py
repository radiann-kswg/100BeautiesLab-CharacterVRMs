"""Synthetic Corefolder regression cases. Run python -B -m unittest -v test_detail here."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

import check_detail as detail
from check_character_export import expressions
from summarize_spring_clearance import POSES, read_capture


class ModelTests(unittest.TestCase):
    def test_cheek_uv_outside_three_row_cell(self):
        # A shared UV accessor contains a neighbouring material and 28 stray faces.
        uv = np.array([[4, 4], [4, 338], [508, 4], [597, 602],
                       [4, 346], [4, 679], [508, 346]], dtype=float) / 1024
        arrays = [uv, np.array([0, 1, 2] * 1552 + [0, 1, 3] * 28), np.array([4, 5, 6])]
        doc = dict(images=[dict(name="CoreFolder-85-2.png")], textures=[dict(source=0)],
                   materials=[dict(name=name, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0)))
                              for name in ("85 Chestnut strands", "85 Fur ear L")],
                   meshes=[dict(primitives=[dict(attributes=dict(TEXCOORD_0=0), indices=i+1, material=i)
                                            for i in range(2)])])
        glb = SimpleNamespace(doc=doc, array=arrays.__getitem__)
        errors = []
        hair, ear = detail.atlas(glb, 85, errors)
        self.assertEqual(hair["cellPx"], [[4, 4], [508, 338]])
        self.assertEqual((hair["triangles"], hair["outside"], ear["outside"]), (1580, 28, 0))
        self.assertEqual(errors, ["85 Chestnut strands: 28 triangles outside the inferred cell"])
        uv[3] = np.array([508, 338]) / 1024
        self.assertEqual(detail.atlas(glb, 85, [])[0]["outside"], 0)

    def test_shared_vertices_and_missing_left_leg_weights(self):
        # Two materials share rows 1 and 2. Row 4 is never drawn and cannot supply a left weight.
        arrays = [np.array([0, 1, 2]), np.array([1, 2, 3]),
                  np.array([[j, 0, 0, 0] for j in (1, 1, 3, 3, 0)]),
                  np.array([[1., 0, 0, 0]] * 5), np.ones((5, 3))]
        attrs = dict(POSITION=5, JOINTS_0=2, WEIGHTS_0=3)
        mesh = dict(name="shared", primitives=[dict(attributes=attrs, indices=i, material=i,
                                                    targets=[dict(POSITION=4)]) for i in (0, 1)])
        doc = dict(meshes=[mesh], skins=[dict(joints=[0, 1, 2, 3])],
                   nodes=[dict(name=name, mesh=0, skin=0) for name in ("Body", "Outfit")])
        slots = ("leftUpperLeg", "rightUpperLeg", "leftToes", "rightToes")
        group = dict(presetName="aa", binds=[dict(weight=100, mesh=0, index=0)])
        vrm = dict(meta=dict(title="Corefolder-85"), blendShapeMaster=dict(blendShapeGroups=[group]),
                   humanoid=dict(humanBones=[dict(bone=k, node=i) for i, k in enumerate(slots)]))
        glb = SimpleNamespace(doc=doc, vrm=vrm, array=arrays.__getitem__, data=b"fixture")
        self.assertEqual(expressions(glb, [])["aa"][0]["moving_primitive_vertices"], 4)
        face = dict(joints={"head": dict(restTranslationErrorMM=0, matchesParent=True,
                                         maxAxisOrScaleDifference=0)},
                    eyes={"eye": dict(maxBidirectionalDistanceMM=0)}, jawMapped=False)
        with patch.multiple(detail, Glb=lambda _: glb, read_rig=lambda _: None, compare=lambda *_: face,
                            springs=lambda *_: dict(tail_roots_attached_to_hips=8, hair_roots_attached_to_head=3),
                            geometry=lambda _: dict(triangles=4), textures=lambda *_: [],
                            check_plumes=lambda *_: {}, atlas=lambda *_: [], expressions=lambda *_: range(13)):
            result = detail.check(None, {"Num": 85}, None, SimpleNamespace(validator=None, captures=None))
        self.assertEqual(result["skin"]["skinned_primitive_vertices"], 8)
        self.assertEqual(result["legs"]["rightUpperLeg"], {"Body": 2, "Outfit": 2})
        self.assertCountEqual(result["findings"], [
            "Missing Body weight on leftUpperLeg", "Missing Body weight on leftToes",
            "Necklace has rightUpperLeg weights", "Necklace has rightToes weights"])


class GeometryTests(unittest.TestCase):
    def test_tsugumi_mirror_is_independent_of_point_order(self):
        a = np.array([[.2, 1.18, -.1], [.25, 1.05, -.2], [.1, .91, -.15]])
        b = a[::-1] * [-1, 1, 1]
        for offset in (0, .027):
            errors = []
            parts = [(p.copy(), None, {"23 Cream inner ear"}, None)
                     for p in (a, b + [0, offset, 0])]
            with patch.object(detail, "surfaces", return_value=parts):
                result = detail.mirror_23(None, errors)
            self.assertAlmostEqual(result["maxMirrorMM"], offset * 1000)
            self.assertEqual(bool(errors), bool(offset))

    def test_tail_profile_requires_a_closed_matching_perimeter(self):
        glb = SimpleNamespace(doc={"nodes": [{"name": "root"}]})
        anim = {"groups": [{"name": "Tail_Lower_08", "parent": "hips", "nodes": ["root"]}]}
        source = {"TailsUnit": [{"Branches": [{"Laterality": "#Lat_Lower", "ClusterCount": 2}]}]}
        faces = np.array([[0, 1, 2], [2, 1, 3], [3, 1, 0], [2, 3, 0]])
        with patch.object(detail, "surfaces", return_value=[(np.zeros((4,3)), faces, set(), {0})]):
            errors = []
            info = detail.check_plumes(glb, anim, source, errors)["Tail_Lower_08"]
            self.assertTrue(info["closed"])
            self.assertIsNone(info["profileClusters"])
            self.assertEqual(len(errors), 1)


class CaptureTests(unittest.TestCase):
    def save(self, name, **fields):
        path = self.folder / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"sha256": self.sha, **fields}), encoding="utf8")

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.native = self.folder / "fixture.vrm"
        self.native.write_bytes(b"fixture")
        self.sha = detail.sha(self.native.read_bytes())
        chains = ("Hair", "Tail")
        self.save("unity.json", number=85, unity="test", playMode=True, validHumanoid=True,
                  humanoidBones=53, expressions=list(range(13)), shader="Universal Render Pipeline/MToon10",
                  orthographicSize=.88, renderPipeline="PC", colorSpace="Linear",
                  springs=[dict(chain=c, peakSkinMeters=.1, finalTipMeters=0) for c in chains])
        self.save("mouth/rig.json", neutralReturnMeters=0)
        (self.folder / "mouth/head-turn-speaking.png").write_bytes(b"photo")
        self.save("gaze/gaze.json", samples=[dict(yaw=-12), dict(yaw=12)], returnErrorMm=0)
        self.legs = [dict(joint=side+bone, bodyMM=50, outfitMM=0, returnMM=0)
                     for side in ("Left", "Right") for bone in ("UpperLeg", "Toes")]
        self.save("legs.json", rotationDegrees=15, poses=self.legs)
        self.springs = [dict(chain=c, weightedVertices=3, leftEyeOverlapPixels=0,
                             rightEyeOverlapPixels=0, acrossHeadMidline=0) for c in chains]
        for pose in POSES:
            self.save_pose(pose, self.springs)

    def save_pose(self, pose, springs):
        self.save(f"spring-clearance/{pose}.json", pose=pose, grid=160,
                  leftEyePixels=8, rightEyePixels=8, springs=springs)

    def test_leg_motion_and_pendant(self):
        errors = []
        report = detail.play_mode(self.folder, 85, self.native, errors)
        self.assertEqual((report["springSamples"], errors), (10, []))
        for leg in self.legs:
            if leg["joint"].startswith("Left"):
                leg["bodyMM"] = 0
            else:
                leg["outfitMM"] = 5
        self.save("legs.json", rotationDegrees=15, poses=self.legs)
        detail.play_mode(self.folder, 85, self.native, errors)
        self.assertCountEqual(errors, ["Check deformation or neutral return on LeftUpperLeg",
                                       "Check deformation or neutral return on LeftToes",
                                       "Pendant follows RightUpperLeg", "Pendant follows RightToes"])

    def test_single_incomplete_pose(self):
        hair, tail = self.springs
        for springs in ([hair], [hair, hair], [hair, dict(tail, weightedVertices=0)]):
            with self.subTest(springs=springs):
                self.save_pose("root-018", springs)
                with self.assertRaisesRegex(ValueError, "root-018"):
                    read_capture(self.folder, 85, self.native)

    def test_mixed_capture(self):
        for name in ("gaze/gaze.json", "mouth/rig.json", "legs.json", "spring-clearance/root-006.json"):
            with self.subTest(name=name):
                path = self.folder / name
                original = path.read_bytes()
                self.save(name, **dict(json.loads(original), sha256="0"*64))
                with self.assertRaises(ValueError):
                    detail.play_mode(self.folder, 85, self.native, [])
                path.write_bytes(original)
        self.native.write_bytes(b"other version")
        with self.assertRaisesRegex(ValueError, "production VRM"):
            read_capture(self.folder, 85, self.native)


if __name__ == "__main__":
    unittest.main()
