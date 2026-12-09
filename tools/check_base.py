"""Gate: the parts, composed at rest, reproduce the master grid exactly."""
import sys

from dotkit import BASE, Grid, base_grid
from parts import BASE_PARTS, DRAW_ORDER


def compose_rest():
    acc = Grid()
    for name in DRAW_ORDER:
        acc = acc.over(BASE_PARTS[name])
    return acc


def main():
    want = base_grid().dots
    got = compose_rest().dots
    diff = sorted(set(want) ^ set(got)) + sorted(k for k in set(want) & set(got) if want[k] != got[k])
    if diff:
        for (x, y) in diff[:40]:
            print(f'  x{x} y{y}: base {want.get((x, y), ".")} composed {got.get((x, y), ".")}')
        sys.exit(f'parts do not recompose the base: {len(diff)} dots differ')
    print(f'ok: {len(DRAW_ORDER)} parts recompose the {len(BASE[0])}x{len(BASE)} base grid dot for dot ({len(want)} dots)')


if __name__ == '__main__':
    main()
