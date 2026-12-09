"""Assemble one frame from part offsets, drawn limbs and effects."""
from dotkit import Frame, Grid, Layer
from .parts import ARM_L, ARM_R, HAT, HEAD, PAULDRON_L, PAULDRON_R, TORSO

NECK_X = (12, 16)       # neck columns (outline, 3 fill, outline)
HEAD_BOTTOM_Y = 25      # last head row in the base
TORSO_TOP_Y = 28        # torso's top outline row in the base


def neck(head_dx, head_dy, body_dy):
    """Outline row under the head, then '#bbb#' rows down to the torso's top outline (none if the head sits low)."""
    dots = {}
    top = HEAD_BOTTOM_Y + 1 + head_dy
    bottom = TORSO_TOP_Y - 1 + body_dy
    a, b = NECK_X[0] + head_dx, NECK_X[1] + head_dx
    for x in range(a, b + 1):
        dots[(x, top)] = '#'
    for y in range(top + 1, bottom + 1):
        dots[(a, y)] = '#'
        dots[(b, y)] = '#'
        for x in range(a + 1, b):
            dots[(x, y)] = 'b'
    return Grid(dots)


def pose(name, ms=100, shift=(0, 0), body=(0, 0), head=None, hat=None, pauldron_l=None, pauldron_r=None,
         arm_l=None, arm_r=None, legs=None, head_grid=None, hat_grid=None, fx_back=(), fx_front=(), fx_mid=(),
         fx_ground=(), patch=None, airborne=False, note=''):
    """Offsets are relative to the base; head/hat/pauldrons default to the body offset. `shift` moves everything
    (the jump height, the lunge). arm_* / legs are Grids already drawn in base coordinates (they get `shift` only).
    fx_ground: effects that stay on the ground (dust) — drawn first and never shifted."""
    sx, sy = shift
    bx, by = body
    hx, hy = head if head is not None else body
    tx, ty = hat if hat is not None else (hx, hy)
    plx, ply = pauldron_l if pauldron_l is not None else body
    prx, pry = pauldron_r if pauldron_r is not None else body
    layers = [Layer(g, 0, 0) for g in fx_ground]
    layers += [Layer(g, sx, sy) for g in fx_back]
    # the left arm is the far one: behind the legs and torso, so a forward swing passes behind the hip
    layers.append(Layer(arm_l if arm_l is not None else ARM_L.shifted(bx, by), sx, sy))
    layers.append(Layer(legs, sx, sy))
    layers.append(Layer(TORSO, bx + sx, by + sy))
    layers += [Layer(g, sx, sy) for g in fx_mid]
    layers.append(Layer(arm_r if arm_r is not None else ARM_R.shifted(bx, by), sx, sy))
    layers.append(Layer(neck(hx, hy, by), sx, sy))
    layers.append(Layer(head_grid or HEAD, hx + sx, hy + sy))
    layers.append(Layer(hat_grid or HAT, tx + sx, ty + sy))
    layers.append(Layer(PAULDRON_L, plx + sx, ply + sy))
    layers.append(Layer(PAULDRON_R, prx + sx, pry + sy))
    layers += [Layer(g, sx, sy) for g in fx_front]
    return Frame(name=name, layers=layers, ms=ms, patch=patch or {}, airborne=airborne, note=note)
