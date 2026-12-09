"""Rebuild a character's master dot grid from its source screenshot and extract.json.

The post image is a 578x567 screenshot of a drawing app, so one dot is 11.56 screen px (non-integer, measured from the
colour-edge positions). Every dot is sampled as the majority colour of a 5x5 window at its centre — the 1-px
anti-aliased seams between dots never win. The drawing app's own UI square (bottom right) is not part of the
character and is dropped; the character touches the canvas bottom, so one outline row is added under the shoes.

Usage: python3 tools/extract_base.py --char myobi
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SAMPLE_RADIUS = 2       # majority of the same 5x5 centre window, excluding the screenshot's seams


def rgb(hex_value):
    return tuple(int(hex_value[i:i + 2], 16) for i in (1, 3, 5))


def extract(folder):
    # Read configuration directly: extraction can regenerate base.txt before the character package is importable.
    settings = json.loads((folder / 'extract.json').read_text(encoding='utf-8'))
    palette = [(letter, rgb(hex_value), name) for letter, hex_value, name in settings['palette']]
    background = rgb(settings['background'])
    pitch, origin = settings['pitch'], settings['origin']
    im = Image.open(folder / 'source.png').convert('RGB')
    w, h = im.size
    by_rgb = {colour: letter for letter, colour, _ in palette}
    rows = []
    for r in range(*settings['crop_rows']):
        line = ''
        for c in range(*settings['crop_cols']):
            cx = int(origin[0] + pitch * (c + 0.5))
            cy = int(origin[1] + pitch * (r + 0.5))
            win = Counter(im.getpixel((cx + dx, cy + dy))
                          for dx in range(-SAMPLE_RADIUS, SAMPLE_RADIUS + 1)
                          for dy in range(-SAMPLE_RADIUS, SAMPLE_RADIUS + 1)
                          if 0 <= cx + dx < w and 0 <= cy + dy < h)
            colour = win.most_common(1)[0][0]
            if colour == background or c >= settings['app_ui_min_col']:
                line += '.'
            elif colour in by_rgb:
                line += by_rgb[colour]
            else:
                raise SystemExit(f'unmapped colour {colour} at col {c} row {r}')
        rows.append(line)
    # close the shoes: an outline row under every shoe dot of the last row
    if settings['add_sole_row']:
        rows.append(''.join('#' if ch != '.' else '.' for ch in rows[-1]))
    out_path = folder / 'base.txt'
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('# palette: letter hex name\n')
        for letter, colour, name in palette:
            f.write('# %s #%02x%02x%02x %s\n' % (letter, *colour, name))
        f.write('# grid %dx%d\n' % (len(rows[0]), len(rows)))
        for line in rows:
            f.write(line + '\n')
    print(f'wrote {out_path}: {len(rows[0])}x{len(rows)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    folders = {folder.name: folder for folder in (ROOT / 'characters').iterdir() if (folder / 'extract.json').is_file()}
    parser.add_argument('--char', required=True, choices=sorted(folders))
    args = parser.parse_args()
    extract(folders[args.char])


if __name__ == '__main__':
    main()
