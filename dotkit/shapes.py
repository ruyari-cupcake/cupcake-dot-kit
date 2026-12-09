"""Character-independent dot drawing helpers."""
from .grid import Grid, OUTLINE, outline_of


def shear(grid, row_shift):
    """Shift each row of a part by row_shift[y] dots (rows missing from the map stay), then rebuild its outline."""
    fill = {}
    for (x, y), c in grid.dots.items():
        if c != OUTLINE:
            fill[(x + row_shift.get(y, 0), y)] = c
    dots = outline_of(set(fill))
    dots.update(fill)
    return Grid(dots)
