"""Build dist/: per-frame PNGs (1 dot = 1 px), sprite sheets, scaled GIFs, data.js for the viewer, the site files.

Gates (any failure stops the build): the parts recompose the base grid; every animation passes dotkit.validate;
every GIF re-reads with only palette colours.
Usage: python3 tools/build.py [--char ID]
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from characters import REGISTRY                      # noqa: E402
from dotkit import changed_dots, rows_to_image, save_gif, upscale, validate  # noqa: E402
from tools import check_base                        # noqa: E402

DIST = ROOT / 'dist'
SITE = ROOT / 'site'
GIF_SCALE = 6
CROP_MARGIN = 2
GIF_BG = (0x20, 0x20, 0x20)      # the drawing app's canvas grey from the post


def git_version():
    try:
        sha = subprocess.check_output(['git', '-C', ROOT, 'rev-parse', '--short', 'HEAD'], text=True,
                                      stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.run(['git', '-C', ROOT, 'diff', '--quiet', 'HEAD', '--',
                                'dotkit', 'characters', 'tools', 'site', 'tests'], check=False).returncode != 0
        return sha + ('-dirty' if dirty else '')
    except Exception:
        return 'unknown'


def render_animations(character):
    animations, failures = [], []
    for anim in character.anims:
        frames = anim.make()
        problems, rendered = validate(anim.id, frames, character.canvas, character.palette)
        failures += problems
        animations.append((anim, frames, rendered))
    if failures:
        for problem in failures:
            print('  ', problem)
        sys.exit(f'build stopped: {len(failures)} frame problems')
    return animations


def export_animation(character, anim, frames, rendered, output_dir):
    canvas = character.canvas
    name = anim.id
    relative = f'sprites/{character.id}'
    sprites = output_dir / relative
    folder = sprites / name
    folder.mkdir(parents=True)
    sheet = Image.new('RGBA', (canvas.w * len(frames), canvas.h), (0, 0, 0, 0))
    entries = []
    for k, (frame, rows) in enumerate(zip(frames, rendered)):
        image = rows_to_image(rows, character.palette)
        filename = f'{name}-{k + 1:02d}.png'
        image.save(folder / filename)
        sheet.paste(image, (canvas.w * k, 0))
        entries.append({'name': frame.name, 'ms': frame.ms, 'src': f'{relative}/{name}/{filename}',
                        'changed': changed_dots(rendered[k - 1], rows)})
    sheet.save(sprites / f'{name}-sheet.png')
    upscale(sheet, GIF_SCALE).save(sprites / f'{name}-sheet-x{GIF_SCALE}.png')
    save_gif(rendered, [frame.ms for frame in frames], sprites / f'{name}-x{GIF_SCALE}.gif',
             GIF_SCALE, GIF_BG, character.palette)
    # one crop box per animation (union of all its frames + 2 dots, ground line included) so the player and the
    # thumbnails frame the character the same way on every frame
    pts = [(x, y) for rows in rendered for y, row in enumerate(rows) for x, colour in enumerate(row) if colour != '.']
    x0 = max(0, min(p[0] for p in pts) - CROP_MARGIN)
    x1 = min(canvas.w, max(p[0] for p in pts) + 1 + CROP_MARGIN)
    y0 = max(0, min(p[1] for p in pts) - CROP_MARGIN)
    y1 = min(canvas.h, max(max(p[1] for p in pts) + 1, canvas.ground_y + 2) + CROP_MARGIN)
    print(f'{name}: {len(frames)} frames, {sum(frame.ms for frame in frames)} ms per loop')
    return {'id': name, 'title': anim.title, 'note': anim.note, 'frames': entries,
            'crop': [x0, y0, x1 - x0, y1 - y0],
            'sheet': f'{relative}/{name}-sheet.png', 'gif': f'{relative}/{name}-x{GIF_SCALE}.gif',
            'sheetBig': f'{relative}/{name}-sheet-x{GIF_SCALE}.png', 'stageSpeed': anim.stage_speed}


def export_character(character, animations, output_dir, stamp):
    canvas = character.canvas
    relative = f'sprites/{character.id}'
    sprites = output_dir / relative
    sprites.mkdir(parents=True)
    data = {'id': character.id, 'title': character.title, 'note': character.note,
            'canvas': [canvas.w, canvas.h], 'origin': list(canvas.origin), 'groundY': canvas.ground_y,
            'palette': {key: '#%02x%02x%02x' % rgb for key, rgb in character.palette.items()},
            'anims': [], 'nextUp': character.next_up,
            'base': {'w': len(character.rows[0]), 'h': len(character.rows),
                     'src': f'{relative}/base.png', 'source': f'{relative}/source.png'}}
    for anim, frames, rendered in animations:
        data['anims'].append(export_animation(character, anim, frames, rendered, output_dir))
    # the master grid and the source image, for side-by-side reference
    rows_to_image(character.rows, character.palette).save(sprites / 'base.png')
    shutil.copy(character.source_path, sprites / 'source.png')
    # Cache stamp: sheets/GIFs/scripts keep fixed names, so every URL carries the build version — a browser can never
    # pair a new data.js with an old cached sheet after the next batch of frames.
    for anim in data['anims']:
        for key in ('sheet', 'gif', 'sheetBig'):
            anim[key] += stamp
        for frame in anim['frames']:
            frame['src'] += stamp
    for key in ('src', 'source'):
        data['base'][key] += stamp
    return data


def copy_site(output_dir, stamp):
    for source in SITE.iterdir():
        if source.name == 'index.html':
            html = source.read_text(encoding='utf-8')
            for asset in ('style.css', 'data.js', 'viewer.js'):
                if html.count(f'"{asset}"') != 1:
                    sys.exit(f'index.html must reference {asset} exactly once')
                html = html.replace(f'"{asset}"', f'"{asset}{stamp}"')
            (output_dir / source.name).write_text(html, encoding='utf-8')
        else:
            shutil.copy(source, output_dir / source.name)


def build(characters=None, output_dir=DIST):
    """The CLI and tests share this entry point; all sprite state and the destination are explicit inputs."""
    characters = list(REGISTRY if characters is None else characters)
    output_dir = Path(output_dir)
    check_base.main(characters)
    # Finish the gates before writing images: an unknown palette letter must report a frame problem, not an encoder error.
    rendered = [(character, render_animations(character)) for character in characters]
    if output_dir.is_dir():
        shutil.rmtree(output_dir)
    (output_dir / 'sprites').mkdir(parents=True)
    version = git_version()
    stamp = '?v=' + version
    data = {'version': version,
            'characters': [export_character(character, animations, output_dir, stamp)
                           for character, animations in rendered]}
    copy_site(output_dir, stamp)
    (output_dir / 'data.js').write_text('window.DOT_DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n', encoding='utf-8')
    (output_dir / 'version.txt').write_text(version + '\n', encoding='utf-8')
    print('dist ready', version)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--char', choices=[character.id for character in REGISTRY])
    args = parser.parse_args()
    build([character for character in REGISTRY if character.id == args.char] if args.char else None)


if __name__ == '__main__':
    main()
