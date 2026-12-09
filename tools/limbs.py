"""Dot-by-dot limb drawers (base coordinates). Each returns a Grid with its own 1-dot outline."""
from dotkit import OUTLINE, Grid, outline_of

# Thigh plates exactly as in the base art (left plate is 6 wide at its widest row, the nearer right one 7).
PLATE_L = Grid.from_text('''
.###a###
.#aaaaa#
#aaaaaa#
.#aaaaa#
.#######
''', x0=7, y0=38)
PLATE_R = Grid.from_text('''
###a###.
#aaaaa#.
aaaaaaa#
#aaaaa#.
#######.
''', x0=15, y0=38).over(Grid({(14, 40): OUTLINE}))
PLATE_CENTER_X = {'l': 11, 'r': 18}
KNEE_Y = 42          # plate bottom outline row in the base
SOLE_Y = 48


def leg(side, foot_dx=0, lift=0, plate_dx=0, plate_dy=0, toe='out', shoe_len=8, shin_w=5, body_dy=0, far=False):
    """One leg: thigh plate (moved with the hip), a shin drawn row by row from the knee to the ankle, a shoe.

    foot_dx: ankle x offset from the leg's rest column; lift: dots the sole is raised above the ground;
    plate_dx/plate_dy: hip/knee offset (plate_dy also follows body_dy); toe: 'out' (rest stance — left shoe
    points left, right shoe right) or 'fwd' (both point right, the facing direction) or 'down' (toes pointing down,
    airborne: a short shoe hung under the shin). far: the leg behind the other one in a stride — its shin is shaded
    one step darker so the overlap reads as depth.
    """
    plate = (PLATE_L if side == 'l' else PLATE_R).shifted(plate_dx, plate_dy + body_dy)
    knee_y = KNEE_Y + plate_dy + body_dy
    knee_cx = PLATE_CENTER_X[side] + plate_dx
    ankle_cx = PLATE_CENTER_X[side] + foot_dx
    sole_y = SOLE_Y - lift
    shoe_fill_y = sole_y - 1
    shin_last = shoe_fill_y - 2               # one outline row between shin and shoe
    shin = set()
    rows = list(range(knee_y + 1, shin_last + 1))
    half_l = shin_w // 2
    half_r = shin_w - half_l - 1
    for k, y in enumerate(rows):
        t = (k + 1) / (len(rows) + 1) if rows else 1
        cx = round(knee_cx + (ankle_cx - knee_cx) * t)
        for x in range(cx - half_l, cx + half_r + 1):
            shin.add((x, y))
    if toe == 'out' and side == 'l':
        x0 = ankle_cx - half_l - (shoe_len - shin_w)
    elif toe == 'down':
        x0 = ankle_cx - half_l
        shoe_len = shin_w + 1
    else:
        x0 = ankle_cx - half_l
    shoe = {(x, shoe_fill_y) for x in range(x0, x0 + shoe_len)}
    dots = {}
    dots.update(outline_of(shin))
    dots.update(outline_of(shoe, diag=True))   # boxy shoe corners, as in the base art
    for p in shin:
        dots[p] = 'f' if far else 'b'
    for p in shoe:
        dots[p] = 'f'
    # the knee: the plate (with its bottom outline row) is painted over the shin's top outline
    return Grid(dots).over(plate)


def legs(l_kw, r_kw, near='r'):
    """Both legs; the nearer leg is painted last."""
    gl, gr = leg('l', **l_kw), leg('r', **r_kw)
    return gl.over(gr) if near == 'r' else gr.over(gl)


def shear(grid, row_shift):
    """Shift each row of a part by row_shift[y] dots (rows missing from the map stay), then rebuild its outline."""
    fill = {}
    for (x, y), c in grid.dots.items():
        if c != OUTLINE:
            fill[(x + row_shift.get(y, 0), y)] = c
    dots = outline_of(set(fill))
    dots.update(fill)
    return Grid(dots)
