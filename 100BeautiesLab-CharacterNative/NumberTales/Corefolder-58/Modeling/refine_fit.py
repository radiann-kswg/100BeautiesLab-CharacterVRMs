"""Fit the outer face-framing waves and separate the low central plume in depth."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Corefolder-49/Modeling"))
from refine_fit import seat_lock


def refine(objects):
    for label, sign in (("R", -1), ("L", 1)):
        seat_lock(objects[f"Hair | face-framing wave {label}"], shift=(sign*.012, -.021, 0),
                  taper=.13, transition=.46, spread=.31)

    center_tail = objects["Tail_Lower_08"]
    world = center_tail.matrix_world
    inverse = world.inverted()
    for vertex in center_tail.data.vertices:
        point = world @ vertex.co
        # Keep the attachment on the rump. The exposed rounded lobe moves
        # backward to establish its overlap with the lower side plumes.
        taper = max(0., min(1., (.31 - point.z)/.17))
        root_clearance = max(0., min(1., (point.y - .24)/.13))
        point.y += .024*taper*root_clearance
        vertex.co = inverse @ point
    center_tail.data.update()
