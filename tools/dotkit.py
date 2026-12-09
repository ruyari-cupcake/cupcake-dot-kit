"""Dot-sprite kit: palette, part grids, frame composition, hand-drawn limbs, validation and export.

Every frame is a grid of palette letters ('.' = transparent). Nothing is rotated, scaled or resampled: parts move by
integer offsets, limbs are rasterised dot by dot, and per-frame pixel patches can repaint any dot by hand.
Coordinates: "base" = the 30x49 master grid in art/base.txt (x right, y down). A frame canvas places base (0, 0) at
CANVAS_ORIGIN, so the feet's sole row (base y 48) sits on GROUND_Y.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CANVAS_W, CANVAS_H = 80, 76      # one frame; room for a jump apex, a full punch reach and dust on both sides
CANVAS_ORIGIN = (22, 24)         # canvas position of base (0, 0)
SOLE_Y = 48                      # base row of the shoe sole outline
GROUND_Y = CANVAS_ORIGIN[1] + SOLE_Y   # canvas row every grounded frame's soles rest on
TRANSPARENT = '.'


def load_base(path=os.path.join(ROOT, 'art', 'base.txt')):
    palette, rows = {}, []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if line.startswith('# grid'):
                continue
            if line.startswith('# ') and len(line) > 4 and line[3] == ' ' and line[4] == '#':
                ch, hexv = line[2], line[4:11]
                palette[ch] = tuple(int(hexv[i:i + 2], 16) for i in (1, 3, 5))
            elif line and not line.startswith('#'):
                rows.append(line)
            elif line.startswith('#') and not line.startswith('# '):
                rows.append(line)     # a grid row that starts with an outline dot
    return palette, rows


PALETTE, BASE = load_base()
OUTLINE = '#'


# ---------------------------------------------------------------- grids

class Grid:
    """A sparse dot layer: {(x, y): letter}. Coordinates are in whatever space the caller uses."""

    def __init__(self, dots=None):
        self.dots = dict(dots or {})

    @classmethod
    def from_text(cls, text, x0=0, y0=0):
        dots = {}
        lines = [ln for ln in text.strip('\n').split('\n')]
        for j, ln in enumerate(lines):
            for i, ch in enumerate(ln):
                if ch not in (TRANSPARENT, ' '):
                    dots[(x0 + i, y0 + j)] = ch
        return cls(dots)

    def shifted(self, dx, dy):
        return Grid({(x + dx, y + dy): c for (x, y), c in self.dots.items()})

    def over(self, other):
        """Return other painted on top of self."""
        out = dict(self.dots)
        out.update(other.dots)
        return Grid(out)

    def without(self, coords):
        return Grid({k: v for k, v in self.dots.items() if k not in coords})

    def bbox(self):
        xs = [x for x, _ in self.dots]
        ys = [y for _, y in self.dots]
        return min(xs), min(ys), max(xs), max(ys)

    def to_rows(self, w, h, ox=0, oy=0):
        rows = [[TRANSPARENT] * w for _ in range(h)]
        for (x, y), c in self.dots.items():
            cx, cy = x + ox, y + oy
            if 0 <= cx < w and 0 <= cy < h:
                rows[cy][cx] = c
        return [''.join(r) for r in rows]


def base_grid():
    return Grid.from_text('\n'.join(BASE))


def mask_part(spans, extra=None, drop=()):
    """Cut a part out of the base grid. spans: {y: [(x_from, x_to_inclusive), ...]}.
    extra: text patch {(x, y): letter} for dots hidden under other parts (drawn by hand)."""
    g = base_grid()
    dots = {}
    for y, ranges in spans.items():
        for a, b in ranges:
            for x in range(a, b + 1):
                c = g.dots.get((x, y))
                if c:
                    dots[(x, y)] = c
    for k in drop:
        dots.pop(k, None)
    if extra:
        dots.update(extra)
    return Grid(dots)


def rows_span(y0, y1, a, b):
    return {y: [(a, b)] for y in range(y0, y1 + 1)}


def outline_of(fill_dots, diag=False):
    """1-dot outline around a filled shape: 4-neighbourhood (rounded, the base art's usual style) or with corners."""
    out = {}
    steps = ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (1, -1), (-1, 1), (-1, -1)) if diag else ())
    for (x, y) in fill_dots:
        for sx, sy in steps:
            nx, ny = x + sx, y + sy
            if (nx, ny) not in fill_dots:
                out[(nx, ny)] = OUTLINE
    return out


# ---------------------------------------------------------------- frames

@dataclass
class Layer:
    grid: Grid
    dx: int = 0
    dy: int = 0


@dataclass
class Frame:
    name: str
    layers: list            # back to front
    ms: int = 100
    patch: dict = field(default_factory=dict)   # {(canvas_x, canvas_y): letter or '.'} — hand repaint, applied last
    airborne: bool = False   # soles may leave the ground row
    note: str = ''

    def render_rows(self):
        acc = Grid()
        for layer in self.layers:
            acc = acc.over(layer.grid.shifted(layer.dx, layer.dy))
        rows = acc.to_rows(CANVAS_W, CANVAS_H, *CANVAS_ORIGIN)
        if self.patch:
            rows = [list(r) for r in rows]
            for (x, y), c in self.patch.items():
                rows[y][x] = c
            rows = [''.join(r) for r in rows]
        return rows


def patch_from_text(text, x0, y0):
    """Hand repaint in CANVAS coordinates. ' ' = leave alone, '.' = erase, letter = paint."""
    out = {}
    for j, ln in enumerate(text.strip('\n').split('\n')):
        for i, ch in enumerate(ln):
            if ch != ' ':
                out[(x0 + i, y0 + j)] = ch
    return out


# ---------------------------------------------------------------- validation

def validate(anim_name, frames):
    problems = []
    rendered = [f.render_rows() for f in frames]
    allowed = set(PALETTE) | {TRANSPARENT}
    for f, rows in zip(frames, rendered):
        if len(rows) != CANVAS_H or any(len(r) != CANVAS_W for r in rows):
            problems.append(f'{anim_name}/{f.name}: canvas size')
        bad = {c for r in rows for c in r} - allowed
        if bad:
            problems.append(f'{anim_name}/{f.name}: colours outside the palette {bad}')
        if any(r[0] != TRANSPARENT or r[-1] != TRANSPARENT for r in rows) or \
                set(rows[0]) != {TRANSPARENT} or set(rows[-1]) != {TRANSPARENT}:
            problems.append(f'{anim_name}/{f.name}: art touches the canvas edge (clipped?)')
        if not f.airborne:
            lowest = max(y for y, r in enumerate(rows) if any(c == OUTLINE for c in r[CANVAS_ORIGIN[0] - 6:CANVAS_ORIGIN[0] + 36]))
            # the lowest outline dot of the character must be the ground row (dust effects use no outline)
            if lowest != GROUND_Y:
                problems.append(f'{anim_name}/{f.name}: soles at row {lowest}, ground is {GROUND_Y}')
    # consecutive frames must differ by redrawn dots, not only by a shifted copy of the whole sprite
    for k in range(len(frames)):
        a, b = rendered[k], rendered[(k + 1) % len(frames)]
        if a == b:
            problems.append(f'{anim_name}: frames {frames[k].name} and {frames[(k + 1) % len(frames)].name} are identical')
            continue
        if is_pure_shift(a, b):
            problems.append(f'{anim_name}: {frames[(k + 1) % len(frames)].name} is only a shifted copy of {frames[k].name}')
    return problems, rendered


def is_pure_shift(a, b, reach=24):
    da = {(x, y): c for y, r in enumerate(a) for x, c in enumerate(r) if c != TRANSPARENT}
    db = {(x, y): c for y, r in enumerate(b) for x, c in enumerate(r) if c != TRANSPARENT}
    if len(da) != len(db) or not da:
        return False
    ax, ay = min(da)
    bx, by = min(db)
    dx, dy = bx - ax, by - ay
    if abs(dx) > reach or abs(dy) > reach:
        return False
    return all(db.get((x + dx, y + dy)) == c for (x, y), c in da.items())


def changed_dots(a, b):
    return sum(1 for ra, rb in zip(a, b) for ca, cb in zip(ra, rb) if ca != cb)


# ---------------------------------------------------------------- export

def rows_to_image(rows, bg=None):
    h, w = len(rows), len(rows[0])
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0) if bg is None else (*bg, 255))
    px = im.load()
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != TRANSPARENT:
                px[x, y] = (*PALETTE[c], 255)
    return im


def upscale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def save_gif(frames_rows, durations, path, scale, bg):
    """Paletted GIF, no dithering: every dot keeps its exact palette colour (re-checked after writing)."""
    pal_rgb = [bg] + [PALETTE[c] for c in sorted(PALETTE)]
    index = {c: i + 1 for i, c in enumerate(sorted(PALETTE))}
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
    allowed = {tuple(bg)} | {tuple(v) for v in PALETTE.values()}
    chk = Image.open(path)
    for k in range(chk.n_frames):
        chk.seek(k)
        seen = {c for _, c in chk.convert('RGB').getcolors(1 << 16)}
        if not seen <= allowed:
            raise SystemExit(f'{path}: frame {k} has colours outside the palette: {sorted(seen - allowed)[:5]}')


def write_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
