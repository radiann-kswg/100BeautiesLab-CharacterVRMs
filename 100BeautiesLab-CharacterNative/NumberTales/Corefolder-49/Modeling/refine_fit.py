"""Seat the loose cheek locks and bring the low tails level with their torso."""
import math

from mathutils import Vector


def seat_lock(obj, *, shift, taper, transition, spread):
    """Ease a loft's cross sections while preserving its established attachment."""
    vertices = obj.data.vertices
    if len(vertices) != 112:
        raise ValueError(f"Unexpected ring count in {obj.name}")
    world = obj.matrix_world
    inverse = world.inverted()
    for ring in range(14):
        t = ring / 13
        influence = math.exp(-((t - transition) / spread) ** 2) * (1 - t**3)
        section = vertices[ring * 8:(ring + 1) * 8]
        points = [world @ vertex.co for vertex in section]
        center = sum(points, Vector()) / 8
        offset = Vector(shift) * influence
        for vertex, point in zip(section, points):
            vertex.co = inverse @ (center + offset + (point - center) * (1 - taper * influence))
    obj.data.update()


def refine(objects):
    for label, sign in (("R", -1), ("L", 1)):
        seat_lock(objects[f"Hair | cheek {label}"], shift=(sign*.008, -.028, 0),
                  taper=.14, transition=.41, spread=.34)

    for name in ("Tail | low wrap R", "Tail | low middle"):
        obj = objects[name]
        world = obj.matrix_world
        inverse = world.inverted()
        points = [world @ v.co for v in obj.data.vertices]
        low = min(point.z for point in points)
        floor, blend_end = .003, .080
        for vertex, point in zip(obj.data.vertices, points):
            if point.z < blend_end:
                ease = min(1., (blend_end - point.z) / (blend_end - low))
                point.z += (floor - low) * ease**2
                vertex.co = inverse @ point
        obj.data.update()
