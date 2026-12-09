# 도트 동작 킷 (Cupcake Dot Kit)

도트 그림 한 장을 받아서 **점 하나하나 그대로** 옮긴 뒤, 점프·공격·걷기 동작을 **프레임마다 한 장씩** 찍은 예시예요.
고화질로 늘리거나 흐리게 만든 게 아니라, 원본과 같은 크기의 점과 원본 색 15개만 써요.
[Claude Code](https://claude.com/claude-code)(Claude)로 만들었어요.

| 점프 (11프레임) | 공격 (8프레임) | 걷기 (8프레임) |
|---|---|---|
| ![점프](examples/jump-x6.gif) | ![공격](examples/attack-x6.gif) | ![걷기](examples/walk-x6.gif) |

## 구조: 엔진 하나, 그림마다 폴더 하나

```
dotkit/             엔진 — 점 격자·외곽선·프레임 합성·검사·PNG/GIF 내보내기 (어떤 그림에도 안 묶임)
characters/myobi/   예시 그림 하나 (묘비 부대)
  source.png          원본 그림
  extract.json        점 크기·자를 범위·팔레트 같은 뽑기 설정
  base.txt            원본을 글자로 옮긴 기준 그림 (글자 하나 = 점 하나, `#` 외곽선, `.` 투명)
  parts.py            조각 나누기 (모자·머리·몸통·어깨·팔·다리)
  limbs.py, pose.py   이 그림 전용 다리 그리기·자세 합치기
  anims.py            동작을 프레임마다 짠 것
  __init__.py         이 그림의 정보 (캔버스 크기, 동작 목록)
tools/              만들기·검사·뽑기·확인 시트·로컬 서버·뷰어 점검
tests/              검사기가 틀린 그림을 진짜 잡는지, 새 그림이 엔진 수정 없이 들어가는지 시험
site/               뷰어 (그림이 여러 개면 탭으로 골라요)
examples/           만들어진 6배 GIF
```

## 어떻게 만들었나

1. **점 격자 뽑기** (`tools/extract_base.py --char myobi`)
   스크린샷에서 점 한 칸 크기(11.56px)를 재고, 칸 한가운데 색을 읽어 **30×49 점 + 15색 팔레트**로 옮겨요.
2. **조각 나누기** (`characters/myobi/parts.py`)
   다시 합쳤을 때 원본과 **점 하나까지 똑같은지** 검사해요(`tools/check_base.py`).
   어깨에 가려졌던 몸통 부분은 손으로 그려 넣어서, 어깨가 움직여도 구멍이 안 나요.
3. **팔다리를 점으로 그리기** (`characters/myobi/limbs.py`)
   다리는 엉덩이·무릎·발 위치만 주면 정강이를 한 줄씩 점으로 그리고 신발과 외곽선을 붙여요.
4. **동작을 프레임마다 짜기** (`characters/myobi/anims.py`)
   몸·머리·모자·어깨는 점 단위로 옮기고, 다리·팔·먼지·섬광은 새로 찍어요.
   주먹 지르는 팔처럼 필요한 건 글자 그림으로 직접 그렸어요.
5. **검사하고 내보내기** (`tools/build.py`)
   아래 규칙을 어긴 프레임이 하나라도 있으면 멈춰요.
   - 원본 색만 썼는지
   - 그림판 크기가 그대로인지
   - 땅에 서 있는 프레임은 발이 바닥선에 붙어 있는지
   - 앞 프레임을 통째로 밀기만 한 게 아닌지
   - 그림판 가장자리에서 잘리지 않았는지

   통과하면 프레임 PNG, 시트, 6배 GIF, 뷰어 페이지를 `dist/`에 만들어요.

## 직접 돌려 보기

```bash
python3 -m pip install -r requirements.txt            # Pillow, pytest
python3 tools/build.py                                # 검사 + dist/ 만들기
python3 -m pytest -q tests                            # 검사기·새 그림 시험
python3 tools/serve.py 8765                           # http://127.0.0.1:8765 에서 뷰어 보기
python3 tools/preview.py myobi jump preview.png 8 4   # 동작 하나를 8배로 펼친 확인용 시트
```

뷰어 자동 점검은 Node와 Playwright가 필요해요: `npm install`, `npx playwright install chromium`,
`node tools/smoke.cjs http://127.0.0.1:8765/ out/`.

## 내 도트로 해 보려면 — Claude Code에 이렇게 부탁하기

이 저장소를 내려받은 폴더에서 Claude Code를 열고, 단계별로 부탁해요.
한 번에 다 시키는 것보다 **두세 동작씩** 나눠서 보고 고치는 게 훨씬 잘 나와요.

1. "`characters/새이름/` 폴더를 만들고 내 도트 그림을 `source.png`로 넣었어. 점 한 칸 크기를 재서 `extract.json`을
   만들고 `python3 tools/extract_base.py --char 새이름`으로 `base.txt`를 뽑아 줘. 그림판 UI나 배경은 빼 줘."
2. "`base.txt`를 보고 이 캐릭터를 조각(머리, 몸통, 팔, 다리…)으로 나눠서 `parts.py`를 만들어 줘.
   `python3 tools/check_base.py --char 새이름`이 통과해야 해. `characters/myobi/`를 참고해."
3. "`anims.py`에 걷기 8프레임을 짜 줘. 진짜 도트로, 원본 색만 쓰고, 늘리기·회전·흐림은 하지 말고, 프레임마다
   다리는 점으로 새로 그려 줘. 프레임을 한 장씩 8배로 확대해서 확인해 줘."
4. "`python3 tools/build.py`랑 `python3 -m pytest -q tests`를 돌리고, 뷰어를 띄워서 보여 줘."
5. 보고 나서 "3번 프레임 발이 어색해" 하는 식으로 프레임 번호를 짚어서 고쳐 달라고 해요.

`dotkit/`(엔진), `tools/`, `site/`(뷰어)는 고칠 필요 없어요. 새 폴더를 만들면 자동으로 찾아서 뷰어에 탭이 생겨요.

## 라이선스

- **코드는 MIT 라이선스**예요(`LICENSE`). `dotkit/`, `tools/`, `tests/`, `site/`, `characters/` 안의 파이썬 코드는
  자유롭게 쓰고 고치고 나눠도 돼요. 저작권 표시와 라이선스 문구만 같이 남겨 주세요.
- **그림은 포함되지 않아요.** 원본 도트(산나비 '묘비 부대'를 바탕으로 한 그림), `characters/myobi/`의 `source.png`·`base.txt`와
  코드 안에 글자로 그려 둔 점 그림, `examples/`, 그리고 빌드로 만들어지는 모든 이미지의 권리는 원작자에게 있어요.
- 이 한국어 요약은 설명용이고, 정확한 조건은 영어로 된 `LICENSE`(MIT 본문)와 `NOTICE.md`(적용 범위)를 따라요.
