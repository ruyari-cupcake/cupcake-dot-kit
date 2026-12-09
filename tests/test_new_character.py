"""A new sprite uses only Character data: exercise the real build and reopen every asset."""
import importlib
from dataclasses import replace
import json
from pathlib import Path
import sys

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def build_api():
    # The pre-split builder can be imported for RED; fail on behavior, not a missing package import.
    from tools import build
    assert callable(getattr(build, 'build', None)), 'build must accept explicit characters and an output directory'
    return build.build


def read_data(folder):
    text = (folder / 'data.js').read_text(encoding='utf-8')
    assert text.startswith('window.DOT_DATA = ') and text.endswith(';\n')
    return json.loads(text[len('window.DOT_DATA = '):-2])


@pytest.fixture
def tiny(tmp_path):
    build_api()
    from dotkit import Anim, Canvas, Character, Frame, Grid, Layer, load_base

    folder = tmp_path / 'tiny'
    folder.mkdir()
    rows = ['..##..', '.#aa#.', '#aaaa#', '#abba#', '.#aa#.', '..##..']
    base = folder / 'base.txt'
    base.write_text('# palette: letter hex name\n# # #010203 outline\n# a #33cc66 fill\n'
                    '# b #f04090 accent\n# grid 6x6\n' + '\n'.join(rows) + '\n', encoding='utf-8')
    palette, loaded = load_base(base)
    assert loaded == rows
    top = Grid.from_text('\n'.join(rows[:3]))
    bottom = Grid.from_text('\n'.join(rows[3:]), y0=3)
    canvas = Canvas(w=14, h=14, origin=(4, 4), sole_y=5)

    def wave():
        return [Frame('open', [Layer(top), Layer(bottom)], ms=90),
                Frame('blink', [Layer(top.over(Grid({(2, 1): 'b'}))), Layer(bottom)], ms=170)]

    source = folder / 'source.png'
    Image.new('RGB', (6, 6), (65, 20, 100)).save(source)
    character = Character(id='tiny', title='Tiny sprite', note='Independent palette and canvas', folder=folder,
                          base_path=base, source_path=source, canvas=canvas, palette=palette, rows=rows,
                          parts={'top': top, 'bottom': bottom}, draw_order=['top', 'bottom'],
                          anims=[Anim(id='wave', title='Wave', note='Two redrawn frames', make=wave, stage_speed=2)],
                          next_up=['rest'], extract={})
    return character


def test_new_character_builds_and_assets_round_trip(tiny, tmp_path):
    build = build_api()
    output = tmp_path / 'output'
    repo_dist_before = {p.relative_to(ROOT / 'dist'): p.read_bytes() for p in (ROOT / 'dist').rglob('*') if p.is_file()}
    repo_characters_before = sorted(str(p.relative_to(ROOT / 'characters')) for p in (ROOT / 'characters').rglob('*')
                                    if '__pycache__' not in p.parts)
    build(characters=[tiny], output_dir=output)
    data = read_data(output)
    assert set(data) == {'version', 'characters'}
    assert [c['id'] for c in data['characters']] == ['tiny']
    entry = data['characters'][0]
    assert {k: entry[k] for k in ('title', 'note', 'canvas', 'origin', 'groundY', 'palette', 'nextUp')} == {
        'title': 'Tiny sprite', 'note': 'Independent palette and canvas', 'canvas': [14, 14], 'origin': [4, 4],
        'groundY': 9, 'palette': {'#': '#010203', 'a': '#33cc66', 'b': '#f04090'}, 'nextUp': ['rest']}
    assert entry['base']['w'] == entry['base']['h'] == 6
    assert 'post' not in entry['base']
    anim, = entry['anims']
    assert (anim['id'], anim['title'], anim['note'], anim['stageSpeed']) == ('wave', 'Wave', 'Two redrawn frames', 2)
    assert anim['crop'] == [2, 2, 10, 11]
    assert [(f['name'], f['ms'], f['changed']) for f in anim['frames']] == [('open', 90, 1), ('blink', 170, 1)]

    def asset(url):
        path, stamp = url.split('?v=')
        assert stamp == data['version']
        assert path.startswith('sprites/tiny/')
        return output / path

    colours = {'#': (1, 2, 3, 255), 'a': (51, 204, 102, 255), 'b': (240, 64, 144, 255), '.': (0, 0, 0, 0)}
    expected = []
    for index in range(2):
        pixels = [(0, 0, 0, 0)] * (14 * 14)
        for y, row in enumerate(tiny.rows):
            for x, letter in enumerate(row):
                pixels[(y + 4) * 14 + x + 4] = colours[letter]
        if index:
            pixels[(1 + 4) * 14 + 2 + 4] = colours['b']
        expected.append(pixels)
        with Image.open(asset(anim['frames'][index]['src'])) as image:
            assert image.size == (14, 14)
            assert list(image.convert('RGBA').getdata()) == pixels
    for key, scale in (('sheet', 1), ('sheetBig', 6)):
        with Image.open(asset(anim[key])) as image:
            assert image.size == (28 * scale, 14 * scale)
            pixels = image.convert('RGBA')
            for y in range(image.height):
                for x in range(image.width):
                    frame = x // (14 * scale)
                    assert pixels.getpixel((x, y)) == expected[frame][(y // scale) * 14 + (x // scale) % 14]
    with Image.open(asset(anim['gif'])) as image:
        assert image.n_frames == 2
        assert image.size == (84, 84)
        assert image.info['loop'] == 0
        for index, ms in enumerate((90, 170)):
            image.seek(index)
            assert image.info['duration'] == ms
            pixels = image.convert('RGB')
            for y in range(84):
                for x in range(84):
                    rgba = expected[index][(y // 6) * 14 + x // 6]
                    assert pixels.getpixel((x, y)) == (rgba[:3] if rgba[3] else (32, 32, 32))
    with Image.open(asset(entry['base']['src'])) as image:
        assert list(image.convert('RGBA').getdata()) == [colours[c] for row in tiny.rows for c in row]
    assert asset(entry['base']['source']).read_bytes() == tiny.source_path.read_bytes()
    assert repo_dist_before == {p.relative_to(ROOT / 'dist'): p.read_bytes() for p in (ROOT / 'dist').rglob('*') if p.is_file()}
    assert repo_characters_before == sorted(str(p.relative_to(ROOT / 'characters')) for p in (ROOT / 'characters').rglob('*')
                                           if '__pycache__' not in p.parts)


def test_registry_build_is_complete(tmp_path):
    build = build_api()
    from characters import REGISTRY
    output = tmp_path / 'all'
    build(characters=REGISTRY, output_dir=output)
    entries = read_data(output)['characters']
    assert [entry['id'] for entry in entries] == [character.id for character in REGISTRY]
    for character, entry in zip(REGISTRY, entries):
        assert [anim['id'] for anim in entry['anims']] == [anim.id for anim in character.anims]
        for anim, rendered in zip(character.anims, entry['anims']):
            frames = anim.make()
            assert len(rendered['frames']) == len(frames)
            assert [(f['name'], f['ms']) for f in rendered['frames']] == [(f.name, f.ms) for f in frames]
            for frame in rendered['frames']:
                assert (output / frame['src'].split('?')[0]).is_file()


def test_registry_discovers_packages_in_id_order(tiny, tmp_path, monkeypatch):
    import characters
    packages = tmp_path / 'packages'
    packages.mkdir()
    # Add only folders; the shared discovery code must find them without a hand-maintained id list.
    for name in ('z_fixture', 'a_fixture'):
        folder = packages / name
        folder.mkdir()
        (folder / '__init__.py').write_text(
            f'from dataclasses import replace\nfrom characters import _test_character\n'
            f'CHARACTER = replace(_test_character, id={name!r})\n', encoding='utf-8')
    monkeypatch.setattr(characters, '__path__', [str(packages)])
    monkeypatch.setattr(characters, '_test_character', tiny, raising=False)
    importlib.invalidate_caches()
    try:
        discovered = characters.discover()
        assert [character.id for character in discovered] == ['a_fixture', 'z_fixture']
        assert all(character.palette == tiny.palette for character in discovered)
    finally:
        for name in ('a_fixture', 'z_fixture'):
            sys.modules.pop('characters.' + name, None)


def test_characters_with_shared_anim_ids_keep_their_own_state(tiny, tmp_path):
    from characters import REGISTRY
    build = build_api()
    reference = REGISTRY[0]
    # Shared motion names are normal; neither asset paths nor the active palette may leak between sprites.
    tiny.anims = [replace(tiny.anims[0], id=reference.anims[0].id)]
    characters = [tiny, reference]
    expected_entries = []
    expected_assets = {}
    for character in characters:
        output = tmp_path / ('alone-' + character.id)
        build(characters=[character], output_dir=output)
        expected_entries.extend(read_data(output)['characters'])
        expected_assets.update({path.relative_to(output): path.read_bytes()
                                for path in (output / 'sprites').rglob('*') if path.is_file()})
    together = tmp_path / 'together'
    build(characters=characters, output_dir=together)
    assert read_data(together)['characters'] == expected_entries
    actual_assets = {path.relative_to(together): path.read_bytes()
                     for path in (together / 'sprites').rglob('*') if path.is_file()}
    assert actual_assets == expected_assets


def test_build_stops_on_bad_character_parts(tiny, tmp_path):
    from dotkit import Grid
    tiny.parts['top'] = Grid()
    with pytest.raises(SystemExit, match='parts do not recompose the base'):
        build_api()(characters=[tiny], output_dir=tmp_path / 'bad-parts')


def test_build_stops_on_bad_frame(tiny, tmp_path):
    from dotkit import Anim
    make = tiny.anims[0].make

    def invalid():
        frames = make()
        frames[1].patch = {(6, 5): 'Z'}
        return frames

    tiny.anims = [Anim('bad', 'Bad', 'Bad colour', invalid, 0)]
    with pytest.raises(SystemExit, match='build stopped: .* frame problems'):
        build_api()(characters=[tiny], output_dir=tmp_path / 'bad-frame')
