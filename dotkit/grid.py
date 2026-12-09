"""Sparse dot layers and their outlines; coordinates belong to the caller."""
TRANSPARENT = '.'
OUTLINE = '#'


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
