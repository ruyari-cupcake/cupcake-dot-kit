"""Gate: the parts, composed at rest, reproduce the master grid exactly."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from characters import REGISTRY           # noqa: E402
from dotkit import Grid, base_grid        # noqa: E402


def compose_rest(character):
    acc = Grid()
    for name in character.draw_order:
        acc = acc.over(character.parts[name])
    return acc


def check(character):
    want = base_grid(character.rows).dots
    got = compose_rest(character).dots
    diff = sorted(set(want) ^ set(got)) + sorted(k for k in set(want) & set(got) if want[k] != got[k])
    if diff:
        for (x, y) in diff[:40]:
            print(f'  x{x} y{y}: base {want.get((x, y), ".")} composed {got.get((x, y), ".")}')
        sys.exit(f'parts do not recompose the base: {len(diff)} dots differ')
    print(f'ok: {len(character.draw_order)} parts recompose the {len(character.rows[0])}x{len(character.rows)} '
          f'base grid dot for dot ({len(want)} dots)')


def main(characters=None):
    for character in REGISTRY if characters is None else characters:
        check(character)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--char', choices=[character.id for character in REGISTRY])
    args = parser.parse_args()
    main([character for character in REGISTRY if character.id == args.char] if args.char else None)
