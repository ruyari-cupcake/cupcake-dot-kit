"""The motions, frame by frame. Each frame is posed by hand: body/head/hat/pauldron offsets, legs drawn dot by dot
from foot positions, arms re-drawn by row shifts, effects painted with the base palette, then optional per-dot
patches. Facing: right (the lens looks right)."""
from dotkit import Grid
from limbs import legs, shear
from parts import ARM_L, ARM_R, HEAD
from pose import pose


def sign(v):
    return (v > 0) - (v < 0)


def swing(arm, amount, body_dy=0, body_dx=0):
    """Arm hanging from its shoulder: the sleeve top stays, the lower sleeve moves half, the glove moves fully."""
    half = round(amount / 2) if amount else 0
    shifted = shear(arm, {37: half, 38: half, 39: amount, 40: amount, 41: amount})
    return shifted.shifted(body_dx, body_dy)


# ------------------------------------------------------------------ walk
# 8 frames: contact, down, passing, up — then the same with the other leg. The near (right) leg leads in frame 1.
# Each leg: planted phase slides back under the body, swing phase lifts and carries the foot forward.
STRIDE = [(2, 0), (1, 0), (0, 0), (-1, 0), (-2, 0), (-1, 1), (0, 2), (1, 1)]    # (foot dx, lift) per phase
BOB = [0, 1, 0, -1, 0, 1, 0, -1]                                                 # body dy per frame
ARM_SWING_R = [-1, -1, 0, 1, 1, 1, 0, -1]                                       # near arm: opposite to near leg
WALK_NAMES = ['contact R', 'down R', 'passing', 'up', 'contact L', 'down L', 'passing', 'up']


def leg_kw(dx, lift, body_dy, far=False):
    return dict(foot_dx=dx, lift=lift, plate_dx=0, plate_dy=-1 if lift >= 2 else 0,
                toe='fwd', body_dy=body_dy, far=far)


def walk():
    frames = []
    for i in range(8):
        by = BOB[i]
        prev = BOB[i - 1]
        hat_dy = prev if prev >= by else by          # rising: the hat lags and presses down a dot
        r = STRIDE[i]
        l = STRIDE[(i + 4) % 8]
        frames.append(pose(
            WALK_NAMES[i], ms=100, body=(0, by), hat=(0, hat_dy), pauldron_l=(0, hat_dy), pauldron_r=(0, hat_dy),
            arm_r=swing(ARM_R, ARM_SWING_R[i], by), arm_l=swing(ARM_L, -ARM_SWING_R[i], by),
            legs=legs(leg_kw(*l, by, far=True), leg_kw(*r, by)),
        ))
    return frames



# ------------------------------------------------------------------ effects (base palette, no outline: dust is soft)
def mirror(grid, axis_x):
    """Flip a grid left-right around base column axis_x (the result's columns run the other way)."""
    return Grid({(2 * axis_x - x, y): c for (x, y), c in grid.dots.items()})


PUFF_S = """
.aa.
acca
"""
PUFF_M = """
..aa..
.adda.
accaca
.cc.c.
"""
PUFF_L = """
..aa..aa.
.adda.dac
accaacca.
.cc..cc..
"""
PUFF_FADE = """
.a..c
c..a.
"""
GROUND_ROW = 48          # dust sits on the sole row


def dust(text, right_edge, left_edge, rise=0):
    """A pair of puffs: one ending at base column right_edge (left of the feet) and its mirror starting at
    left_edge (right of the feet), bottom row on the ground."""
    h = len(text.strip('\n').split('\n'))
    w = max(len(r) for r in text.strip('\n').split('\n'))
    left = Grid.from_text(text, x0=right_edge - w + 1, y0=GROUND_ROW - h + 1 - rise)
    right = mirror(Grid.from_text(text, x0=0, y0=GROUND_ROW - h + 1 - rise), 0).shifted(left_edge + w - 1, 0)
    return left.over(right)


# ------------------------------------------------------------------ jump
def jump_legs(body_dy=0, spread=0, lift=0, plate_dy=0, toe='out', plate_out=0):
    l = dict(foot_dx=-spread, lift=lift, plate_dx=-plate_out, plate_dy=plate_dy, toe=toe, body_dy=body_dy)
    r = dict(foot_dx=spread, lift=lift, plate_dx=plate_out, plate_dy=plate_dy, toe=toe, body_dy=body_dy)
    return legs(l, r)


def arms(r_amount, l_amount, dy=0, by=0):
    return dict(arm_r=swing(ARM_R, r_amount, by + dy), arm_l=swing(ARM_L, l_amount, by + dy))


def jump():
    f = []
    # 1-2: anticipation — knees out, body sinks, the head squashes into the shoulders, arms pull back
    f.append(pose('crouch', ms=80, body=(0, 1), head=(0, 1), hat=(0, 1), pauldron_l=(0, 1), pauldron_r=(0, 1),
                  **arms(-1, -1, by=1), legs=jump_legs(body_dy=1, spread=1)))
    f.append(pose('deep crouch', ms=140, body=(0, 3), head=(0, 4), hat=(0, 4), pauldron_l=(0, 4), pauldron_r=(0, 4),
                  **arms(-2, -2, by=3), legs=jump_legs(body_dy=3, spread=1, plate_out=1)))
    # 3: takeoff — stretched long, toes down, the hat and pauldrons lag a dot behind, dust kicked out
    f.append(pose('takeoff', ms=60, shift=(0, -5), body=(0, 0), head=(0, -1), hat=(0, 0), pauldron_l=(0, 1),
                  pauldron_r=(0, 1), **arms(-2, -2, by=0), legs=jump_legs(lift=-1, toe='down'),
                  fx_ground=[dust(PUFF_M, 4, 25)], airborne=True))
    # 4: rising — knees start to tuck, dust drifts out and thins
    f.append(pose('rise', ms=80, shift=(0, -12), **arms(-1, -1), legs=jump_legs(lift=1, toe='down'),
                  fx_ground=[dust(PUFF_S, 2, 27, rise=1)], airborne=True))
    # 5-6: apex — tucked, arms out, the hat floats off the head and the pauldrons drift up
    f.append(pose('apex', ms=110, shift=(0, -16), hat=(0, -1), pauldron_l=(0, -1), pauldron_r=(0, -1),
                  **arms(2, -2, dy=-1), legs=jump_legs(lift=2, plate_dy=-1, toe='down'),
                  fx_ground=[dust(PUFF_FADE, 0, 29, rise=1)], airborne=True))
    f.append(pose('hang', ms=110, shift=(0, -15), hat=(0, -2), pauldron_l=(0, -1), pauldron_r=(0, -1),
                  **arms(2, -2, dy=-1), legs=jump_legs(lift=2, plate_dy=-1, toe='down'), airborne=True))
    # 7-8: falling — legs reach down for the ground, the hat still a dot above the head
    f.append(pose('fall', ms=80, shift=(0, -10), hat=(0, -2), pauldron_l=(0, -1), pauldron_r=(0, -1),
                  **arms(1, -1, dy=-1), legs=jump_legs(lift=0, toe='down'), airborne=True))
    f.append(pose('reach', ms=60, shift=(0, -4), hat=(0, -1), **arms(1, -1, dy=-1),
                  legs=jump_legs(lift=-1, toe='out'), airborne=True))
    # 9-10: landing — squash, the hat thumps down onto the head, dust bursts out and settles
    f.append(pose('land', ms=110, body=(0, 3), head=(0, 4), hat=(0, 4), pauldron_l=(0, 5), pauldron_r=(0, 5),
                  **arms(1, 1, by=3), legs=jump_legs(body_dy=3, spread=1, plate_out=1),
                  fx_ground=[dust(PUFF_L, 4, 25)]))
    f.append(pose('recover', ms=100, body=(0, 1), head=(0, 1), hat=(0, 2), pauldron_l=(0, 2), pauldron_r=(0, 2),
                  **arms(0, 0, by=1), legs=jump_legs(body_dy=1, spread=1), fx_ground=[dust(PUFF_S, 1, 28)]))
    # 11: back to the stance (held, so the loop breathes before the next jump)
    f.append(pose('stand', ms=320, legs=legs({}, {}), fx_ground=[dust(PUFF_FADE, -1, 30)]))
    return f



# ------------------------------------------------------------------ attack: a lunging straight with the near (right) arm
# The punching arm, drawn by hand: a 3-dot sleeve coming out from under the right pauldron, a big fist with a white top
# light and a grey shadow, and a cuff line where sleeve meets fist. Base coordinates (body offset added per frame).
PUNCH = Grid.from_text("""
...........####..
##########.dddd#.
hhhhhhhhhh#daaaa#
bbbbbbbbbb#aaaaa#
bbbbbbbbbb#aaaac#
##########.cccc#.
...........####..
""", x0=24, y0=28).over(Grid({(34, 29): '#', (34, 33): '#'}))
# Cocked back: the fist pulled in front of the belt, the sleeve running back up under the pauldron.
WINDUP = Grid.from_text("""
.###.....
#dda#####
#aaa#bbb#
#acc#bbb#
.###.###.
""", x0=13, y0=33)
# Speed streaks trailing the arm (just right of the pauldron, above and below the sleeve) and the impact burst in
# front of the fist (base palette; no outline — light, not matter).
STREAKS = Grid.from_text("""
.dddd
.....
.....
.....
.....
.....
aaaaa
.....
..ccc
""", x0=29, y0=28)
SPARK = Grid.from_text("""
....d....
.d..d..d.
..d.j.d..
...jej...
ddjeeejdd
...jej...
..d.j.d..
.d..d..d.
....d....
""", x0=41, y0=27)
SPARK_FADE = Grid.from_text("""
d.......d
.........
....j....
...j.j...
.j.....j.
...j.j...
....j....
.........
d.......d
""", x0=42, y0=27)
# Lens flash: the blue lens brightens one step (blue -> light blue -> white) for the strike.
HEAD_FLASH = Grid({k: {'e': 'j', 'j': 'd'}.get(c, c) for k, c in HEAD.dots.items()})


def stance(body_dx, body_dy, l_foot, r_foot, r_lift=0, l_lift=0):
    return legs(dict(foot_dx=l_foot, lift=l_lift, plate_dx=body_dx, toe='fwd', body_dy=body_dy),
                dict(foot_dx=r_foot, lift=r_lift, plate_dx=body_dx, toe='fwd', body_dy=body_dy))


def attack():
    f = []
    # 1: guard — weight drops a dot, the front (right) foot slides forward, fist comes up a little
    f.append(pose('guard', ms=110, body=(0, 1), hat=(0, 1), arm_r=swing(ARM_R, -1, 0).shifted(0, 0),
                  arm_l=swing(ARM_L, 1, 1), legs=stance(0, 1, -1, 2)))
    # 2: wind-up — lean back two dots, fist cocked in front of the belt, the hat drifts less than the head
    f.append(pose('wind-up', ms=150, body=(-2, 1), head=(-2, 1), hat=(-1, 1), pauldron_l=(-2, 1), pauldron_r=(-3, 1),
                  arm_r=WINDUP.shifted(-2, 1), arm_l=swing(ARM_L, 1, 1, -2), legs=stance(-2, 1, -1, 2)))
    # 3: strike — lunge three dots, the front foot steps in, the arm shoots out, lens flashes, streaks trail
    f.append(pose('strike', ms=60, body=(3, 0), head=(3, 0), hat=(1, 0), pauldron_l=(2, 0), pauldron_r=(4, 0),
                  head_grid=HEAD_FLASH, arm_r=PUNCH.shifted(3, 0), arm_l=swing(ARM_L, -1, 0, 3),
                  legs=stance(3, 0, -1, 5), fx_front=[STREAKS.shifted(3, 0)]))
    # 4: impact — the burst at the knuckles, the hat catches up
    f.append(pose('impact', ms=90, body=(3, 0), head=(3, 0), hat=(3, 0), pauldron_l=(3, 0), pauldron_r=(4, 0),
                  head_grid=HEAD_FLASH, arm_r=PUNCH.shifted(3, 0), arm_l=swing(ARM_L, -1, 0, 3),
                  legs=stance(3, 0, -1, 5), fx_front=[SPARK.shifted(3, 0)]))
    # 5: follow-through — the burst opens into a ring and fades, the hat overshoots a dot
    f.append(pose('follow', ms=100, body=(3, 0), head=(3, 0), hat=(4, 0), pauldron_l=(3, 0), pauldron_r=(4, 0),
                  arm_r=PUNCH.shifted(3, 0), arm_l=swing(ARM_L, -1, 0, 3),
                  legs=stance(3, 0, -1, 5), fx_front=[SPARK_FADE.shifted(3, 0)]))
    # 6: pull back — half retracted, weight settling, front foot slides back
    f.append(pose('retract', ms=100, body=(1, 1), head=(1, 1), hat=(2, 1), pauldron_l=(1, 1), pauldron_r=(2, 1),
                  arm_r=PUNCH.shifted(-3, 1), arm_l=swing(ARM_L, 0, 1, 1), legs=stance(1, 1, -1, 3)))
    # 7: back to guard, 8: stand (held)
    f.append(pose('guard', ms=110, body=(0, 1), hat=(0, 1), arm_r=swing(ARM_R, -1, 1),
                  arm_l=swing(ARM_L, 1, 1), legs=stance(0, 1, -1, 2)))
    f.append(pose('stand', ms=300, legs=legs({}, {})))
    return f


ANIMS = {'walk': walk, 'jump': jump, 'attack': attack}
