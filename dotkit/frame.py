"""Compose layers in base coordinates onto an explicit frame canvas."""
from dataclasses import dataclass, field

from .grid import Grid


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

    def render_rows(self, canvas):
        acc = Grid()
        for layer in self.layers:
            acc = acc.over(layer.grid.shifted(layer.dx, layer.dy))
        rows = acc.to_rows(canvas.w, canvas.h, *canvas.origin)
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
