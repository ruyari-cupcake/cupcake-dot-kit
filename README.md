# 도트 동작 킷 (Cupcake Dot Kit)

도트 그림 한 장을 받아서 **점 하나하나 그대로** 옮긴 뒤, 점프·공격·걷기 동작을 **프레임마다 한 장씩** 찍은 예시예요.
고화질로 늘리거나 흐리게 만든 게 아니라, 원본과 같은 크기의 점과 원본 색 15개만 써요.
[Claude Code](https://claude.com/claude-code)(Claude)로 만들었어요.

| 점프 (11프레임) | 공격 (8프레임) | 걷기 (8프레임) |
|---|---|---|
| ![점프](examples/jump-x6.gif) | ![공격](examples/attack-x6.gif) | ![걷기](examples/walk-x6.gif) |

## 어떻게 만들었나

1. **점 격자 뽑기** (`tools/extract_base.py`)
   스크린샷에서 점 한 칸 크기(11.56px)를 재고, 칸 한가운데 색을 읽어 **30×49 점 + 15색 팔레트**로 옮겨요.
   결과는 글자로 된 그림 `art/base.txt`예요. 글자 하나가 점 하나, 예를 들어 `#`이 외곽선이고 `.`이 투명이에요.
2. **조각 나누기** (`tools/parts.py`)
   모자·머리·목·몸통·어깨·팔·다리로 나눠요. 다시 합쳤을 때 원본과 **점 하나까지 똑같은지** 검사해요
   (`tools/check_base.py`). 어깨에 가려졌던 몸통 부분은 손으로 그려 넣어서, 어깨가 움직여도 구멍이 안 나요.
3. **팔다리를 점으로 그리기** (`tools/limbs.py`)
   다리는 엉덩이·무릎·발 위치만 주면 정강이를 한 줄씩 점으로 그리고 신발과 외곽선을 붙여요.
   팔은 줄마다 조금씩 밀어서 흔들어요.
4. **동작을 프레임마다 짜기** (`tools/anims.py`)
   프레임마다 몸·머리·모자·어깨를 점 단위로 옮기고, 다리·팔·먼지·섬광은 새로 찍어요.
   주먹 지르는 팔처럼 필요한 건 글자 그림으로 직접 그렸어요. 모자가 한 박자 늦게 따라오는 것 같은 작은 연출도 여기 있어요.
5. **검사하고 내보내기** (`tools/build.py`)
   아래 규칙을 어긴 프레임이 하나라도 있으면 멈춰요.
   - 원본 색만 썼는지
   - 그림판 크기가 그대로인지
   - 땅에 서 있는 프레임은 발이 바닥선에 붙어 있는지
   - 앞 프레임을 통째로 밀기만 한 게 아닌지
   - 그림판 가장자리에서 잘리지 않았는지

   통과하면 프레임 PNG, 시트, 6배 GIF, 뷰어 페이지를 `dist/`에 만들어요.
6. **뷰어** (`site/`)
   재생·멈춤, 한 장씩 넘기기, 속도·확대·배경, 앞 프레임 겹쳐 보기, 프레임 전체 펼쳐 보기를 할 수 있어요.
   확대는 정수배로만 하고 흐림 없이 그려요.

## 직접 돌려 보기

```bash
python3 -m pip install -r requirements.txt     # Pillow, pytest
python3 tools/build.py                         # 검사 + dist/ 만들기
python3 -m pytest -q tools                     # 검사기가 틀린 그림을 진짜로 잡는지 시험
python3 tools/serve.py 8765                    # http://127.0.0.1:8765 에서 뷰어 보기
python3 tools/preview.py jump preview.png 8 4  # 동작 하나를 8배로 펼친 확인용 시트 (tools/ 안에서 실행)
```

뷰어 자동 점검은 Node와 Playwright가 필요해요: `npm install`, `npx playwright install chromium`,
`node tools/smoke.cjs http://127.0.0.1:8765/ out/`.

## 내 도트로 해 보려면 — Claude Code에 이렇게 부탁하기

이 저장소를 내려받은 폴더에서 Claude Code를 열고, 내 도트 이미지를 `art/source/`에 넣은 다음 단계별로 부탁해요.
한 번에 다 시키는 것보다 **두세 동작씩** 나눠서 보고 고치는 게 훨씬 잘 나와요.

1. "`art/source/내그림.png`의 점 한 칸 크기를 재서, `tools/extract_base.py` 방식으로 `art/base.txt`를 다시 만들어 줘.
   그림판 UI나 배경은 빼 줘."
2. "`art/base.txt`를 보고 이 캐릭터를 조각(머리, 몸통, 팔, 다리…)으로 나눠서 `tools/parts.py`를 고쳐 줘.
   `tools/check_base.py`가 통과해야 해."
3. "`tools/anims.py`에 걷기 8프레임을 짜 줘. 진짜 도트로, 원본 색만 쓰고, 늘리기·회전·흐림은 하지 말고, 프레임마다
   다리는 점으로 새로 그려 줘. 프레임을 한 장씩 8배로 확대해서 확인해 줘."
4. "`python3 tools/build.py`랑 `python3 -m pytest -q tools`를 돌리고, 뷰어를 띄워서 보여 줘."
5. 보고 나서 "3번 프레임 발이 어색해" 하는 식으로 프레임 번호를 짚어서 고쳐 달라고 해요.

다른 캐릭터에 맞게 바뀌어야 하는 곳은 정해져 있어요.
- `tools/extract_base.py`: 점 크기, 시작 위치, 자를 범위, 팔레트
- `tools/parts.py`: 조각을 자르는 범위
- `tools/limbs.py`: 허벅지 판 모양과 다리 위치
- `tools/anims.py`: 동작들

`tools/dotkit.py`(점 다루기·검사·내보내기)와 `site/`(뷰어)는 그대로 써도 돼요.

## 파일

```
art/base.txt          원본 도트를 글자로 옮긴 기준 그림 (팔레트 포함)
art/source/source.png 원본 그림
tools/                점 도구, 동작, 검사, 빌드, 확인용 시트, 로컬 서버, 뷰어 점검
site/                 뷰어 페이지 (HTML + JS 캔버스, 외부 라이브러리 없음)
examples/             빌드로 만든 6배 GIF
```

## 그림에 대해

원본 도트(산나비 '묘비 부대'를 바탕으로 한 그림)와 거기서 만든 프레임의 권리는 원작자에게 있어요.
도구 코드는 보고 따라 하라고 공개한 예시예요.
