"""Review sheet for the artist: frames of one animation, cropped to the union box, x8 nearest-neighbour, labelled.

Usage: python3 preview.py <anim> <out.png> [scale] [per_row] [first] [count]
"""
import sys

from PIL import Image, ImageDraw

from anims import ANIMS
from dotkit import CANVAS_W, GROUND_Y, rows_to_image, validate

BG = (0x20, 0x20, 0x20)
GROUND = (0x3a, 0x3a, 0x3a)


def main():
    name, out = sys.argv[1], sys.argv[2]
    scale = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    per_row = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    frames = ANIMS[name]()
    problems, rendered = validate(name, frames)
    first = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    count = int(sys.argv[6]) if len(sys.argv) > 6 else len(frames)
    sel = list(range(first, min(len(frames), first + count)))
    xs, ys = [], []
    for k in sel:
        for y, r in enumerate(rendered[k]):
            for x, c in enumerate(r):
                if c != '.':
                    xs.append(x)
                    ys.append(y)
    x0, x1 = max(0, min(xs) - 2), min(CANVAS_W, max(xs) + 3)
    y0, y1 = max(0, min(ys) - 2), max(ys) + 3
    cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
    label_h = 22
    nrows = (len(sel) + per_row - 1) // per_row
    sheet = Image.new('RGB', (per_row * (cw + 6), nrows * (ch + label_h + 6)), (0x10, 0x10, 0x10))
    d = ImageDraw.Draw(sheet)
    for n, k in enumerate(sel):
        im = rows_to_image(rendered[k], bg=BG).crop((x0, y0, x1, y1))
        g = ImageDraw.Draw(im)
        if y0 <= GROUND_Y + 1 < y1:
            g.line([(0, GROUND_Y + 1 - y0), (im.width, GROUND_Y + 1 - y0)], fill=GROUND)
        im = im.resize((cw, ch), Image.NEAREST)
        gx, gy = (n % per_row) * (cw + 6), (n // per_row) * (ch + label_h + 6)
        sheet.paste(im, (gx, gy + label_h))
        d.text((gx + 4, gy + 4), f'{k + 1}. {frames[k].name}  {frames[k].ms}ms', fill=(230, 230, 230))
    sheet.save(out)
    print('frames', len(frames), 'box', (x0, y0, x1, y1), 'problems:', problems or 'none')


if __name__ == '__main__':
    main()
