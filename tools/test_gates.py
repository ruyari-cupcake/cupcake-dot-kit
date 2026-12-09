"""The build gates must actually fire: each test feeds validate() a deliberately broken frame and expects the problem
to be reported (a gate that passes everything would make every green build meaningless). Run: python3 -m pytest tools"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from anims import ANIMS                                   # noqa: E402
from dotkit import CANVAS_ORIGIN, GROUND_Y, Frame, Layer, validate   # noqa: E402
from limbs import legs                                    # noqa: E402
from pose import pose                                     # noqa: E402
import check_base                                         # noqa: E402


def stand(name='stand', **kw):
    return pose(name, legs=legs({}, {}), **kw)


def test_parts_recompose_the_master_grid():
    check_base.main()     # raises SystemExit on any differing dot


def test_shipped_animations_pass():
    for name, make in ANIMS.items():
        problems, _ = validate(name, make())
        assert problems == [], (name, problems)


def test_off_palette_colour_is_caught():
    bad = stand('bad')
    bad.patch = {(CANVAS_ORIGIN[0] + 15, CANVAS_ORIGIN[1] + 20): 'Z'}
    problems, _ = validate('t', [stand(), bad])
    assert any('outside the palette' in p for p in problems)


def test_floating_soles_are_caught_on_a_grounded_frame():
    lifted = pose('lifted', shift=(0, -3), legs=legs({}, {}))      # airborne=False but 3 dots up
    problems, _ = validate('t', [stand(), lifted])
    assert any(f'ground is {GROUND_Y}' in p for p in problems)


def test_airborne_frame_may_leave_the_ground():
    up = pose('up', shift=(0, -3), legs=legs({}, {}), airborne=True)
    problems, _ = validate('t', [stand(), up])
    assert not any('ground is' in p for p in problems)


def test_pure_shift_is_caught():
    a = stand('a')
    b = Frame('b', [Layer(layer.grid, layer.dx + 2, layer.dy) for layer in stand().layers])   # same art, moved
    problems, _ = validate('t', [a, b])
    assert any('only a shifted copy' in p for p in problems)


def test_identical_frames_are_caught():
    problems, _ = validate('t', [stand('a'), stand('b')])
    assert any('identical' in p for p in problems)


def test_clipped_art_is_caught():
    edge = pose('edge', shift=(-CANVAS_ORIGIN[0], 0), legs=legs({}, {}))   # hat brim reaches canvas column 0
    problems, _ = validate('t', [stand(), edge])
    assert any('canvas edge' in p for p in problems)
