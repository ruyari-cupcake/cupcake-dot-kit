"""Build dist/: per-frame PNGs (1 dot = 1 px), sprite sheets, scaled GIFs, data.js for the viewer, the site files.

Gates (any failure stops the build): the parts recompose the base grid; every animation passes dotkit.validate;
every GIF re-reads with only palette colours.
Usage: python3 tools/build.py
"""
import json
import os
import shutil
import subprocess
import sys

from PIL import Image

import check_base
from anims import ANIMS
from dotkit import (BASE, CANVAS_H, CANVAS_ORIGIN, CANVAS_W, GROUND_Y, PALETTE, ROOT, changed_dots, rows_to_image,
                    save_gif, upscale, validate)

DIST = os.path.join(ROOT, 'dist')
SITE = os.path.join(ROOT, 'site')
GIF_SCALE = 6
CROP_MARGIN = 2
GIF_BG = (0x20, 0x20, 0x20)      # the drawing app's canvas grey from the post
ORDER = ['jump', 'attack', 'walk']   # 점프, 공격, 걷기 순서
TITLES = {'jump': '점프', 'attack': '공격', 'walk': '걷기'}
NOTES = {
    'jump': '웅크려 모으기 → 도약(먼지) → 정점에서 모자가 살짝 뜸 → 낙하 → 착지 찌그러짐(먼지) → 회복',
    'attack': '가드 → 뒤로 젖혀 주먹 장전 → 앞발 내딛으며 스트레이트(렌즈 번쩍) → 타격 섬광 → 잔광 → 회수',
    'walk': '오른발 착지 → 내려앉기 → 교차 → 올라서기 → 왼발로 반복 (뒷다리는 한 톤 어둡게)',
}
NEXT_UP = ['주저앉기', '한쪽 무릎 꿇기', '넘어지기', '죽기']


def git_version():
    try:
        sha = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True,
                                      stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.run(['git', '-C', ROOT, 'diff', '--quiet', 'HEAD', '--', 'art', 'tools', 'site'],
                               check=False).returncode != 0
        return sha + ('-dirty' if dirty else '')
    except Exception:
        return 'unknown'


def main():
    check_base.main()
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(os.path.join(DIST, 'sprites'))
    data = {'canvas': [CANVAS_W, CANVAS_H], 'origin': list(CANVAS_ORIGIN), 'groundY': GROUND_Y,
            'palette': {k: '#%02x%02x%02x' % v for k, v in PALETTE.items()}, 'anims': [], 'nextUp': NEXT_UP,
            'base': {'w': len(BASE[0]), 'h': len(BASE), 'src': 'sprites/base.png', 'post': 'sprites/post.png'}}
    failures = []
    for name in ORDER:
        frames = ANIMS[name]()
        problems, rendered = validate(name, frames)
        failures += problems
        folder = os.path.join(DIST, 'sprites', name)
        os.makedirs(folder)
        sheet = Image.new('RGBA', (CANVAS_W * len(frames), CANVAS_H), (0, 0, 0, 0))
        entries = []
        for k, (f, rows) in enumerate(zip(frames, rendered)):
            im = rows_to_image(rows)
            fn = f'{name}-{k + 1:02d}.png'
            im.save(os.path.join(folder, fn))
            sheet.paste(im, (CANVAS_W * k, 0))
            entries.append({'name': f.name, 'ms': f.ms, 'src': f'sprites/{name}/{fn}',
                            'changed': changed_dots(rendered[k - 1], rows)})
        sheet.save(os.path.join(DIST, 'sprites', f'{name}-sheet.png'))
        upscale(sheet, GIF_SCALE).save(os.path.join(DIST, 'sprites', f'{name}-sheet-x{GIF_SCALE}.png'))
        save_gif(rendered, [f.ms for f in frames], os.path.join(DIST, 'sprites', f'{name}-x{GIF_SCALE}.gif'),
                 GIF_SCALE, GIF_BG)
        # one crop box per animation (union of all its frames + 2 dots, ground line included) so the player and the
        # thumbnails frame the character the same way on every frame
        pts = [(x, y) for rows in rendered for y, r in enumerate(rows) for x, c in enumerate(r) if c != '.']
        x0 = max(0, min(p[0] for p in pts) - CROP_MARGIN)
        x1 = min(CANVAS_W, max(p[0] for p in pts) + 1 + CROP_MARGIN)
        y0 = max(0, min(p[1] for p in pts) - CROP_MARGIN)
        y1 = min(CANVAS_H, max(max(p[1] for p in pts) + 1, GROUND_Y + 2) + CROP_MARGIN)
        data['anims'].append({'id': name, 'title': TITLES[name], 'note': NOTES[name], 'frames': entries,
                              'crop': [x0, y0, x1 - x0, y1 - y0],
                              'sheet': f'sprites/{name}-sheet.png', 'gif': f'sprites/{name}-x{GIF_SCALE}.gif',
                              'sheetBig': f'sprites/{name}-sheet-x{GIF_SCALE}.png',
                              'stageSpeed': 1 if name == 'walk' else 0})
        print(f'{name}: {len(frames)} frames, {sum(f.ms for f in frames)} ms per loop')
    if failures:
        for p in failures:
            print('  ', p)
        sys.exit(f'build stopped: {len(failures)} frame problems')
    # the master grid and the posted image, for side-by-side reference
    rows = [r + '.' * 0 for r in BASE]
    rows_to_image(rows).save(os.path.join(DIST, 'sprites', 'base.png'))
    shutil.copy(os.path.join(ROOT, 'art', 'source', 'source.png'), os.path.join(DIST, 'sprites', 'post.png'))
    data['version'] = git_version()
    # Cache stamp: sheets/GIFs/scripts keep fixed names, so every URL carries the build version — a browser can never
    # pair a new data.js with an old cached sheet after the next batch of frames.
    stamp = '?v=' + data['version']
    for a in data['anims']:
        for key in ('sheet', 'gif', 'sheetBig'):
            a[key] += stamp
        for f in a['frames']:
            f['src'] += stamp
    data['base']['src'] += stamp
    data['base']['post'] += stamp
    for fn in os.listdir(SITE):
        if fn == 'index.html':
            with open(os.path.join(SITE, fn), encoding='utf-8') as src:
                html = src.read()
            for asset in ('style.css', 'data.js', 'viewer.js'):
                if html.count(f'"{asset}"') != 1:
                    sys.exit(f'index.html must reference {asset} exactly once')
                html = html.replace(f'"{asset}"', f'"{asset}{stamp}"')
            with open(os.path.join(DIST, fn), 'w', encoding='utf-8') as out:
                out.write(html)
        else:
            shutil.copy(os.path.join(SITE, fn), os.path.join(DIST, fn))
    with open(os.path.join(DIST, 'data.js'), 'w', encoding='utf-8') as f:
        f.write('window.DOT_DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n')
    with open(os.path.join(DIST, 'version.txt'), 'w') as f:
        f.write(data['version'] + '\n')
    print('dist ready', data['version'])


if __name__ == '__main__':
    main()
