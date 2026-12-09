"""Lossless dot PNGs, integer enlargement and palette-checked GIFs."""
from PIL import Image

from .grid import TRANSPARENT


def rows_to_image(rows, palette, bg=None):
    h, w = len(rows), len(rows[0])
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0) if bg is None else (*bg, 255))
    px = im.load()
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != TRANSPARENT:
                px[x, y] = (*palette[c], 255)
    return im


def upscale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def save_gif(frames_rows, durations, path, scale, bg, palette):
    """Paletted GIF, no dithering: every dot keeps its exact palette colour (re-checked after writing)."""
    pal_rgb = [bg] + [palette[c] for c in sorted(palette)]
    index = {c: i + 1 for i, c in enumerate(sorted(palette))}
    flat = []
    for rgb in pal_rgb:
        flat.extend(rgb)
    flat.extend([0, 0, 0] * (256 - len(pal_rgb)))
    ims = []
    for rows in frames_rows:
        im = Image.new('P', (len(rows[0]), len(rows)), 0)
        im.putpalette(flat)
        px = im.load()
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c != TRANSPARENT:
                    px[x, y] = index[c]
        ims.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST))
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=durations, loop=0, optimize=False, disposal=1)
    # re-read: every colour in the file must be the background or a palette colour
    allowed = {tuple(bg)} | {tuple(v) for v in palette.values()}
    chk = Image.open(path)
    for k in range(chk.n_frames):
        chk.seek(k)
        seen = {c for _, c in chk.convert('RGB').getcolors(1 << 16)}
        if not seen <= allowed:
            raise SystemExit(f'{path}: frame {k} has colours outside the palette: {sorted(seen - allowed)[:5]}')
