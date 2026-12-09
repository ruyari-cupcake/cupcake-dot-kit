"""The build gates must actually fire: each test feeds validate() a deliberately broken frame and expects the problem
to be reported (a gate that passes everything would make every green build meaningless). Run: python3 -m pytest tests"""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from characters import REGISTRY                              # noqa: E402
from dotkit import Frame, Layer, validate                    # noqa: E402
from tools import check_base                                # noqa: E402


@pytest.fixture(params=REGISTRY, ids=lambda character: character.id)
def character(request):
    return request.param


def stand(character, name='stand', shift=(0, 0), **kw):
    return Frame(name, [Layer(character.parts[part], *shift) for part in character.draw_order], **kw)


def test_parts_recompose_the_master_grid(character):
    check_base.main([character])     # raises SystemExit on any differing dot


def test_shipped_animations_pass(character):
    for anim in character.anims:
        problems, _ = validate(anim.id, anim.make(), character.canvas, character.palette)
        assert problems == [], (anim.id, problems)


def test_off_palette_colour_is_caught(character):
    bad = stand(character, 'bad')
    x, y = next(iter(character.parts[character.draw_order[0]].dots))
    outside = 'Z'
    while outside in character.palette:
        outside = chr(ord(outside) + 1)
    bad.patch = {(character.canvas.origin[0] + x, character.canvas.origin[1] + y): outside}
    problems, _ = validate('t', [stand(character), bad], character.canvas, character.palette)
    assert any('outside the palette' in p for p in problems)


def test_floating_soles_are_caught_on_a_grounded_frame(character):
    lifted = stand(character, 'lifted', shift=(0, -3))      # airborne=False but 3 dots up
    problems, _ = validate('t', [stand(character), lifted], character.canvas, character.palette)
    assert any(f'ground is {character.canvas.ground_y}' in p for p in problems)


def test_airborne_frame_may_leave_the_ground(character):
    up = stand(character, 'up', shift=(0, -3), airborne=True)
    problems, _ = validate('t', [stand(character), up], character.canvas, character.palette)
    assert not any('ground is' in p for p in problems)


def test_pure_shift_is_caught(character):
    a = stand(character, 'a')
    b = Frame('b', [Layer(layer.grid, layer.dx + 2, layer.dy) for layer in stand(character).layers])   # same art, moved
    problems, _ = validate('t', [a, b], character.canvas, character.palette)
    assert any('only a shifted copy' in p for p in problems)


def test_identical_frames_are_caught(character):
    problems, _ = validate('t', [stand(character, 'a'), stand(character, 'b')], character.canvas, character.palette)
    assert any('identical' in p for p in problems)


def test_clipped_art_is_caught(character):
    left = min(x for part in character.parts.values() for x, _ in part.dots)
    edge = stand(character, 'edge', shift=(-character.canvas.origin[0] - left, 0))   # leftmost dot at canvas column 0
    problems, _ = validate('t', [stand(character), edge], character.canvas, character.palette)
    assert any('canvas edge' in p for p in problems)


def test_wrong_canvas_is_caught(character):
    class ShortFrame(Frame):
        def render_rows(self, canvas):
            return super().render_rows(canvas)[:-1]

    short = ShortFrame('short', stand(character).layers)
    problems, _ = validate('t', [stand(character), short], character.canvas, character.palette)
    assert 't/short: canvas size' in problems


@pytest.mark.parametrize('character', [c for c in REGISTRY if c.canvas.ground_span is not None], ids=lambda c: c.id)
def test_sole_inspection_span_is_preserved(character):
    effect = stand(character, 'effect')
    # The original sole gate excludes far-right outlined effects; moving it must not turn it into a new rule.
    effect.patch = {(character.canvas.w - 2, character.canvas.ground_y + 1): '#'}
    problems, _ = validate('t', [stand(character), effect], character.canvas, character.palette)
    assert problems == []
