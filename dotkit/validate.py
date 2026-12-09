"""Build gates: preserve dot colours, canvas, grounded soles and genuine redraws."""
from .grid import OUTLINE, TRANSPARENT


def validate(anim_name, frames, canvas, palette):
    problems = []
    rendered = [f.render_rows(canvas) for f in frames]
    allowed = set(palette) | {TRANSPARENT}
    for f, rows in zip(frames, rendered):
        if len(rows) != canvas.h or any(len(r) != canvas.w for r in rows):
            problems.append(f'{anim_name}/{f.name}: canvas size')
        bad = {c for r in rows for c in r} - allowed
        if bad:
            problems.append(f'{anim_name}/{f.name}: colours outside the palette {bad}')
        if any(r[0] != TRANSPARENT or r[-1] != TRANSPARENT for r in rows) or \
                set(rows[0]) != {TRANSPARENT} or set(rows[-1]) != {TRANSPARENT}:
            problems.append(f'{anim_name}/{f.name}: art touches the canvas edge (clipped?)')
        if not f.airborne:
            left, right = canvas.ground_span if canvas.ground_span is not None else (0, canvas.w)
            lowest = max(y for y, r in enumerate(rows) if any(c == OUTLINE for c in r[left:right]))
            # the lowest outline dot of the character must be the ground row (dust effects use no outline)
            if lowest != canvas.ground_y:
                problems.append(f'{anim_name}/{f.name}: soles at row {lowest}, ground is {canvas.ground_y}')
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
