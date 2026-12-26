"""Paint Izu's bib, chin and two independent iris palettes."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

NATIVE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NATIVE / "Corefolder-49/Modeling"))
from paint_49 import reference_cheeks, reference_iris_colors

TEAL = (97, 218, 172)
MINT = (127, 226, 197)


def paint_body(output):
    y, x = np.mgrid[:1024, :1024]
    height = 1 - y / 1023
    angle = (x / 1023 - .5) * np.pi * 2
    width = np.sqrt(np.interp(height, [0, .08, .14, .28, .50, .74, 1],
                              np.square([0, .36, .55, .68, .66, .56, .65])))
    border = width - abs(angle)
    rgb = np.empty((1024, 1024, 3), dtype=float)
    rgb[:] = TEAL
    rgb += np.clip((border + .025) / .055, 0, 1)[:, :, None] * (np.array(MINT) - rgb)
    rgb += np.clip((border - .045) / .022, 0, 1)[:, :, None] * (np.array((255, 255, 254)) - rgb)
    image = Image.fromarray(np.rint(rgb).astype(np.uint8), "RGB")
    number = Image.new("RGBA", (120, 150))
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 123)
    ImageDraw.Draw(number).text((60, 76), "5", fill=(29, 53, 47), font=font, anchor="mm")
    number = number.crop(number.getbbox()).resize((34, 71), Image.Resampling.LANCZOS)
    number = number.rotate(12, Image.Resampling.BICUBIC, expand=True)
    image.paste(number, (557, 188), number)
    image.save(output / "5-body.png")


def paint_face(output):
    source = np.array(Image.open(NATIVE / "Corefolder-4/CoreFolder-4.png").convert("RGBA"))
    red, green, blue = np.moveaxis(source[:, :, :3].astype(float), -1, 0)
    cyan = (green > red + 9) & (blue > red + 9)
    y, x = np.mgrid[:1024, :1024]
    iris = (750 < x) & (x < 897) & (865 < y) & cyan
    source[cyan, :3] = 255
    # The unshifted iris island sits on the model's anatomical left.
    # The copied island is assigned to the right eye beneath the bandage.
    other = source.copy()
    right = reference_iris_colors(other, iris, red, (0, 111, 100), (79, 214, 231))
    reference_iris_colors(source, iris, red, (0, 91, 77), (36, 164, 132))
    source[865:1024, 899:1024, :] = 0
    face = Image.fromarray(source, "RGBA")
    face.paste(right, (10, 500))
    highlight = Image.new("RGBA", (148 * 4, 159 * 4))
    pen = ImageDraw.Draw(highlight)
    pen.ellipse((55 * 4, 38 * 4, 82 * 4, 96 * 4), fill=(25, 55, 51, 255))
    pen.ellipse((60 * 4, 42 * 4, 77 * 4, 91 * 4), fill=(255, 254, 244, 255))
    highlight = highlight.resize((148, 159), Image.Resampling.LANCZOS)
    face.alpha_composite(highlight, (750, 865))
    face.alpha_composite(highlight.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (10, 500))
    reference_cheeks(face, TEAL, 6).save(output / "5-face.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=True)
    paint_body(out)
    paint_face(out)
