"""Read a character-provided master grid and cut its sparse parts."""
from .grid import Grid


def load_base(path):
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


def base_grid(rows):
    return Grid.from_text('\n'.join(rows))


def mask_part(rows, spans, extra=None, drop=()):
    """Cut a part out of the base grid. spans: {y: [(x_from, x_to_inclusive), ...]}.
    extra: text patch {(x, y): letter} for dots hidden under other parts (drawn by hand)."""
    g = base_grid(rows)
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
