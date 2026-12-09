"""The master sprite, its measured extraction settings and hand-authored motions."""
import json
from pathlib import Path

from dotkit import Anim, Canvas, Character, load_base

FOLDER = Path(__file__).resolve().parent
BASE_PATH = FOLDER / 'base.txt'
PALETTE, ROWS = load_base(BASE_PATH)

# Parts read the loaded master grid above; only this package assembles character-specific inputs.
from .parts import BASE_PARTS, DRAW_ORDER   # noqa: E402
from .anims import attack, jump, walk       # noqa: E402

CHARACTER = Character(
    id='myobi', title='묘비 부대', note='원본 도트를 바탕으로 프레임마다 그린 점프·공격·걷기',
    folder=FOLDER, base_path=BASE_PATH, source_path=FOLDER / 'source.png',
    # The original sole gate inspects canvas columns [16, 58), separate from far-right effects.
    canvas=Canvas(80, 76, (22, 24), 48, ground_span=(16, 58)),
    palette=PALETTE, rows=ROWS, parts=BASE_PARTS, draw_order=DRAW_ORDER,
    anims=[  # 점프, 공격, 걷기 순서
        Anim('jump', '점프', '웅크려 모으기 → 도약(먼지) → 정점에서 모자가 살짝 뜸 → 낙하 → 착지 찌그러짐(먼지) → 회복', jump, 0),
        Anim('attack', '공격', '가드 → 뒤로 젖혀 주먹 장전 → 앞발 내딛으며 스트레이트(렌즈 번쩍) → 타격 섬광 → 잔광 → 회수', attack, 0),
        Anim('walk', '걷기', '오른발 착지 → 내려앉기 → 교차 → 올라서기 → 왼발로 반복 (뒷다리는 한 톤 어둡게)', walk, 1),
    ],
    next_up=['주저앉기', '한쪽 무릎 꿇기', '넘어지기', '죽기'],
    extract=json.loads((FOLDER / 'extract.json').read_text(encoding='utf-8')),
)
