"""Build Isōya's face and cylindrical torso source maps."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[1]
sys.path.insert(0, str(NATIVE / "Corefolder-49/Modeling"))
from paint_49 import reference_cheeks, reference_iris_colors

BROWN = (196, 132, 85)
WHITE = (255, 255, 253)


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    size = 1024
    y, x = np.mgrid[:size, :size]
    v = 1 - y / (size - 1)
    longitude = abs(2 * np.pi * (x / (size - 1) - .5))
    border = np.sqrt(np.interp(
        v, [0, .075, .095, .145, .235, .41, .63, .83, .96, 1],
        np.square([0, 0, .31, .57, .72, .73, .69, .60, .68, .78]),
    ))
    difference = longitude - border
    trim = np.clip((.026 - difference) / .015, 0, 1) * (border > 0)
    white = np.clip((.002 - difference) / .018, 0, 1) * (border > 0)
    tint = np.array(BROWN) + trim[:, :, None] * (np.array((179, 113, 68)) - np.array(BROWN))
    rgb = np.rint(tint + white[:, :, None] * (np.array(WHITE) - tint)).astype(np.uint8)
    Image.fromarray(rgb).save(output / "58-body.png")

    native = np.asarray(Image.open(NATIVE / "Corefolder-4/CoreFolder-4.png").convert("RGBA")).copy()
    red, green, blue = np.moveaxis(native[:, :, :3].astype(float), -1, 0)
    donor_cyan = (green > red + 9) & (blue > red + 9)
    native[donor_cyan, :3] = WHITE
    iris = (x > 750) & (x < 897) & (y > 865) & donor_cyan
    second = reference_iris_colors(native, iris, red, (2, 161, 200), (133, 230, 234))
    native[865:1024, 899:1024, :] = 0
    native[(x < 202) & (y < 238), 3] = 255
    face = Image.fromarray(native)
    face.paste(second, (10, 500))
    face = reference_cheeks(face, BROWN, 2)
    draw = ImageDraw.Draw(face)
    draw.ellipse((774, 900, 800, 926), fill=(255, 255, 249, 255))
    draw.ellipse((109, 535, 135, 561), fill=(255, 255, 249, 255))
    face.save(output / "58-face.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
