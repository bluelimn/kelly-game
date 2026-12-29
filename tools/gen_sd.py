"""일행 2배 그림 — 정면 · 큰 얼굴(설계서 24.7): 약 2.5등신, 얼굴은 정면(눈 · 코 · 입이 좌우 같은 자리), 몸은 조금 돌려
들고 있는 것이 왼쪽(적 쪽)에 온다. gen_hd 의 일행 그림(3~4등신 · 옆얼굴)을 덮어쓴다 — 동작 칸은 gen_anims 가 덧붙인다.

얼굴은 모두 face() 하나로 그린다(사용자가 고른 켈리 「B 정면」 얼굴 — 폭 14, 무거운 윗눈꺼풀, 빛점 하나, 2칸 입).
머리카락은 얼굴 위에 격자로 덮는다(빈칸은 얼굴이 보인다).

    python tools/gen_sd.py                 # 일행 저장
    python tools/gen_sd.py preview x.png   # 일행 나란히(크게 · 게임 크기)
"""
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_hd import (  # noqa: E402
    BART, GOSH, KELLY, KELLY_FREE, NIKA, OBEL, RIN, YUAN, Canvas, emblem, frames, outline, patch, tone_row,
)
from pixel import IMG, save, strip  # noqa: E402


def face(c, x0, y0, w=14, eyes='big', blush=True, mouth='q'):
    """정면 얼굴(폭 w, 짝수): y0 은 앞머리 끝 줄 — 아래로 11줄(눈꺼풀 줄 y0+1, 입 y0+7, 턱 y0+10).
    eyes: big(눈꺼풀 줄 + 세 줄 — 빛점 · 홍채 · 아래 밝은 점) · small(두 줄) · sharp(가늘고 눈꼬리가 올라간 눈 — 한 줄) ·
    narrow(눈꺼풀 줄 + 한 줄 — 적) · closed(감은 눈) · none.
    빛은 왼쪽 위 — 오른쪽 끝 한두 칸이 그늘, 코 그늘 한 칸은 가운데 오른쪽."""
    for j in range(8):
        c.span(y0 + j, x0, x0 + w - 1, 'S')
        c.span(y0 + j, x0 + w - (2 if j >= 6 else 1), x0 + w - 1, 's')
    c.span(y0 + 8, x0 + 1, x0 + w - 2, 'S')
    c.put(x0 + 1, y0 + 8, 's')
    c.span(y0 + 8, x0 + w - 3, x0 + w - 2, 's')
    c.span(y0 + 9, x0 + 2, x0 + w - 3, 'S')
    c.put(x0 + 2, y0 + 9, 's')
    c.span(y0 + 9, x0 + w - 4, x0 + w - 3, 's')
    c.span(y0 + 10, x0 + 4, x0 + w - 5, 's')
    left, right = x0 + 2, x0 + w - 5
    if eyes == 'big' or eyes == 'small':
        c.span(y0 + 1, left - 1, left + 2, 'k')
        c.span(y0 + 1, right, right + 3, 'k')
        c.put(left - 1, y0 + 2, 'k')
        c.put(right + 3, y0 + 2, 'k')
        for x in (left, right):
            c.row(x, y0 + 2, 'fwf')
            c.row(x, y0 + 3, 'EEE')
            if eyes == 'big':
                c.put(x + 1, y0 + 4, 'e')
    elif eyes == 'sharp':
        # 눈꼬리가 올라간 가는 눈: 눈꼬리(바깥) 한 칸 위, 눈동자 한 줄
        c.put(left - 1, y0, 'k')
        c.span(y0 + 1, left, left + 2, 'k')
        c.put(right + 3, y0, 'k')
        c.span(y0 + 1, right, right + 2, 'k')
        for x in (left, right):
            c.row(x, y0 + 2, 'Ewk' if x == left else 'kwE')
    elif eyes == 'narrow':
        # 적: 눈꺼풀 줄 아래 눈동자 한 줄(빛점) — 작고 매서운 눈
        for x in (left, right):
            c.span(y0 + 1, x - 1, x + 2, 'k')
            c.row(x, y0 + 2, 'fwE' if x == left else 'Ewf')
    elif eyes == 'closed':
        for x in (left, right):
            c.span(y0 + 2, x - 1, x + 2, 'k')
    if blush and eyes != 'none':
        c.put(x0 + 1, y0 + 4, 'p')
        c.put(x0 + w - 2, y0 + 4, 'p')
    c.put(x0 + w // 2, y0 + 5, 's')
    if mouth:
        c.span(y0 + 7, x0 + w // 2 - 1, x0 + w // 2, mouth)


def hair(c, x, y, rows):
    """머리카락 격자(빈칸은 그대로 — 얼굴이 보인다)."""
    c.grid(x, y, rows)


# ───────── 켈리: 키가 크다(정수리 y 3) — 남색 로브 · 흰 띠 · 은실 문장 · 지팡이 ─────────

# 켈리 팔레트에 더하는 색(옷 색은 그대로 — 갈색 옷이면 KELLY_FREE 위에 얹는다)
KELLY_SD = {
    'J': (104, 76, 58),      # 머리 빛(뭉치 윗면)
    'j': (140, 106, 80),     # 머리 윤기(가장 밝은 점)
    'E': (104, 146, 124),    # 회녹색 눈(가운데)
    'e': (150, 186, 160),    # 눈 아래 밝은 쪽
    'f': (58, 86, 76),       # 눈 위(무거운 눈꺼풀 그늘)
    'w': (246, 244, 238),    # 눈 빛점
    'p': (232, 184, 170),    # 볼 기운(눈 밑 바깥쪽, 옅게)
}

# 26칸 폭, 그림 (18, 3) 에 놓는다 — 얼굴 14칸(격자 6~19)이 몸 한가운데(x 30). 사용자가 고른 「B 정면」: 머리 크기는 그대로, 얼굴만 작게.
# 머리 뭉치(가르는 짙은 줄) · 눈썹까지 오는 들쭉날쭉한 앞머리(눈 사이로 한 가닥) · 턱선 길이 단발 · 양옆 머리가 같은 폭으로 얼굴을 감싼다.
KELLY_HEAD = [
    '          HHH  HH         ',
    '       HHHJHHHHHHHH       ',
    '     HHJjJHHhHHhHHHHH     ',
    '    HJjJJHHhHHHHhHHHHh    ',
    '   HJJHHHHhHHHHHHhHHHhh   ',
    '  HJHHHHHhHHHHHHHHhHHHhh  ',
    ' HJHHHHHhHHHHJHHHHHhHHHhh ',
    ' HHHHHHhHHHHHHHHHHHHhHHhh ',
    'HHHHHHhHHHHHhHHHHHHHhHHHhh',
    'HHHHHhHHHHHhHHhHHHHHHhHHhh',
    'HHHHhHHHHHhHHHHhHHHHHHhHhh',
    'HHHhHHhHHhHHHHHHhHHhHHHhhh',
    'HHHhHHHhHHHhHHhHHHhHHHhHHh',
    'HHhHHH Hh H HH H h  HHHhHh',
    'HHhHHh      H       hHHhHh',
    'HHhHHh              hHHhhh',
    'HhHHHh              hHHhhh',
    'HhHHHh              hHHhhh',
    'HhHHh                hHHhh',
    ' HhHh                hHhh ',
    ' HhHh                hHhh ',
    ' Hh h                h hh ',
    ' h  H                H  h ',
]


def kelly(free=False):
    """켈리: 머리 24줄 · 몸 24줄 · 다리 12줄. 로브는 어깨에서 자락으로 A자로 퍼지고, 지팡이 머리는 눈높이.
    free: 짝이 안 맞는 옷(덧댄 조각 · 다른 천 소매 · 붉은 소맷단 · 트인 앞섶의 녹색 속옷)."""
    pal = {**(KELLY_FREE if free else KELLY), **KELLY_SD}
    c = Canvas()
    # 다리: 짧은 바지 · 감은 각반 · 낡은 장화(짧고 굵게)
    for x0 in (22, 31):
        c.span(52, x0, x0 + 6, 'P')
        for y in range(53, 58):
            c.span(y, x0, x0 + 6, 'R')
            c.put(x0 + (y - 53) % 3 * 2, y, 'r')
            c.put(x0 + 6, y, 'r')
        for y in range(58, 63):
            c.span(y, x0 - 1, x0 + 6, 'B')
            c.put(x0 + 6, y, 'b')
        c.span(63, x0 - 1, x0 + 6, 'b')
        c.put(x0, 58, 'X')
        c.put(x0 - 1, 59, 'X')
    # 로브: 어깨에서 자락으로 넓게 퍼진다(A자)
    for y in range(27, 52):
        k = (y - 27) / 24
        x0, x1 = round(20 - 5 * k), round(39 + 5 * k)
        c.span(y, x0, x1, 'N')
        c.span(y, x0, x0 + 1, 'L')
        c.span(y, x1 - 3, x1 - 1, 'n')
        c.put(x1, y, 'l')
    for y in range(40, 52):
        c.put(24 + (y - 40) // 4, y, 'n')
        c.put(34 + (y - 40) // 5, y, 'n')
        c.put(35 + (y - 40) // 5, y, 'l')
    if free:
        # 트인 앞섶 사이 녹색 속옷 · 해진 자락 · 왼쪽 자락에 덧댄 조각
        for y in range(28, 52):
            c.put(29, y, 'l')
            c.put(30, y, 'G')
            c.put(31, y, 'g')
        for x in (16, 21, 37, 43):
            c.px.pop((x, 51), None)
        patch(c, 19, 42, 5, 5)
    else:
        emblem(c, 30, 35)
        # 자락 끝 흰 띠 두 줄
        for y, ch in ((48, 'W'), (49, 'N'), (50, 'W'), (51, 'n')):
            xs = [x for (x, yy) in c.px if yy == y]
            c.span(y, min(xs), max(xs), ch)
            if ch == 'W':
                c.put(max(xs), y, 'V')
    # 둥근 목깃(회색 내의)
    c.span(27, 25, 33, 'G')
    c.span(28, 26, 32, 'g')
    # 먼 팔(오른쪽): 넓은 소매를 내리고 손
    cuff = ((40, 'V'), (41, 'V'), (42, 'V'), (43, 'l')) if free else ((40, 'V'), (41, 'n'), (42, 'V'), (43, 'l'))
    for y in range(28, 44):
        x0 = 38 + (y - 28) // 6
        c.span(y, x0, x0 + 5, 'n')
        c.put(x0, y, 'l')
        c.put(x0 + 1, y, 'N')
    for y, ch in cuff:
        x0 = 38 + (y - 28) // 6
        c.span(y, x0, x0 + 5, ch)
    c.row(41, 44, 'SSSs')
    c.row(41, 45, 'sSSs')
    c.row(42, 46, 'ss')
    # 지팡이(가까운 손으로 세워 쥔다): 머리는 눈높이, 쇠 테 두 줄
    for y in range(12, 64):
        c.put(12, y, 'T')
        c.put(13, y, 'y' if y % 9 == 3 else 't')
    c.row(12, 10, 'Ty')
    c.row(11, 11, 'TTty')
    for y in (16, 46):
        c.row(11, y, 'IIii')
        c.row(11, y + 1, 'Iiii')
    c.row(12, 63, 'ii')
    # 가까운 팔(왼쪽): 어깨에서 앞으로 비스듬히 — 넓은 소매(안쪽 깊은 주름으로 몸과 가른다), 소맷단 흰 띠 둘
    base, light, deep, shade = ('A', 'C', 'c', 'a') if free else ('N', 'L', 'l', 'n')
    for y in range(28, 38):
        k = (y - 28) / 9
        x0, x1 = round(19 - 5 * k), round(23 - 3 * k)
        c.span(y, x0, x1, base)
        c.span(y, x0, x0 + 1, light)
        c.put(x1, y, shade)
        c.put(x1 + 1, y, deep)
    for y, ch in ((35, 'W'), (36, 'W'), (37, 'V')) if free else ((35, 'W'), (36, base), (37, 'W')):
        k = (y - 28) / 9
        c.span(y, round(19 - 5 * k), round(23 - 3 * k), ch)
    c.span(38, 15, 20, deep)
    # 지팡이를 쥔 손(소매 밖으로)
    c.row(11, 38, 'SSSSs')
    c.row(10, 39, 'SSSSSs')
    c.row(10, 40, 'SsSsSs')
    c.row(11, 41, 'sSSs')
    # 얼굴과 머리
    face(c, 24, 16)
    hair(c, 18, 3, KELLY_HEAD)
    return outline(c.image(pal))


def kelly_free():
    return kelly(free=True)


# ───────── 린: 작고 가볍다(정수리 y 10) — 가운데 가른 짧은 앞머리, 구슬 꿴 땋은 머리, 연두 웃옷 · 하늘색 바지, 맨발로 발끝을 세운다 ─────────

RIN_SD = {
    **RIN,
    'j': (226, 178, 124),    # 머리 윤기
    'k': (70, 42, 28),       # 눈꺼풀 줄(밝은 머리에 맞춘 짙은 밤색)
    'f': (56, 98, 62), 'E': (98, 150, 96), 'e': (156, 200, 140),   # 초록 눈
    'p': (236, 176, 160), 'q': (196, 120, 112),
}

# 24칸 폭, 그림 (19, 10) 에 놓는다 — 얼굴(격자 5~18)이 x 24~37.
RIN_HEAD = [
    '         HHHHHH         ',
    '      HHHJJJHHhHHH      ',
    '    HHJJjJJHhHHHHHHH    ',
    '   HJJJJJHHhhHHHHHHHh   ',
    '  HJJHHHHHhHHhHHHHHHHh  ',
    '  HJHHHHHhHHHHhHHHHHHh  ',
    ' HJHHHHHhHHHHHHhHHHHHhh ',
    ' HHHHHHhHHHHHHHHhHHHHhh ',
    'HHHHHHhHHHHHHHHHHhHHHhhh',
    'HHHHHhHHHHHHhHHHHHhHHhhh',
    'HHHHH HHh      hHH HHhhh',
    'HHhHH              HHhhh',
    'HHhHh              hHhhh',
    'HhHHh              hHHhh',
    'HhHHh              hHHhh',
    'HhHh                hHhh',
    'hHHh                hHHh',
    'hHHh                hHHh',
    ' HHh                hHh ',
    ' hHh                hHh ',
    ' hHh                hHh ',
]


def braid(c, x, y0, y1, beads):
    """땋은 머리 한 갈래(두 칸이 엇갈린다) — 끝에 구슬."""
    for y in range(y0, y1):
        c.put(x, y, 'H' if y % 2 else 'h')
        c.put(x + 1, y, 'h' if y % 2 else 'J')
    for k, b in enumerate(beads):
        c.put(x + k % 2, y1 + k, b)


def rin():
    c = Canvas()
    # 맨 정강이 · 발목 구슬 · 발끝으로 선 맨발(흙)
    for x0 in (24, 33):
        for y in range(55, 59):
            tone_row(c, y, x0, x0 + 2, 'S', 'S', 's', nl=0, nd=1)
        c.row(x0 - 1, 56, '12W3' if x0 < 30 else '4W12')
        for y in range(59, 62):
            c.row(x0, y, 'SSs')
        c.row(x0 - 1, 62, 'dSSs')
        c.row(x0 - 1, 63, 'dddd')
    # 하늘색 헐렁한 바지(정강이 위까지, 아래가 조금 퍼진다)
    for y in range(43, 55):
        x0, x1 = (22, 37) if y < 50 else (21, 38)
        tone_row(c, y, x0, x1, 'B', 'L', 'b', nl=2, nd=3)
    for y in range(48, 55):
        c.put(29, y, 'b')
        c.put(30, y, 'b')
    c.span(54, 21, 38, 'b')
    c.px.pop((29, 54), None)
    c.px.pop((30, 54), None)
    # 연두 웃옷(헐렁하다)
    for y in range(31, 43):
        x0, x1 = (23, 36) if y == 31 else (22, 37) if y == 32 else (21, 38)
        tone_row(c, y, x0, x1, 'G', 'Y', 'g', nl=2, nd=2)
    for y in range(34, 40, 3):
        c.put(25, y, 'g')
        c.put(29, y + 1, 'g')
        c.put(33, y, 'g')
    c.row(27, 31, 'gSSSSg')
    c.row(28, 32, 'gSSg')
    # 허리의 여러 겹 천 띠(분홍 · 청록 · 흰) — 띠 끝이 늘어진다
    c.span(40, 21, 38, 'R')
    c.span(41, 21, 38, 'T')
    c.span(42, 21, 38, 'W')
    for y in range(43, 48):
        c.row(34, y, 'RT' if y % 2 else 'TR')
    # 두 팔: 팔꿈치까지 소매 · 가는 팔뚝 · 손목 구슬 다발 · 손
    for x0, x1 in ((17, 20), (39, 42)):
        for y in range(32, 38):
            tone_row(c, y, x0, x1, 'G', 'Y', 'g', nl=1, nd=1)
        for y in range(38, 44):
            tone_row(c, y, x0 + 1, x1 - 1, 'S', 'S', 's', nl=0, nd=1)
        c.row(x0, 42, '12W3'[: x1 - x0 + 1])
        c.row(x0, 43, '34W1'[: x1 - x0 + 1])
        c.row(x0 + 1, 44, 'SSs'[: x1 - x0])
        c.row(x0 + 1, 45, 'ss')
    # 얼굴 · 머리 · 앞으로 늘어뜨린 땋은 머리(구슬)
    face(c, 24, 20)
    hair(c, 19, 10, RIN_HEAD)
    braid(c, 20, 31, 40, '1W2')
    braid(c, 38, 31, 41, '34W')
    return outline(c.image(RIN_SD))


# ───────── 유안: 중키 · 호리호리(정수리 y 6, 상투 y 0) — 이마가 드러나게 높이 묶은 검은 머리, 날카로운 눈,
# 발목까지 오는 흰 긴 상의 · 먹색 띠 · 넓은 소매, 붓을 세워 들고, 등에 두루마리 다발, 품에서 삐져나온 주홍 부적 ─────────

YUAN_SD = {
    **YUAN,
    'k': (30, 28, 36), 'f': (40, 44, 52), 'E': (52, 58, 70), 'e': (90, 96, 110), 'w': (236, 236, 230),
    'p': (232, 184, 170), 'q': (176, 116, 104), 'j': (104, 102, 120),
}

# 26칸 폭, 그림 (18, 6) 에 놓는다 — 이마 위로 빗어 넘긴 머리(이마 y 14~), 귀 위까지만 덮는다.
YUAN_HEAD = [
    '        HHHHHHHHHH        ',
    '      HHJJJHHHHHHHHH      ',
    '    HHJjJHHHHHHHHHHHHh    ',
    '   HJJHHHHHhHHHHhHHHHhh   ',
    '  HJHHHHHHhHHHHHhHHHHHhh  ',
    '  HHHHHHHhHHHHHHHhHHHHhh  ',
    ' HHHHHHHhHHHHHHHHhHHHHHhh ',
    ' HHHHHHhHHHHHHHHHHhHHHHhh ',
    ' HHHHHh            hHHHhh ',
    ' HHHHh              hHHhh ',
    '  HHh                hHh  ',
    '   Hh                hh   ',
]


def yuan():
    c = Canvas()
    # 등에 진 종이 두루마리 다발(오른 어깨 뒤로 머리 옆까지 솟는다) — 먹색 노끈 두 번
    for x0, top in ((40, 13), (44, 9), (48, 15)):
        for y in range(top + 2, 40):
            c.row(x0, y, 'YPPp')
        c.row(x0, top, 'WWWW')
        c.row(x0, top + 1, 'WooW')
        c.row(x0, top + 2, 'pWWp')
    for y in (22, 32):
        c.span(y, 40, 51, 'K')
    # 발목까지 오는 흰 긴 상의(넓은 아랫자락)
    for y in range(28, 61):
        k = (y - 28) / 32
        x0, x1 = round(21 - 3 * k), round(38 + 3 * k)
        tone_row(c, y, x0, x1, 'W', 'Y', 'w', 'v', nl=1, nd=3)
    for y in range(43, 61):
        c.put(29, y, 'w')
        c.put(24 - (y - 43) // 8, y, 'w')
        c.put(35 + (y - 43) // 8, y, 'v')
    # 여민 깃(오른쪽 깃이 위) · 목
    c.row(28, 28, 'SSSs')
    for k in range(6):
        c.put(27 + k // 2 + k % 2, 29 + k, 'w')
        c.put(32 - k // 2 - k % 2, 29 + k, 'v')
    # 두루마리 멜빵: 오른 어깨에서 가슴을 비스듬히 가로질러 왼 옆구리로
    for k in range(13):
        c.put(37 - k, 29 + k, 'u')
        c.put(38 - k, 29 + k, 'U')
    # 품(여민 깃 사이)에서 삐져나온 주홍 부적 한 장(먹 글씨)
    for y in range(31, 38):
        c.row(30, y, 'RRr')
    c.put(31, 32, 'k')
    c.row(30, 34, 'kk')
    c.put(31, 36, 'k')
    # 먹색 띠 · 늘어진 띠 끝 · 허리의 붓통
    c.span(41, 20, 39, 'K')
    c.span(42, 20, 39, 'K')
    c.span(43, 20, 39, 'H')
    for y in range(44, 50):
        c.row(26, y, 'KH' if y % 2 else 'HK')
    for y in range(41, 49):
        c.row(37, y, 'UUu')
    c.row(37, 40, 'uuu')
    # 신
    for x0 in (23, 31):
        c.span(61, x0, x0 + 5, 'K')
        c.span(62, x0 - 1, x0 + 5, 'K')
        c.span(63, x0 - 1, x0 + 5, 'H')
    # 먼 팔(오른쪽): 넓은 소매를 내린다 — 소매 끝에 먹물 자국, 손
    for y in range(29, 47):
        x0 = 38 + (y - 29) // 9
        c.span(y, x0, x0 + 5, 'w')
        c.put(x0, y, 'v')
        c.put(x0 + 5, y, 'v')
    c.span(46, 39, 44, 'K')
    c.row(40, 47, 'SSs')
    c.row(40, 48, 'ss')
    # 가까운 팔(왼쪽): 굽혀 가슴 앞에서 붓을 세워 쥐고 허공에 쓴다 — 넓은 소매가 늘어진다
    c.poly([(21, 29), (25, 30), (23, 38), (21, 44), (13, 44), (15, 34)], 'W')
    c.poly([(19, 38), (23, 37), (21, 44), (14, 44)], 'w')
    c.span(44, 13, 21, 'v')
    c.oval([14, 30, 20, 35], 'S')
    c.row(15, 34, 'sss')
    for y in range(19, 31):
        c.put(17, y, 'T')
    c.row(16, 18, 'kk')
    c.put(17, 17, 'k')
    # 얼굴(이마가 드러난다) · 귀 · 눈썹 · 머리 · 상투(먹색 끈)
    for y in range(14, 18):
        c.span(y, 24, 37, 'S')
        c.put(37, y, 's')
    face(c, 24, 18, eyes='sharp')
    for y in range(19, 22):
        c.put(23, y, 'S' if y < 21 else 's')
        c.put(38, y, 's')
    c.row(25, 17, 'kkk')
    c.put(24, 16, 'k')
    c.row(34, 17, 'kkk')
    c.put(37, 16, 'k')
    hair(c, 18, 6, YUAN_HEAD)
    c.oval([26, 0, 34, 7], 'H')
    c.row(28, 1, 'JJ')
    c.put(27, 2, 'J')
    c.span(7, 27, 33, 'K')
    return outline(c.image(YUAN_SD))


# ───────── 오벨: 중키 · 마름(정수리 y 5) — 뒤로 넘긴 옅은 갈색 머리(한 가닥이 삐져나온다), 둥근 금속테 안경,
# 목까지 잠근 셔츠, 구겨진 회색 장코트, 가까운 손에 계약서 뭉치 · 먼 손에 가죽 서류 가방 ─────────

OBEL_SD = {
    **OBEL,
    'k': (70, 56, 46), 'f': (60, 74, 70), 'E': (96, 116, 108), 'e': (140, 160, 150), 'w': (236, 236, 230),
    'p': (230, 182, 168), 'q': (168, 110, 98), 'j': (226, 208, 168),
    'g': (112, 116, 128),    # 가는 금속테(짙게 — 밝으면 물안경처럼 보인다)
}

# 26칸 폭, 그림 (18, 5) 에 놓는다 — 머리를 머리통에 붙여 뒤로 넘겼다(빗질 자국이 뒤로 모인다), 이마 위로 한 가닥(격자 13 · 14)이 삐져나온다.
OBEL_HEAD = [
    '          HHHHHH          ',
    '       HHJJJHHHHHHh       ',
    '     HHJJJhJJHHhHHHHh     ',
    '    HJJJhJJHhHHHhHHHHh    ',
    '    HJJhJJHHhHHHHhHHHh    ',
    '    HJhJHHHhHHHHHhHHHh    ',
    '    HHhHHHhHHHHHHHhHHh    ',
    '    HHHhHHHHHHHHHHhHHh    ',
    '    HHH      H     HHh    ',
    '    Hh        H      hh   ',
    '    H                h    ',
]


def obel():
    c = Canvas()
    # 다리 · 구두
    for x0 in (23, 31):
        for y in range(56, 61):
            tone_row(c, y, x0, x0 + 5, 'T', 'T', 't', nl=0, nd=2)
        for y in range(61, 63):
            c.span(y, x0 - 1, x0 + 5, 'D')
        c.span(63, x0 - 1, x0 + 5, 'd')
    # 구겨진 회색 장코트(무릎 아래까지) — 넓은 깃, 목까지 채운 단추, 비스듬한 주름
    for y in range(28, 56):
        k = (y - 28) / 27
        x0, x1 = round(21 - 3 * k), round(38 + 3 * k)
        tone_row(c, y, x0, x1, 'C', 'K', 'c', 'q')
    for y in range(36, 56):
        c.put(29, y, 'c')
        if y % 4 == 0 and y < 52:
            c.put(28, y, 'o')
        c.put(23 + (y - 36) // 6, y, 'c')
        c.put(35 - (y - 36) // 7, y, 'q' if y > 46 else 'c')
    # 넓은 깃(V) 사이로 목까지 잠근 흰 셔츠
    for k in range(8):
        c.put(25 + k // 2, 28 + k, 'K')
        c.put(34 - k // 2, 28 + k, 'c')
    for y in range(28, 36):
        w = (y - 28) // 2
        c.span(y, 29 - (3 - w if w < 3 else 0), 30 + (3 - w if w < 3 else 0), 'W')
    c.row(28, 28, 'wWWw')
    c.row(29, 29, 'oo')
    # 가슴 주머니의 기억 수첩
    c.row(33, 33, 'UUU')
    c.row(33, 34, 'UWU')
    c.span(35, 32, 36, 'c')
    # 먼 팔(오른쪽): 늘어뜨린 소매 끝에 가죽 서류 가방
    for y in range(29, 45):
        x0 = 38 + (y - 29) // 8
        tone_row(c, y, x0, x0 + 4, 'C', 'C', 'c', 'q', nl=0, nd=2)
    c.row(40, 45, 'sSs')
    c.row(40, 46, 'ss')
    c.row(41, 47, 'uu')
    for y in range(48, 56):
        tone_row(c, y, 36, 47, 'U', 'U', 'u', nl=0, nd=2)
    c.span(48, 36, 47, 'u')
    c.row(41, 50, 'QQ')
    c.row(41, 51, 'Qu')
    # 가까운 팔(왼쪽): 계약서 뭉치를 든 손
    for y in range(29, 41):
        x0 = 21 - (y - 29) // 4
        tone_row(c, y, x0 - 3, x0 + 1, 'C', 'K', 'c', nl=1, nd=1)
    c.span(41, 16, 21, 'c')
    for y in range(37, 47):
        c.span(y, 9, 17, 'W')
        c.put(17, y, 'w')
        if y % 2 == 0:
            c.span(y, 10, 15, 'w')
    c.span(41, 9, 17, 'U')
    c.row(15, 41, 'SSSs')
    c.row(15, 42, 'SSss')
    c.row(16, 43, 'ss')
    # 얼굴(이마가 드러난다) · 귀 · 둥근 금속테 안경 · 머리(삐져나온 한 가닥)
    for y in range(13, 17):
        c.span(y, 24, 37, 'S')
        c.put(37, y, 's')
    face(c, 24, 17, eyes='small', blush=False)
    for y in range(18, 21):
        c.put(23, y, 'S' if y < 20 else 's')
        c.put(38, y, 's')
    for x in (25, 32):
        c.row(x, 17, ' ggg ')
        c.row(x, 21, ' ggg ')
        for y in (18, 19, 20):
            c.put(x, y, 'g')
            c.put(x + 4, y, 'g')
    c.row(30, 18, 'gg')
    c.row(23, 18, 'g')
    c.row(38, 18, 'g')
    c.span(16, 25, 28, 'h')
    c.span(16, 33, 36, 'h')
    hair(c, 18, 5, OBEL_HEAD)
    return outline(c.image(OBEL_SD))


# ───────── 바르트: 가장 크고 두껍다(정수리 y 2) — 짧게 민 갈색 섞인 백발, 짧은 수염, 굵은 눈썹, 맨팔 · 팔토시,
# 가죽 앞치마 조끼, 허리띠에 줄줄이 매단 시약병, 목덜미 · 팔뚝의 회갈색 혹, 가까운 손에 끈으로 묶은 실험노트 ─────────

BART_SD = {
    **BART,
    'k': (60, 46, 40), 'f': (60, 56, 52), 'E': (98, 88, 80), 'e': (130, 120, 110), 'w': (236, 232, 222),
    'p': (226, 170, 150), 'q': (150, 96, 86), 'h': (96, 84, 70),
}

# 26칸 폭, 그림 (17, 2) 에 놓는다 — 짧게 민 머리(납작한 정수리), 구레나룻이 수염으로 이어진다.
BART_HEAD = [
    '        aAAAAAAAAa        ',
    '      aAAAAAAAAAAAAa      ',
    '    aAAAAAAAAAAAAAAAAa    ',
    '   aAAaAAAAaAAAAaAAAAAa   ',
    '  aAAAAAAAAAAAAAAAAAAAAa  ',
    '  aAAAaAAAAAaAAAAAaAAAaa  ',
    '  aAAAAAAAAAAAAAAAAAAAaa  ',
    '  aAAA              AAaa  ',
    '  aAAa              aAaa  ',
    '   aAa              aAa   ',
    '   aBB              BBa   ',
    '   aBB              BBa   ',
    '   bBB              BBb   ',
    '   bBB              BBb   ',
    '   bBB              BBb   ',
]

# 얼굴(폭 14) 아래쪽을 덮는 짧은 수염 — 콧수염(짙게) · 입 · 턱 아래로 조금 더 내려온다. 얼굴 y0+4 부터.
BART_BEARD = [
    'B            B',
    'BB          BB',
    'BBB  bbbb  BBB',
    'BBBBBbqqbBBBBb',
    'BBBBBBBBBBBBBb',
    ' BBBBBBBBBBBb ',
    '  bBBBBBBBBb  ',
    '   bbBBBBbb   ',
    '     bbbb     ',
]


def bart():
    c = Canvas()
    # 다리: 짙은 바지(굵다) · 낡은 장화
    for x0 in (20, 31):
        for y in range(47, 57):
            tone_row(c, y, x0, x0 + 8, 'P', 'P', 'p', nl=0, nd=2)
        for y in range(57, 63):
            c.span(y, x0 - 1, x0 + 9, 'D')
            c.put(x0 - 1, y, 'd')
            c.put(x0 + 9, y, 'o')
        c.span(63, x0 - 1, x0 + 9, 'o')
        c.span(57, x0, x0 + 8, 'd')
    # 몸통: 가죽 앞치마 조끼(배가 조금 나왔다) — 어깨끈 둘
    for y in range(24, 45):
        x0, x1 = (18, 42) if y < 34 else (17, 43)
        tone_row(c, y, x0, x1, 'V', 'U', 'v', 'x')
    for y in range(29, 45):
        c.span(y, 23, 37, 'U' if y > 29 else 'v')
        c.put(23, y, 'v')
        c.put(37, y, 'v')
        if y % 4 == 1:
            c.put(30, y, 'v')
    for y in range(24, 30):
        c.put(23, y, 'v')
        c.put(37, y, 'v')
    c.row(26, 33, 'vxv')
    c.row(33, 38, 'xv')
    # 굵은 목(혹)
    c.span(24, 25, 35, 'S')
    c.span(24, 33, 35, 's')
    c.row(33, 24, 'Kk')
    # 가까운 손에 든 두꺼운 실험노트(끈으로 묶었다) — 손보다 먼저
    for y in range(39, 50):
        c.span(y, 5, 13, 'V')
        c.put(5, y, 'x')
        c.put(13, y, 'v')
    c.span(39, 6, 12, 'c')
    c.span(49, 5, 13, 'x')
    c.span(44, 5, 13, 'Q')
    # 두 팔: 굵은 맨팔(혹) · 팔토시 · 뭉툭한 손
    for x0, x1 in ((11, 17), (43, 49)):
        for y in range(25, 42):
            xa, xb = (x0 + 1, x1) if y == 25 else (x0, x1)
            if 33 <= y <= 40:
                tone_row(c, y, xa, xb, 'F', 'F', 'f', nl=0, nd=2)
                if y in (35, 38):
                    c.span(y, xa, xb, 'f')
            else:
                tone_row(c, y, xa, xb, 'S', 'S', 's', 'z', nl=0, nd=2)
        for y in range(41, 46):
            tone_row(c, y, x0, x1, 'S', 'S', 's', nl=0, nd=1)
        c.span(46, x0 + 1, x1 - 1, 's')
        c.put(x0 + 2, 43, 's')
        c.put(x0 + 4, 43, 's')
    for x, y in ((13, 28), (15, 30), (14, 29), (45, 28), (47, 30), (46, 29)):
        c.put(x, y, 'K')
    c.put(14, 30, 'k')
    c.put(46, 30, 'k')
    # 허리띠와 황동 고리, 줄줄이 매단 시약병
    c.span(43, 17, 43, 'L')
    c.span(44, 17, 43, 'L')
    c.row(29, 43, 'QQq')
    c.row(29, 44, 'QQQ')
    for i, x in enumerate(range(18, 43, 3)):
        col = '1234'[i % 4]
        c.row(x, 45, 'cc')
        for y in range(46, 50):
            c.row(x, y, col * 2)
        c.put(x, 46, 'W')
    # 얼굴(이마 · 귀) · 굵은 눈썹 · 수염 · 머리
    for y in range(9, 13):
        c.span(y, 23, 36, 'S')
        c.put(36, y, 's')
    face(c, 23, 13, eyes='small', blush=False, mouth=None)
    for y in (15, 16, 17):
        c.put(22, y, 'S' if y < 17 else 's')
        c.put(37, y, 's')
    c.span(13, 24, 28, 'a')
    c.span(13, 31, 35, 'a')
    c.span(12, 25, 27, 'a')
    c.span(12, 32, 34, 'a')
    c.grid(23, 17, BART_BEARD)
    hair(c, 17, 2, BART_HEAD)
    return outline(c.image(BART_SD))


# ───────── 니카: 가장 작고 마르다(후드 꼭대기 y 14) — 깊은 검은 후드(자주 안감), 눈을 덮는 검은 앞머리(한쪽 눈만 틈으로),
# 창백한 얼굴 · 멍 · 목의 붕대, 팔짱(손가락 없는 장갑), 목에 건 카드 주머니 ─────────

NIKA_SD = {
    **NIKA,
    'k': (30, 28, 36), 'f': (70, 66, 90), 'E': (120, 112, 150), 'e': (170, 160, 196), 'w': (236, 236, 240),
    'p': (230, 196, 200), 'q': (170, 130, 140), 'h': (52, 48, 62), 'z': (176, 160, 170),
}

# 앞머리(얼굴 폭 12 위, 얼굴 y0 부터 네 줄): 왼눈은 덮고 오른눈은 틈으로 반쯤 보인다.
NIKA_FRINGE = [
    'HHHHHHHHHHHH',
    'HHhHHHHHh  H',
    'HHHHhHHH   h',
    ' HhH hH     ',
]


def nika():
    c = Canvas()
    # 가는 다리 · 장화
    for x0 in (25, 31):
        for y in range(55, 60):
            tone_row(c, y, x0, x0 + 3, 'T', 'T', 't', nl=0, nd=1)
        for y in range(60, 63):
            c.span(y, x0 - 1, x0 + 4, 'B')
            c.put(x0 + 4, y, 'b')
        c.span(63, x0 - 1, x0 + 4, 'b')
    # 짧은 망토(무릎 위) — 웅크린 몸, 자락 안감
    for y in range(36, 55):
        k = (y - 36) / 18
        x0, x1 = round(21 - 2 * k), round(38 + 2 * k)
        tone_row(c, y, x0, x1, 'K', 'G', 'k', nl=1, nd=4)
    for y in range(44, 54, 4):
        c.put(23, y, 'k')
        c.put(36, y + 1, 'G')
    c.span(53, 19, 40, 'P')
    c.span(54, 20, 39, 'p')
    # 팔짱: 앞으로 포갠 팔(망토 소매 · 붕대 감은 손목 · 손가락 없는 장갑)
    for y, (x0, x1) in {41: (21, 38), 42: (20, 39), 43: (20, 39), 44: (21, 38), 45: (22, 37)}.items():
        c.span(y, x0, x1, 'K')
        c.put(x0, y, 'G')
    c.span(41, 22, 37, 'G')
    c.span(45, 23, 36, 'k')
    for k in range(4):
        c.put(28 + k, 45 - k, 'k')
    c.row(22, 42, 'WWw')
    c.row(22, 43, 'Www')
    c.row(19, 42, 'gg')
    c.row(18, 43, 'gSSg')
    c.row(19, 44, 'gSg')
    c.row(35, 42, 'WWw')
    c.row(38, 42, 'gg')
    c.row(38, 43, 'Sg')
    # 목의 붕대 · 목에 건 카드 주머니
    c.span(36, 27, 32, 'W')
    c.span(37, 27, 32, 'w')
    c.put(29, 38, 'Q')
    c.row(28, 39, 'UUU')
    c.row(28, 40, 'UQU')
    # 깊은 후드(검정 · 자주 안감 테) — 그 안에 검은 머리, 얼굴, 앞머리
    c.oval([15, 14, 44, 41], 'K')
    c.oval([16, 15, 30, 30], 'G')
    c.oval([18, 16, 41, 40], 'K')
    c.poly([(36, 18), (44, 26), (43, 38), (38, 40)], 'k')
    c.oval([20, 19, 39, 38], 'P')
    c.oval([21, 20, 38, 38], 'H')
    face(c, 24, 24, w=12, eyes='small', blush=False)
    c.put(26, 29, 'u')
    c.grid(24, 24, NIKA_FRINGE)
    return outline(c.image(NIKA_SD))


# ───────── 고슈: 쪼그려 앉아 땅을 본다 — 얼굴을 덮는 헝클어진 회색 갈기(눈만 보인다), 모피 · 가죽, 이끼 녹색 띠,
# 땅을 짚은 손의 길고 두꺼운 손톱, 무릎을 세운 다리, 목에 건 뼈와 깃털 ─────────

GOSH_SD = {**GOSH, 'w': (250, 226, 150), 'Q': (72, 64, 62)}


def gosh():
    rnd = random.Random(23)
    c = Canvas()
    # 넓게 벌린 발(발싸개) · 가죽 바지의 정강이
    for x0 in (13, 37):
        c.poly([(x0 + 2, 46), (x0 + 9, 46), (x0 + 10, 57), (x0 + 1, 57)], 'L')
        c.span(50, x0 + 2, x0 + 9, 'H')
        c.poly([(x0 - 1, 56), (x0 + 12, 56), (x0 + 12, 63), (x0 - 1, 63)], 'l')
        for y in (58, 60, 62):
            c.span(y, x0, x0 + 11, 'H')
    # 세운 무릎(앞으로 튀어나온 둥근 무릎)
    for x0 in (12, 36):
        c.oval([x0, 36, x0 + 12, 48], 'L')
        c.oval([x0 + 2, 37, x0 + 8, 43], 'l')
    # 무릎 사이 웅크린 몸통: 모피 · 무두질한 가죽 · 이끼 녹색 띠
    c.poly([(22, 34), (38, 34), (37, 54), (23, 54)], 'H')
    c.poly([(23, 34), (37, 34), (36, 42), (24, 42)], 'F')
    c.span(43, 23, 37, 'f')
    c.span(48, 23, 37, 'G')
    c.span(49, 23, 37, 'g')
    # 무릎 위에 걸친 두 팔과 늘어뜨린 손(길고 두꺼운 손톱) — 팔뚝에 모피 토시
    for x0 in (8, 46):
        for y in range(31, 45):
            tone_row(c, y, x0 + 1, x0 + 6, 'S', 'S', 's', nl=0, nd=2)
        c.span(37, x0 + 1, x0 + 6, 'F')
        c.span(38, x0 + 1, x0 + 6, 'F')
        c.span(39, x0 + 1, x0 + 6, 'f')
        c.oval([x0, 43, x0 + 7, 50], 'S')
        c.span(49, x0 + 1, x0 + 6, 's')
        for k in range(4):
            c.put(x0 + 1 + k * 2, 51, 'n')
            c.put(x0 + 1 + k * 2, 52, 'n')
    # 갈기: 머리통 · 얼굴을 덮고 가슴까지 흘러내린다 — 눈만 보인다
    c.oval([13, 7, 47, 36], 'M')
    c.poly([(16, 28), (44, 28), (40, 44), (30, 48), (20, 44)], 'M')
    c.oval([16, 8, 34, 22], 'N')
    c.oval([19, 10, 45, 30], 'M')
    # 얼굴 그늘(갈기 틈) · 황갈색 눈(빛점) · 코끝
    c.oval([20, 19, 40, 31], 'q')
    c.oval([22, 21, 38, 30], 'Q')
    c.row(23, 24, 'zew')
    c.row(34, 24, 'ewz')
    c.row(23, 25, 'zzz')
    c.row(34, 25, 'zzz')
    c.row(29, 27, 'sS')
    c.row(29, 28, 'zz')
    # 앞머리 갈래(이마를 덮고 눈 위까지) · 수염 갈래(입을 덮고 가슴까지) — 한 칸 굵기, 길이가 제각각
    for x in range(17, 44, 2):
        end = (22 if 22 <= x <= 39 else 27) + rnd.randint(0, 2)
        ch = 'mNm'[rnd.randint(0, 2)] if x < 30 else 'mqm'[rnd.randint(0, 2)]
        for y in range(11 + rnd.randint(0, 3), end):
            c.put(x + (1 if y > end - 3 and x > 30 else 0), y, ch)
    for x in range(19, 42, 2):
        top = 28 + rnd.randint(0, 2)
        end = 41 + rnd.randint(0, 6) - abs(x - 30) // 3
        for y in range(top, end):
            c.put(x, y, 'm' if x % 4 else 'q')
    for x, y in ((14, 12), (11, 19), (47, 14), (49, 22), (48, 30), (12, 28), (30, 6), (23, 7), (38, 7), (21, 46), (39, 46)):
        c.put(x, y, 'M')
    c.poly([(42, 8), (48, 11), (45, 15)], 'm')
    c.poly([(14, 10), (20, 6), (19, 11)], 'N')
    # 목에 건 뼈와 깃털 끈(수염 위로)
    for x, y in ((22, 39), (25, 41), (30, 42), (35, 41), (38, 39)):
        c.put(x, y, 'W')
    c.row(29, 43, 'PP')
    c.row(30, 44, 'P')
    return outline(c.image(GOSH_SD))


SPRITES = [
    (kelly, 'party/kelly_battle.png', 52),
    (kelly_free, 'party/kelly_free_battle.png', 52),
    (rin, 'party/rin_battle.png', 55),
    (yuan, 'party/yuan_battle.png', 56),
    (obel, 'party/obel_battle.png', 56),
    (bart, 'party/bart_battle.png', 47),
    (nika, 'party/nika_battle.png', 55),
    (gosh, 'party/gosh_battle.png', 48),
]


def build():
    for fn, path, legs_from in SPRITES:
        save(strip(frames(fn, legs_from)), IMG / path)


def preview(out):
    """일행 나란히: 위는 크게(×5), 아래는 게임 크기에 가깝게(×2)."""
    figs = [fn() for fn, _, _ in SPRITES]
    S = 5
    board = Image.new('RGBA', (len(figs) * (64 * S + 8) + 8, 64 * S + 64 * 2 + 32), (48, 52, 66, 255))
    for i, f in enumerate(figs):
        board.alpha_composite(f.resize((64 * S, 64 * S), Image.NEAREST), (8 + i * (64 * S + 8), 8))
        board.alpha_composite(f.resize((128, 128), Image.NEAREST), (8 + i * 136, 64 * S + 20))
    board.save(out)
    print(out, board.size)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 2 and sys.argv[1] == 'preview':
        preview(sys.argv[2])
    else:
        build()
