"""Prepare #23's individual face, waist band and number artwork."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[1]
sys.path.insert(0, str(NATIVE / 'Corefolder-49/Modeling'))
from paint_49 import crown_paint, reference_cheeks, reference_iris_colors

FUR = (194, 242, 222)
FUR_EDGE = (142, 192, 176)
BELT = (240, 250, 229)


def paint_body(dest):
    y, x = np.mgrid[:1024, :1024]
    height = 1 - y / 1023
    angle = (x / 1023 - .5) * np.pi * 2
    white = np.interp(height, [0, .08, .30, .55, .78, 1], [.82, .79, .70, .66, .68, .80])
    border = abs(angle) - white
    distance = abs(height - (.545 - .037 * np.sin(abs(angle) / 2)))
    rgb = np.broadcast_to(np.array(FUR, dtype=float), (1024, 1024, 3)).copy()
    for color, mask in ((FUR_EDGE, (.082-distance)/.006), (BELT, (.076-distance)/.006),
                        (FUR_EDGE, (.015-border)/.013), ((255,255,255), (.006-border)/.014)):
        alpha = np.clip(mask, 0, 1)[:, :, None]
        rgb += (np.asarray(color)-rgb)*alpha
    Image.fromarray(np.rint(rgb).astype(np.uint8), 'RGB').save(dest / '23-body.png')
    mark = Image.new('RGBA', (420, 440))
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 350)
    pen = ImageDraw.Draw(mark)
    pen.text((210, 217), '23', fill=(38, 56, 50, 255), font=font, anchor='mm')
    mark = mark.crop(mark.getbbox()).resize((61, 105), Image.Resampling.LANCZOS)
    decal = Image.new('RGBA', (1024, 1024))
    decal.alpha_composite(mark, (643, 443))
    decal.save(dest / '23-number.png')


def paint_face(dest):
    donor = Image.open(NATIVE / 'Corefolder-4/CoreFolder-4.png').convert('RGBA')
    rgba = np.array(donor)
    r, g, b = np.moveaxis(rgba[:, :, :3].astype(float), -1, 0)
    cyan = (g > r + 9) & (b > r + 9)
    y, x = np.mgrid[:1024, :1024]
    iris = (750 < x) & (x < 897) & (865 < y) & cyan
    rgba[cyan, :3] = 255
    mirrored = reference_iris_colors(rgba, iris, r, (98, 192, 161), (184, 223, 153))
    rgba[865:1024, 899:1024, :] = 0
    face = Image.fromarray(rgba, 'RGBA')
    face.paste(mirrored, (10, 500))
    pupil = Image.new('RGBA', (148 * 4, 159 * 4))
    pen = ImageDraw.Draw(pupil)
    pen.ellipse((55*4, 36*4, 83*4, 94*4), fill=(32, 53, 47, 255))
    pen.ellipse((60*4, 41*4, 78*4, 89*4), fill=(255, 254, 240, 255))
    pupil = pupil.resize((148, 159), Image.Resampling.LANCZOS)
    face.alpha_composite(pupil, (750, 865))
    face.alpha_composite(pupil.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (10, 500))
    reference_cheeks(face, FUR, 6).save(dest / '23-face.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    paint_body(args.out)
    paint_face(args.out)
    crown_paint(FUR, FUR_EDGE, [(-.38, -.15, .35, .98, -.11), (.31, .18, .38, .99, .09),
                                (-1.23, -.91, .54, .99, -.06), (1.21, .91, .50, .99, .07)],
                args.out / '23-crown.png')


if __name__ == '__main__':
    main()
