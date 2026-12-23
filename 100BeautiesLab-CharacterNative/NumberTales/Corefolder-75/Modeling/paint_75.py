"""Paint the expression, body and outfit UV maps used by model_75.py."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[1]
sys.path.insert(0, str(NATIVE / "Corefolder-49/Modeling"))
from paint_49 import reference_cheeks

YELLOW = (255, 238, 98)


def paint_face(target):
    source = NATIVE / "Corefolder-4/CoreFolder-4.png"
    donor = np.array(Image.open(source).convert("RGBA"))
    red, green, blue = donor[:, :, :3].astype(float).transpose(2, 0, 1)
    cyan = (green > red + 9) & (blue > red + 9)
    donor[cyan, :3] = 255
    donor[865:, 750:898, :] = 0
    donor[865:, 898:, 3] = 0
    face = np.array(reference_cheeks(Image.fromarray(donor), YELLOW, 15))
    cheek = face[136:198, 49:151, :3].astype(float)
    spread = np.clip((cheek[..., 0] - cheek[..., 2]) / 91, 0, 1)
    blend = (0.36 * spread)[..., None]
    face[136:198, 49:151, :3] = np.rint((1 - blend) * cheek + blend * 255)
    Image.fromarray(face).save(target)


def paint_eyes(target):
    # One neutral iris per eye. The official winking face shows the same blue
    # upper band, yellow lower field and narrow pupil used in this map.
    size, supersample = 256, 4
    y, x = np.mgrid[:size * supersample, :size * supersample] / supersample
    board = Image.new("RGBA", (size * 2, size))
    for cell in (0, 1):
        lean = (-.029, .014)[cell]
        xx = (x - 128 - (y - 126) * lean) / 118
        yy = (y - 128) / 123
        radius = np.sqrt(xx ** 2 + yy ** 2)
        colorline = 122 - 13 * (1 - xx ** 2) + 6 * xx
        mix = np.clip((y - colorline) / 2.5, 0, 1)[..., None]
        rgb = (1 - mix) * (68, 110, 171) + mix * (238, 240, 93)
        outline = np.clip((radius - .947) / .018, 0, 1)[..., None]
        rgb = (1 - outline) * rgb + outline * (68, 56, 48)
        alpha = np.clip((1 - radius) / .010, 0, 1) * 255
        iris = Image.fromarray(np.uint8(np.dstack((rgb, alpha))))
        pen = ImageDraw.Draw(iris)
        for bounds, color in (((111, 73, 148, 205), "#443C34"),
                              ((118, 80, 141, 199), "#A99B52"),
                              ((144, 34, 182, 87), "#FFFEFA")):
            pen.ellipse(tuple(value * supersample for value in bounds), fill=color)
        board.alpha_composite(iris.resize((size, size), Image.Resampling.LANCZOS),
                              (cell * size, 0))
    board.save(target)


def paint_body(target):
    width, height = 768, 384
    y, x = np.mgrid[:height, :width]
    level = .713 * (1 - (y + .5) / height)
    angle = 2 * np.pi * abs((x + .5) / width - .5)
    levels = [.010, .028, .062, .105, .19, .29, .39, .49, .59, .65, .713]
    angles = [0, .29, .46, .56, .62, .64, .64, .61, .55, .53, .54]
    border = np.sqrt(np.interp(level, levels, np.square(angles)))
    white = np.clip((border - angle) / .012, 0, 1)[..., None]
    gold = np.clip((border + .027 - angle) / .018, 0, 1)[..., None]
    fur = (1 - gold) * YELLOW + gold * (230, 211, 76)
    Image.fromarray(np.uint8(np.rint((1 - white) * fur + white * 255))).save(target)


def paint_band(target):
    # Shape sampled from the authorised Corefolder -2 illustration; the mark
    # is drawn upright in UV space and the mesh carries its diagonal placement.
    board = Image.new("RGB", (512, 280), "#FFFEF8")
    pen = ImageDraw.Draw(board)
    for top in (18, 250):
        pen.rectangle((0, top, 511, top + 10), fill="#E8ED74")
    ink = "#5379AD"
    pen.polygon([(147, 61), (239, 61), (239, 80), (198, 225), (171, 225),
                 (213, 86), (147, 86)], fill=ink)
    pen.polygon([(273, 61), (356, 61), (356, 85), (298, 85), (294, 126),
                 (334, 126), (355, 134), (367, 150), (367, 201), (357, 215),
                 (339, 225), (293, 225), (275, 218), (265, 201), (265, 187),
                 (291, 187), (291, 195), (300, 202), (333, 202), (341, 194),
                 (341, 159), (332, 151), (270, 151)], fill=ink)
    board.save(target)


def paint_ears(target):
    y, x = np.mgrid[:256, :512]
    altitude = 1 - (y + .5) / 256
    angle = (x + .5) / 512 * 2 * np.pi
    center = .83 + .18 * altitude
    half = np.interp(altitude, [0, .13, .30, .52, .78, .98, 1],
                     [0, .12, .48, .73, .69, .18, 0])
    inner = np.clip((half - abs(angle - center)) / .035, 0, 1)[..., None]
    cushion = ((angle - .86) / .39) ** 2 + ((altitude - .40) / .132) ** 2
    pad = np.clip((1 - cushion) * 7, 0, 1)[..., None] * inner
    fur = (1 - inner) * YELLOW + inner * (255, 252, 235)
    Image.fromarray(np.uint8(np.rint((1 - pad) * fur + pad * (248, 255, 185)))).save(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    for name, painter in (("face", paint_face), ("eyes", paint_eyes),
                          ("body", paint_body), ("band", paint_band), ("ears", paint_ears)):
        painter(args.destination / f"75-{name}.png")
