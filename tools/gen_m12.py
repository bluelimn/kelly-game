"""M12 그림(17~19장): 로엔 서쪽에서 아르베인 관문까지 — 새 적 8종, 지킬 것 둘, 전투 배경 8장.

적은 오른쪽을, 지킬 것(호위)은 왼쪽을 본다(gen_m4.py·gen_m7.py·gen_m10.py·gen_m11.py 와 같은 약속). 모두 2프레임 대기 동작 — 6칸 동작
시트(공격·술법·피격·쓰러짐)는 gen_anims.py 가 덧붙인다(지킬 것은 2칸 그대로). 격자 문자는 gen_m11.PAL(pixel.PALETTE · M4 · M7 · M8 ·
M9 · M10 · M11) 에 아래 M12_COLORS(키릴 문자 몇)를 더한 것. 격자의 바깥 테두리는 edge() 가 빠진 자리만 채운다.
  - 노마 삼형제(우두머리 셋): 자플랜 무가 노마 가문. 셋 다 각지게 재단한 강철 회색 상의에 진홍 깃, 왼 가슴에 순번대로 놋쇠 단추
    하나·둘·셋. 한 노마(장남) — 짧게 친 머리, 각진 턱, 왼쪽 눈썹 끝의 흉, 빼 든 장검, 큰 키. 이 노마(차남) — 형과 엇비슷한 얼굴,
    더 마르고 목이 길다, 두 손에 공방제 연발 쇠뇌(위에 살 다섯 든 나무 상자). 요 노마(막내) — 형들보다 머리 하나 작다(칸 아래쪽),
    볼에 주근깨, 양 허벅지에 단검(하나는 빼 들었다), 짝짝이 장화(앞발은 경비대의 검은 장화).
  - 노엘(우두머리): 벨류엔 회수과의 결계형 술사. 회색 여행 외투, 마른 몸, 앞으로 편 누런 손바닥과 그 앞의 옅은 결계 막.
  - 비앙카 세렌(우두머리): 특무 집검관. 몸에 맞춘 남색 코트(소매 끝 은색 선 두 줄), 흰 장갑, 가죽 어깨·가슴 갑주, 목덜미에서
    짧게 묶은 검은 머리, 곧은 실용 장검, 뒤허리 칼집의 가는 홈들. 꼿꼿한 자세.
  - 파스칼(우두머리): 회수과 서기. 갈색 말 위에서 회색 외투 속 나무 상자(소문 카드)를 끌어안았다 — 고삐는 놓칠 듯 늘어지고 카드 두 장이
    뒤로 날린다.
  - 메뚜기 떼(짐승): 황록색 메뚜기 구름과 뜯긴 밀 이삭 조각.
  - 갈매기 떼(짐승): 흰 몸·회색 날개·노란 부리 셋, 하나는 마른 생선을 물었다.
  - 문서 뭉치(지킬 것): 기름천에 싼 종이 뭉치 위로 외투·털가죽·망토를 겹쳐 덮은 「사람 지붕」, 처마 끝에서 빗물이 떨어진다.
  - 아르베인 국경 관문(지킬 것): 지붕이 꺼진 낡은 문루(바랜 청색·돌), 열린 두꺼운 문짝, 앞에 닭 셋, 날 없는 창 자루를 든 작은 할머니.
배경(산사태 관문·곡물청 헛간·밀밭 사잇길·세관 마당·빗속 여울·통과로 짐칸·안장 고개·아르베인 관문)은 아래쪽에서 코드로 그린다 —
대화·명령 창이 덮는 y 198 아래는 단순하게 둔다. 로엔 서쪽은 8월 말, 밀이 다 익어 금빛이다.
"""
import math
import random
import sys

from PIL import Image, ImageDraw

from gen_m4 import breathing
from gen_m4_bg import finish, gradient, lerp, sack, shade, speckle
from gen_m7 import far_trees, overlay, reeds, ripples
from gen_m9 import cairn, mountains, pebble, smoke_line, soft_glow, wash
from gen_m10 import HORSE, stick, wheat_band
from gen_m11 import PAL as M11_PAL, flame, rain, torch
import hd_bg
import hd_draw
from pixel import IMG, breathe, grid_to_image, pad_to, recolor, save, strip

M12_COLORS = {
    'Д': (126, 132, 142),   # 노마 강철 회색 상의
    'Л': (86, 92, 104),     # 강철 회색 그늘
    'П': (164, 170, 180),   # 강철 회색 밝은 면
    'Ъ': (172, 184, 70),    # 메뚜기 황록
    'Ы': (110, 124, 46),    # 메뚜기 그늘
    'Ь': (222, 224, 150),   # 메뚜기 날개
    'У': (214, 190, 110),   # 노엘의 누런 손바닥
    'Ф': (156, 130, 72),    # 기름천
    'Й': (110, 92, 52),     # 기름천 그늘
    'г': (112, 138, 168),   # 아르베인 바랜 청색
    'д': (78, 98, 128),     # 바랜 청색 그늘
    'ж': (156, 178, 200),   # 바랜 청색 밝은 면
}
PAL = dict(M11_PAL, **M12_COLORS)
C = PAL
OUTLINE = C['O']


def sprite(rows, name, colors=None):
    img = grid_to_image(rows, name, PAL)
    return recolor(img, colors) if colors else img


def put(base, rows, name, xy, colors=None):
    base.alpha_composite(sprite(rows, name, colors), xy)
    return base


def dot(img, x, y, ch, alpha=255):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), C[ch] + (alpha,))


def edge(img):
    """외곽선이 빠진 자리만 채운다: 외곽선 색이 아닌 칸과 맞닿은 투명 칸에 외곽선(이미 그은 선 바깥으로 두 겹이 되지 않는다)."""
    out = img.copy()
    src, dst = img.load(), out.load()
    for y in range(img.height):
        for x in range(img.width):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < img.width and 0 <= ny < img.height:
                    r, g, b, a = src[nx, ny]
                    if a == 255 and (r, g, b) != OUTLINE:
                        dst[x, y] = OUTLINE + (255,)
                        break
    return out


def blob(img, pts, ch):
    """다각형 하나를 한 색으로 칠한다(작은 칸이라 계단처럼 찍힌다)."""
    ImageDraw.Draw(img).polygon(pts, fill=C[ch] + (255,))


def oval(img, box, ch):
    ImageDraw.Draw(img).ellipse(box, fill=C[ch] + (255,))


def line(img, pts, ch, width=1):
    ImageDraw.Draw(img).line(pts, fill=C[ch] + (255,), width=width)


# ───────── 한 노마 (우두머리, 오른쪽을 본다) ─────────

# 노마 가문 장남, 스물다섯쯤. 짧게 친 짙은 머리(위가 평평하다), 각진 턱, 왼쪽 눈썹 끝을 가로지른 흉(u), 굳게 다문 입. 각지게 재단한
# 강철 회색 상의(가운데 여밈선 Л, 반듯한 아랫단), 진홍 깃, 왼 가슴의 놋쇠 단추 하나(!). 칼집 띠, 짙은 바지, 무릎까지 오는 장화.
# 셋 가운데 가장 크다 — 칸 위 끝까지 선다.
HAN_NOMA = [
    "........OOOOOOO",
    ".......O%%%%%%%OO",
    "......O%%%%%%%%%%O",
    "......O%%%%%%%%%%O",
    "......O%%%%SSuSSSO",
    "......O%%%SSSuOOSO",
    "......O%%SSSSuSOESO",
    "......O%%SSSSSSSSSSO",
    "......O%SSSSSSSSSSSO",
    "......O%sSSSSSSSOOOO",
    "......OssSSSSSSSSSO",
    "......OssSSSSSSSSsO",
    ".......OOsssssssOO",
    ".........OsssssO",
    ".......OO0000000OO",
    ".....OOДД0000000ДДOO",
    "....OПДДДДД00Д00ДДДДO",
    "...OПДДДДДДДЛДДДДДДДДO",
    "...OПДДOДДДДЛДДДДДOДДO",
    "...OПДДOДДДДЛД!ДДДOДДO",
    "...OПДДOДДДДЛДДДДДOДДO",
    "...OПДДOДДДДЛДДДДДOДДO",
    "...OЛДДOДДДДЛДДДДДOДДO",
    "...OЛДДOДДДДЛДДДДДOДДO",
    "...OЛДДOДДДДЛДДДДДOДДO",
    "...OSSSOBBBBBCBBBBOSSSO",
    "...OSSSOДДДДЛДДДДДOSSSO",
    "...OOOOOДДДДЛДДДДДOOOOO",
    "....OЛДДДДДДЛДДДДДДO",
    "....OЛДДДДДДЛДДДДДДO",
    "....OOOOOOOOOOOOOOOO",
    "......OЛЛЛЛЛЛЛЛЛЛO",
    "......OЛЛЛЛЛOOЛЛЛЛO",
    "......OЛЛЛЛO..OЛЛЛO",
    "......OЛЛЛЛO..OЛЛЛO",
    "......OBBBBO..OBBBO",
    "......OBbBBO..OBbBO",
    "......OBbBBO..OBbBO",
    ".....OBBBBBO.OBBBBO",
    ".....OOOOOOO.OOOOOO",
]


def han_noma():
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 4, 44 - len(HAN_NOMA)
    # 뒤허리의 칼집(장검을 빼서 비었다 — 놋쇠 입구)
    sheath = stick((44, 44), (ox + 6, oy + 26), (ox - 1, oy + 37), 'B', tip='C', tip_len=1, width=2)
    img.alpha_composite(sheath)
    img.alpha_composite(sprite(HAN_NOMA, 'han_noma'), (ox, oy))
    dot(img, ox + 5, oy + 26, 'C'), dot(img, ox + 4, oy + 27, 'C')
    # 빼 든 장검: 앞손에서 앞 위로 길게, 놋쇠 코등이, 두 겹 날
    hx, hy = ox + 20, oy + 25
    blade = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    line(blade, [(hx + 3, hy - 3), (hx + 18, hy - 18)], 'j')
    line(blade, [(hx + 4, hy - 3), (hx + 18, hy - 17)], 'i')
    for x, y in ((hx + 1, hy - 3), (hx + 2, hy - 2), (hx + 3, hy - 1), (hx + 4, hy)):
        dot(blade, x, y, 'C')
    dot(blade, hx + 1, hy, 'B'), dot(blade, hx + 2, hy - 1, 'B')
    img.alpha_composite(edge(blade))
    dot(img, hx, hy + 1, 'S'), dot(img, hx + 1, hy, 'S'), dot(img, hx, hy, 'S')
    return edge(img)


# ───────── 이 노마 (우두머리, 오른쪽을 본다) ─────────

# 차남, 스물셋쯤. 형과 엇비슷한 얼굴(흉 없음), 더 마르고 목이 길다, 셈하느라 살짝 벌린 입(u). 같은 강철 회색 상의, 놋쇠 단추 둘.
# 두 손으로 앞을 겨눈 공방제 연발 쇠뇌(REPEATER) — 위에 살 다섯 든 나무 상자. 등에는 갈아 끼울 살을 담은 살통(QUIVER).
I_NOMA = [
    "........OOOOOO",
    ".......O%%%%%%OO",
    "......O%%%%%%%%%O",
    "......O%%%%%%%%%O",
    "......O%%%SSSSSSO",
    "......O%%SSSSOOSO",
    "......O%%SSSSSSOESO",
    "......O%SSSSSSSSSSSO",
    "......O%SSSSSSSSSSO",
    "......O%sSSSSSSuSSO",
    "......OssSSSSSSSSO",
    ".......OOssssssOO",
    ".........OsssO",
    ".........OsssO",
    ".........OsssO",
    "........OO000OO",
    "......OOДД000ДДOO",
    ".....OПДДДДЛДДДДДO",
    "....OПДДДДДЛД!ДДДO",
    "....OПДДДДДЛДДДДДO",
    "....OПДДДДДЛД!ДДДO",
    "....OЛДДДДДЛДДДДДO",
    "....OЛДДДДДЛДДДДДO",
    "....OЛДДДДДЛДДДДДO",
    "....OBBBBBBCBBBBBO",
    "....OЛДДДДДЛДДДДДO",
    "....OЛДДДДДЛДДДДДO",
    "....OOOOOOOOOOOOOO",
    ".....OЛЛЛЛЛЛЛЛЛO",
    ".....OЛЛЛЛOOЛЛЛЛO",
    ".....OЛЛЛO..OЛЛЛO",
    ".....OЛЛЛO..OЛЛЛO",
    ".....OЛЛЛO..OЛЛЛO",
    ".....OBBBO..OBBBO",
    ".....OBbBO..OBbBO",
    "....OBBBBO.OBBBBO",
    "....OOOOOO.OOOOOO",
]
# 연발 쇠뇌: 나무 몸(w), 위에 얹은 나무 상자(@·w)에서 살 끝 다섯(z)이 솟았다, 쇠 활(i·j)과 시위, 걸린 살 하나. 두 손(S)이 몸을 쥐었다.
REPEATER = [
    ".....OOOOOOOOOOO....O..",
    ".....OzOzOzOzOzO...OiO.",
    "....OOwwwwwwwwwwO..OiO.",
    "....Ow@w@w@w@w@wO..OiO.",
    "OOOOOwwwwwwwwwwwOOOOiOOO",
    "OSSwwwwwwwwwwwwwwwwwizzjO",
    "OSSOSSOOOOOOOOOOOOOOiOOO",
    ".OOOOOO............OiO.",
    "...................OiO.",
    "....................O..",
]


QUIVER = [
    ".O.O.O",
    "OzOzOzO",
    "OBBBBBO",
    "OBbBBBO",
    "OBBBBBO",
    "OBbBBBO",
    "OBBBBBO",
    "OBbBBBO",
    "OBBBBBO",
    "OOOOOOO",
]


def i_noma():
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 5, 44 - len(I_NOMA)
    img.alpha_composite(sprite(QUIVER, 'quiver'), (ox, oy + 13))
    img.alpha_composite(sprite(I_NOMA, 'i_noma'), (ox, oy))
    img.alpha_composite(sprite(REPEATER, 'repeater'), (ox + 10, oy + 15))
    return edge(img)


# ───────── 요 노마 (우두머리, 오른쪽을 본다) ─────────

# 막내, 열여덟쯤 — 형들보다 머리 하나 작아 칸 아래쪽에 선다. 정수리에 뻗친 짧은 머리, 볼의 주근깨(<), 아직 각이 없는 턱, 말하다 만
# 입. 같은 강철 회색 상의(조금 크다), 놋쇠 단추 셋. 양 허벅지에 단검집 — 뒷다리 것에는 자루가 꽂혔고 앞다리 것은 비었다(앞손에
# 빼 들었다). 짝짝이 장화: 뒷발은 갈색 장화, 앞발은 경비대의 검은 장화(쇠 버클).
YO_NOMA = [
    "..........O.O",
    ".......OOOO%O%O",
    "......O%%%%%%%%O",
    ".....O%%%%%%%%%%O",
    ".....O%%%%SSSSSSO",
    ".....O%%%SSSSOOSO",
    ".....O%%SSSSSSOESO",
    ".....O%SS<S<SSSSSSO",
    ".....O%SSS<S<SSSSO",
    ".....OsSSSSSSSSOSO",
    "......OsSSSSSSSSO",
    ".......OOsssssOO",
    ".........OsssO",
    ".......OO00000OO",
    ".....OOДД00000ДДO",
    "....OПДДДДДЛДДДДДO",
    "...OПДДOДДДЛД!ДДOДO",
    "...OПДДOДДДЛДДДДOДO",
    "...OЛДДOДДДЛД!ДДOДO",
    "...OЛДДOДДДЛДДДДOДO",
    "...OЛДДOДДДЛД!ДДOSSO",
    "...OSSSOBBBBCBBBOSSO",
    "...OOOOOДДДЛДДДДOOO",
    "....OЛДДДДДЛДДДДДO",
    "....OOOOOOOOOOOOOO",
    ".....OЛBwЛЛЛЛЛBBO",
    ".....OЛBBЛЛOOЛBBЛO",
    ".....OЛЛЛO..OЛЛЛO",
    ".....OЛЛЛO..OЛЛЛO",
    ".....OBBBO..O777O",
    ".....OBbBO..O7j7O",
    "....OBBBBO.O7777O",
    "....OOOOOO.OOOOOO",
]
# 빼 든 단검: 앞으로 낮게 겨눈 짧은 날, 작은 코등이
YO_DAGGER = [
    "OOO.......",
    "OwOOOOOOO.",
    "OwiOjjjjjOO",
    "OwOOiiiiiijO",
    "OOO.OOOOOOO",
]


def yo_noma():
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 8, 44 - len(YO_NOMA)
    img.alpha_composite(sprite(YO_NOMA, 'yo_noma'), (ox, oy))
    img.alpha_composite(sprite(YO_DAGGER, 'yo_dagger'), (ox + 18, oy + 19))
    dot(img, ox + 18, oy + 21, 'S')
    return edge(img)


# ───────── 노엘 (우두머리, 오른쪽을 본다) ─────────

# 벨류엔 회수과의 결계형 술사, 스물여덟. 어깨에 닿는 바랜 갈색 머리, 창백하고 마른 얼굴, 눈 밑 그늘(u), 얕은 숨에 벌어진 입.
# 무릎까지 오는 회색 여행 외투(목에 젖힌 두건), 가죽 띠. 앞팔을 앞으로 뻗어 누런 손바닥(У)을 폈다 — 그 앞에 옅은 결계 막.
NOEL = [
    "........OOOOO",
    ".......OhhhhhOO",
    "......OhhhhhhhhO",
    ".....OhhhhhhhhhhO",
    ".....OhhhheeeeeeO",
    ".....OhhheeeeOOeO",
    ".....OhhheeeeeeOEeO",
    ".....OhhheeeeeuueeeO",
    ".....OhhheeeeeeeeeO",
    ".....OhhheeeeeeeOeO",
    ".....OhhhOeeeeeeeO",
    "......OhhOOeeeeOO",
    "......OhhO.OeeeO",
    "......OOOωοοeeeοO",
    ".....OωοοοπππποοO",
    "....OοοοοοοποοοοοO",
    "...OοοOοοοοποοοοοOOOOOOO",
    "...OοοOοοοοποοοοοοοοοοοO",
    "...OοοOοοοοποοοοοπππππO",
    "...OποOοοοοποοοοOOOOOO",
    "...OπeeOοοοποοοοO",
    "...OeeeOοοοποοοοO",
    "...OOOOBBBBCBBBBO",
    "....OοοοοοοποοοοO",
    "....OοοοοοοποοοοO",
    "....OποοοοοποοοοοO",
    "....OποοοοοποοοοοO",
    "....OπποοοοποοοοοO",
    "....OπποοοοποοοοοO",
    "....OπποοοοOOοοοοO",
    "....OOOOOOO..OOOOO",
    "......OPPO...OPPO",
    "......OPPO...OPPO",
    "......OPPO...OPPO",
    ".....OBBBO..OBBBO",
    ".....OOOOO..OOOOO",
]
NOEL_COLORS = {C['h']: (128, 106, 84), C['e']: (232, 214, 200)}


def noel(frame=0):
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 5, 44 - len(NOEL)
    body = sprite(NOEL, 'noel', NOEL_COLORS)
    if frame:
        body = breathe(body, 22)
    img.alpha_composite(body, (ox, oy))
    # 편 손바닥(누렇다): 앞팔 끝에서 손가락이 위로 선다
    px, py = ox + 23, oy + 14 + frame
    for x, y in ((px, py + 1), (px + 1, py + 1), (px, py + 2), (px + 1, py + 2), (px, py + 3), (px + 1, py + 3), (px, py + 4),
                 (px + 1, py + 4), (px + 2, py + 2), (px + 2, py + 3), (px - 1, py + 3), (px - 1, py + 4)):
        dot(img, x, y, 'У')
    for x in (px, px + 2):
        dot(img, x, py, 'У')
    dot(img, px + 1, py + 5, 'У')
    img = edge(img)
    # 결계 막: 손바닥 앞의 옅은 세로 렌즈(가장자리만 조금 밝다). 둘째 칸은 빛이 한 칸 흔들린다.
    cx, cy, rx, ry = px + 8, oy + 17, 3, 13
    ward = Image.new('RGBA', img.size, (0, 0, 0, 0))
    for y in range(cy - ry, cy + ry + 1):
        hw = rx * max(0.0, 1 - ((y - cy) / ry) ** 2) ** 0.5
        for x in range(round(cx - hw), round(cx + hw) + 1):
            dot(ward, x, y, '5', 70)
        rim = round(cx + hw) if (y + frame) % 3 else round(cx - hw)
        dot(ward, rim, y, 'χ', 170)
        dot(ward, round(cx - hw) - 1, y, 'χ', 90)
    for k in range(3):
        dot(ward, cx - 1 + k, cy - ry + 3 + k * 9 + frame, 'W', 200)
    ward.alpha_composite(img)
    return ward


# ───────── 비앙카 세렌 (우두머리, 오른쪽을 본다) ─────────

# 스물여덟. 뒤로 단정히 넘겨 목덜미에서 짧게 묶은 검은 머리(뒤로 삐죽 나온 묶음 끝), 옅은 회청색 눈, 표정 없는 입. 몸에 맞춘 남색
# 코트(가운데 여밈선 L), 가죽 어깨 갑주(A·a)와 가슴 갑주, 가슴의 작은 은 문장, 소매 끝의 은색 선 두 줄(M), 흰 장갑(W).
# 키가 크고 마른 몸, 다리를 붙이고 꼿꼿이 섰다.
BIANCA = [
    "........OOOOOO",
    ".......OκκκκκκOO",
    "......OκλκκκκκκκO",
    "......OκκκκκκκκκO",
    "......OκκκκSSSSSO",
    "......OκκκSSSSOOSO",
    "......OκκκSSSSSSOTSO",
    "....OO.OκSSSSSSSSSSO",
    "...OκκOκκSSSSSSSSSO",
    "...OκκκκκSSSSSSSuSO",
    "....OOOOκSSSSSSSSO",
    ".......OOssssssO",
    "........OsssO",
    "......OOnNssNnOO",
    "....OAANNNNNLNNNNAAO",
    "...OaAAONNNNLNNNNOAAO",
    "...ONNNOAAAALAAAAONNO",
    "...ONNNOAAAMLAAAAONNO",
    "...ONNNOAAAALAAAAONNO",
    "...ONNNOaAAALAAAaONNO",
    "...OMMMONNNNLNNNNOMMO",
    "...ONNNONNNNLNNNNONNO",
    "...OMMMOBBBBMBBBBOMMO",
    "...OWWWONNNNLNNNNOWWO",
    "...OOOOONNNNLNNNNOOOO",
    "....ONNNNNNNLNNNNNO",
    "....OnNNNNNNLNNNNNO",
    "....OnNNNNNNLNNNNNO",
    "....OnNNNNNNLNNNNNO",
    "....OnNNNNNOONNNNNO",
    "....OOOOOOO..OOOOOO",
    "......OnnO...OnnO",
    "......OnnO...OnnO",
    "......OBBO...OBBO",
    "......OBbO...OBbO",
    "......OBbO...OBbO",
    ".....OBBBO..OBBBO",
    ".....OOOOO..OOOOO",
]


def bianca():
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 6, 44 - len(BIANCA)
    # 뒤허리의 칼집: 가는 홈이 줄지어 났다(밝은 칸 · 짙은 칸이 번갈아)
    sx0, sy0, sx1, sy1 = ox + 6, oy + 22, ox - 3, oy + 35
    sheath = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    n = max(abs(sx1 - sx0), abs(sy1 - sy0))
    for k in range(n + 1):
        x = round(sx0 + (sx1 - sx0) * k / n)
        y = round(sy0 + (sy1 - sy0) * k / n)
        dot(sheath, x, y, 'B'), dot(sheath, x, y + 1, 'B')
        if 1 < k < n and k % 2 == 0:
            dot(sheath, x, y, 'r')
    dot(sheath, sx0, sy0, 'M'), dot(sheath, sx0, sy0 + 1, 'M'), dot(sheath, sx1, sy1 + 1, 'M')
    img.alpha_composite(edge(sheath))
    img.alpha_composite(sprite(BIANCA, 'bianca'), (ox, oy))
    # 빼 든 곧은 장검: 장식 없는 날, 짙은 코등이, 앞으로 비스듬히 겨눈 자세
    hx, hy = ox + 19, oy + 23
    blade = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    line(blade, [(hx + 3, hy - 2), (hx + 17, hy - 12)], 'j')
    line(blade, [(hx + 4, hy - 1), (hx + 17, hy - 11)], 'i')
    for x, y in ((hx + 2, hy - 3), (hx + 2, hy - 2), (hx + 3, hy), (hx + 3, hy + 1)):
        dot(blade, x, y, 'I')
    dot(blade, hx + 1, hy - 1, 'B'), dot(blade, hx + 2, hy - 1, 'B')
    img.alpha_composite(edge(blade))
    dot(img, hx, hy, 'W'), dot(img, hx + 1, hy, 'W'), dot(img, hx, hy - 1, 'W')
    return edge(img)


# ───────── 파스칼 (우두머리, 말 위 — 오른쪽을 본다) ─────────

# 회수과 서기, 스물 남짓. 헝클어진 밤색 머리, 놀라 벌린 입, 회색 외투(앞섶이 불룩하다 — 나무 상자를 끌어안았다). 말은 갈색(gen_m10 의
# 작은 말을 달리는 다리로), 남색 안장 깔개(은 테). 고삐는 손에서 미끄러져 늘어지고, 상자 틈에서 카드 두 장이 뒤로 날린다.
PASCAL = [
    "...OOOOO.",
    "..OhhhhhOO",
    ".OhhhhhhhhO",
    ".OhhhhSSSSO",
    ".OhhhSSOSOSO",
    ".OhhSSSSSEO",
    ".OhhSSSSSSSO",
    "..OhSSSSSOSO",
    "...OOssssOO",
    "..OOωsssωO",
    ".OωοοοοοοοO",
    "OοοοwwwwwοO",
    "Oοοw@w@w@wO",
    "OοοwwwwwwwSO",
    "OποοοοοοοοSSO",
    "OπποοοοοοοOO",
    ".OBBBBCBBBO",
    ".OπποοοοοοO",
    "..OPPPPPPPO",
    "..OPPPPPPPPO",
    ".......OPPO",
    ".......OPPO",
    ".......OBBO",
    "......OBBBO",
    "......OOOOO",
]
HORSE_RUN_LEGS = [
    "ς...ΦυυΦ.ΦυυΦ....ΦυυΦυυ.........",
    "...ΦυΦ....ΦυΦ.....ΦυΦ.Φυ........",
    "..ΦυΦ......ΦυΦ.....ΦυΦ.Φυ.......",
    ".ΦυΦ........Φυ......Φυ..Φυ......",
    "QQQ.........QQ......QQ...QQ.....",
]
SADDLE_NAVY = [
    "..AAAAAAA..",
    "MNNNNNNNNNM",
    "MNLNNNNNLNM",
    "MNNNNNNNNNM",
    ".MMMMMMMMM.",
]
CARD = [
    "OOOO",
    "OWWO",
    "OGWO",
    "OWWO",
    "OOOO",
]


def pascal(frame=0):
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    horse = edge(sprite(HORSE[:14] + HORSE_RUN_LEGS, 'horse_run'))
    hx, hy = 6, 44 - horse.height
    img.alpha_composite(horse, (hx, hy))
    put(img, SADDLE_NAVY, 'saddle_navy', (hx + 6, hy + 6))
    rider = sprite(PASCAL, 'pascal')
    img.alpha_composite(rider, (hx + 8, hy - 15))
    img = edge(img)
    # 놓칠 듯 늘어진 고삐: 손에서 말 입까지 처진 줄
    rx, ry = hx + 19, hy - 1
    for k, (x, y) in enumerate(((rx, ry + 1), (rx + 1, ry + 2), (rx + 2, ry + 3), (rx + 3, ry + 4), (rx + 4, ry + 4), (rx + 5, ry + 4),
                                (rx + 6, ry + 3), (rx + 7, ry + 2), (rx + 8, ry + 1), (rx + 9, ry))):
        if img.getpixel((x, y))[3] == 0 or k > 6:
            dot(img, x, y, 'Γ')
    # 날리는 카드 둘(둘째 칸은 한 칸씩 더 뒤로·위로)
    for k, (cx, cy) in enumerate(((hx + 1, hy - 14), (hx - 4, hy - 7))):
        card = sprite(CARD, 'card')
        if (k + frame) % 2:
            card = card.rotate(90, expand=True)
        img.alpha_composite(card, (cx - frame, cy - frame * (1 + k)))
    return img


# ───────── 메뚜기 떼 (짐승, 오른쪽을 본다) ─────────

# 황록색 메뚜기 구름: 앞쪽 큰 메뚜기 둘(접은 뒷다리·더듬이)과 뒤의 작은 메뚜기들, 사이사이 뜯긴 밀 이삭 조각(+·-).
LOCUST_BIG = [
    ".....Ы.Ы.",
    "..ЬЬЬЬЬ.Ы",
    ".ЬЬЬЬЬЪЪЪ",
    "ЫЪЪЪЪЪЪЪO",
    "..ЫЫЫ.Ы..",
    ".Ы...Ы.Ы.",
]
LOCUST_SMALL = [
    ".ЬЬ.",
    "ЫЪЪO",
]
EAR = [
    ".+.",
    "+-+",
    ".+-",
]


def locusts(frame=0):
    img = Image.new('RGBA', (40, 28), (0, 0, 0, 0))
    rnd = random.Random(1201)
    # 메뚜기 구름의 옅은 그늘(뒤)
    haze = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(haze).ellipse((3, 3, 37, 25), fill=C['Ы'] + (34,))
    img.alpha_composite(haze)
    small = sprite(LOCUST_SMALL, 'locust_small')
    spots = [(4, 6), (11, 3), (19, 2), (27, 4), (33, 8), (6, 14), (14, 10), (31, 15), (24, 11), (9, 20), (3, 11), (34, 21), (18, 7)]
    for k, (x, y) in enumerate(spots):
        jx, jy = rnd.choice((-1, 0, 1)), rnd.choice((-1, 0, 1))
        if frame:
            x, y = x + jx, y + jy
        s = small if k % 3 else small.transpose(Image.FLIP_LEFT_RIGHT)
        img.alpha_composite(edge(pad_to(s, 6, 4, anchor='center')), (x - 1, y - 1))
    for x, y in ((22, 21), (14, 17), (29, 2)):
        img.alpha_composite(edge(pad_to(sprite(EAR, 'ear'), 5, 5, anchor='center')), (x - 1 + frame, y - 1 - frame))
    big = edge(pad_to(sprite(LOCUST_BIG, 'locust_big'), 11, 8, anchor='center'))
    img.alpha_composite(big, (15, 13 + frame))
    img.alpha_composite(big, (25, 6 - frame))
    return img


# ───────── 갈매기 떼 (짐승, 오른쪽을 본다) ─────────

# 흰 몸(Ω·W), 회색 날개(И·Ц)와 검은 날개 끝(κ), 노란 부리(Ч). 날개를 든 놈, 내린 놈, 앞에서 마른 생선(Б·З)을 문 놈.
GULL_UP = [
    "..κ.........",
    "..ИИ........",
    "...ИИ.......",
    "...ЦИИ......",
    "....ЦИΩΩ....",
    "..ΩΩΩΩΩΩΩΩЧЧ",
    "...ΩΩΩΩΩΩκ..",
    "....ΨΨΩΩ....",
]
GULL_DOWN = [
    "...ΩΩΩΩΩΩЧЧ.",
    "..ΩΩΩИИΩκ...",
    "...ΨИИЦΩ....",
    "....ИИЦ.....",
    ".....ИЦ.....",
    ".....κκ.....",
]
GULL_FISH = [
    "........ИИИ.......",
    "......ИИИИЦ.......",
    "....ИИИИЦЦ........",
    "..κκИИЦЦΩΩΩ.......",
    ".κκ..ΩΩΩΩΩΩΩЧЧЖЖЖЖ",
    "......ΩΩΩΩΩΩκ.ЗЗБЖЖ",
    ".......ΨΨΩΩ....Ж..Ж",
    ".........Ч.Ч.......",
]


def gulls(frame=0):
    img = Image.new('RGBA', (40, 28), (0, 0, 0, 0))
    a, b = (GULL_UP, GULL_DOWN) if frame == 0 else (GULL_DOWN, GULL_UP)
    img.alpha_composite(edge(pad_to(sprite(a, 'gull_a'), 14, 10, anchor='center')), (2, 1 + frame))
    img.alpha_composite(edge(pad_to(sprite(b, 'gull_b'), 14, 10, anchor='center')), (24, 4 - frame))
    img.alpha_composite(edge(pad_to(sprite(GULL_FISH, 'gull_fish'), 20, 10, anchor='center')), (11, 15 + frame))
    return img


# ───────── 문서 뭉치 (지킬 것, 왼쪽을 본다) ─────────

# 「사람 지붕」: 지팡이 둘에 걸쳐 회색 외투(ο·π)·털가죽(μ·ν·ξ)·남색 망토(N·n)를 겹쳐 덮었다. 그 밑 납작한 돌 위에 기름천(Ф·Й)으로
# 싸서 새끼줄(Γ)로 묶은 종이 뭉치. 비가 오고, 처마 끝마다 빗물이 떨어진다.
DOCUMENTS = [
    "................OOO.....................",
    "..............OOttOOO...................",
    "...........OOοοtοοOμμOO.................",
    ".........OOοοοοtοοOμνμμμOOO.............",
    ".......OOοοοοοοtοοOμμμνμμμμOOOO.........",
    ".....OOοοοοωοοοtοπOμξμμμμνμNNNNOO.......",
    "...OOοοοοοωοοοοtοπOμμμνμμμμNNNNNNOO.....",
    "..OπππππππππππOtπOμμμμμνμμμNLNNNNNNOO...",
    "..OOOOOOOOOOOOOtOOννννννννOnnnnnnnnnnO..",
    "...............t........OO.OOOOOOOOOOO..",
    "...............t.....................t..",
    "..........OOOOOtOOOOOOOOO............t..",
    ".........OФФФФФtФФФФФФФФO............t..",
    "........OФФФФФФtФФФФФФФФФO...........t..",
    "........OФΓΓΓΓΓtΓΓΓΓΓΓΓΓФO...........t..",
    "........OФФФФФФtФФФΓФФФФФO...........t..",
    "........OЙФФФФФtФФФΓФФФФЙO...........t..",
    "........OЙЙЙЙЙЙtЙЙЙΓЙЙЙЙЙO...........t..",
    "......OOOOOOOOOOOOOOOOOOOOOOO........t..",
    ".....ORRRRRRRRRRRRRRRRRRRRRRRO.......t..",
    ".....OrrrrrrrrrrrrrrrrrrrrrrrO.......t..",
    "......OOOOOOOOOOOOOOOOOOOOOOO........O..",
]


def documents(frame=0):
    img = Image.new('RGBA', (40, 28), (0, 0, 0, 0))
    body = sprite(DOCUMENTS, 'documents')
    img.alpha_composite(body, (0, 28 - body.height))
    img = edge(img)
    oy = 28 - body.height
    # 젖어 짙어진 처마 끝, 떨어지는 빗물(칸마다 자리가 내려간다)
    for x, y0 in ((3, 9), (8, 9), (14, 9), (21, 10), (27, 10), (33, 10), (37, 9)):
        for k in range(2):
            y = oy + y0 + 1 + (k * 4 + frame * 2) % 8
            if img.getpixel((x, y))[3] == 0:
                dot(img, x, y, 'T', 200)
    rnd = random.Random(1203 + frame)
    for _ in range(16):
        x, y = rnd.randrange(40), rnd.randrange(0, 18)
        if img.getpixel((x, y))[3] == 0 and img.getpixel((x, min(27, y + 1)))[3] == 0:
            dot(img, x, y, 'T', 110), dot(img, x, y + 1, 'T', 70)
    return img


# ───────── 아르베인 국경 관문 (지킬 것, 왼쪽을 본다) ─────────

# 지붕이 꺼진 낡은 문루: 돌 기둥(R·r) 위 바랜 청색(г·д·ж) 회벽, 무너져 내려앉은 지붕(서까래 끝이 삐죽하다), 벽의 칼자국.
# 왼쪽으로 활짝 열린 두꺼운 문짝(나무 w·@, 쇠띠 i). 문 앞의 닭 셋(흰 깃·붉은 볏), 왼쪽 끝에 날 없는 창 자루를 든 작은 할머니
# (바랜 청색 숄, 흰 머리).
GATE = [
    "...................OO..........OO.......",
    "..................OwwO........OwO.......",
    "...........OOOO..OwOOOO......OwwO.......",
    "...........OгггOOwOжжжOOOOOOOwwOOOO.....",
    "...........OдгггOwOгггжжжOгггггггггO....",
    "...........OдгггггггггггггOггOOгггггO...",
    "...........OдOOOOOOOOOOOOOOOOгOггггггO..",
    "...........ORRRO.........ORRRRRRRRRRRO..",
    "...........ORrRO.........ORRRRrRRRRRRO..",
    "...........ORRRO.........ORRrRRRRORRRO..",
    "...........ORRRO.........ORRRRRRORRRRO..",
    "...........ORRrO.........ORRRRROrRRRRO..",
    "...........ORRRO.........ORRRrRRRRRRRO..",
    "...........ORRRO.........ORRRRRRRRrRRO..",
    "...........ORrRO.........ORRRRRRRRRRRO..",
    "...........ORRRO.........ORrRRRRRRRRRO..",
    "...........ORRRO.........ORRRRRRRRRRRO..",
    "...........OOOOO.........OOOOOOOOOOOOO..",
]
GATE_DOOR = [
    "OOOOOOOO",
    "O@w@w@wO",
    "Ow@w@w@O",
    "OiiiiiiO",
    "O@w@w@wO",
    "Ow@w@w@O",
    "O@w@w@wO",
    "Ow@w@w@O",
    "OiiiiiiO",
    "O@w@w@wO",
    "Ow@w@w@O",
    "OOOOOOOO",
]
GRANNY = [
    "..OOO..",
    ".OzzzO.",
    "OггzSSO",
    "OгSSESO",
    "OггSSSO",
    "OдггггO",
    "OдггггSO",
    "OдддггO.",
    ".OPPPO..",
    ".OBOBO..",
    ".OOOOO..",
]
HEN = [
    ".Z...",
    "ЮЮЧ..",
    "ЮκЮ.Я",
    ".ЮЮЮЯ",
    ".ЮЮЯ.",
    "..Ч..",
]


def arbein_gate(frame=0):
    img = Image.new('RGBA', (40, 28), (0, 0, 0, 0))
    gate = sprite(GATE, 'arbein_gate')
    img.alpha_composite(gate, (0, 28 - gate.height - 1))
    # 왼쪽으로 열린 두꺼운 문짝(비스듬히 보이는 면)
    door = sprite(GATE_DOOR, 'gate_door').resize((6, 12), Image.NEAREST)
    img.alpha_composite(door, (6, 28 - gate.height + 5))
    # 문루 안쪽의 그늘(열린 문 너머)
    for y in range(28 - gate.height + 7, 27):
        for x in range(16, 26):
            if img.getpixel((x, y))[3] == 0:
                dot(img, x, y, '7' if y < 22 else 'Q')
    img = edge(img)
    # 벽의 칼자국
    for x, y in ((29, 12), (30, 13), (31, 14), (33, 12), (34, 13)):
        dot(img, x, y, 'r')
    # 날 없는 창 자루를 든 작은 할머니(왼쪽 끝)
    g = sprite(GRANNY, 'gate_granny')
    if frame:
        g = breathe(g, 8)
    img.alpha_composite(edge(pad_to(g, 9, 13)), (0, 15))
    for y in range(6, 27):
        dot(img, 7, y, 't')
    dot(img, 7, 5, 'O'), dot(img, 6, 6, 'O'), dot(img, 8, 6, 'O')
    # 닭 셋: 둘째 칸은 가운데 닭이 모이를 쪼는다
    hen = edge(pad_to(sprite(HEN, 'hen').transpose(Image.FLIP_LEFT_RIGHT), 7, 8))
    peck = edge(pad_to(breathe(sprite(HEN, 'hen').transpose(Image.FLIP_LEFT_RIGHT), 1), 7, 8))
    img.alpha_composite(hen, (11, 20))
    img.alpha_composite(peck if frame else hen, (19, 21))
    img.alpha_composite(hen.transpose(Image.FLIP_LEFT_RIGHT), (27, 20))
    return img


# ───────── 시트 ─────────

SPRITES = [
    # (키, 파일, 프레임 폭, 높이)
    ('enemy.han_noma', 'enemy/han_noma.png', 44, 44),
    ('enemy.i_noma', 'enemy/i_noma.png', 44, 44),
    ('enemy.yo_noma', 'enemy/yo_noma.png', 44, 44),
    ('enemy.noel', 'enemy/noel.png', 44, 44),
    ('enemy.bianca', 'enemy/bianca.png', 44, 44),
    ('enemy.pascal', 'enemy/pascal.png', 44, 44),
    ('enemy.locusts', 'enemy/locusts.png', 40, 28),
    ('enemy.gulls', 'enemy/gulls.png', 40, 28),
    ('escort.documents', 'escort/documents.png', 40, 28),
    ('escort.arbein_gate', 'escort/arbein_gate.png', 40, 28),
]


def make_sheets():
    return {
        'enemy.han_noma': breathing(han_noma(), 44, 44, 31),
        'enemy.i_noma': breathing(i_noma(), 44, 44, 35),
        'enemy.yo_noma': breathing(yo_noma(), 44, 44, 36),
        'enemy.noel': strip([noel(0), noel(1)]),
        'enemy.bianca': breathing(bianca(), 44, 44, 37),
        'enemy.pascal': strip([pascal(0), pascal(1)]),
        'enemy.locusts': strip([locusts(0), locusts(1)]),
        'enemy.gulls': strip([gulls(0), gulls(1)]),
        'escort.documents': strip([documents(0), documents(1)]),
        'escort.arbein_gate': strip([arbein_gate(0), arbein_gate(1)]),
    }


def preview(sheets, scale=4, frame=0):
    """새 스프라이트의 한 프레임씩을 어두운 바탕에 늘어놓은 확인용 그림(맨 앞은 견줄 켈리·자플랜 보병·위그)."""
    refs = [Image.open(IMG / 'party' / 'kelly_battle.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST),
            Image.open(IMG / 'enemy' / 'zaflan_infantry.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST),
            Image.open(IMG / 'enemy' / 'wieg.png').convert('RGBA').crop((0, 0, 80, 80)).resize((40, 40), Image.NEAREST)]
    cells = refs + [sheets[key].crop((frame * w, 0, frame * w + w, h)) for key, _, w, h in SPRITES]
    row_w = 260
    x, y, line_h = 4, 4, 0
    placed = []
    for cell in cells:
        if x + cell.width > row_w:
            x, y = 4, y + line_h + 4
            line_h = 0
        placed.append((cell, x, y))
        x += cell.width + 4
        line_h = max(line_h, cell.height)
    sheet = Image.new('RGBA', (row_w, y + line_h + 4), (30, 34, 50, 255))
    for cell, cx, cy in placed:
        sheet.alpha_composite(cell, (cx, cy))
    return sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST)


def build_sprites():
    sheets = make_sheets()
    for key, path, w, h in SPRITES:
        sheet = sheets[key]
        assert sheet.size == (w * 2, h), (key, sheet.size)
        save(sheet, IMG / path)
    return sheets


# ───────── 전투 배경 ─────────

W, H = 480, 270


def pine(d, x, base, h, color=(40, 52, 40), flip=False):
    """소나무 한 그루(flip 이면 거꾸로 — 산사태에 뿌리째 박혔다): 줄기와 층층이 좁아지는 가지."""
    s = -1 if flip else 1
    trunk = (70, 54, 42)
    d.line([(x, base), (x, base - s * h)], fill=trunk, width=3)
    for k in range(5):
        y = base - s * (h * 0.25 + k * h * 0.15)
        w = h * 0.32 * (1 - k * 0.16)
        d.polygon([(x - w, y + s * 4), (x + w, y + s * 4), (x, y - s * h * 0.14)], fill=shade(color, 1 + 0.06 * (k % 2)))
        if hd_draw.current() > 1:
            with hd_draw.fine():
                c = shade(color, 1 + 0.06 * (k % 2))
                d.line([(x - w + 0.5, y + s * 4 - s * 0.5), (x, y - s * h * 0.14 + s * 0.5)], fill=shade(c, 1.25))
                d.line([(x - w + 1, y + s * 4), (x + w - 1, y + s * 4)], fill=shade(c, 0.7))
    if flip:
        for k in range(6):
            a = math.radians(-60 - k * 12)
            d.line([(x, base), (x + 12 * math.cos(a) * (1 if k % 2 else -1), base - 10 * math.sin(a))], fill=(84, 64, 46))


def hen_dot(d, x, y, rnd, s=1):
    """멀리 있는 닭 한 마리(흰 · 갈색 몸, 붉은 볏)."""
    body = rnd.choice(((236, 230, 214), (204, 150, 92), (170, 110, 64)))
    d.ellipse([x, y - 4 * s, x + 7 * s, y], fill=body, outline=shade(body, 0.55))
    d.ellipse([x + 5 * s, y - 7 * s, x + 9 * s, y - 3 * s], fill=body)
    d.point((x + 7 * s, y - 8 * s), fill=(206, 50, 40))
    d.point((x + 9 * s, y - 5 * s), fill=(230, 180, 60))
    d.line([(x + 3 * s, y), (x + 3 * s, y + 2 * s)], fill=(200, 150, 60))


def plank_wall(d, x0, y0, x1, y1, base, rnd, step=(7, 11), gaps=None):
    """세로 판자 벽: 판자마다 조금씩 다른 빛, 이음 줄, 옹이. gaps 이면 판자 틈의 빛(x 목록)."""
    x = x0
    while x < x1:
        w = rnd.randint(*step)
        c = shade(base, rnd.choice((0.86, 0.94, 1.0, 1.08)))
        d.rectangle([x, y0, min(x1, x + w - 1), y1], fill=c)
        d.line([(x, y0), (x, y1)], fill=shade(base, 0.6))
        if hd_draw.current() > 1:
            r = random.Random(x * 7 + y0)
            with hd_draw.fine():
                d.line([(x + 1, y0), (x + 1, y1)], fill=shade(c, 1.12))
                for _ in range(int(w * 1.5)):
                    gx, gy = r.uniform(x + 1.5, min(x1, x + w - 1)), r.uniform(y0, y1)
                    d.line([(gx, gy), (gx + r.uniform(-0.4, 0.4), min(y1, gy + r.uniform(6, 20)))], fill=shade(c, r.choice((0.84, 0.9, 1.08))))
        if rnd.random() < 0.3:
            ky = rnd.randint(y0 + 4, y1 - 4)
            d.ellipse([x + 2, ky, x + 4, ky + 2], fill=shade(base, 0.7))
        x += w
    for gx in gaps or ():
        d.line([(gx, y0), (gx, y1)], fill=(250, 214, 140))


def slide_gate(seed=81):
    """산사태 관문(「여섯 번째」): 해 질 녘 로엔 서쪽 협곡. 오른쪽은 사람 키 세 배의 산사태(흙 · 거꾸로 박힌 소나무 둘 · 끼인 큰
    바위), 그 꼭대기에 망보기 자리. 왼쪽 멀리 협곡 바닥을 막은 관문과 초소. 길바닥에는 숯으로 그은 동그라미."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 96
    gradient(d, 0, hz, (70, 62, 104), (236, 160, 110), steps=9)
    for _ in range(6):
        y, x = rnd.randint(10, 60), rnd.randint(-60, W)
        d.line([(x, y), (x + rnd.randint(60, 140), y + rnd.randint(-1, 1))], fill=(236, 170, 140))
    hd_bg.wisps(img, (-40, 8, W, 62), ((240, 178, 146), (190, 130, 140), (120, 96, 130)), 60, 811, length=(14, 44))
    ridge = mountains(d, -20, 300, hz, [(30, 40, 1), (110, 18, 1), (190, 46, 1), (260, 30, 1)], (92, 78, 96), rnd)
    hd_bg.rim(img, ridge, (150, 110, 120))
    mountains(d, -20, 260, hz + 8, [(0, 54, 1), (70, 48, 1), (160, 62, 1)], (70, 62, 70), rnd)
    gradient(d, hz + 8, H, (104, 84, 72), (140, 112, 86), steps=7)
    # 왼쪽 멀리 관문: 통나무 목책과 초소, 등불 둘
    d.rectangle([40, 70, 176, 104], fill=(58, 46, 42))
    for x in range(40, 178, 5):
        d.polygon([(x, 72), (x + 4, 72), (x + 2, 66)], fill=(70, 56, 48))
        d.line([(x, 72), (x, 104)], fill=(44, 36, 34))
    hd_bg.grain(img, (40, 68, 176, 104), (58, 46, 42), 260, 812, vertical=True, length=(4, 14), k=(0.82, 1.16))
    d.rectangle([92, 52, 128, 76], fill=(74, 58, 50), outline=(40, 32, 30))
    d.polygon([(86, 54), (134, 54), (110, 42)], fill=(56, 44, 40))
    d.rectangle([100, 84, 120, 104], fill=(30, 24, 24))
    # 오른쪽 산사태: 흙 비탈(층), 끼인 바위, 거꾸로 박힌 소나무 둘
    slide = [(230, H), (230, 150), (276, 96), (330, 40), (380, 14), (W, 0), (W, H)]
    d.polygon(slide, fill=(128, 98, 70))
    for k in range(14):
        y = 30 + k * 12
        d.line([(300 - k * 4 + rnd.randint(-4, 4), y + 40), (W, y + rnd.randint(-6, 6))], fill=rnd.choice(((110, 84, 60), (146, 114, 82), (98, 74, 54))))
    speckle(img, (240, 10, W, 200), (128, 98, 70), (-18, -10, 10, 18), 1400, rnd)
    hd_bg.dots(img, (240, 10, W, 200), ((110, 84, 60), (150, 118, 86), (96, 74, 54), (140, 132, 120)), 2400, 813)
    hd_bg.cracks(img, (250, 20, W, 196), (98, 74, 54), 50, 814, steps=(2, 5))
    d = hd_draw.draw(img)
    for bx, by, r in ((372, 96, 22), (300, 150, 12), (430, 160, 16), (350, 44, 10)):
        d.ellipse([bx - r, by - r * 0.8, bx + r, by + r * 0.8], fill=(112, 108, 104), outline=(64, 60, 58))
        d.ellipse([bx - r * 0.6, by - r * 0.7, bx + r * 0.2, by - r * 0.1], fill=(146, 140, 132))
        hd_bg.cracks(img, (bx - r * 0.7, by - r * 0.3, bx + r * 0.7, by + r * 0.5), (84, 80, 78), max(1, r // 5), 815 + bx, steps=(2, 4))
        hd_bg.dots(img, (bx - r * 0.7, by - r * 0.7, bx + r * 0.6, by + r * 0.5), ((128, 124, 118), (96, 92, 88), (100, 112, 80)), r * 6, 816 + bx)
    pine(d, 326, 112, 54, flip=True)
    pine(d, 418, 60, 44, flip=True)
    # 꼭대기 망보기 자리: 통나무 받침과 작은 천막
    d.rectangle([392, 6, 444, 12], fill=(84, 64, 48), outline=(46, 36, 30))
    d.polygon([(400, 6), (436, 6), (418, -6)], fill=(110, 96, 74))
    # 길바닥: 협곡 바닥의 흙길, 숯 동그라미
    speckle(img, (0, hz + 10, 236, H), (120, 96, 78), (-14, -8, 8, 12), 1500, rnd)
    hd_bg.dots(img, (0, hz + 10, 236, H), ((104, 82, 66), (140, 114, 92), (120, 112, 100)), 1600, 817)
    hd_bg.tufts(img, (0, hz + 12, 236, H), ((112, 104, 70), (134, 120, 80)), 30, 818, h=(2, 5), avoid=(30, 80, 236, 200))
    d = hd_draw.draw(img)
    d.ellipse([60, 168, 200, 196], outline=(40, 34, 32), width=2)
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(819)
            for _ in range(160):
                a = r.uniform(0, 2 * math.pi)
                fd.point((130 + 71 * math.cos(a) + r.uniform(-1, 1), 182 + 15 * math.sin(a) + r.uniform(-0.5, 0.5)), fill=r.choice(((60, 52, 48), (30, 26, 26))))
    for _ in range(20):
        x, y = rnd.randint(0, 236), rnd.randint(hz + 20, H)
        pebble(d, x, y, 1.5 + (y - hz) / 50, (130, 120, 108))
    wash(img, (240, 130, 90), 26)
    soft_glow(img, 100, 96, 10, (255, 190, 90), 140)
    soft_glow(img, 120, 96, 10, (255, 190, 90), 140)
    return finish(img, colors=44)


def grain_barn(seed=82):
    """곡물청 헛간(「나눠 낸 값」): 밤. 판자 벽 틈으로 새어 드는 바깥 등불, 서까래, 뒤쪽 낟알 더미, 바닥의 등불 하나,
    오른쪽 쪽문이 조금 열려 빛이 길게 든다. 일곱이 누운 바닥은 낟알이 흩어진 흙바닥."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    plank_wall(d, 0, 0, W, 120, (66, 50, 38), rnd, gaps=(46, 118, 203, 290, 371, 455))
    # 서까래와 기둥
    for y in (14, 30):
        d.rectangle([0, y, W, y + 6], fill=(46, 34, 28))
        d.line([(0, y), (W, y)], fill=(92, 70, 52))
        hd_bg.grain(img, (0, y + 1, W, y + 6), (46, 34, 28), 160, 821 + y, vertical=False, length=(6, 20), k=(0.8, 1.2))
    for x in (8, 160, 320, 470):
        d.rectangle([x - 5, 0, x + 5, 124], fill=(52, 38, 30))
        d.line([(x - 5, 0), (x - 5, 124)], fill=(96, 74, 54))
        hd_bg.grain(img, (x - 4, 0, x + 5, 124), (52, 38, 30), 40, 822 + x, vertical=True, length=(8, 24), k=(0.8, 1.2))
    # 쪽문(오른쪽 — 조금 열려 빛이 든다)
    d.rectangle([396, 52, 436, 120], fill=(36, 28, 24))
    d.polygon([(420, 52), (436, 52), (436, 120), (420, 120)], fill=(210, 170, 110))
    d.polygon([(420, 120), (436, 120), (470, 200), (380, 200)], fill=(120, 96, 66))
    # 뒤쪽 낟알 더미
    for cx, w, h in ((60, 110, 40), (190, 90, 30), (300, 80, 34)):
        d.pieslice([cx - w / 2, 120 - h, cx + w / 2, 120 + h], 180, 360, fill=(196, 160, 86))
        with hd_bg.fine_draw(img) as fd:
            if fd is not None:
                r = random.Random(823 + cx)
                for _ in range(int(w * h / 3)):
                    a = r.uniform(math.pi, 2 * math.pi)
                    u = r.random() ** 0.6
                    fd.point((cx + math.cos(a) * w / 2 * u, 120 + math.sin(a) * h * u), fill=r.choice(((222, 190, 110), (164, 128, 64), (206, 172, 96))))
        for _ in range(60):
            a = rnd.uniform(math.pi, 2 * math.pi)
            r = rnd.uniform(0, 1)
            x, y = cx + math.cos(a) * w / 2 * r, 120 + math.sin(a) * h * r
            d.point((x, y), fill=rnd.choice(((222, 190, 110), (164, 128, 64))))
    for x in range(20, 360, 46):
        sack(d, x + rnd.randint(-4, 4), 104 + rnd.randint(-2, 2), 18, 18, (170, 146, 104))
    # 흙바닥과 흩어진 낟알
    gradient(d, 120, H, (74, 58, 42), (104, 82, 58), steps=7)
    speckle(img, (0, 122, W, H), (90, 70, 50), (-12, -8, 8, 12), 1400, rnd)
    d = hd_draw.draw(img)
    for _ in range(260):
        x, y = rnd.randint(0, W), rnd.randint(124, H)
        d.point((x, y), fill=rnd.choice(((200, 168, 96), (170, 140, 80))))
    hd_bg.dots(img, (0, 124, W, H), ((200, 168, 96), (170, 140, 80), (80, 62, 46)), 1600, 824)
    wash(img, (14, 12, 30), 48)
    # 등불(바닥 가운데)과 쪽문 빛
    soft_glow(img, 240, 186, 70, (250, 170, 80), 90, squash=0.45)
    soft_glow(img, 240, 176, 16, (255, 210, 120), 150)
    soft_glow(img, 428, 90, 30, (240, 200, 130), 70)
    for gx in (46, 118, 203, 290, 371, 455):
        soft_glow(img, gx, 60, 8, (250, 210, 140), 70, squash=3)
    d = hd_draw.draw(img)
    d.rectangle([234, 170, 246, 184], fill=(60, 48, 34), outline=(30, 24, 20))
    d.rectangle([236, 173, 244, 181], fill=(255, 220, 130))
    d.line([(240, 166), (240, 170)], fill=(30, 24, 20))
    return finish(img, colors=44)


def wheat_lane(seed=83):
    """밀밭 사잇길(「겨눈 손」): 한낮, 밝은 하늘에 높은 해. 뒤로 끝없는 금빛 밀밭과 먼 밭둑의 나무, 가운데를 가로지르는 사잇길
    (서는 자리 — 밟혀 누운 밀과 흙), 뒤와 앞은 가슴까지 오는 밀. 날리는 밀 껍질.
    2배(설계서 24.5): 가는 줄기 · 이삭의 까락 · 낟알 · 흙길의 잔돌과 지푸라기를 반 칸 굵기로 더한다."""
    rnd = random.Random(seed)
    S = hd_draw.current()
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 62
    gradient(d, 0, hz, (116, 164, 222), (226, 232, 228), steps=8)
    soft_glow(img, 360, 14, 30, (255, 250, 220), 160)
    d = hd_draw.draw(img)
    for _ in range(5):
        cx, cy = rnd.randint(-20, W), rnd.randint(8, 40)
        for k in range(4):
            r = rnd.randint(5, 10)
            d.ellipse([cx + k * 8 - r, cy - r * 0.5, cx + k * 8 + r, cy + r * 0.4], fill=(246, 246, 240))
    far_trees(d, hz, (118, 132, 78), rnd, step=(14, 30), height=(4, 12))
    wheat_band(img, d, hz, 120, ((214, 176, 86), (238, 206, 120), (172, 136, 62)), rnd)
    d = hd_draw.draw(img)
    # 뒤쪽 가까운 밀(사잇길 가장자리 — 가슴 높이)
    ears = []
    for x in range(0, W, 2):
        h = rnd.randint(16, 30)
        c = rnd.choice(((212, 172, 80), (230, 196, 104), (186, 148, 66)))
        d.line([(x, 124), (x + rnd.randint(-1, 2), 124 - h)], fill=c)
        d.ellipse([x - 1, 124 - h - 4, x + 2, 124 - h + 1], fill=shade(c, 1.08))
        ears.append((x, 124 - h - 4, c))
    # 사잇길: 밟혀 누운 밀과 흙
    gradient(d, 124, 202, (176, 146, 96), (194, 162, 108), steps=5)
    speckle(img, (0, 125, W, 202), (180, 150, 100), (-14, -8, 8, 12), 1300, rnd)
    d = hd_draw.draw(img)
    for _ in range(140):
        x, y = rnd.randint(0, W), rnd.randint(126, 200)
        ln = rnd.randint(4, 9)
        d.line([(x, y), (x + ln, y + rnd.choice((-1, 0, 1)))], fill=rnd.choice(((214, 180, 96), (160, 128, 70))))
    # 앞쪽 밀(아래 띠)
    gradient(d, 202, H, (150, 116, 50), (112, 84, 36), steps=4)
    front = []
    for x in range(-4, W + 4, 2):
        h = rnd.randint(40, 70)
        c = rnd.choice(((200, 160, 70), (224, 188, 96), (170, 132, 56)))
        top = H - h
        lean = rnd.randint(-3, 4)
        d.line([(x, H), (x + lean, max(202, top))], fill=c)
        d.ellipse([x + lean - 1, max(198, top - 5), x + lean + 2, max(204, top + 2)], fill=shade(c, 1.1))
        front.append((x + lean, max(198, top - 5), c))
    # 날리는 밀 껍질
    for _ in range(120):
        x, y = rnd.randint(0, W), rnd.randint(0, 200)
        d.point((x, y), fill=rnd.choice(((240, 220, 160), (226, 200, 130))))
    if S > 1:
        with hd_draw.fine():
            # 먼 밀밭: 가는 이삭 줄기를 촘촘히
            for _ in range(5200):
                x, y = rnd.uniform(0, W), rnd.uniform(hz + 1, 119)
                t = (y - hz) / (120 - hz)
                d.line([(x, y), (x + 0.5, y - 0.5 - t * 2.5)], fill=rnd.choice(((240, 212, 130), (196, 158, 70), (226, 190, 100))))
            # 가까운 이삭: 낟알 줄과 위로 뻗은 까락
            for row in (ears, front):
                for x, y, c in row:
                    d.point([(x, y + 1), (x + 1, y + 2.5), (x, y + 4)], fill=shade(c, 0.78))
                    for k in range(3):
                        d.line([(x + 0.5, y), (x - 1.5 + k * 1.5, y - 4 - rnd.random() * 2)], fill=shade(c, 1.18))
            # 흙길: 잔돌 · 지푸라기 · 바퀴 자국 테두리
            for _ in range(500):
                x, y = rnd.uniform(0, W), rnd.uniform(126, 200)
                d.line([(x, y), (x + rnd.uniform(1.5, 4), y + rnd.uniform(-0.5, 0.5))], fill=rnd.choice(((226, 194, 116), (150, 120, 74), (200, 170, 110))))
            for _ in range(160):
                x, y = rnd.uniform(0, W), rnd.uniform(128, 200)
                d.point((x, y), fill=rnd.choice(((132, 112, 84), (214, 196, 160))))
            # 날리는 껍질: 반 칸짜리 더
            for _ in range(260):
                d.point((rnd.uniform(0, W), rnd.uniform(0, 200)), fill=rnd.choice(((248, 232, 180), (230, 206, 140))))
    return finish(img, colors=44 if S == 1 else 64)


def stone_joints(d, blocks, stone, rnd):
    """2배 배경: 돌마다 아래 · 오른쪽 줄눈 그늘과 윗면 빛을 반 칸 굵기로, 드물게 짧은 금."""
    with hd_draw.fine():
        for x0, y0, x1, y1 in blocks:
            d.line([(x0, y1 + 0.5), (x1 + 0.5, y1 + 0.5)], fill=shade(stone, 0.7))
            d.line([(x1 + 0.5, y0), (x1 + 0.5, y1 + 0.5)], fill=shade(stone, 0.7))
            d.line([(x0, y0), (x1 - 1, y0)], fill=shade(stone, 1.12))
            if rnd.random() < 0.06:
                cx = rnd.uniform(x0 + 2, x1 - 3)
                d.line([(cx, y0 + 1), (cx + 1.5, y0 + 3)], fill=shade(stone, 0.8))


def customs_yard(seed=84):
    """세관 마당(「두 줄」): 맑은 낮. 뒤로 이층 돌집 세관(창 · 문, 처마에 푸른 테 저울 깃발 둘), 왼쪽 오른쪽 돌담, 마당 한쪽의 수레
    저울판(놋쇠 바늘), 흙 마당에 바퀴 자국. 서는 자리는 흙 마당.
    2배(설계서 24.5): 돌 줄눈 · 기와 줄 · 창살과 유리 빛 · 문 널판과 경첩 · 깃발 주름 · 저울 눈금 · 마당 잔돌을 반 칸 굵기로 더한다."""
    rnd = random.Random(seed)
    S = hd_draw.current()
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 120
    gradient(d, 0, hz, (104, 152, 210), (206, 222, 236), steps=7)
    for _ in range(5):
        cx, cy = rnd.randint(-20, W), rnd.randint(6, 40)
        for k in range(5):
            r = rnd.randint(6, 12)
            d.ellipse([cx + k * 9 - r, cy - r * 0.6, cx + k * 9 + r, cy + r * 0.5], fill=(242, 244, 244))
    # 이층 돌집
    stone = (176, 166, 148)
    d.rectangle([110, 20, 370, hz], fill=stone)
    blocks = []
    y, row = 20, 0
    while y < hz:
        x = 110 - (row % 2) * 6
        while x < 370:
            w = rnd.randint(10, 16)
            box = [max(110, x + 1), y + 1, min(370, x + w - 1), y + 5]
            d.rectangle(box, fill=shade(stone, rnd.choice((0.88, 0.95, 1.0, 1.05))))
            blocks.append(box)
            x += w
        y += 6
        row += 1
    if S > 1:
        stone_joints(d, blocks, stone, rnd)
    d.polygon([(100, 22), (380, 22), (360, 6), (120, 6)], fill=(96, 72, 62))
    d.line([(100, 22), (380, 22)], fill=(60, 44, 40), width=2)
    d.rectangle([108, 64, 372, 68], fill=(120, 108, 96))
    windows = [(x, wy) for x in (130, 180, 280, 330) for wy in (32, 80)]
    for x, wy in windows:
        d.rectangle([x, wy, x + 18, wy + 20], fill=(46, 50, 60), outline=(96, 80, 64))
        d.line([(x + 9, wy), (x + 9, wy + 20)], fill=(96, 80, 64))
    d.rectangle([222, 78, 258, hz], fill=(70, 52, 40), outline=(40, 30, 26))
    d.line([(240, 78), (240, hz)], fill=(40, 30, 26))
    # 푸른 테 저울 깃발 둘
    for fx in (150, 330):
        d.line([(fx, 22), (fx, 62)], fill=(80, 60, 44), width=2)
        d.rectangle([fx + 1, 24, fx + 26, 44], fill=(232, 228, 214), outline=(52, 90, 150))
        d.rectangle([fx + 3, 26, fx + 24, 42], outline=(64, 110, 176))
        d.line([(fx + 8, 30), (fx + 20, 30)], fill=(120, 96, 48))
        d.line([(fx + 14, 28), (fx + 14, 38)], fill=(120, 96, 48))
        d.arc([fx + 6, 30, fx + 12, 36], 0, 180, fill=(120, 96, 48))
        d.arc([fx + 16, 30, fx + 22, 36], 0, 180, fill=(120, 96, 48))
    # 양옆 돌담
    wall_blocks = []
    for x0, x1 in ((0, 112), (368, W)):
        d.rectangle([x0, 74, x1, hz], fill=(150, 140, 124))
        for y in range(76, hz, 8):
            for x in range(x0 + (y // 8 % 2) * 7, x1, 14):
                d.rectangle([x, y, x + 12, y + 6], fill=shade((150, 140, 124), rnd.choice((0.86, 0.94, 1.04))))
                wall_blocks.append([x, y, x + 12, y + 6])
        if S > 1:
            stone_joints(d, [b for b in wall_blocks if x0 <= b[0] <= x1], (150, 140, 124), rnd)
        d.rectangle([x0, 70, x1, 75], fill=(124, 116, 104))
    # 흙 마당, 바퀴 자국
    gradient(d, hz, H, (164, 136, 100), (186, 158, 118), steps=6)
    speckle(img, (0, hz + 1, W, H), (172, 144, 106), (-14, -8, 8, 12), 1600, rnd)
    d = hd_draw.draw(img)
    for k, x in enumerate((150, 172)):
        d.line([(x, hz + 2), (x - 60, H)], fill=(140, 112, 82), width=2)
    for x in (300, 324):
        d.line([(x, hz + 2), (x + 70, H)], fill=(140, 112, 82), width=2)
    # 수레 저울판(오른쪽 앞 — 놋쇠 바늘)
    d.rectangle([396, 124, 470, 132], fill=(98, 90, 82), outline=(60, 54, 50))
    d.rectangle([452, 96, 466, 124], fill=(110, 84, 60), outline=(60, 46, 36))
    d.ellipse([450, 92, 468, 110], fill=(232, 222, 196), outline=(150, 120, 60))
    d.line([(459, 101), (464, 95)], fill=(196, 150, 60))
    if S > 1:
        with hd_draw.fine():
            # 기와: 처마 쪽으로 좁아지는 기와 줄과 골
            for k in range(1, 8):
                yy = 6 + k * 2
                t = (yy - 6) / 16
                d.line([(120 - 20 * t, yy), (360 + 20 * t, yy)], fill=(120, 92, 78))
            for x in range(124, 360, 4):
                d.line([(x, 7), (x - (x - 240) * 0.08, 21)], fill=(78, 58, 50))
            # 창: 창살 · 유리 빛 · 창턱
            for x, wy in windows:
                d.line([(x + 1, wy + 10), (x + 17, wy + 10)], fill=(96, 80, 64))
                d.line([(x + 2, wy + 2), (x + 5, wy + 2)], fill=(150, 170, 196))
                d.line([(x + 2, wy + 2), (x + 2, wy + 6)], fill=(150, 170, 196))
                d.line([(x - 1, wy + 21), (x + 19, wy + 21)], fill=(196, 186, 166))
            # 문: 널판 줄 · 쇠 경첩 · 손잡이
            for x in (226, 231, 236, 245, 250, 254):
                d.line([(x, 79), (x, hz)], fill=(56, 42, 32))
            for yy in (84, 112):
                d.line([(223, yy), (234, yy)], fill=(40, 40, 46))
                d.line([(246, yy), (257, yy)], fill=(40, 40, 46))
            d.point([(237, 100), (243, 100)], fill=(196, 160, 70))
            # 깃발: 천 주름과 매단 끈
            for fx in (150, 330):
                for k in (6, 13, 20):
                    d.line([(fx + k, 25), (fx + k + 1, 43)], fill=(204, 198, 182))
                d.line([(fx, 23), (fx + 4, 25)], fill=(150, 130, 100))
            # 저울: 눈금
            for k in range(9):
                a = math.radians(200 + k * 17.5)
                d.line([(459 + 7 * math.cos(a), 101 + 7 * math.sin(a)), (459 + 8.5 * math.cos(a), 101 + 8.5 * math.sin(a))], fill=(90, 70, 40))
            # 마당: 잔돌과 바퀴 자국 테두리 빛
            for _ in range(420):
                x, y = rnd.uniform(0, W), rnd.uniform(hz + 2, H)
                d.point((x, y), fill=rnd.choice(((132, 108, 80), (206, 184, 146), (150, 140, 128))))
            for x0 in (150, 172):
                d.line([(x0 + 1, hz + 2), (x0 - 59, H)], fill=(196, 168, 128))
            for x0 in (300, 324):
                d.line([(x0 + 1, hz + 2), (x0 + 71, H)], fill=(196, 168, 128))
    return finish(img, colors=44 if S == 1 else 64)


def rain_ford(seed=85):
    """빗속 여울(「열일곱째 줄」): 새벽, 회색 비. 뒤로 키 큰 갈대밭과 흐린 숲, 불어난 여울이 가로로 흐른다(서는 자리 — 정강이까지 오는
    물과 자갈톱), 앞은 흙탕 물살.
    2배(설계서 24.5): 갈대 잎 · 빗줄기 · 물결은 반 칸 굵기로 가늘고 촘촘하게, 수면에 빗방울 고리, 자갈에 빛."""
    rnd = random.Random(seed)
    S = hd_draw.current()
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 70
    gradient(d, 0, hz, (92, 100, 110), (150, 156, 160), steps=6)
    far_trees(d, hz - 6, (78, 88, 84), rnd, step=(6, 12), height=(8, 20))
    for x in range(-4, W + 4, 4):
        reeds(d, x, 118, rnd.randint(40, 62), rnd, lean=3, colors=((92, 110, 76), (120, 132, 90), (74, 90, 62)), n=6)
    if S > 1:
        with hd_draw.fine():
            for x in range(-4, W + 4, 3):
                reeds(d, x + rnd.uniform(-1, 1), 118, rnd.randint(36, 58), rnd, lean=3, colors=((140, 152, 104), (160, 168, 118)), n=2, heads=False)
    d.rectangle([0, 116, W, 122], fill=(86, 80, 66))
    # 여울: 회색 물, 물살 줄, 자갈톱
    gradient(d, 122, H, (120, 126, 128), (88, 92, 94), steps=7)
    with hd_draw.fine(S > 1):
        ripples(d, 124, H - 2, ((168, 174, 176), (100, 106, 108), (196, 200, 200)), 420 * S, rnd, length=(6, 22))
    pebbles = []
    for _ in range(30):
        x, y = rnd.randint(0, W), rnd.randint(130, H)
        r = 2 + (y - 120) / 40
        pebble(d, x, y, r, (112, 108, 100))
        pebbles.append((x, y, r))
    with hd_draw.fine(S > 1):
        for _ in range(90 * S):
            x, y = rnd.randint(0, W), rnd.randint(128, H)
            d.line([(x, y), (x + rnd.randint(4, 12), y)], fill=(214, 218, 216))
    wash(img, (120, 128, 140), 50)
    with hd_draw.fine(S > 1):
        rain(img, rnd, n=900 * S, color=(196, 204, 214), alpha=60, slant=2)
        rain(img, rnd, n=300 * S, color=(230, 234, 240), alpha=90, length=(4, 8))
    d = hd_draw.draw(img)
    for _ in range(140):
        x, y = rnd.randint(0, W), rnd.randint(124, H)
        d.point((x, y), fill=(220, 226, 230))
    if S > 1:
        with hd_draw.fine():
            # 수면에 떨어지는 빗방울 고리(납작한 동그라미)
            for _ in range(160):
                x, y = rnd.uniform(0, W), rnd.uniform(126, H - 2)
                r = 1.5 + (y - 122) / 60
                d.arc([x - r, y - r * 0.35, x + r, y + r * 0.35], 0, 360, fill=(200, 206, 210))
            # 젖은 자갈의 빛
            for x, y, r in pebbles:
                d.line([(x - r * 0.5, y - r * 0.45), (x + r * 0.1, y - r * 0.45)], fill=(176, 172, 164))
    return finish(img, colors=40 if S == 1 else 64)


def pass_cart(seed=86):
    """통과로 짐칸(「붙잡는 서식」): 밤. 구릉을 깎아 낸 새 길이 오른쪽 뒤로 오르고, 길 머리에 차단봉과 횃불들, 왼쪽은 바다 쪽
    어둠. 뒤쪽에 곡식 자루를 실은 짐칸 수레. 서는 자리는 다진 흙길."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 92
    gradient(d, 0, hz, (10, 12, 26), (34, 38, 60), steps=7)
    for _ in range(50):
        d.point((rnd.randint(0, W), rnd.randint(0, 60)), fill=rnd.choice(((200, 204, 220), (140, 146, 170))))
    hd_bg.stars(img, (0, 0, W, 64), ((200, 204, 220), (140, 146, 170), (110, 116, 140)), 160, 831)
    # 왼쪽 바다(어둠 속 희미한 물결)
    d.rectangle([0, 70, 200, hz], fill=(18, 24, 40))
    ripples(d, 72, hz - 2, ((40, 50, 76), (28, 34, 56)), 40, rnd, length=(4, 14))
    hd_bg.glints(img, (0, 71, 196, hz - 1), ((52, 64, 94), (34, 42, 66), (80, 90, 120)), 160, 832, length=(1.5, 6))
    # 깎아 낸 구릉(오른쪽) — 잘린 흙벽 층
    d.polygon([(170, hz), (260, 48), (W, 30), (W, hz)], fill=(54, 46, 44))
    for k in range(6):
        y = 50 + k * 8
        d.line([(250 - k * 12, y), (W, y - 16 + k * 2)], fill=(72, 60, 54))
    hd_bg.cracks(img, (220, 36, W, hz - 2), (44, 38, 36), 40, 833, steps=(2, 4))
    hd_bg.dots(img, (220, 34, W, hz - 2), ((64, 54, 50), (46, 40, 38), (80, 68, 60)), 900, 834)
    # 차단봉과 초소, 횃불
    d.rectangle([292, 56, 300, hz], fill=(70, 54, 42))
    d.line([(300, 62), (420, 66)], fill=(200, 180, 150), width=3)
    for x in range(306, 420, 16):
        d.line([(x, 62), (x + 8, 62)], fill=(170, 40, 40), width=3)
    d.rectangle([424, 46, 466, hz], fill=(58, 46, 40), outline=(32, 26, 24))
    d.polygon([(418, 48), (472, 48), (445, 36)], fill=(44, 34, 30))
    # 다진 흙길
    gradient(d, hz, H, (60, 50, 44), (92, 76, 60), steps=7)
    speckle(img, (0, hz + 1, W, H), (74, 62, 52), (-14, -8, 8, 12), 1500, rnd)
    hd_bg.dots(img, (0, hz + 1, W, H), ((64, 54, 46), (92, 78, 64), (80, 70, 60)), 2000, 835)
    d = hd_draw.draw(img)
    for x in (160, 190):
        d.line([(x + 140, hz), (x - 40, H)], fill=(52, 44, 38), width=2)
        hd_bg.rim(img, [(x + 139, hz), (x - 41, H)], (90, 76, 62), dy=-1)
    # 짐칸 수레(곡식 자루)
    cx, cy = 50, 124
    d.rectangle([cx, cy - 20, cx + 110, cy - 6], fill=(96, 72, 50), outline=(52, 38, 28))
    hd_bg.grain(img, (cx + 1, cy - 19, cx + 109, cy - 7), (96, 72, 50), 50, 836, vertical=False, length=(6, 18))
    for k in range(6):
        sack(d, cx + 4 + k * 17, cy - 36 - (k % 2) * 6, 18, 18, (176, 150, 104))
    for wx in (cx + 22, cx + 88):
        d.ellipse([wx - 14, cy - 18, wx + 14, cy + 10], outline=(50, 36, 26), width=3)
        for a in range(0, 360, 45):
            d.line([(wx, cy - 4), (wx + 13 * math.cos(math.radians(a)), cy - 4 + 13 * math.sin(math.radians(a)))], fill=(96, 72, 50))
    d.line([(cx + 110, cy - 10), (cx + 150, cy - 2)], fill=(70, 52, 38), width=2)
    wash(img, (12, 16, 40), 40)
    torches = ((250, 120, 34), (330, 104, 30), (396, 98, 28), (446, 112, 30), (20, 126, 30))
    for x, base, h in torches:
        torch(img, x, base, h, glow=30, s=2)
    for x, y in ((250, 200), (380, 180)):
        soft_glow(img, x, y, 40, (250, 150, 70), 50, squash=0.3)
    out = finish(img, colors=44)
    d = hd_draw.draw(out)
    for x, base, h in torches:
        flame(d, x, base - h, 2)
    return out


def saddle_pass(seed=87):
    """안장 고개(「세 손」): 아침, 바람. 나무 없는 고원의 끝 — 돌무지 둘, 깃발 없는 깃대, 바람에 누운 마른 풀. 오른쪽 아래로 고개가
    떨어지고 그 너머 멀리 서쪽 바다가 빛난다. 서는 자리는 돌 섞인 풀밭."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 84
    gradient(d, 0, hz, (130, 168, 214), (232, 230, 214), steps=8)
    for _ in range(6):
        y, x = rnd.randint(8, 50), rnd.randint(-60, W)
        d.line([(x, y), (x + rnd.randint(40, 110), y + rnd.randint(-2, 2))], fill=(244, 244, 240), width=2)
    hd_bg.wisps(img, (-40, 6, W, 56), ((246, 246, 242), (210, 222, 234)), 60, 841, length=(16, 50))
    # 멀리 바다(오른쪽) — 빛나는 수평선
    d.rectangle([240, hz - 18, W, hz], fill=(126, 160, 190))
    for _ in range(60):
        x, y = rnd.randint(244, W), rnd.randint(hz - 16, hz - 1)
        d.line([(x, y), (x + rnd.randint(3, 10), y)], fill=rnd.choice(((214, 228, 236), (160, 190, 214))))
    hd_bg.glints(img, (242, hz - 17, W, hz - 1), ((236, 244, 248), (150, 180, 206), (196, 214, 228)), 260, 842, length=(1.5, 6))
    ridge = mountains(d, -20, 300, hz, [(20, 56, 1), (110, 44, 1), (200, 62, 1), (260, 70, 1)], (120, 128, 110), rnd)
    hd_bg.rim(img, ridge, (156, 164, 140))
    hd_bg.dots(img, (-20, 44, 300, hz), ((110, 118, 100), (136, 144, 120), (100, 104, 92)), 900, 843)
    # 고원 — 마른 풀밭
    gradient(d, hz, H, (150, 144, 96), (176, 164, 110), steps=7)
    speckle(img, (0, hz + 1, W, H), (160, 150, 100), (-16, -10, 8, 14), 1800, rnd)
    d = hd_draw.draw(img)
    for _ in range(280):
        x, y = rnd.randint(0, W), rnd.randint(hz + 2, H)
        if 40 < x < 440 and 128 < y < 196 and rnd.random() < 0.6:
            continue
        ln = 3 + (y - hz) / 20
        d.line([(x, y), (x + ln, y - ln * 0.4)], fill=rnd.choice(((132, 126, 80), (190, 178, 120), (110, 106, 70))))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(844)
            for _ in range(1600):
                x, y = r.uniform(0, W), r.uniform(hz + 2, H)
                if 40 < x < 440 and 128 < y < 196 and r.random() < 0.7:
                    continue
                ln = 2 + (y - hz) / 24
                fd.line([(x, y), (x + ln * 0.9, y - ln * 0.45), (x + ln * 1.4, y - ln * 0.5)],
                        fill=r.choice(((140, 134, 86), (196, 184, 126), (118, 112, 74), (170, 160, 104))))
    for _ in range(26):
        x, y = rnd.randint(0, W), rnd.randint(hz + 10, H)
        pebble(d, x, y, 2 + (y - hz) / 40, (150, 146, 136))
    cairn(d, 60, 124, 34, (138, 134, 126))
    cairn(d, 420, 118, 28, (130, 126, 118))
    # 깃발 없는 깃대
    d.line([(300, 120), (300, 40)], fill=(96, 80, 60), width=2)
    d.line([(300, 42), (304, 42)], fill=(70, 60, 50))
    return finish(img, colors=44)


def arbein_gate_bg(seed=88):
    """아르베인 관문(「마지막 관문」): 해 질 녘. 지붕이 꺼진 문루(바랜 청색 회벽 · 돌 기둥, 벽의 칼자국), 열린 두꺼운 문짝 너머로
    아르베인 쪽 노을 언덕. 문 앞 흙바닥에 닭들. 서는 자리는 문 앞 흙바닥."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 110
    gradient(d, 0, hz, (96, 86, 130), (246, 168, 110), steps=9)
    hd_bg.wisps(img, (-40, 8, W, 70), ((250, 184, 136), (170, 120, 140), (130, 110, 150)), 50, 851, length=(14, 44))
    ridge = mountains(d, -20, W + 20, hz, [(40, 92, 1), (160, 80, 1), (300, 94, 1), (420, 84, 1)], (110, 92, 104), rnd)
    hd_bg.rim(img, ridge, (190, 130, 120))
    # 문루: 양쪽 돌 기둥 위 바랜 청색 회벽, 가운데 아치 문, 꺼진 지붕
    blue, dblue, lblue = C['г'], C['д'], C['ж']
    d.rectangle([120, 26, 360, hz], fill=blue)
    for _ in range(140):
        x, y = rnd.randint(122, 358), rnd.randint(28, hz - 2)
        d.point((x, y), fill=rnd.choice((dblue, lblue)))
    hd_bg.dots(img, (122, 28, 358, hz - 2), (dblue, lblue, shade(blue, 1.06)), 1800, 852)
    hd_bg.cracks(img, (124, 30, 356, hz - 4), dblue, 30, 853, steps=(2, 5))
    for x0 in (120, 316):
        d.rectangle([x0, 60, x0 + 44, hz], fill=(150, 144, 132), outline=(90, 86, 80))
        for y in range(62, hz, 7):
            d.line([(x0, y), (x0 + 44, y)], fill=(118, 112, 104))
        hd_bg.course(img, x0 + 1, x0 + 43, [(61, 61)] + [(y + 1, min(y + 6, hz - 1)) for y in range(62, hz, 7)], (150, 144, 132), 854 + x0, w=(7, 13))
    d.rectangle([186, 58, 294, hz], fill=(40, 34, 36))
    d.chord([186, 36, 294, 80], 180, 360, fill=(40, 34, 36))
    # 문 너머 노을 언덕
    d.rectangle([196, 70, 284, hz], fill=(230, 160, 110))
    d.polygon([(196, 96), (230, 86), (284, 92), (284, hz), (196, hz)], fill=(150, 110, 96))
    # 열린 문짝 둘(안쪽으로)
    for x0, x1, s in ((186, 206, 1), (274, 294, -1)):
        d.polygon([(x0, 58), (x1, 66), (x1, hz + 4), (x0, hz)], fill=(84, 60, 42), outline=(44, 32, 24))
        hd_bg.grain(img, (x0 + 1, 66, x1 - 1, hz), (84, 60, 42), 30, 855 + x0, vertical=True, length=(6, 18))
        for y in (72, 92):
            d.line([(x0, y), (x1, y + 4)], fill=(60, 60, 64), width=2)
    # 꺼진 지붕: 들쭉날쭉한 끝, 서까래 끝이 삐죽
    d.polygon([(110, 28), (180, 14), (230, 30), (262, 10), (370, 26), (370, 32), (110, 34)], fill=(74, 60, 56))
    for x in range(118, 368, 14):
        d.line([(x, 30), (x + rnd.randint(-4, 4), 18 + rnd.randint(-6, 4))], fill=(60, 46, 40), width=2)
    # 벽의 칼자국
    for x, y in ((140, 44), (150, 50), (330, 40), (344, 48)):
        d.line([(x, y), (x + 10, y + 6)], fill=dblue)
    # 문 앞 흙바닥과 닭들
    gradient(d, hz, H, (130, 100, 80), (164, 128, 96), steps=7)
    speckle(img, (0, hz + 1, W, H), (146, 114, 88), (-14, -8, 8, 12), 1500, rnd)
    hd_bg.dots(img, (0, hz + 1, W, H), ((126, 98, 76), (170, 136, 104), (150, 130, 110)), 2000, 856)
    hd_bg.tufts(img, (0, hz + 4, W, H), ((120, 116, 74), (146, 134, 86)), 40, 857, h=(2, 5), avoid=(40, 100, 440, 200))
    d = hd_draw.draw(img)
    for x in (8, 60, 420, 456):
        d.rectangle([x, 96, x + 14, hz + 4], fill=(110, 90, 70))
    for _ in range(14):
        x = rnd.choice((rnd.randint(4, 110), rnd.randint(370, 470)))
        y = rnd.randint(hz + 8, 200)
        hen_dot(d, x, y, rnd)
    for _ in range(18):
        x, y = rnd.randint(0, W), rnd.randint(hz + 8, H)
        pebble(d, x, y, 1.5 + (y - hz) / 50, (150, 130, 110))
    wash(img, (240, 140, 100), 20)
    return finish(img, colors=44)


BACKGROUNDS = [
    # (함수, 파일) — 에셋 키는 img/manifest.json 의 bg.*
    (slide_gate, 'bg/slide_gate.png'),
    (grain_barn, 'bg/grain_barn.png'),
    (wheat_lane, 'bg/wheat_lane.png'),
    (customs_yard, 'bg/customs_yard.png'),
    (rain_ford, 'bg/rain_ford.png'),
    (pass_cart, 'bg/pass_cart.png'),
    (saddle_pass, 'bg/saddle_pass.png'),
    (arbein_gate_bg, 'bg/arbein_gate.png'),
]


def build_backgrounds():
    # 모든 배경을 2배로(설계서 24.5) — manifest 의 같은 bg 키에 density 2.
    with hd_draw.scale(2):
        for draw, path in BACKGROUNDS:
            save(draw(), IMG / path)


def preview_backgrounds(out):
    thumbs = [draw().resize((W, H), Image.NEAREST) for draw, _ in BACKGROUNDS]
    sheet = Image.new('RGB', (W * 2 + 12, (H + 6) * ((len(thumbs) + 1) // 2) + 6), (13, 15, 26))
    for i, t in enumerate(thumbs):
        sheet.paste(t, (4 + (i % 2) * (W + 4), 4 + (i // 2) * (H + 6)))
    sheet.save(out)


def build():
    build_sprites()
    build_backgrounds()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        sheets = make_sheets()
        preview(sheets, scale=int(sys.argv[3]) if len(sys.argv) > 3 else 4, frame=int(sys.argv[4]) if len(sys.argv) > 4 else 0).save(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == 'preview_bg':
        preview_backgrounds(sys.argv[2])
    else:
        build()
