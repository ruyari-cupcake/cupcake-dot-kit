"""Rebuild art/base.txt (the master dot grid) from the posted screenshot.

The post image is a 578x567 screenshot of a drawing app, so one dot is 11.56 screen px (non-integer, measured from the
colour-edge positions). Every dot is sampled as the majority colour of a 5x5 window at its centre — the 1-px
anti-aliased seams between dots never win. The drawing app's own UI square (bottom right) is not part of the
character and is dropped; the character touches the canvas bottom, so one outline row is added under the shoes.

Usage: python3 -I tools/extract_base.py art/source/source.png art/base.txt
"""
import sys
from collections import Counter
from PIL import Image

PITCH = 11.56          # screen px per dot (measured)
ORIGIN = (0.4, 2.0)    # screen position of dot (0, 0)
CROP_COLS = (10, 40)   # character columns in the app canvas (hat brim .. right mitt)
CROP_ROWS = (0, 48)    # character rows; row 47 is the last visible one (shoes)
APP_UI_MIN_COL = 41    # the drawing app's UI square starts here — not part of the art
BACKGROUND = (0x20, 0x20, 0x20)

# Palette letters: a fixed, documented mapping so frame authors can type pixels by hand.
PALETTE = [
    ('#', (0x08, 0x08, 0x10), 'outline'),
    ('a', (0xc8, 0xd7, 0xe8), 'steel light'),
    ('b', (0x16, 0x23, 0x41), 'navy dark'),
    ('c', (0x91, 0xa5, 0xbc), 'steel shadow'),
    ('d', (0xee, 0xf5, 0xff), 'white'),
    ('e', (0x2d, 0x82, 0xf5), 'lens blue'),
    ('f', (0x0c, 0x12, 0x24), 'navy black'),
    ('h', (0x26, 0x37, 0x5f), 'navy mid'),
    ('i', (0x14, 0x16, 0x1e), 'panel'),
    ('j', (0x78, 0xc3, 0xff), 'lens light'),
    ('k', (0x41, 0x5a, 0x8c), 'navy light'),
    ('m', (0xbe, 0x8c, 0x08), 'gold dark'),
    ('n', (0xeb, 0xbe, 0x14), 'gold'),
    ('p', (0xd2, 0x41, 0x41), 'emblem red'),
    ('q', (0x32, 0x55, 0xd2), 'emblem blue'),
]


def main(src_path, out_path):
    im = Image.open(src_path).convert('RGB')
    w, h = im.size
    by_rgb = {rgb: ch for ch, rgb, _ in PALETTE}
    rows = []
    for r in range(*CROP_ROWS):
        line = ''
        for c in range(*CROP_COLS):
            cx = int(ORIGIN[0] + PITCH * (c + 0.5))
            cy = int(ORIGIN[1] + PITCH * (r + 0.5))
            win = Counter(im.getpixel((cx + dx, cy + dy)) for dx in range(-2, 3) for dy in range(-2, 3)
                          if 0 <= cx + dx < w and 0 <= cy + dy < h)
            rgb = win.most_common(1)[0][0]
            if rgb == BACKGROUND or c >= APP_UI_MIN_COL:
                line += '.'
            elif rgb in by_rgb:
                line += by_rgb[rgb]
            else:
                raise SystemExit(f'unmapped colour {rgb} at col {c} row {r}')
        rows.append(line)
    # close the shoes: an outline row under every shoe dot of the last row
    rows.append(''.join('#' if ch != '.' else '.' for ch in rows[-1]))
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('# palette: letter hex name\n')
        for ch, rgb, name in PALETTE:
            f.write('# %s #%02x%02x%02x %s\n' % (ch, *rgb, name))
        f.write('# grid %dx%d\n' % (len(rows[0]), len(rows)))
        for line in rows:
            f.write(line + '\n')
    print(f'wrote {out_path}: {len(rows[0])}x{len(rows)}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
