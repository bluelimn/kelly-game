"""2배로 새로 그린 인물(설계서 24): 설계 1칸 = 그림 2×2칸. 대기 2칸만 그리고, 동작 4칸은 gen_anims 가 덧붙인다.

1배 그림(gen_battle · gen_m2 …)이 같은 파일을 먼저 쓰고, 이 단계가 2배 그림으로 덮어쓴다 — 그다음 hd.upscale 은 이미 2배인
그림을 건드리지 않는다. 그리는 법: 칸마다 글자(아래 PAL)로 면을 칠하고, 바깥 외곽선은 outline() 이 빠진 자리만 두른다.
빛은 왼쪽 위에서 온다 — 왼쪽 가장자리 밝게, 오른쪽 그늘, 주름은 짙은 색 줄.

    python tools/gen_hd.py                 # 새로 그린 인물 저장
    python tools/gen_hd.py preview x.png   # 1배(지금) · 2배(새로) 나란히
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel import IMG, PALETTE, breathe, pad_to, recolor, save, strip  # noqa: E402

OUT = PALETTE['O']

# 켈리(설계 31칸 키 → 그림 62칸). 1배 그림의 색을 이어받고 사이 색을 더했다.
KELLY = {
    'H': PALETTE['H'],      # 머리 짙은 갈색
    'h': (40, 28, 24),      # 머리 그늘
    'J': PALETTE['h'],      # 머리 빛
    'S': PALETTE['S'],      # 피부
    's': PALETTE['s'],      # 피부 그늘
    'z': (168, 126, 108),   # 피부 깊은 그늘(손 마디)
    'E': (126, 150, 132),   # 연한 회녹색 눈(홍채 아래)
    'f': (84, 108, 98),     # 홍채 위(눈꺼풀 그늘)
    'k': (44, 30, 34),      # 무거운 윗눈꺼풀 · 속눈썹
    'o': (222, 216, 208),   # 흰자
    'w': (236, 232, 222),   # 눈 빛점
    'q': (190, 126, 120),   # 작은 장밋빛 입
    'N': PALETTE['N'],      # 남색 로브
    'n': PALETTE['n'],      # 남색 그늘
    'L': PALETTE['L'],      # 남색 빛
    'l': (18, 24, 46),      # 남색 깊은 주름
    'W': PALETTE['W'],      # 흰 띠
    'V': (188, 188, 186),   # 흰 띠 그늘
    'M': PALETTE['M'],      # 은실 문장
    'K': (130, 140, 158),   # 은실 그늘
    'G': PALETTE['G'],      # 회색 내의
    'g': (96, 94, 90),      # 내의 그늘
    'P': (74, 66, 62),      # 짧은 바지
    'R': (138, 126, 104),   # 각반
    'r': (104, 96, 84),     # 각반 감은 줄
    'B': PALETTE['B'],      # 장화
    'X': PALETTE['b'],      # 장화 빛
    'b': (52, 36, 28),      # 장화 그늘 · 밑창
    'T': (142, 126, 108),   # 아이언우드 빛
    't': PALETTE['t'],      # 아이언우드
    'y': (80, 70, 60),      # 나뭇결
    'I': (150, 156, 166),   # 쇠 테(제조로 감은 것)
    'i': (92, 96, 108),     # 쇠 테 그늘
}

# 켈리 — 여울 건너편 뒤 난민이 정해 준 값: 짝이 안 맞는 옷(원작 10_외형설정 「옷을 얻는 날」). 벨류엔 문장 · 흰 띠 두 줄은 없다.
KELLY_FREE = {
    **KELLY,
    'N': (128, 96, 62), 'n': (92, 68, 44), 'L': (156, 122, 84), 'l': (66, 48, 32),   # 갈색 외투
    'A': (112, 104, 76), 'C': (138, 130, 98), 'a': (86, 78, 56), 'c': (60, 54, 38),  # 다른 천의 가까운 소매(빛바랜 올리브)
    'W': (168, 72, 60), 'V': (130, 52, 44),                                          # 붉은 소맷단
    'M': (196, 166, 92), 'K': (150, 124, 66),                                        # 황토 덧댄 조각
    'G': (104, 124, 86), 'g': (78, 94, 64),                                          # 녹색 속옷
}

# 켈리 머리(왼쪽 앞을 본다 — 얼굴은 왼쪽, 오른쪽은 뒷머리). 24칸 폭, 그림 (20, 7) 에 놓는다.
# 얼굴은 원작 삽화(물리법사켈리/img 1 · Title)와 10_외형설정 기준: 눈썹까지 덮는 들쭉날쭉한 앞머리(눈 사이로 한 가닥),
# 얼굴을 감싸는 옆머리, 윗눈꺼풀이 무거운 옅은 회녹색 눈(무표정), 작은 장밋빛 입, 좁은 턱. 눈 밑 그늘은 뺐다(사용자).
KELLY_HEAD = [
    '       HHHH  HH         ',
    '     HHJJJHHHHHHH       ',
    '    HJJJJHHHHHHHHhH     ',
    '   HJJHHHHJHHHHHHHHhhh  ',
    '  HJHHHJJHHHHHHHHhHHhhh ',
    ' HHHHHJHHHHHHHHhHHHhhhh ',
    'HHhHHHhHHHhHHHHhHHHhhhh ',
    'HHHhHHHhHHHhHHHhHHHhhhhh',
    'HHHhHHJhHHhHsHHHhHHHhhhh',
    'HHShHSShHShsHHHHhHHHhhhh',
    'HhkkkSSkkkksHHHhHHHHhhhh',
    'HhkfoSSfwkSsHHHHhHHHhhhh',
    'HhsEsSSsEsSsHHHhHHHhhhhh',
    'HhSSSSSSSSSsHHHHhHHhhhhh',
    'HhSSSSsSSSssHHHhHHHhhhhh',
    'HhSSSSSSSSssHHHHhHHhhhhh',
    'HhSSSqqSSSssHHHhHHhhhhh ',
    'H hSSSSSSssHHHHHhHhhhhh ',
    'H  sSSSSSs HHHhHHhh hh  ',
    'h   sssss  hHh hHh h  h ',
    '     ssss   h  h     h  ',
]


class Canvas:
    def __init__(self, w=64, h=64):
        self.w, self.h = w, h
        self.px = {}

    def put(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h and ch != ' ':
            self.px[(x, y)] = ch

    def row(self, x, y, s):
        for i, ch in enumerate(s):
            self.put(x + i, y, ch)

    def grid(self, x, y, rows):
        for j, s in enumerate(rows):
            self.row(x, y + j, s)

    def span(self, y, x0, x1, ch):
        for x in range(x0, x1 + 1):
            self.put(x, y, ch)

    def get(self, x, y):
        return self.px.get((x, y))

    def _mask(self, shape, args, ch):
        m = Image.new('1', (self.w, self.h), 0)
        getattr(ImageDraw.Draw(m), shape)(args, fill=1)
        for y in range(self.h):
            for x in range(self.w):
                if m.getpixel((x, y)):
                    self.put(x, y, ch)

    def poly(self, pts, ch):
        """다각형 면(갈기 · 망토 같은 둥근 덩어리)"""
        self._mask('polygon', pts, ch)

    def oval(self, box, ch):
        self._mask('ellipse', box, ch)

    def image(self, pal):
        img = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
        for (x, y), ch in self.px.items():
            img.putpixel((x, y), pal[ch] + (255,))
        return img


def outline(img):
    """그림 둘레 바깥 한 칸에 외곽선(투명한 칸만 칠한다)."""
    out = img.copy()
    src, dst = img.load(), out.load()
    for y in range(img.height):
        for x in range(img.width):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < img.width and 0 <= ny < img.height and src[nx, ny][3] and src[nx, ny][:3] != OUT:
                    dst[x, y] = OUT + (255,)
                    break
    return out


def robe_row(c, y, x0, x1, light=2, dark=3):
    """로브 한 줄: 왼쪽 light 칸 밝게, 오른쪽 dark 칸 그늘, 맨 오른쪽 한 칸 깊은 그늘."""
    c.span(y, x0, x1, 'N')
    c.span(y, x0, min(x1, x0 + light - 1), 'L')
    c.span(y, max(x0, x1 - dark + 1), x1, 'n')
    c.put(x1, y, 'l')


def emblem(c, cx, cy):
    """벨류엔 문장: 은실로 수놓은 원 안에서 뻗어 나온 아홉 가닥의 실."""
    for k in range(9):
        a = math.radians(-90 + k * 40)
        for r, ch in ((3, 'K'), (4, 'M'), (5, 'M')):
            c.put(round(cx + r * math.cos(a)), round(cy + r * math.sin(a)), ch)
    for dx, dy in ((-1, -2), (0, -2), (1, -2), (2, -1), (2, 0), (2, 1), (1, 2), (0, 2), (-1, 2), (-2, 1), (-2, 0), (-2, -1)):
        c.put(cx + dx, cy + dy, 'M')
    c.put(cx, cy, 'K')


def patch(c, x, y, w, h):
    """덧댄 조각: 오른쪽 · 아래 그늘, 위 · 왼쪽 둘레에 바늘땀."""
    for j in range(h):
        for i in range(w):
            c.put(x + i, y + j, 'K' if i == w - 1 or j == h - 1 else 'M')
    for i in range(0, w, 2):
        c.put(x + i, y - 1, 'l')
    for j in range(1, h, 2):
        c.put(x - 1, y + j, 'l')


def kelly(free=False):
    """켈리: 큰 키(또래보다 머리 하나)에 마른 몸 — 머리 꼭대기 y 3, 로브 폭 22칸(설계 11칸), 다리 12줄.
    free: 짝이 안 맞는 옷 — 앞이 트인 갈색 외투 사이로 녹색 속옷, 덧댄 조각, 다른 천 소매, 붉은 소맷단 한 줄, 해진 자락."""
    c = Canvas()
    # 다리: 짧은 바지 · 감은 각반 · 낡은 장화(앞코는 왼쪽)
    for x0 in (22, 30):
        c.span(52, x0, x0 + 4, 'P')
        c.span(53, x0, x0 + 4, 'P')
        for y in range(54, 59):
            c.span(y, x0, x0 + 4, 'R')
            c.put(x0 + (y - 54) % 3 * 2, y, 'r')
            c.put(x0 + 4, y, 'r')
        c.span(59, x0, x0 + 4, 'B')
        c.span(60, x0 - 1, x0 + 4, 'B')
        c.span(61, x0 - 1, x0 + 4, 'B')
        c.span(62, x0 - 1, x0 + 4, 'B')
        c.span(63, x0 - 1, x0 + 4, 'b')
        c.put(x0, 59, 'X')
        c.put(x0 - 1, 60, 'X')
        for y in (60, 61, 62):
            c.put(x0 + 4, y, 'b')
    # 몸통 로브: 좁은 어깨에서 자락으로 조금 퍼진다
    body = {25: (22, 32), 26: (21, 34), 27: (20, 35)}
    for y in range(28, 49):
        body[y] = (20, 36) if y < 42 else (19, 37) if y < 46 else (18, 38)
    for y, (x0, x1) in body.items():
        robe_row(c, y, x0, x1)
    # 둥근 목깃의 회색 내의와 목
    c.span(23, 25, 28, 's')
    c.row(24, 24, 'GsSSsG')
    c.span(25, 23, 30, 'G')
    c.put(30, 25, 'g')
    # 가슴의 문장(짝이 안 맞는 옷에는 없다)
    if not free:
        emblem(c, 28, 32)
    # 앞자락 주름
    for y in range(39, 49):
        c.put(24 + (y - 39) // 5, y, 'n')
        c.put(31 + (y - 39) // 6, y, 'n')
        c.put(32 + (y - 39) // 6, y, 'l')
        if y > 42:
            c.put(20, y, 'L')
    if free:
        # 해진 자락(흰 띠 없음) · 트인 앞섶 사이 녹색 속옷 · 왼쪽 자락에 덧댄 조각
        for y in (49, 50, 51):
            robe_row(c, y, 17, 38)
        for x in (21, 22, 31, 36):
            c.px.pop((x, 51), None)
        for y in range(26, 52):
            c.put(27, y, 'l')
            c.put(28, y, 'G')
            c.put(29, y, 'g')
        patch(c, 21, 41, 5, 5)
    else:
        # 자락 끝 흰 띠 두 줄
        for y, ch in ((49, 'W'), (50, 'N'), (51, 'W')):
            c.span(y, 17, 38, ch)
            c.span(y, 34, 38, 'V' if ch == 'W' else 'n')
            c.put(17, y, 'W' if ch == 'W' else 'L')
    # 먼 팔(화면 오른쪽): 몸 옆으로 내린 소매, 소맷단 흰 띠 두 줄(짝이 안 맞는 옷은 붉은 단 한 줄), 늘어뜨린 손
    for y in range(27, 44):
        x1 = 37 if y < 36 else 38
        c.put(33, y, 'l')
        c.span(y, 34, x1, 'n')
        c.put(34, y, 'N')
        if y in (31, 37):
            c.put(36, y, 'l')
    cuff = ((40, 'V'), (41, 'V'), (42, 'V'), (43, 'l')) if free else ((40, 'V'), (41, 'n'), (42, 'V'), (43, 'l'))
    for y, ch in cuff:
        c.span(y, 34, 38, ch)
    c.row(35, 44, 'sSs')
    c.row(35, 45, 'sss')
    c.row(36, 46, 'z')
    # 가까운 팔(화면 왼쪽): 어깨에서 아래로 조금 넓어지는 소매, 끝에 흰 띠 두 줄, 소매 속은 어둡다
    sleeve = {26: (20, 24), 27: (19, 24), 28: (19, 24), 29: (19, 24), 30: (18, 24), 31: (18, 24), 32: (18, 24), 33: (18, 24),
              34: (18, 24), 35: (18, 24), 36: (18, 24)}
    base, light, deep, shade = ('A', 'C', 'c', 'a') if free else ('N', 'L', 'l', 'n')
    for y, (x0, x1) in sleeve.items():
        c.span(y, x0, x1, base)
        c.span(y, x0, x0 + 1, light)
        c.put(x1, y, deep)
        if 28 <= y <= 32:
            c.put(x0 + 3 + (y - 28) // 2, y, shade)
    if free:
        for y in (34, 35, 36):
            c.span(y, 18, 23, 'W')
            c.put(24, y, 'V')
    else:
        for y, ch in ((34, 'W'), (35, 'N'), (36, 'W')):
            c.span(y, 18, 24, ch)
            c.put(24, y, 'V' if ch == 'W' else 'l')
        c.span(35, 18, 19, 'L')
    c.span(37, 19, 23, deep)
    # 아이언우드 지팡이(몸 바로 옆에 세워 쥔다): 손때 묻은 머리, 쇠 테 두 줄(제조로 감은 것), 쇠 끝
    for y in range(3, 64):
        c.put(16, y, 'T')
        c.put(17, y, 'y' if y % 9 == 3 else 't')
    c.row(16, 0, 'Ty')
    c.row(15, 1, 'TTty')
    c.row(15, 2, 'Ttty')
    for y in (6, 46):
        c.row(15, y, 'IIii')
        c.row(15, y + 1, 'Iiii')
    c.row(16, 62, 'ii')
    c.row(16, 63, 'ii')
    # 지팡이를 쥔 손(굳은살 · 마디)
    c.row(15, 38, 'SSSSs')
    c.row(14, 39, 'SSSSSs')
    c.row(14, 40, 'SsSsSs')
    c.row(15, 41, 'sSSSs')
    c.row(16, 42, 'zs')
    # 머리(뒷머리 끝 두 칸은 덜어 낸다 — 옆으로 퍼져 보이지 않게)
    c.grid(20, 3, [r[:22] for r in KELLY_HEAD])
    return outline(c.image(KELLY_FREE if free else KELLY))


def kelly_free():
    return kelly(free=True)


def tone_row(c, y, x0, x1, base, light, dark, deep=None, nl=2, nd=3):
    """한 줄을 면으로: 왼쪽 nl 칸 밝게, 오른쪽 nd 칸 그늘, 맨 오른쪽 한 칸 깊은 그늘(빛은 왼쪽 위)."""
    c.span(y, x0, x1, base)
    if nl:
        c.span(y, x0, min(x1, x0 + nl - 1), light)
    if nd:
        c.span(y, max(x0, x1 - nd + 1), x1, dark)
    if deep:
        c.put(x1, y, deep)


# ───────── 바르트 뮐렌(연금술사): 가장 크고 두껍다 ─────────

BART = {
    'A': (160, 150, 140), 'a': (120, 110, 104),           # 짧게 민 갈색 섞인 백발
    'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108),
    'e': PALETTE['E'], 'w': (236, 232, 222), 'm': (150, 96, 86),
    'B': (120, 110, 104), 'b': (96, 84, 70),               # 짧은 수염
    'K': (140, 120, 104), 'k': (112, 96, 84),              # 회갈색 각질과 혹
    'V': (122, 78, 44), 'U': (150, 100, 62), 'v': (88, 56, 32), 'x': (64, 40, 24),   # 가죽 앞치마 조끼
    'F': (96, 84, 70), 'f': (70, 60, 50),                  # 팔토시
    'L': (78, 54, 40), 'Q': (176, 140, 60), 'q': (232, 200, 110),   # 허리띠 · 황동
    'c': (168, 146, 112),                                  # 시약병 마개
    '1': (120, 200, 190), '2': (200, 120, 160), '3': (176, 140, 60), '4': (146, 196, 232), 'W': (236, 240, 240),
    'P': (96, 84, 70), 'p': (70, 60, 50),                  # 바지
    'D': (78, 54, 40), 'd': (110, 80, 58), 'o': (52, 36, 28),   # 장화
}

BART_HEAD = [
    '      aAAAAAAAAa      ',
    '    aAAAAAAAAAAAAa    ',
    '   aAAAAAAAAAAAAAAa   ',
    '  aAAaAAAAAAaAAAAAAa  ',
    '  aSSSSSSSSSSSaAAAAa  ',
    '  SSSSSSSSSSSSsaAAAa  ',
    '  SbbbSSSbbbSSsSaAa   ',
    '  SewSSSSewSSssSsa    ',
    '  SSSSSzSSSSSssKsa    ',
    '  SSSSszSSSSssKKs     ',
    '  BSSSSSSSSSBssKs     ',
    '  BBSSmmmSSBBBsKK     ',
    '  BBBBBBBBBBBBbKK     ',
    '   bBBBBBBBBBbbK      ',
    '    bbBBBBBBbb        ',
    '      bbbbbb          ',
]


def bart():
    c = Canvas()
    # 다리: 짙은 바지 · 낡은 장화
    for x0 in (21, 33):
        for y in range(46, 57):
            tone_row(c, y, x0, x0 + 8, 'P', 'P', 'p', nl=0, nd=2)
        for y in range(57, 63):
            c.span(y, x0 - 1, x0 + 9, 'D')
            c.put(x0 - 1, y, 'd')
            c.put(x0 + 9, y, 'o')
        c.span(63, x0 - 1, x0 + 9, 'o')
        c.span(57, x0, x0 + 8, 'd')
    # 몸통: 가죽 앞치마 조끼(배가 조금 나왔다)
    torso = {21: (22, 39), 22: (21, 40)}
    for y in range(23, 44):
        torso[y] = (19, 42) if 33 <= y <= 41 else (20, 41)
    for y, (x0, x1) in torso.items():
        tone_row(c, y, x0, x1, 'V', 'U', 'v', 'x')
    for y in range(27, 44):
        c.span(y, 24, 36, 'U' if y > 27 else 'v')
        c.put(24, y, 'v')
        c.put(36, y, 'v')
        if y % 4 == 1:
            c.put(30, y, 'v')
    for y in range(21, 28):
        c.put(24, y, 'v')
        c.put(36, y, 'v')
    c.row(25, 31, 'vxv')
    c.row(33, 36, 'xv')
    # 굵은 목(각질)
    for y in range(18, 22):
        c.span(y, 25, 34, 'S')
        c.span(y, 32, 34, 's')
    c.row(31, 19, 'Kk')
    c.row(33, 20, 'K')
    # 가까운 손에 든 두꺼운 실험노트(끈으로 묶었다) — 손보다 먼저 그린다
    for y in range(41, 51):
        c.span(y, 7, 14, 'V')
        c.put(7, y, 'x')
        c.put(14, y, 'v')
    c.span(41, 8, 13, 'c')
    c.span(50, 7, 14, 'x')
    c.span(45, 7, 14, 'Q')
    # 두 팔: 맨팔 · 팔토시 · 뭉툭한 손(각질 · 화상 자국)
    for arm, rows in (('near', {21: (17, 21), 22: (15, 21)}), ('far', {21: (40, 44), 22: (40, 46)})):
        for y in range(23, 44):
            rows[y] = ((14, 20) if y < 33 else (13, 20) if y < 42 else (13, 19)) if arm == 'near' else ((41, 47) if y < 33 else (41, 48) if y < 42 else (42, 48))
        for y, (x0, x1) in rows.items():
            if 33 <= y <= 41:
                tone_row(c, y, x0, x1, 'F', 'F', 'f', nl=0, nd=2)
                if y in (35, 38):
                    c.span(y, x0, x1, 'f')
            else:
                tone_row(c, y, x0, x1, 'S', 'S', 's', 'z', nl=0, nd=2)
    for x, y in ((15, 30), (17, 29), (16, 31), (44, 29), (46, 31), (45, 30)):
        c.put(x, y, 'K')
    c.put(16, 30, 'k')
    c.put(45, 31, 'k')
    for x0, x1 in ((12, 19), (42, 48)):
        for y in range(44, 48):
            tone_row(c, y, x0, x1, 'S', 'S', 's', nl=0, nd=1)
        c.put(x0 + 2, 45, 's')
        c.put(x0 + 4, 45, 's')
        c.span(48, x0 + 1, x1 - 1, 's')
    c.put(43, 45, 'z')
    # 허리띠와 황동 고리, 줄줄이 매단 시약병
    c.span(44, 19, 42, 'L')
    c.span(45, 19, 42, 'L')
    c.row(29, 44, 'QQq')
    c.row(29, 45, 'QQQ')
    for i, x in enumerate(range(20, 42, 3)):
        col = '1234'[i % 4]
        c.put(x, 46, 'c')
        c.put(x + 1, 46, 'c')
        for y in range(47, 51):
            c.span(y, x, x + 1, col)
        c.put(x, 47, 'W')
    # 머리
    c.grid(21, 4, BART_HEAD)
    return outline(c.image(BART))


# ───────── 니카 셰르(주술사): 가장 작고 마른 몸, 깊은 후드, 팔짱 ─────────

NIKA = {
    'K': (40, 36, 50), 'k': (30, 26, 38), 'G': (70, 64, 88),          # 검은 후드 망토
    'P': (106, 58, 124), 'p': (78, 40, 92),                            # 자주 안감
    'H': (30, 28, 36), 'S': (228, 216, 214), 's': (196, 180, 186),    # 검은 직모 · 창백한 얼굴
    'u': (150, 120, 150), 'e': (184, 194, 208),                        # 멍 · 앞머리 사이 눈빛
    'W': (232, 230, 220), 'w': (190, 186, 180),                        # 붕대
    'g': (60, 64, 74), 'U': (122, 78, 44), 'Q': (176, 140, 60),       # 손가락 없는 장갑 · 카드 주머니
    'T': (60, 64, 74), 't': (44, 46, 56), 'B': (78, 54, 40), 'b': (52, 36, 28),
}

NIKA_HEAD = [
    '        kKKKK           ',
    '      kKKGGKKKK         ',
    '     kKGGKKKKKKKk       ',
    '    kKGKKKKKKKKKKKk     ',
    '   kKGKPPPPPPKKKKKKk    ',
    '   kKKPpHHHHHPKKKKKKk   ',
    '  kKKPpHHHHHHHPKKKKKKk  ',
    '  kKKPHHHHHHHHHPKKKKKk  ',
    '  kKPHHHHHHHHHHPKKKKKKk ',
    '  kKPHHHeHHHHHHPKKKKKKk ',
    '  kKPHSSSHSSSSHPKKKKKKk ',
    '  kKPSSSSSSSSsSPKKKKKKk ',
    '  kKPSSuSSSSSsPKKKKKKk  ',
    '  kKKPSSSSSssPKKKKKKk   ',
    '   kKKPsSSssPKKKKKKKk   ',
    '   kKKKPWWWWPKKKKKKKk   ',
    '  kKKKKKPPPPKKKKKKKKKk  ',
    '  kKKKKKKKKKKKKKKKKKKKk ',
]


def nika():
    c = Canvas()
    # 가는 다리 · 장화
    for x0 in (25, 32):
        for y in range(53, 59):
            tone_row(c, y, x0, x0 + 4, 'T', 'T', 't', nl=0, nd=1)
        for y in range(59, 63):
            c.span(y, x0 - 1, x0 + 4, 'B')
            c.put(x0 + 4, y, 'b')
        c.span(63, x0 - 1, x0 + 4, 'b')
    # 짧은 망토(무릎 위) — 웅크린 몸
    for y in range(34, 53):
        x0, x1 = (20, 42) if y < 40 else (19, 43) if y < 48 else (20, 42)
        tone_row(c, y, x0, x1, 'K', 'G', 'k', nl=1, nd=4)
    for y in range(36, 52, 5):
        c.put(23 + (y - 36) // 6, y, 'k')
        c.put(38, y + 1, 'G')
    # 자락 안감
    c.span(51, 21, 41, 'P')
    c.span(52, 22, 40, 'p')
    # 팔짱: 앞으로 포갠 팔(망토 소매 · 붕대 감은 손목 · 손가락 없는 장갑)
    for y, (x0, x1) in {38: (24, 35), 39: (23, 36), 40: (22, 37), 41: (23, 37), 42: (24, 36)}.items():
        c.span(y, x0, x1, 'K')
        c.put(x0, y, 'G')
    c.span(38, 25, 34, 'G')
    c.span(42, 25, 35, 'k')
    for k in range(5):
        c.put(27 + k * 2, 42 - k, 'k')
        c.put(28 + k * 2, 42 - k, 'k')
    c.row(21, 39, 'WWw')
    c.row(21, 40, 'Www')
    c.row(18, 39, 'ggg')
    c.row(17, 40, 'gSSg')
    c.row(18, 41, 'gSg')
    c.row(36, 40, 'WWw')
    c.row(38, 40, 'gg')
    c.row(38, 41, 'Sg')
    # 목에 건 카드 주머니
    c.put(27, 35, 'Q')
    c.row(26, 36, 'UUU')
    c.row(26, 37, 'UQU')
    # 후드와 얼굴
    c.grid(19, 17, NIKA_HEAD)
    return outline(c.image(NIKA))


# ───────── 오벨 리스트(소환술사): 중키 · 마름, 안경, 구겨진 회색 장코트 ─────────

OBEL = {
    'H': (168, 146, 112), 'h': (128, 104, 80), 'J': (200, 180, 140),     # 뒤로 넘긴 옅은 갈색 머리
    'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108),
    'e': PALETTE['E'], 'm': (170, 112, 100),
    'g': (184, 194, 208), 'G': (214, 222, 232),                         # 금속테 안경 · 알
    'C': (128, 126, 120), 'K': (156, 154, 146), 'c': (96, 96, 100), 'q': (70, 70, 78),   # 회색 장코트
    'o': (60, 64, 74), 'W': (232, 230, 220), 'w': (190, 188, 180),      # 단추 · 셔츠 · 계약서
    'U': (122, 78, 44), 'u': (90, 56, 32), 'Q': (176, 140, 60),        # 가죽 서류 가방 · 수첩 · 황동 잠금쇠
    'T': (60, 64, 74), 't': (44, 46, 56), 'D': (78, 54, 40), 'd': (52, 36, 28),
}

OBEL_HEAD = [
    '       hHHHH  H       ',
    '     hHHJJJHHHHH      ',
    '    hHJJJHHHHHHHh     ',
    '   hHHHHHHHHHHHHHh    ',
    '   SSSSSSSSSShHHHHh   ',
    '   SSSSSSSSSSShHHHh   ',
    '   ShhhSShhhSSshHHh   ',
    '  SggggSggggSSshHHh   ',
    '  gGeGgggGeGgSshHHh   ',
    '  SggggSggggSSshHHh   ',
    '  SSSSSzSSSSSsshHh    ',
    '  SSSSszSSSSssshh     ',
    '  SSSmmmSSSSssh       ',
    '   SSSSSSSSss         ',
    '    sSSSSSss          ',
    '     ssssz            ',
]


def obel():
    c = Canvas()
    # 다리 · 구두
    for x0 in (23, 31):
        for y in range(54, 60):
            tone_row(c, y, x0, x0 + 5, 'T', 'T', 't', nl=0, nd=2)
        for y in range(60, 63):
            c.span(y, x0 - 1, x0 + 5, 'D')
        c.span(63, x0 - 1, x0 + 5, 'd')
    # 구겨진 회색 장코트(무릎까지) — 목까지 채운 단추, 비스듬한 주름
    coat = {21: (23, 33), 22: (21, 36)}
    for y in range(23, 55):
        coat[y] = (20, 37) if y < 44 else (19, 38)
    for y, (x0, x1) in coat.items():
        tone_row(c, y, x0, x1, 'C', 'K', 'c', 'q')
    for y in range(22, 55):
        c.put(29, y, 'c')
        if y % 4 == 0 and y < 50:
            c.put(28, y, 'o')
    for y in range(34, 54):
        c.put(23 + (y - 34) // 5, y, 'c')
        c.put(34 - (y - 34) // 7, y, 'q' if y > 44 else 'c')
    c.row(25, 22, 'cKc')
    c.row(30, 23, 'cKc')
    # 목까지 잠근 셔츠 깃 · 가슴 주머니의 기억 수첩
    c.row(26, 21, 'WWWWw')
    c.row(26, 22, 'wWWw')
    c.row(32, 26, 'UUU')
    c.row(32, 27, 'UWU')
    c.row(31, 28, 'cccccc')
    # 먼 팔(화면 오른쪽): 늘어뜨린 소매 끝에 가죽 서류 가방
    for y in range(23, 43):
        tone_row(c, y, 36, 39, 'C', 'C', 'c', 'q', nl=0, nd=2)
    c.row(36, 43, 'sSs')
    c.row(37, 44, 'ss')
    c.row(38, 45, 'uu')
    for y in range(46, 54):
        tone_row(c, y, 34, 45, 'U', 'U', 'u', nl=0, nd=2)
    c.span(46, 34, 45, 'u')
    c.row(39, 47, 'QQ')
    c.row(39, 48, 'Qq'.replace('q', 'u'))
    # 가까운 팔(화면 왼쪽): 계약서 뭉치를 든 손
    sleeve = {22: (19, 23), 23: (18, 23)}
    for y in range(24, 37):
        sleeve[y] = (17, 23)
    for y, (x0, x1) in sleeve.items():
        tone_row(c, y, x0, x1, 'C', 'K', 'c', nl=1, nd=1)
    c.span(37, 17, 23, 'c')
    for y in range(33, 43):
        c.span(y, 10, 18, 'W')
        c.put(18, y, 'w')
        if y % 2 == 0:
            c.span(y, 11, 16, 'w')
    c.span(37, 10, 18, 'U')
    c.row(15, 38, 'SSSs')
    c.row(15, 39, 'SSss')
    c.row(16, 40, 'ss')
    # 머리
    c.grid(21, 6, OBEL_HEAD)
    return outline(c.image(OBEL))


# ───────── 린 소아레(정령술사): 작고 가볍다, 구슬 꿴 땋은 머리, 맨발로 발끝을 세운다 ─────────

RIN = {
    'H': (168, 110, 68), 'h': (128, 80, 46), 'J': (200, 146, 96),       # 밝은 밤색 땋은 머리
    'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108),
    'e': (118, 164, 112), 'w': (236, 232, 222), 'm': (196, 120, 112),
    'G': (172, 212, 150), 'g': (130, 170, 112), 'Y': (204, 232, 186),   # 연두 웃옷
    'B': (146, 196, 232), 'b': (96, 142, 194), 'L': (190, 222, 244),    # 하늘색 헐렁한 바지
    'R': (200, 120, 160), 'T': (120, 200, 190), 'W': (232, 230, 220),   # 여러 겹 천 띠
    '1': (200, 120, 160), '2': (120, 200, 190), '3': (176, 140, 60), '4': (146, 196, 232),   # 구슬 · 조가비 · 유리
    'd': (150, 112, 80),                                                # 발에 묻은 흙
}

RIN_HEAD = [
    '      hHHHHHh       ',
    '    hHHJJJHHHHh     ',
    '   hHJJHHHHHHHHh    ',
    '  hHJHHHHHHHHHHHh   ',
    '  hHHSSHHSSHHHHHHh  ',
    '  hHSSSSSSSSsHHHHh  ',
    '  hHShhSSShhSsHHHh  ',
    '  hHSewSSSewSsHHHh  ',
    '  hHSSSSzSSSSsHHHh  ',
    '  hHSSSSSSSSssHHhh  ',
    '  hHSSSmmSSSssHHh   ',
    '  hH sSSSSSss HHh   ',
    '  hH  ssss    Hh    ',
]


def braid(c, x, y0, y1, beads):
    """땋은 머리 한 갈래: 엇갈린 두 칸, 끝에 구슬."""
    for y in range(y0, y1):
        c.put(x, y, 'H' if y % 2 else 'h')
        c.put(x + 1, y, 'h' if y % 2 else 'H')
    for k, b in enumerate(beads):
        c.put(x + k % 2, y1 + k, b)


def rin():
    c = Canvas()
    # 맨 정강이 · 발목 구슬 · 발끝으로 선 맨발(흙)
    for x0 in (25, 31):
        for y in range(53, 59):
            tone_row(c, y, x0, x0 + 2, 'S', 'S', 's', nl=0, nd=1)
        c.row(x0 - 1, 56, '1234'[x0 % 4] + '2W3')
        c.row(x0 - 1, 57, '4' + 'W1' + '2')
        c.row(x0 - 1, 59, 'SSs')
        c.row(x0 - 2, 60, 'SSSs')
        c.row(x0 - 3, 61, 'SSSs')
        c.row(x0 - 3, 62, 'dSs')
        c.row(x0 - 3, 63, 'dd')
    # 하늘색 헐렁한 바지(정강이 위까지)
    for y in range(41, 53):
        x0, x1 = (24, 35) if y < 46 else (23, 36)
        tone_row(c, y, x0, x1, 'B', 'L', 'b', nl=2, nd=3)
        if y > 45:
            c.put(29 + (y % 2), y, 'b')
    # 연두 웃옷(헐렁하다)
    for y in range(27, 41):
        x0, x1 = (25, 33) if y < 29 else (24, 34)
        tone_row(c, y, x0, x1, 'G', 'Y', 'g', nl=2, nd=2)
    for y in range(30, 40, 3):
        c.put(27, y, 'g')
        c.put(31, y + 1, 'g')
    # 허리의 여러 겹 천 띠(분홍 · 청록 · 흰)
    c.span(38, 23, 35, 'R')
    c.span(39, 23, 35, 'T')
    c.span(40, 23, 35, 'W')
    c.row(33, 41, 'RT')
    c.row(34, 42, 'TW')
    c.row(34, 43, 'R')
    # 두 팔: 가는 팔(팔꿈치까지 소매) · 손목 구슬 다발
    for x0, x1, d in ((21, 23, -1), (35, 37, 1)):
        for y in range(28, 34):
            c.span(y, x0, x1, 'G')
            c.put(x1 if d > 0 else x0, y, 'g')
        for y in range(34, 41):
            c.span(y, x0 + (1 if d < 0 else 0), x1 - (0 if d < 0 else 1), 'S')
        c.row(x0, 39, '12W')
        c.row(x0, 40, '34' + 'W')
        c.row(x0 + (0 if d < 0 else 0), 41, 'SSs')
        c.row(x0 + 1, 42, 'Ss')
    # 머리와 땋은 머리 여러 갈래(구슬)
    c.grid(20, 14, RIN_HEAD)
    braid(c, 21, 25, 31, '1W2')
    braid(c, 23, 26, 30, '43')
    braid(c, 35, 24, 33, '2W1')
    braid(c, 37, 22, 35, '34W')
    return outline(c.image(RIN))


# ───────── 고슈(드루이드): 쪼그려 앉아 땅을 본다 — 눈만 보이는 회색 갈기, 모피 · 가죽, 길고 두꺼운 손톱 ─────────

GOSH = {
    'M': (160, 150, 140), 'm': (120, 110, 104), 'N': (196, 190, 182), 'q': (96, 88, 84),   # 헝클어진 회색 갈기
    'S': (214, 176, 146), 's': (180, 140, 112), 'z': (146, 108, 86),                     # 볕에 탄 맨살
    'e': (196, 156, 60), 'n': (226, 216, 190),                                          # 짐승 같은 눈 · 길고 두꺼운 손톱
    'H': (128, 104, 80), 'h': (96, 76, 58), 'F': (110, 96, 84), 'f': (84, 72, 62),      # 무두질한 가죽 · 모피
    'L': (88, 56, 32), 'l': (122, 78, 44),                                              # 가죽 바지 · 발싸개
    'G': (106, 132, 66), 'g': (78, 100, 48),                                            # 이끼 녹색 띠
    'W': (206, 204, 192), 'P': (150, 140, 120),                                         # 뼈 · 깃털
}


def gosh():
    c = Canvas()
    # 쪼그린 다리(먼 다리 먼저): 가죽 바지 · 발싸개
    c.poly([(34, 44), (50, 41), (53, 49), (37, 52)], 'L')
    c.poly([(44, 48), (51, 48), (51, 61), (43, 61)], 'L')
    c.poly([(41, 59), (53, 59), (53, 63), (41, 63)], 'l')
    c.poly([(25, 45), (40, 44), (41, 52), (27, 53)], 'l')
    c.poly([(29, 50), (36, 50), (36, 61), (29, 61)], 'l')
    c.poly([(25, 59), (37, 59), (37, 63), (25, 63)], 'L')
    for y in (53, 56):
        c.span(y, 30, 35, 'L')
        c.span(y + 1, 45, 50, 'l')
    # 웅크린 몸통: 맨어깨 위로 걸친 가죽과 모피
    c.poly([(24, 28), (44, 22), (52, 30), (51, 44), (30, 46), (23, 36)], 'S')
    c.poly([(30, 25), (46, 21), (54, 31), (52, 43), (40, 42), (36, 30)], 'H')
    c.poly([(40, 24), (48, 23), (53, 30), (47, 31)], 'h')
    c.oval([28, 22, 46, 31], 'F')
    c.oval([33, 23, 45, 28], 'f')
    for x in range(30, 46, 3):
        c.put(x, 31, 'f')
        c.put(x + 1, 32, 'F')
    c.poly([(28, 41), (51, 39), (51, 42), (28, 45)], 'G')
    c.span(43, 29, 50, 'g')
    # 먼 손: 무릎 위(손톱)
    c.oval([45, 38, 53, 45], 'S')
    c.row(47, 45, 'nnn')
    c.row(52, 42, 's')
    # 가까운 팔: 어깨에서 땅으로 — 땅을 짚은 손, 길고 두꺼운 손톱
    c.poly([(23, 31), (30, 33), (25, 47), (22, 57), (15, 57), (18, 45)], 'S')
    c.poly([(26, 33), (30, 33), (24, 48), (21, 57), (19, 57), (22, 46)], 's')
    c.poly([(13, 56), (24, 56), (24, 61), (12, 61)], 'S')
    for x in range(12, 24, 3):
        c.put(x, 62, 'n')
        c.put(x, 63, 'n')
        c.put(x + 1, 62, 'n')
    c.row(15, 58, 'zz')
    c.row(19, 58, 'z')
    # 갈기: 얼굴을 덮고 가슴까지 흘러내린다 — 눈만 보인다
    c.oval([12, 13, 40, 38], 'M')
    c.poly([(14, 28), (32, 30), (30, 44), (24, 46), (18, 40)], 'M')
    c.oval([15, 14, 30, 24], 'N')
    c.oval([18, 15, 36, 26], 'M')
    for k in range(10):
        x = 15 + k * 2.4
        c.poly([(x, 30 + (k % 3)), (x + 1.5, 30 + (k % 3)), (x + 1 + (k % 2), 42 + (k % 4)), (x, 40)], 'm' if k % 2 else 'q')
    for x, y in ((14, 16), (12, 21), (38, 18), (40, 24), (39, 31), (13, 27)):
        c.put(x, y, 'M')
    c.poly([(37, 15), (42, 19), (39, 21)], 'm')
    c.poly([(13, 14), (17, 12), (16, 16)], 'N')
    # 눈(짐승 같은 황갈색) — 갈기 틈
    c.span(24, 18, 28, 'm')
    c.row(19, 25, 'zeSzeS')
    c.span(26, 19, 27, 'q')
    c.row(22, 28, 'z')
    # 목에 건 뼈와 깃털 끈
    for x, y in ((25, 37), (27, 39), (30, 40), (33, 40)):
        c.put(x, y, 'W')
    c.row(31, 41, 'PP')
    c.row(32, 42, 'P')
    return outline(c.image(GOSH))


# ───────── 유안(도술사): 호리호리, 높이 묶은 상투, 흰 긴 상의 · 먹색 띠, 주홍 부적, 등에 두루마리 ─────────

YUAN = {
    'H': (30, 28, 36), 'h': (46, 44, 56), 'J': (70, 68, 82),            # 검은 머리 · 상투
    'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108),
    'e': (52, 70, 62), 'k': (30, 28, 36), 'm': (170, 112, 100),
    'W': (232, 230, 220), 'w': (188, 186, 176), 'v': (150, 148, 140), 'Y': (246, 244, 238),   # 흰 긴 상의
    'K': (46, 44, 56),                                                  # 먹색 띠 · 먹통 · 신 · 먹 자국
    'U': (128, 94, 60), 'u': (96, 70, 44),                              # 붓통
    'P': (206, 196, 170), 'p': (164, 150, 122), 'o': (120, 108, 86),    # 종이 두루마리
    'R': (232, 86, 44), 'r': (180, 60, 30),                             # 주홍 부적
    'T': (140, 120, 104),                                               # 붓대
}

YUAN_HEAD = [
    '     HHHHHHHH       ',
    '   HHJJHHHHHHHH     ',
    '  HJJHHHHHHHHHHh    ',
    '  HHHHHHHHHHHHHHh   ',
    '  SSSSSSSSSShHHHh   ',
    '  SSSSSSSSSSShHHh   ',
    '  SkkkSSSkkkSshHh   ',
    '  SekkSSSekkSshHh   ',
    '  SSSSSzSSSSSshHh   ',
    '  SSSSszSSSSsshh    ',
    '  SSSSmmSSSSssh     ',
    '   SSSSSSSSss       ',
    '    sSSSSSss        ',
    '     sssss          ',
]


def yuan():
    c = Canvas()
    # 등에 진 종이 두루마리 다발: 굵은 두루마리 셋을 거의 곧게(높이가 다르고 사이가 조금 뜬다) 세워 먹색 노끈으로 두 번 묶었다 —
    # 끝은 몸통과 같은 폭의 말린 단면(가운데 먹빛). 부채꼴로 펼치면 날개처럼 보였다(사용자).
    for x0, top in ((35, 9), (40, 13), (45, 11)):
        for y in range(top + 2, 36):
            lean = (36 - y) // 12
            c.put(x0 + lean, y, 'Y')
            c.put(x0 + 1 + lean, y, 'P')
            c.put(x0 + 2 + lean, y, 'P')
            c.put(x0 + 3 + lean, y, 'p')
        lean = (36 - top) // 12
        c.row(x0 + lean, top, 'WWWW')
        c.row(x0 + lean, top + 1, 'WooW')
        c.row(x0 + lean, top + 2, 'pWWp')
        if top < 12:
            c.put(x0 + 1 + lean, top + 6, 'o')
            c.put(x0 + 1 + lean, top + 9, 'o')
    for y in (20, 28):
        c.span(y, 35, 49, 'K')
    # 발목까지 오는 흰 긴 상의(넓은 아랫자락)
    robe = {20: (25, 33), 21: (23, 35)}
    for y in range(22, 61):
        robe[y] = (22, 37) if y < 40 else (21, 38) if y < 52 else (20, 39)
    for y, (x0, x1) in robe.items():
        tone_row(c, y, x0, x1, 'W', 'Y', 'w', 'v', nl=1, nd=3)
    for y in range(40, 61):
        c.put(29, y, 'w')
        c.put(24 + (y - 40) // 7, y, 'w')
        c.put(35 - (y - 40) // 8, y, 'v' if y > 50 else 'w')
    c.row(26, 21, 'wSSw')
    c.row(25, 22, 'wSSSw')
    c.put(28, 23, 'w')
    for k in range(5):
        c.put(27 - k // 2, 23 + k, 'w')
        c.put(30 + k // 2, 23 + k, 'w')
    # 신
    for x0 in (23, 31):
        c.span(61, x0, x0 + 6, 'K')
        c.span(62, x0 - 1, x0 + 6, 'K')
        c.span(63, x0 - 1, x0 + 6, 'H')
    # 먹색 띠 · 늘어진 띠 끝 · 허리의 붓통과 먹통
    c.span(37, 21, 38, 'K')
    c.span(38, 21, 38, 'K')
    c.span(39, 22, 37, 'H')
    for y in range(40, 47):
        c.put(26 + (y - 40) // 3, y, 'K')
    for y in range(37, 46):
        c.span(y, 36, 38, 'U')
        c.put(38, y, 'u')
    c.span(36, 36, 38, 'u')
    c.row(32, 40, 'KK')
    c.row(32, 41, 'KK')
    c.put(32, 39, 'H')
    # 먼 팔: 몸 옆으로 내린 넓은 소매
    for y in range(22, 43):
        x1 = 40 if y < 34 else 41
        c.put(37, y, 'v')
        c.span(y, 38, x1, 'w')
        c.put(x1, y, 'v')
    c.span(42, 37, 41, 'v')
    # 가까운 팔: 굽혀 가슴 앞에서 붓을 세워 쥐고 허공에 쓴다 — 넓은 소매가 늘어진다
    c.poly([(23, 23), (27, 24), (24, 34), (20, 40), (14, 40), (17, 31)], 'W')
    c.poly([(21, 34), (25, 33), (22, 40), (15, 40)], 'w')
    c.span(40, 14, 22, 'v')
    c.oval([15, 26, 21, 31], 'S')
    c.row(16, 30, 'ss')
    c.put(17, 28, 'K')
    for y in range(16, 27):
        c.put(18, y, 'T')
    c.row(17, 14, 'kk')
    c.put(18, 15, 'k')
    # 두루마리를 멘 멜빵: 오른 어깨에서 가슴을 비스듬히 가로질러 왼 옆구리로(가까운 팔 뒤로 사라진다)
    for k in range(12):
        c.put(34 - k, 23 + k, 'u')
        c.put(35 - k, 23 + k, 'U')
    # 품(여민 깃 사이)에서 삐져나온 주홍 부적 한 장(먹 글씨) — 원작 「소매나 품에서 삐져나와 있다」. 손 옆에 두면 주황 손처럼 보였다(사용자).
    for y in range(27, 36):
        c.row(30, y, 'RRr')
    c.row(30, 26, 'RR')
    c.put(31, 29, 'k')
    c.row(30, 30, 'kk')
    c.put(31, 33, 'k')
    # 머리 · 상투(먹색 끈)
    c.grid(22, 7, YUAN_HEAD)
    c.oval([30, 1, 36, 7], 'H')
    c.row(31, 2, 'JJ')
    c.span(7, 31, 35, 'K')
    c.put(33, 0, 'H')
    return outline(c.image(YUAN))


# ───────── 늑대가 된 고슈: 회색 털, 목의 이끼 끈과 흰 뼈(고슈라는 표시) ─────────

WOLF = {
    'F': (160, 150, 140), 'f': (128, 126, 120), 'q': (86, 86, 94), 'N': (206, 204, 192),
    'e': (196, 156, 60), 'K': (30, 28, 36), 'G': (106, 132, 66), 'W': (232, 230, 220), 'n': (220, 214, 196),
}


def gosh_wolf():
    c = Canvas()
    # 먼 다리 · 꼬리 · 몸 · 가까운 다리 순
    c.poly([(25, 46), (30, 46), (30, 60), (25, 60)], 'f')
    c.poly([(48, 45), (54, 45), (54, 60), (49, 60)], 'f')
    c.poly([(51, 37), (62, 42), (61, 49), (51, 44)], 'f')
    c.poly([(55, 43), (62, 45), (61, 49)], 'q')
    c.oval([18, 32, 56, 52], 'F')
    c.poly([(20, 33), (52, 34), (56, 41), (22, 38)], 'f')
    for x in range(24, 54, 3):
        c.poly([(x, 34), (x + 2, 30), (x + 3, 35)], 'f')
    c.oval([24, 44, 50, 52], 'N')
    c.oval([22, 40, 52, 49], 'F')
    c.poly([(18, 46), (24, 46), (24, 62), (17, 62)], 'F')
    c.poly([(42, 47), (49, 47), (50, 62), (43, 62)], 'F')
    c.span(62, 16, 24, 'f')
    c.span(62, 42, 50, 'f')
    c.row(16, 63, 'n n n')
    c.row(42, 63, 'n n n')
    # 목 · 머리(왼쪽을 본다) · 귀
    c.poly([(16, 32), (28, 30), (30, 46), (17, 46)], 'F')
    c.poly([(3, 37), (12, 31), (22, 28), (26, 34), (22, 42), (9, 42)], 'F')
    c.poly([(3, 38), (14, 38), (16, 42), (8, 42)], 'N')
    c.poly([(16, 30), (19, 22), (22, 30)], 'F')
    c.poly([(21, 29), (25, 21), (27, 31)], 'f')
    c.put(19, 27, 'q')
    c.put(24, 26, 'q')
    c.row(2, 37, 'KK')
    c.row(3, 38, 'K')
    c.row(12, 34, 'eK')
    c.span(33, 11, 14, 'q')
    c.row(6, 41, 'nn')
    # 목의 이끼 끈과 흰 뼈
    for k in range(9):
        c.put(18 + k, 40 + k // 4, 'G')
    c.put(21, 42, 'W')
    c.put(24, 43, 'W')
    return outline(c.image(WOLF))


# ───────── 손님: 가브릴 · 호른 — 수염 난 사내 머리를 함께 쓰고 색과 소품만 다르다 ─────────

BEARD_HEAD = [
    '     aAAAAAAa       ',
    '   aAAJJAAAAAAa     ',
    '  aAJJAAAAAAAAAa    ',
    '  aAAAAAAAAAAAAAa   ',
    '  aAAAAAAAAAaAAAAa  ',
    '  aSSSSSSSSSSaAAAa  ',
    '  SbbbSSSbbbSsaAAa  ',
    '  SewSSSSewSSsaAAa  ',
    '  SSSSSzSSSSssaAa   ',
    '  BSSSszSSSBssaAa   ',
    '  BBSSmmmSSBBsaa    ',
    '  BBBBBBBBBBBBb     ',
    '   bBBBBBBBBBb      ',
    '    bbBBBBBbb       ',
    '      bbbbb         ',
]

SKIN = {'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108), 'e': PALETTE['E'], 'w': (236, 232, 222), 'm': (150, 96, 86)}

GAVRIL = dict(SKIN, **{
    'A': (78, 54, 40), 'a': (52, 36, 28), 'J': (110, 80, 58), 'B': (78, 54, 40), 'b': (52, 36, 28),
    'C': PALETTE['N'], 'Y': PALETTE['L'], 'c': PALETTE['n'], 'q': (18, 24, 46),          # 남색 긴 외투
    'M': PALETTE['M'], 'K': (146, 152, 162),                                              # 은 견갑 · 테
    'U': (110, 80, 58), 'u': (78, 54, 40), 'Q': (196, 170, 90),                           # 가죽 띠 · 황동
    'D': (66, 58, 52), 'T': (66, 58, 52), 't': (46, 40, 36), 'O': (52, 36, 28), 'o': (34, 24, 20),
})

HORN = dict(SKIN, **{
    'A': (160, 150, 140), 'a': (120, 110, 104), 'J': (196, 190, 182), 'B': (160, 150, 140), 'b': (120, 110, 104),
    'C': (62, 80, 58), 'Y': (90, 110, 80), 'c': (42, 54, 40), 'q': (30, 38, 28),          # 녹색 웃옷
    'F': (130, 114, 94), 'f': (94, 80, 66),                                               # 어깨의 모피
    'U': (122, 78, 44), 'u': (88, 56, 32), 'Q': (176, 140, 60),
    'T': (78, 54, 40), 't': (56, 38, 28), 'O': (52, 36, 28), 'o': (34, 24, 20),
    'P': (128, 94, 60), 'p': (96, 70, 44), 'M': (146, 152, 162), 'K': (100, 106, 116),   # 창 자루 · 창날
})


def guest(pal, long_coat, extra):
    c = Canvas()
    # 다리 · 장화
    for x0 in (23, 31):
        for y in range(47 if long_coat else 45, 58):
            tone_row(c, y, x0, x0 + 5, 'T', 'T', 't', nl=0, nd=2)
        for y in range(58, 63):
            c.span(y, x0 - 1, x0 + 5, 'O')
        c.span(63, x0 - 1, x0 + 5, 'o')
    # 몸통(외투 · 웃옷)
    torso = {19: (24, 33), 20: (22, 36)}
    for y in range(21, 49 if long_coat else 45):
        torso[y] = (21, 37) if y < 40 else (20, 38)
    for y, (x0, x1) in torso.items():
        tone_row(c, y, x0, x1, 'C', 'Y', 'c', 'q')
    for y in range(21, 49 if long_coat else 45):
        c.put(29, y, 'c')
    # 두 팔
    for x0, x1 in ((18, 21), (37, 40)):
        for y in range(21, 40):
            tone_row(c, y, x0, x1, 'C', 'Y', 'c', nl=1, nd=1)
        c.row(x0, 40, 'SSs'[: x1 - x0 + 1] if x1 - x0 < 3 else 'SSSs')
        c.row(x0, 41, 'sSSs')
        c.row(x0 + 1, 42, 'ss')
    # 허리띠
    c.span(38, 20, 38, 'U')
    c.span(39, 20, 38, 'u')
    c.row(28, 38, 'QQ')
    extra(c)
    c.grid(20, 4, BEARD_HEAD)
    return outline(c.image(pal))


def gavril():
    """가브릴: 남색 긴 외투(은 테), 은 견갑, 허리의 장검 — 칼자루에 손."""
    def extra(c):
        for y in range(21, 49):
            c.put(21, y, 'K')
        for x0 in (19, 35):
            c.oval([x0, 19, x0 + 6, 25], 'M')
            c.span(24, x0, x0 + 6, 'K')
        c.span(26, 26, 32, 'M')
        for y in range(40, 52):
            c.row(16 - (y - 40) // 4, y, 'DD')
        c.row(15, 38, 'KMK')
        c.row(16, 39, 'K')
        for y in range(40, 44):
            c.put(18, y, 'S')
    return guest(GAVRIL, True, extra)


def horn():
    """호른 가르(드란 용병): 녹색 웃옷, 어깨의 모피, 키보다 긴 창."""
    def extra(c):
        c.oval([19, 17, 39, 26], 'F')
        for x in range(20, 39, 3):
            c.put(x, 26, 'f')
        c.oval([23, 18, 35, 23], 'f')
        for y in range(1, 64):
            c.put(15, y, 'P')
            c.put(16, y, 'p')
        c.poly([(13, 7), (15.5, 0), (18, 7), (15.5, 9)], 'M')
        c.put(16, 4, 'K')
        c.row(14, 9, 'QQQ')
        for y in range(38, 43):
            c.row(14, y, 'SSSS' if y < 42 else 'ssss')
    return guest(HORN, False, extra)


# ═════════ 적(설계서 24 — 동료처럼 왼쪽을 보게 그린 뒤 뒤집는다: 적끼리 빛은 오른쪽 위로 같다) ═════════

def foe(c, pal, w=64, h=64):
    """적 그림 마무리: 외곽선 → 뒤집기(오른쪽을 본다)."""
    return ImageOps.mirror(outline(c.image(pal)))


def canvas(w, h):
    c = Canvas(w, h)
    return c


# ───────── E1(프롤로그~2장): 들개 · 우두머리 개 · 폐허 도적 · 도적 두목 · 쇠뇌 수레 ─────────

DOG = {
    'k': PALETTE['k'], 'd': PALETTE['d'], 'l': PALETTE['l'], 'x': (56, 44, 36),
    'E': (196, 150, 60), 'W': PALETTE['W'], 'K': (30, 26, 30),
}
DOG_LEADER = {DOG['k']: (112, 112, 120), DOG['d']: (70, 70, 80), DOG['l']: (170, 170, 178), DOG['x']: (46, 46, 54), DOG['E']: (210, 60, 50)}


def wild_dog():
    """들개: 마른 들개 — 드러난 갈비, 거친 털 결, 치켜든 꼬리, 드러낸 이빨."""
    c = Canvas(64, 40)
    c.poly([(50, 18), (56, 12), (61, 5), (63, 8), (59, 16), (53, 22)], 'k')
    c.poly([(58, 9), (61, 5), (63, 8), (61, 11)], 'd')
    c.poly([(51, 28), (55, 28), (55, 38), (51, 38)], 'd')
    c.poly([(21, 28), (25, 28), (25, 37), (21, 37)], 'd')
    c.oval([16, 14, 56, 31], 'k')
    c.poly([(18, 15), (52, 15), (55, 20), (20, 19)], 'd')
    c.poly([(24, 26), (50, 26), (46, 31), (27, 31)], 'l')
    for x in range(26, 44, 4):
        c.poly([(x, 21), (x + 2, 21), (x + 3, 26), (x + 1, 26)], 'd')
    c.poly([(10, 12), (22, 9), (27, 26), (14, 28)], 'k')
    c.poly([(12, 19), (18, 19), (18, 28), (13, 27)], 'l')
    c.poly([(2, 12), (8, 7), (14, 4), (20, 6), (23, 12), (18, 16), (10, 17), (3, 15)], 'k')
    c.poly([(1, 12), (9, 11), (10, 16), (3, 15)], 'l')
    c.poly([(12, 6), (14, 0), (18, 6)], 'd')
    c.poly([(17, 6), (20, 0), (23, 7)], 'k')
    c.put(19, 3, 'x')
    c.row(10, 8, 'EE')
    c.put(11, 8, 'K')
    c.row(9, 7, 'xxx')
    c.row(0, 12, 'KK')
    c.span(15, 3, 10, 'x')
    for x in (4, 6, 8):
        c.put(x, 14, 'W')
    c.poly([(14, 27), (19, 27), (19, 38), (14, 38)], 'k')
    c.poly([(44, 27), (49, 27), (50, 38), (45, 38)], 'k')
    c.span(39, 13, 19, 'x')
    c.span(39, 44, 50, 'x')
    c.span(38, 20, 25, 'x')
    c.span(38, 50, 55, 'x')
    for x in range(20, 52, 4):
        c.put(x, 17, 'd')
        c.put(x + 1, 18, 'd')
        c.put(x + 2, 25, 'd')
    for y in range(9, 14, 2):
        c.put(24, y, 'd')
    return foe(c, DOG)


def dog_leader():
    return ImageOps.mirror(recolor(ImageOps.mirror(wild_dog()), DOG_LEADER))


BANDIT = {
    'q': PALETTE['q'], 'Q': PALETTE['Q'], 'r': (136, 122, 102),           # 두건 · 해진 웃옷
    'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108), 'E': PALETTE['E'], 'w': (236, 232, 222),
    'b': (96, 84, 70), 'm': (150, 96, 86),                                  # 수염 그루터기
    'B': PALETTE['B'], 'R': PALETTE['b'],                                   # 새끼 띠 · 감은 장화
    'P': PALETTE['P'], 'p': (72, 62, 52),                                   # 바지
    'u': PALETTE['w'], 'v': (96, 70, 44), 'o': (70, 50, 34),               # 몽둥이
}
BOSS = {BANDIT['q']: (112, 40, 36), BANDIT['Q']: (74, 26, 24), BANDIT['r']: (140, 62, 52), BANDIT['E']: (34, 24, 28)}

BANDIT_HEAD = [
    '      QqqqqqqQ        ',
    '    QqqrrqqqqqqQ      ',
    '   QqrrqqqqqqqqqQ     ',
    '  QqrqqqqqqqqqqqqQ    ',
    '  QqqQQQQQQQQqqqqqQ   ',
    '  QqQSSSSSSSSQqqqqQ   ',
    '  QQSbbSSSbbSSQqqqQ   ',
    '  QQSEwSSSEwSsQqqqQ   ',
    '  QQSSSSzSSSSsQqqQ    ',
    '  QQbSSszSSbssQqqQ    ',
    '  QQbbSmmmSbbsQqQ     ',
    '  QqQbbbbbbbbbQqQ     ',
    '   QqQbbbbbbbQqQ      ',
    '    QqqQQQQQqqQ       ',
]


def ruin_bandit():
    """폐허 도적: 두건을 쓴 수염 그루터기 사내, 기운 데가 많은 해진 웃옷 · 새끼 띠, 어깨에 걸친 옹이 박힌 몽둥이."""
    c = Canvas()
    for x0 in (23, 31):
        for y in range(44, 55):
            tone_row(c, y, x0, x0 + 5, 'P', 'P', 'p', nl=0, nd=2)
        for y in range(55, 63):
            c.span(y, x0 - 1, x0 + 5, 'B')
            if y % 2:
                c.span(y, x0, x0 + 4, 'R')
        c.span(63, x0 - 1, x0 + 5, 'o')
    tunic = {19: (23, 35), 20: (21, 37)}
    for y in range(21, 45):
        tunic[y] = (20, 38)
    for y, (x0, x1) in tunic.items():
        tone_row(c, y, x0, x1, 'q', 'r', 'Q')
    for x in range(20, 39, 3):
        c.put(x, 45, 'q')
        c.put(x + 1, 45, 'Q')
    for x0, y0 in ((24, 26), (32, 33)):
        c.span(y0, x0, x0 + 3, 'r')
        c.span(y0 + 1, x0, x0 + 3, 'r')
        c.put(x0, y0 + 2, 'Q')
        c.put(x0 + 3, y0, 'Q')
    for y in range(28, 44, 5):
        c.put(26 + (y % 3), y, 'Q')
    c.span(38, 20, 38, 'B')
    c.span(39, 20, 38, 'R')
    c.row(27, 40, 'BB')
    c.row(28, 41, 'B')
    # 먼 팔(늘어뜨림)
    for y in range(20, 38):
        tone_row(c, y, 37, 40, 'q', 'q', 'Q', nl=0, nd=2)
    c.row(37, 38, 'sSSs')
    c.row(37, 39, 'sSs')
    # 가까운 팔: 가슴 앞에서 몽둥이를 쥐고 어깨에 걸쳤다
    c.poly([(21, 20), (26, 21), (22, 31), (16, 31)], 'q')
    c.poly([(5, 4), (11, 2), (21, 28), (17, 30)], 'u')
    c.poly([(5, 4), (8, 3), (19, 29), (17, 30)], 'v')
    for x, y in ((9, 8), (12, 14), (15, 20)):
        c.put(x, y, 'o')
        c.put(x + 1, y + 1, 'o')
    c.oval([14, 27, 21, 33], 'S')
    c.row(15, 31, 'ss')
    c.grid(20, 6, BANDIT_HEAD)
    return foe(c, BANDIT)


def bandit_boss():
    return recolor(ruin_bandit(), BOSS)


CARTP = {
    'j': PALETTE['j'], 'i': PALETTE['i'], 'I': PALETTE['I'], 'M': PALETTE['M'], 'z': PALETTE['z'],
    'w': PALETTE['w'], 'v': (96, 70, 44), 'x': (60, 46, 34),
}


def crossbow_cart():
    """쇠뇌 수레: 리벳 박은 쇠판 짐칸 위에 큰 쇠뇌(나무 활 · 시위 · 쇠 촉 살), 바퀴살 박힌 쇠바퀴. 오른쪽을 본다(그대로)."""
    c = Canvas(80, 48)
    # 쇠뇌: 살받이 · 활 · 시위 · 살
    c.span(6, 26, 74, 'w')
    c.span(7, 26, 74, 'v')
    c.poly([(58, 0), (62, 0), (66, 7), (62, 15), (58, 15), (62, 7)], 'w')
    c.poly([(60, 1), (62, 1), (64, 7), (61, 14), (59, 14)], 'v')
    c.poly([(58, 1), (59, 1), (46, 6), (59, 14), (58, 14), (45, 7)], 'z')
    c.span(5, 34, 72, 'z')
    c.poly([(72, 3), (79, 5), (72, 8)], 'j')
    c.put(73, 5, 'i')
    # 짐칸: 쇠판 · 리벳 · 이음매 · 나무 바닥
    c.span(8, 2, 48, 'j')
    c.span(9, 2, 48, 'j')
    for y in range(10, 19):
        tone_row(c, y, 2, 48, 'i', 'j', 'I', nl=1, nd=2)
    c.span(19, 2, 48, 'I')
    c.span(20, 2, 48, 'I')
    c.span(21, 2, 48, 'w')
    c.span(22, 2, 48, 'v')
    for x in (14, 26, 38):
        for y in range(10, 19):
            c.put(x, y, 'I')
    for x in (6, 20, 32, 44):
        c.put(x, 12, 'M')
        c.put(x, 16, 'M')
    c.row(44, 23, 'vv')
    c.row(45, 24, 'vv')
    # 쇠바퀴(바퀴살)
    for cx in (13, 38):
        c.oval([cx - 9, 28, cx + 9, 46], 'I')
        c.oval([cx - 7, 30, cx + 7, 44], 'i')
        for a in range(0, 360, 45):
            for r in range(2, 7):
                c.put(round(cx + r * math.cos(math.radians(a))), round(37 + r * math.sin(math.radians(a))), 'I')
        c.oval([cx - 2, 35, cx + 2, 39], 'j')
        c.put(cx, 37, 'M')
        c.span(23, cx - 2, cx + 2, 'I')
        for y in range(24, 29):
            c.span(y, cx - 1, cx + 1, 'I')
    return outline(c.image(CARTP))


# ───────── 공용: 군복 입은 사람(머리 격자 · 몸통 · 팔 · 무기) — E2 이후 병사들이 함께 쓴다 ─────────

HELMET_HEAD = [
    '     IIIIIIIII      ',
    '   IjjjIIIIIIII     ',
    '  IjjIIIIIIIIIIi    ',
    ' iiiiiiiiiiiiiiiii  ',
    '  SSSSSSSSSSShhhh   ',
    '  SbbbSSSbbbSshhh   ',
    '  SEwSSSSEwSSshhh   ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  SSSSmmmSSSssh     ',
    '   SSSSSSSSss       ',
    '    sSSSSSss        ',
    '     sssss          ',
]

CAP_HEAD = [
    '     IIIIIIII       ',
    '   IjjIIIIIIIII     ',
    '  IjIIIIIIIIIIIi    ',
    '  IIIIIIIIIIIIIi    ',
    'iiiiiiiiIIIIIIi     ',
    '  SSSSSSSSSShhh     ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  SSSSmmmSSSssh     ',
    '   SSSSSSSSss       ',
    '    sSSSSSss        ',
    '     sssss          ',
]


def soldier(c, head, coat_to=46, belt=True, arms=True, far_hand=True, near_hand=True):
    """왼쪽을 보는 병사 몸: 다리 · 장화 · 웃옷(G 면) · 허리띠 · 두 팔. 머리 격자는 (20, 6)."""
    for x0 in (23, 31):
        for y in range(coat_to, 56):
            tone_row(c, y, x0, x0 + 5, 'P', 'P', 'p', nl=0, nd=2)
        for y in range(56, 63):
            c.span(y, x0 - 1, x0 + 5, 'B')
            c.put(x0 - 1, y, 'R')
        c.span(63, x0 - 1, x0 + 5, 'o')
    torso = {19: (24, 34), 20: (22, 36)}
    for y in range(21, coat_to):
        torso[y] = (21, 37)
    for y, (x0, x1) in torso.items():
        tone_row(c, y, x0, x1, 'G', 'Y', 'g', 'q')
    for y in range(21, coat_to):
        c.put(29, y, 'g')
    for y in range(23, coat_to - 2, 4):
        c.put(28, y, 'K')
    if belt:
        c.span(38, 21, 37, 'B')
        c.span(39, 21, 37, 'R')
        c.row(28, 38, 'KK')
    if arms:
        for y in range(20, 38):
            tone_row(c, y, 37, 40, 'G', 'G', 'g', 'q', nl=0, nd=2)
        c.span(37, 37, 40, 'g')
        if far_hand:
            c.row(37, 38, 'sSSs')
            c.row(37, 39, 'sSs')
        for y in range(20, 33):
            tone_row(c, y, 18, 22, 'G', 'Y', 'g', nl=1, nd=1)
        c.span(33, 18, 22, 'g')
        if near_hand:
            c.oval([16, 33, 22, 38], 'S')
            c.row(17, 37, 'sss')
    c.grid(20, 6, head)


# ───────── E2(3~4장): 늑대 · 우두머리 늑대 · 약탈병 · 전투 술사 · 도깨비불 · 외골격 / 요괴 ─────────

WOLF2 = {'k': (140, 120, 104), 'd': (96, 84, 70), 'l': (168, 146, 112), 'x': (64, 56, 48), 'E': (176, 140, 60), 'W': (232, 230, 220),
         'K': (30, 26, 30), 'c': (86, 46, 46)}
WOLF_LEAD = dict(WOLF2, k=(206, 204, 192), d=(160, 150, 140), l=(232, 230, 220), x=(120, 110, 104), E=(206, 60, 52))


def wolf_body(c, w, h, pal_scar=False):
    """늑대(왼쪽을 본다): 주린 갈비, 목의 갈기, 늘어뜨린 꼬리. w×h 칸에 맞춰 늘인다(기준 72×44)."""
    sx, sy = w / 72, h / 44

    def P(pts):
        return [(x * sx, y * sy) for x, y in pts]
    c.poly(P([(54, 18), (64, 22), (71, 34), (66, 35), (58, 26)]), 'd')
    c.poly(P([(60, 28), (66, 30), (68, 38), (63, 36)]), 'k')
    c.poly(P([(55, 30), (60, 30), (61, 42), (56, 42)]), 'd')
    c.poly(P([(25, 30), (29, 30), (29, 41), (25, 41)]), 'd')
    c.oval(P([(16, 14), (60, 34)])[0] + P([(16, 14), (60, 34)])[1], 'k')
    c.poly(P([(18, 15), (56, 16), (60, 22), (20, 20)]), 'd')
    c.poly(P([(26, 28), (54, 28), (50, 34), (30, 34)]), 'l')
    for x in range(28, 48, 4):
        c.poly(P([(x, 23), (x + 2, 23), (x + 3, 28), (x + 1, 28)]), 'd')
    c.poly(P([(9, 11), (24, 8), (30, 28), (14, 31)]), 'k')
    c.poly(P([(14, 9), (26, 7), (30, 16), (20, 18)]), 'd')
    c.poly(P([(11, 21), (18, 21), (18, 31), (12, 30)]), 'l')
    c.poly(P([(1, 13), (8, 7), (15, 4), (21, 6), (24, 13), (19, 17), (10, 18), (2, 16)]), 'k')
    c.poly(P([(0, 13), (9, 12), (10, 17), (2, 16)]), 'l')
    c.poly(P([(12, 6), (15, 0), (19, 6)]), 'd')
    c.poly(P([(17, 6), (21, 0), (24, 8)]), 'k')
    ex, ey = round(10 * sx), round(8 * sy)
    c.row(ex, ey, 'EE')
    c.put(ex + 1, ey, 'K')
    c.row(ex - 1, ey - 1, 'xxx')
    c.row(0, round(13 * sy), 'KK')
    c.span(round(16 * sy), 2, round(10 * sx), 'x')
    for x in (3, 5, 7):
        c.put(round(x * sx), round(15 * sy), 'W')
    c.poly(P([(15, 30), (20, 30), (20, 42), (15, 42)]), 'k')
    c.poly(P([(46, 30), (51, 30), (52, 42), (47, 42)]), 'k')
    for x0, x1 in ((15, 20), (46, 52), (25, 29), (55, 61)):
        c.span(h - 1, round(x0 * sx) - 1, round(x1 * sx), 'x')
    for x in range(22, 56, 4):
        c.put(round(x * sx), round(18 * sy), 'd')
        c.put(round(x * sx) + 1, round(19 * sy), 'd')
    if pal_scar:
        for k in range(5):
            c.put(ex - 2 + k, ey - 3 + k, 'c')


def wolf():
    c = Canvas(72, 44)
    wolf_body(c, 72, 44)
    return foe(c, WOLF2)


def wolf_leader():
    """우두머리 늑대: 더 크고 흰 털, 붉은 눈, 눈을 가로지른 흉터."""
    c = Canvas(80, 48)
    wolf_body(c, 80, 48, pal_scar=True)
    return foe(c, WOLF_LEAD)


MARAUDER = {
    'I': (92, 98, 108), 'j': (146, 152, 162), 'i': (60, 64, 74),         # 철모
    'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108), 'E': PALETTE['E'], 'w': (236, 232, 222), 'm': (150, 96, 86),
    'b': (70, 56, 46), 'h': (70, 56, 46),
    'G': (70, 88, 56), 'Y': (96, 116, 78), 'g': (46, 58, 40), 'q': (32, 42, 28), 'K': (176, 140, 60),   # 짙은 녹색 군복 · 황동 단추
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'M': (184, 194, 208), 'N': (146, 152, 162),                          # 칼날
}


def marauder():
    """약탈병: 짙은 녹색 군복, 챙 넓은 철모, 앞으로 겨눈 짧은 칼, 허리의 빈 자루."""
    c = Canvas()
    soldier(c, HELMET_HEAD)
    c.poly([(5, 30), (17, 33), (17, 35), (5, 33)], 'M')
    c.poly([(5, 30), (16, 33), (5, 31)], 'N')
    c.row(15, 32, 'oo')
    c.oval([35, 40, 41, 47], 'R')
    c.row(36, 40, 'BBBB')
    return foe(c, MARAUDER)


MAGE = {
    'H': (126, 68, 62), 'h': (86, 46, 46), 'J': (160, 92, 82), 'q': (60, 30, 30),   # 붉은 두건 겉옷
    'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108), 'E': (176, 140, 60), 'm': (150, 96, 86),
    'B': (78, 54, 40), 'K': (176, 140, 60),
    'f': (250, 160, 56), 'F': (255, 238, 164), 'r': (206, 80, 40),
}
MAGE_GLOW = {MAGE['f']: MAGE['F'], MAGE['F']: MAGE['f']}

MAGE_HEAD = [
    '      qHHHHHq       ',
    '    qHHJJHHHHq      ',
    '   qHJJHHHHHHHq     ',
    '  qHJHHHHHHHHHHq    ',
    '  qHhhhhhhhhHHHHq   ',
    '  qhSSSSSSSShHHHq   ',
    '  qhSSSSSSSShHHHq   ',
    '  qhSEESSEESshHHq   ',
    '  qhSSSSzSSSshHHq   ',
    '  qhSSSszSSsshHq    ',
    '  qhhSSmmSSshhHq    ',
    '   qhhsSSSshhHq     ',
    '    qhhhhhhhHq      ',
]


def battle_mage():
    """전투 술사: 붉은 두건 겉옷(발목까지), 새끼 띠, 치켜든 손바닥 위의 불꽃 — 둘째 칸은 불빛이 바뀐다."""
    c = Canvas()
    robe = {18: (24, 34), 19: (22, 36)}
    for y in range(20, 62):
        robe[y] = (21, 37) if y < 40 else (20, 38) if y < 52 else (19, 39)
    for y, (x0, x1) in robe.items():
        tone_row(c, y, x0, x1, 'H', 'J', 'h', 'q')
    for y in range(40, 62):
        c.put(25 + (y - 40) // 8, y, 'h')
        c.put(33 - (y - 40) // 9, y, 'h')
    c.span(62, 20, 38, 'q')
    c.row(24, 62, 'BBBB')
    c.row(31, 62, 'BBBB')
    c.span(37, 21, 37, 'B')
    c.row(28, 37, 'K')
    for y in range(38, 45):
        c.put(30, y, 'B')
    for y in range(20, 40):
        tone_row(c, y, 37, 40, 'H', 'H', 'h', 'q', nl=0, nd=2)
    c.row(37, 40, 'sSs')
    # 치켜든 가까운 팔과 불꽃
    c.poly([(21, 21), (26, 22), (19, 32), (13, 30)], 'H')
    c.poly([(13, 22), (17, 21), (19, 31), (14, 31)], 'J')
    c.oval([11, 17, 18, 23], 'S')
    c.row(12, 18, 'ss')
    c.oval([8, 4, 20, 18], 'f')
    c.oval([10, 8, 18, 17], 'F')
    c.poly([(11, 6), (13, 0), (15, 6)], 'f')
    c.poly([(15, 5), (18, 1), (19, 8)], 'f')
    c.poly([(9, 8), (8, 3), (12, 7)], 'r')
    c.grid(20, 5, MAGE_HEAD)
    a = foe(c, MAGE)
    b = recolor(breathe(a, 40), MAGE_GLOW)
    return [a, b]


WISP = {'O': (30, 78, 90), 'M': (62, 158, 152), 'L': (120, 200, 190), 'C': (216, 252, 240), 'K': (20, 40, 50)}


def wisp_shape(c, sway):
    c.poly([(8, 46), (4, 34), (6, 22), (12 + sway, 10), (18 + sway, 2), (22, 12), (30, 18), (34, 30), (32, 42), (26, 47), (14, 47)], 'O')
    c.poly([(10, 44), (8, 33), (11, 24), (17 + sway, 13), (21, 20), (28, 24), (30, 34), (27, 43), (17, 45)], 'M')
    c.poly([(13, 41), (12, 32), (16, 25), (22, 27), (26, 34), (24, 41)], 'L')
    c.oval([15, 29, 24, 39], 'C')
    c.row(16, 33, 'KK')
    c.row(22, 33, 'KK')
    c.row(18, 37, 'KKK')
    c.poly([(26, 14), (29, 6 - sway), (30, 16)], 'M')


def wisp():
    """도깨비불: 청록 불꽃 혼 — 흔들리는 끝, 하얀 속불, 작은 얼굴. 떠 있다."""
    a, b = Canvas(40, 48), Canvas(40, 48)
    wisp_shape(a, 0)
    wisp_shape(b, 2)
    return float_frames(outline(a.image(WISP)), outline(b.image(WISP)), 40, 48, 8)


SEOGI = {'M': (184, 194, 208), 'N': (146, 152, 162), 'W': (232, 230, 220), 'd': (86, 68, 54), 'D': (78, 54, 40), 'n': (24, 32, 62)}


def seogi():
    """서기(요괴): 땅에서 솟은 은빛 두 손 — 길고 마른 손가락, 손목의 남색 그림자, 흙더미."""
    c = Canvas(48, 48)
    c.oval([2, 38, 46, 48], 'd')
    c.oval([6, 40, 42, 47], 'D')
    for x0, top, tilt in ((8, 6, -1), (26, 14, 1)):
        c.poly([(x0 + 2, 42), (x0 + 9, 42), (x0 + 8, top + 12), (x0 + 3, top + 12)], 'M')
        c.poly([(x0 + 7, 42), (x0 + 9, 42), (x0 + 8, top + 12), (x0 + 6, top + 12)], 'N')
        c.span(38, x0 + 2, x0 + 9, 'n')
        c.span(39, x0 + 2, x0 + 9, 'n')
        c.oval([x0, top + 6, x0 + 11, top + 15], 'M')
        for k in range(4):
            fx = x0 + 1 + k * 3
            c.poly([(fx, top + 8), (fx + 2, top + 8), (fx + 1 + tilt, top - (2 if k in (1, 2) else 0)), (fx + tilt, top)], 'M')
            c.put(fx + 1, top + 6, 'N')
        c.poly([(x0 - 2, top + 10), (x0, top + 9), (x0 + 1, top + 13), (x0 - 1, top + 13)], 'M')
        c.put(x0 + 3, top + 10, 'W')
    return outline(c.image(SEOGI))


EYE = {'W': (232, 230, 220), 'w': (206, 204, 192), 'v': (170, 168, 160), 'r': (206, 60, 52), 'G': (106, 132, 66), 'g': (76, 96, 46),
       'Y': (176, 140, 60), 'K': (20, 18, 24), 'L': (255, 255, 255)}


def eye_img(dx):
    c = Canvas(40, 40)
    c.oval([2, 2, 37, 37], 'W')
    c.oval([20, 6, 37, 37], 'w')
    c.oval([26, 14, 37, 36], 'v')
    for pts in (((4, 18), (9, 16), (12, 20)), ((6, 28), (10, 26), (13, 29)), ((30, 8), (27, 12), (29, 15)), ((33, 26), (29, 27)), ((14, 6), (16, 10))):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for t in range(5):
                c.put(round(x0 + (x1 - x0) * t / 4), round(y0 + (y1 - y0) * t / 4), 'r')
    cx, cy = 17 + dx, 17 + dx // 2
    c.oval([cx - 8, cy - 8, cx + 8, cy + 8], 'Y')
    c.oval([cx - 6, cy - 6, cx + 6, cy + 6], 'G')
    c.oval([cx - 3, cy - 2, cx + 6, cy + 6], 'g')
    c.oval([cx - 3, cy - 3, cx + 3, cy + 3], 'K')
    c.row(cx - 4, cy - 5, 'LL')
    c.put(cx - 5, cy - 4, 'L')
    return outline(c.image(EYE))


def eye():
    """눈(요괴): 떠 있는 큰 눈알 — 핏줄, 황동 테 녹색 홍채, 둘째 칸은 눈동자가 움직인다."""
    return [eye_img(0), eye_img(2)]


GULIM = {'R': (128, 126, 120), 'r': (86, 86, 94), 'L': (160, 150, 140), 'k': (140, 120, 104), 'K': (96, 84, 70), 'm': (104, 96, 84),
         'E': (176, 140, 60), 'l': (168, 146, 112), 'x': (60, 58, 62)}


def gulim():
    """굴림(요괴): 웅크린 바위 짐승 — 둥근 돌 등(이끼 · 금 · 얼룩), 아래로 내민 작은 머리와 노란 눈, 굵은 앞발."""
    c = Canvas(64, 64)
    c.oval([2, 8, 54, 60], 'R')
    c.oval([4, 10, 40, 40], 'L')
    c.oval([20, 24, 54, 60], 'r')
    for x, y, r in ((12, 18, 2), (24, 14, 3), (34, 22, 2), (16, 32, 3), (40, 36, 2), (28, 44, 3), (46, 26, 2), (10, 44, 2)):
        c.oval([x - r, y - r, x + r, y + r], 'm')
        c.put(x - r + 1, y - r + 1, 'L')
    for k in range(9):
        c.put(30 + k, 10 + k * 2, 'x')
        c.put(30 + k, 11 + k * 2, 'r')
    c.poly([(6, 14), (14, 8), (20, 10), (10, 18)], 'k')
    c.poly([(8, 12), (14, 9), (16, 12)], 'l')
    c.oval([40, 42, 62, 60], 'k')
    c.oval([42, 44, 60, 56], 'l')
    c.oval([46, 46, 52, 51], 'E')
    c.put(48, 48, 'x')
    c.span(55, 44, 58, 'K')
    c.oval([28, 50, 44, 63], 'K')
    for x in (30, 34, 38, 42):
        c.put(x, 62, 'x')
        c.put(x, 61, 'L')
    return outline(c.image(GULIM))


TTUK = {'G': (128, 126, 120), 'L': (160, 150, 140), 'g': (86, 86, 94), 'k': (140, 120, 104), 'Y': (176, 140, 60), 'P': (200, 120, 160),
        'K': (30, 26, 30), 'W': (206, 204, 192)}


def ttuksae():
    """뚝새(요괴): 목이 긴 회색 물새 — 긴 노란 부리, 분홍 눈, 접은 날개 깃, 가는 다리."""
    c = Canvas(48, 64)
    c.oval([4, 26, 34, 46], 'G')
    c.oval([6, 28, 26, 40], 'L')
    c.poly([(4, 34), (0, 40), (8, 42)], 'g')
    for k in range(4):
        c.poly([(10 + k * 5, 34), (16 + k * 5, 33), (14 + k * 5, 42)], 'g')
    c.poly([(24, 30), (29, 30), (31, 12), (27, 12)], 'G')
    c.poly([(27, 24), (29, 24), (30, 14), (28, 14)], 'L')
    c.oval([25, 4, 37, 14], 'G')
    c.oval([26, 5, 33, 10], 'L')
    c.poly([(35, 8), (47, 9), (35, 11)], 'Y')
    c.put(31, 7, 'P')
    c.put(32, 7, 'K')
    c.poly([(26, 4), (22, 2), (27, 7)], 'g')
    for x in (14, 20):
        for y in range(46, 62):
            c.put(x + (1 if 52 < y < 57 else 0), y, 'k')
        c.row(x - 2, 63, 'kkkkk')
    return outline(c.image(TTUK))


SOEM = {'G': (128, 126, 120), 'L': (160, 150, 140), 'g': (86, 86, 94), 'M': (146, 152, 162), 'j': (200, 206, 214), 'k': (140, 120, 104),
        'W': (232, 230, 220), 'K': (30, 26, 30)}


def soemeogi():
    """쇠먹이(요괴): 쇠를 먹는 고슴도치 — 쇳빛 가시 등, 길게 내민 주둥이와 이빨, 짧은 다리."""
    c = Canvas(56, 40)
    c.oval([4, 12, 42, 36], 'G')
    c.oval([6, 22, 40, 37], 'g')
    for k in range(11):
        x = 6 + k * 3.4
        top = 12 - (4 if 2 < k < 9 else 1)
        c.poly([(x, 16), (x + 2, top), (x + 4, 16)], 'M')
        c.put(round(x + 2), top + 1, 'j')
    c.poly([(38, 20), (54, 25), (55, 28), (40, 31)], 'k')
    c.poly([(40, 22), (52, 25), (42, 25)], 'L')
    c.row(46, 29, 'WKWKW')
    c.put(41, 21, 'K')
    c.put(55, 26, 'K')
    for x in (10, 18, 28, 34):
        c.poly([(x, 32), (x + 4, 32), (x + 4, 39), (x - 1, 39)], 'k')
        c.put(x - 1, 39, 'K')
    return outline(c.image(SOEM))


EXO = {
    'D': (60, 64, 74), 'd': (42, 46, 58), 'x': (28, 30, 38), 'L': (92, 98, 108), 'H': (146, 152, 162), 'h': (190, 196, 206),
    'R': (128, 70, 46), 'r': (96, 52, 34), 'K': (176, 140, 60), 'W': (232, 230, 220),
    'o': (250, 160, 56), '1': (255, 238, 164), 'G': (70, 88, 56), 'g': (46, 58, 40), 'S': PALETTE['S'], 's': PALETTE['s'], 'Z': (206, 60, 52),
    'v': (200, 200, 196),
}
EXO_GLOW = {EXO['o']: EXO['1'], EXO['1']: EXO['o']}


def exo_body(c):
    """자플랜 외골격(왼쪽을 그린 뒤 뒤집는다): 등의 보일러 · 압력계, 불빛 화실, 둥근 조종석과 조종사, 큰 집게 팔, 굵은 다리."""
    # 다리(먼 다리 먼저) · 발
    c.poly([(70, 74), (84, 74), (86, 112), (72, 112)], 'd')
    c.poly([(66, 110), (94, 110), (96, 122), (64, 122)], 'x')
    c.poly([(36, 76), (54, 76), (56, 114), (38, 114)], 'D')
    c.poly([(38, 78), (44, 78), (44, 112), (40, 112)], 'L')
    c.poly([(30, 112), (62, 112), (64, 126), (28, 126)], 'd')
    c.span(126, 28, 64, 'x')
    c.span(127, 28, 64, 'x')
    for y in (90, 100):
        c.span(y, 36, 54, 'x')
        c.span(y + 1, 36, 54, 'H')
    c.oval([38, 70, 54, 84], 'L')
    c.oval([42, 74, 50, 80], 'K')
    # 몸통 틀 · 화실(불빛 창살)
    c.poly([(30, 40), (88, 36), (92, 76), (32, 80)], 'D')
    c.poly([(30, 40), (88, 36), (88, 42), (31, 46)], 'L')
    c.poly([(34, 50), (60, 48), (60, 72), (35, 74)], 'x')
    for x in range(37, 59, 5):
        c.poly([(x, 52), (x + 2, 52), (x + 2, 70), (x, 70)], 'o')
        c.span(60, x, x + 2, '1')
    for x in range(32, 90, 8):
        c.put(x, 44, 'H')
        c.put(x, 74, 'H')
    c.span(76, 32, 92, 'R')
    c.span(77, 32, 92, 'r')
    # 등의 보일러 · 압력계 · 배기관(오른쪽 — 뒤집으면 왼쪽)
    c.oval([84, 22, 114, 90], 'D')
    c.oval([86, 24, 100, 88], 'L')
    for y in (36, 60, 80):
        c.span(y, 86, 112, 'R')
        c.span(y + 1, 86, 112, 'r')
    c.oval([90, 44, 104, 58], 'K')
    c.oval([92, 46, 102, 56], 'W')
    c.put(97, 51, 'x')
    c.put(98, 49, 'x')
    c.put(99, 48, 'x')
    c.poly([(94, 2), (104, 2), (104, 24), (94, 24)], 'D')
    c.poly([(94, 2), (97, 2), (97, 24), (94, 24)], 'L')
    c.span(2, 92, 106, 'H')
    c.span(3, 92, 106, 'd')
    # 둥근 조종석 덮개와 조종사(녹색 군복)
    c.oval([40, 10, 86, 46], 'L')
    c.oval([44, 12, 84, 30], 'H')
    c.oval([50, 14, 66, 22], 'h')
    c.poly([(40, 30), (86, 28), (86, 40), (40, 42)], 'D')
    c.poly([(14, 24), (40, 22), (42, 42), (14, 44)], 'x')
    c.oval([20, 26, 32, 38], 'S')
    c.poly([(16, 22), (34, 22), (34, 28), (16, 28)], 'G')
    c.row(22, 31, 'ss')
    c.put(22, 30, 'Z')
    c.poly([(16, 38), (36, 38), (36, 44), (16, 44)], 'g')
    c.span(44, 12, 42, 'H')
    c.span(45, 12, 42, 'd')
    # 큰 집게 팔(앞으로 — 뒤집으면 오른쪽)
    c.poly([(30, 52), (16, 64), (12, 82), (22, 84), (26, 68), (36, 60)], 'D')
    c.poly([(30, 52), (20, 62), (24, 64)], 'L')
    c.oval([22, 50, 38, 64], 'L')
    c.oval([26, 54, 34, 60], 'R')
    c.poly([(8, 80), (24, 80), (22, 92), (4, 104), (0, 98), (12, 90)], 'L')
    c.poly([(14, 84), (26, 86), (28, 104), (20, 112), (16, 106), (20, 98)], 'D')
    c.poly([(4, 100), (8, 104), (0, 106)], 'H')
    c.poly([(18, 106), (22, 110), (16, 112)], 'H')


def exoskeleton(pal=None, extra=None):
    """자플랜 외골격: 둘째 칸은 무릎이 눌리고(윗몸 1칸) 화실 불빛이 바뀌며 배기관에서 김이 오른다."""
    c = Canvas(128, 128)
    exo_body(c)
    if extra:
        extra(c)
    a = foe(c, pal or EXO)
    b = recolor(breathe(a, 104), EXO_GLOW)
    puff = Canvas(128, 128)
    for x, y, r in ((28, 6, 4), (22, 4, 3), (32, 2, 3)):
        puff.oval([x - r, y - r, x + r, y + r], 'v')
    b.alpha_composite(puff.image(EXO))
    return [a, b]


# ───────── E3(5~6장 — 타르실): 자플랜 쇠뇌병 · 도박장 문지기 · 추심원 · 추심대장 · 멧돼지 · 까마귀 · 쥐 · 종이좀 · 이삭 할미 / 수레 둘 ─────────

FACE = {'S': PALETTE['S'], 's': PALETTE['s'], 'z': (168, 126, 108), 'E': PALETTE['E'], 'w': (236, 232, 222), 'm': (150, 96, 86)}

ZAFLAN = dict(FACE, **{
    'I': (92, 98, 108), 'j': (146, 152, 162), 'i': (60, 64, 74), 'b': (86, 70, 58), 'h': (86, 70, 58),
    'G': (128, 126, 120), 'Y': (160, 158, 152), 'g': (86, 86, 94), 'q': (60, 60, 68), 'K': (176, 140, 60),   # 자플랜 회색 군복
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 96, 100), 'p': (70, 70, 78),
    'u': (128, 94, 60), 'v': (92, 66, 42), 'M': (184, 194, 208), 'N': (146, 152, 162), 'r': (150, 36, 44), 'n': (206, 204, 192),
})


def zaflan_crossbow(pal=None, masked=False):
    """자플랜 쇠뇌병: 회색 군복 · 철모 · 붉은 목수건, 앞으로 겨눈 쇠뇌(나무 몸 · 쇠 활 · 시위 · 살), 등의 살통.
    masked 면 코와 입을 천(c)으로 감았다(조사대)."""
    c = Canvas()
    for y in range(18, 34):
        c.span(y, 37, 42, 'u')
        c.put(42, y, 'v')
    for x in (38, 40):
        c.span(15, x, x, 'n')
        c.span(16, x, x, 'n')
        c.span(17, x, x, 'n')
    soldier(c, HELMET_HEAD, far_hand=False, near_hand=False)
    c.span(19, 24, 34, 'r')
    c.span(20, 23, 35, 'r')
    c.row(25, 21, 'rr')
    # 쇠뇌: 개머리를 어깨에 대고 앞으로
    c.poly([(2, 32), (34, 30), (34, 34), (2, 35)], 'u')
    c.span(35, 4, 34, 'v')
    c.poly([(4, 22), (7, 22), (8, 33), (7, 45), (4, 45), (6, 33)], 'I')
    c.poly([(4, 22), (5, 22), (6, 33), (5, 45), (4, 45)], 'j')
    for y in range(24, 44):
        c.put(9 + abs(y - 33) // 4, y, 'n')
    c.span(31, 0, 26, 'n')
    c.poly([(0, 30), (-2, 31), (0, 32)], 'M')
    c.row(0, 31, 'M')
    c.oval([17, 30, 23, 36], 'S')
    c.oval([28, 30, 34, 36], 'S')
    c.row(18, 35, 'ss')
    if masked:
        cloth_mask(c, 20, 6)
    return foe(c, pal or ZAFLAN)


def cloth_mask(c, hx, hy):
    """코와 입을 감은 천(머리 격자 (hx, hy) 기준): 눈 아래부터 턱까지, 뒤로 묶은 매듭."""
    for y in range(hy + 7, hy + 12):
        c.span(y, hx + 2, hx + 12, 'c')
        c.put(hx + 12, y, 'C')
    c.span(hy + 9, hx + 3, hx + 11, 'C')
    c.row(hx + 13, hy + 8, 'cc')
    c.row(hx + 14, hy + 9, 'cC')


BALD_HEAD = [
    '      sSSSSSSs      ',
    '    sSSSSSSSSSSs    ',
    '   sSSSSSSSSSSSSs   ',
    '  sSSSSSSSSSSSSSSs  ',
    '  SSSSSSSSSSSSSSss  ',
    '  SSSSSSSSSSSSSss   ',
    '  SbbbSSSbbbSSsss   ',
    '  SEwSSSSEwSSsss    ',
    '  SSSSSzSSSSSss     ',
    '  bSSSszSSSbss      ',
    '  bbSSmmmSbbs       ',
    '  bbbbbbbbbbb       ',
    '   bbbbbbbbb        ',
    '     bbbbb          ',
]

GUARD = dict(FACE, **{
    'b': (96, 84, 70), 'G': (126, 68, 62), 'Y': (158, 92, 82), 'g': (86, 46, 46), 'q': (60, 30, 30), 'K': (176, 140, 60),   # 붉은 조끼
    'W': (206, 196, 170), 'V': (164, 150, 122),                                                                      # 크림 셔츠
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'u': (128, 94, 60), 'v': (92, 66, 42),
})


def casino_guard():
    """도박장 문지기: 민머리 · 수염 그루터기, 굵은 팔(걷은 크림 셔츠), 붉은 조끼의 황동 문장, 감아 든 채찍."""
    c = Canvas()
    soldier(c, BALD_HEAD, arms=False)
    for x0, x1 in ((16, 22), (37, 42)):
        for y in range(20, 30):
            tone_row(c, y, x0, x1, 'W', 'W', 'V', nl=0, nd=2)
        for y in range(30, 40):
            tone_row(c, y, x0, x1, 'S', 'S', 's', 'z', nl=0, nd=2)
        c.span(40, x0, x1, 's')
    for y in range(24, 36):
        c.put(28, y, 'K' if y in (26, 30, 34) else 'g')
    c.poly([(25, 26), (32, 26), (28, 32)], 'K')
    c.poly([(26, 27), (31, 27), (28, 30)], 'Y')
    # 감은 채찍
    for r, ch in ((7, 'u'), (5, 'v'), (3, 'u')):
        c.oval([11 - r, 36 - r, 11 + r, 36 + r], ch)
    c.oval([9, 34, 13, 38], 'G')
    c.poly([(5, 40), (2, 52), (4, 52), (7, 41)], 'u')
    return foe(c, GUARD)


COLLECTOR = dict(FACE, **{
    'I': (60, 54, 62), 'j': (96, 88, 96), 'i': (40, 36, 44), 'b': (80, 66, 56), 'h': (78, 54, 40),
    'G': (60, 54, 62), 'Y': (96, 88, 96), 'g': (40, 36, 44), 'q': (28, 24, 32), 'K': (176, 140, 60),     # 짙은 외투
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'W': (232, 230, 220), 'T': (96, 142, 194), 't': (80, 70, 60), 'u': (128, 94, 60),
})


def collector():
    """추심원: 납작 모자 · 무릎까지 오는 짙은 외투, 내민 손에 파란 테 청구서, 허리의 장부 곤봉."""
    c = Canvas()
    soldier(c, CAP_HEAD, coat_to=50, near_hand=False)
    for y in range(40, 50):
        c.put(25 + (y - 40) // 4, y, 'g')
    c.poly([(36, 40), (40, 40), (42, 54), (38, 54)], 'u')
    for y in range(25, 40):
        c.put(22, y, 'g')
    c.poly([(5, 24), (15, 23), (16, 37), (6, 38)], 'W')
    c.poly([(5, 24), (15, 23), (15, 25), (5, 26)], 'T')
    c.poly([(6, 36), (16, 35), (16, 37), (6, 38)], 'T')
    for y in range(28, 34, 2):
        c.span(y, 8, 13, 't')
    c.oval([9, 31, 14, 35], 'T')
    c.oval([14, 31, 21, 37], 'S')
    c.row(15, 36, 'sss')
    return foe(c, COLLECTOR)


CHIEF = dict(COLLECTOR, **{
    'H': (40, 36, 44), 'J': (70, 64, 74), 'r': (150, 36, 44), 'n': (110, 24, 30),
    'X': (122, 78, 44), 'x': (88, 56, 32), 'L': (206, 196, 170),
})


def collector_chief():
    """추심대장: 챙 넓은 모자(금띠), 발목까지 오는 짙은 망토 외투, 붉은 목도리 · 콧수염, 옆구리에 낀 금고 상자."""
    c = Canvas(80, 80)
    for x0 in (30, 40):
        for y in range(68, 77):
            tone_row(c, y, x0, x0 + 6, 'P', 'P', 'p', nl=0, nd=2)
        c.span(77, x0 - 1, x0 + 6, 'B')
        c.span(78, x0 - 1, x0 + 6, 'B')
        c.span(79, x0 - 1, x0 + 6, 'o')
    cape = {}
    for y in range(26, 70):
        cape[y] = (24 - (y - 26) // 6, 54 + (y - 26) // 8)
    for y, (x0, x1) in cape.items():
        tone_row(c, y, x0, x1, 'G', 'Y', 'g', 'q', nl=2, nd=4)
    for y in range(36, 70):
        c.put(30 + (y - 36) // 9, y, 'g')
        c.put(46 - (y - 36) // 10, y, 'q')
    c.poly([(31, 26), (45, 26), (42, 44), (34, 44)], 'L')
    c.poly([(33, 27), (43, 27), (38, 42)], 'r')
    c.poly([(36, 28), (40, 28), (38, 36)], 'n')
    c.oval([35, 30, 41, 36], 'K')
    for y in range(40, 66, 5):
        c.put(38, y, 'K')
    # 금고 상자(먼 손 옆구리)
    c.poly([(46, 40), (66, 38), (67, 54), (47, 56)], 'X')
    c.poly([(46, 40), (66, 38), (66, 42), (46, 44)], 'x')
    c.poly([(50, 45), (62, 44), (62, 49), (50, 50)], 'W')
    c.span(46, 52, 60, 'q')
    c.span(48, 52, 58, 'q')
    c.oval([54, 51, 58, 55], 'K')
    c.oval([42, 44, 49, 51], 'S')
    # 머리: 얼굴 · 콧수염 · 챙 넓은 모자
    c.oval([28, 8, 48, 28], 'S')
    c.oval([42, 10, 48, 28], 's')
    c.span(17, 30, 35, 'b')
    c.row(30, 18, 'Ew')
    c.row(36, 17, 'bb')
    c.row(37, 18, 'Ew')
    c.span(23, 31, 40, 'h')
    c.span(24, 30, 33, 'h')
    c.span(24, 38, 41, 'h')
    c.row(36, 21, 'zz')
    c.poly([(16, 9), (60, 7), (62, 11), (14, 13)], 'H')
    c.poly([(26, 0), (50, 0), (52, 9), (24, 10)], 'H')
    c.poly([(27, 1), (33, 1), (32, 9), (26, 9)], 'J')
    c.span(7, 25, 51, 'K')
    c.span(8, 25, 51, 'K')
    return foe(c, CHIEF)


BOAR = {'k': (100, 82, 68), 'd': (68, 56, 48), 'x': (50, 44, 42), 'l': (150, 118, 104), 'n': (196, 156, 134), 'W': (232, 230, 220),
        'K': (26, 22, 24), 'e': (150, 60, 40)}


def boar():
    """멧돼지: 등의 뻣뻣한 갈기, 낮게 숙인 큰 머리, 휜 엄니, 짧고 굵은 다리."""
    c = Canvas(72, 48)
    c.poly([(54, 30), (60, 30), (61, 46), (55, 46)], 'd')
    c.poly([(28, 30), (34, 30), (34, 46), (28, 46)], 'd')
    c.oval([18, 10, 66, 40], 'k')
    c.poly([(20, 12), (62, 12), (66, 20), (22, 18)], 'd')
    c.oval([26, 28, 58, 40], 'l')
    for k in range(14):
        x = 22 + k * 3
        c.poly([(x, 13), (x + 2, 5 + (k % 3)), (x + 4, 13)], 'x' if k % 2 else 'd')
    c.poly([(66, 22), (71, 18), (70, 26)], 'd')
    c.poly([(2, 18), (16, 10), (26, 14), (28, 34), (14, 38), (4, 32)], 'k')
    c.poly([(16, 10), (26, 14), (24, 20), (15, 16)], 'd')
    c.poly([(16, 8), (20, 2), (23, 11)], 'd')
    c.poly([(0, 26), (8, 24), (9, 34), (1, 34)], 'n')
    c.row(2, 28, 'KK')
    c.row(2, 31, 'KK')
    c.put(13, 18, 'e')
    c.put(14, 18, 'K')
    c.poly([(9, 31), (11, 30), (7, 22), (6, 24)], 'W')
    c.span(35, 4, 12, 'x')
    c.poly([(14, 34), (20, 34), (20, 46), (14, 46)], 'k')
    c.poly([(44, 33), (50, 33), (51, 46), (45, 46)], 'k')
    for x0 in (14, 44, 28, 55):
        c.span(47, x0 - 1, x0 + 6, 'x')
    for x in range(24, 60, 5):
        c.put(x, 22 + (x % 3), 'd')
        c.put(x + 2, 32, 'l')
    return foe(c, BOAR)


CROW = {'K': (40, 36, 50), 'k': (28, 24, 36), 'G': (60, 64, 74), 'V': (70, 64, 88), 'Y': (60, 54, 48), 'W': (232, 230, 220), 'x': (20, 16, 24)}


def crow():
    """까마귀: 보랏빛 도는 검은 깃, 반쯤 편 날개, 굵은 부리, 흰 눈빛."""
    c = Canvas(40, 32)
    c.poly([(26, 14), (39, 20), (36, 24), (24, 22)], 'k')
    c.oval([12, 10, 32, 26], 'K')
    c.poly([(16, 12), (30, 4), (36, 10), (28, 18)], 'G')
    c.poly([(18, 12), (29, 6), (33, 10), (27, 16)], 'V')
    for k in range(4):
        c.put(24 + k * 3, 8 + k, 'k')
    c.oval([4, 6, 16, 16], 'K')
    c.poly([(0, 11), (6, 9), (6, 13)], 'G')
    c.put(9, 9, 'W')
    c.put(10, 9, 'x')
    c.oval([14, 18, 24, 24], 'V')
    for x in (17, 22):
        c.put(x, 26, 'Y')
        c.put(x, 27, 'Y')
        c.row(x - 2, 28, 'YYYY')
    return foe(c, CROW)


RAT = {'k': (140, 120, 104), 'd': (86, 68, 54), 'l': (168, 146, 112), 'n': (196, 156, 134), 'K': (26, 22, 24), 'W': (232, 230, 220)}


def rat():
    """쥐: 둥근 등, 뾰족한 주둥이와 수염, 분홍 귀 · 발 · 긴 꼬리."""
    c = Canvas(40, 24)
    for x in range(26, 40):
        c.put(x, 18 - (x - 26) // 3, 'n')
    c.oval([8, 6, 30, 22], 'k')
    c.poly([(10, 7), (28, 8), (30, 14), (12, 12)], 'd')
    c.oval([12, 15, 28, 22], 'l')
    c.poly([(0, 15), (10, 9), (14, 18), (4, 19)], 'k')
    c.oval([9, 5, 15, 11], 'n')
    c.oval([10, 6, 14, 10], 'd')
    c.put(6, 13, 'K')
    c.put(0, 16, 'K')
    for y in (14, 17):
        c.span(y, -3, 1, 'W')
    for x in (10, 22):
        c.row(x, 23, 'nnn')
    return foe(c, RAT)


WORM = {'M': (184, 194, 208), 'W': (232, 230, 220), 'g': (86, 86, 94), 'P': (206, 196, 170), 'p': (164, 150, 122), 'E': (52, 70, 62),
        'T': (96, 142, 194), 'r': (206, 60, 52), 'K': (176, 140, 60), 'x': (60, 60, 68)}


def worm_body(c, w, h, seal):
    """종이좀(왼쪽을 본다): 은빛 마디 몸에 종이 조각이 붙었다 — 긴 더듬이 · 꼬리 털. seal 이면 계약서 같은 붉은 도장."""
    sy = h / 32
    for k in range(6):
        x0 = 6 + k * (w - 14) / 6
        c.oval([x0, 14 * sy, x0 + (w - 10) / 5, 28 * sy], 'M' if k % 2 else 'W')
        c.span(round(27 * sy), round(x0 + 1), round(x0 + (w - 10) / 5 - 1), 'g')
    for k in range(5):
        x = 10 + k * (w - 14) / 5
        c.put(round(x), round(29 * sy), 'x')
        c.put(round(x) - 1, round(30 * sy), 'x')
    c.oval([0, 15 * sy, 10, 26 * sy], 'M')
    c.put(3, round(18 * sy), 'E')
    for k in range(6):
        c.put(2 - k // 2, round(14 * sy) - k, 'g')
        c.put(5 - k // 3, round(14 * sy) - k, 'g')
    for k in range(5):
        c.put(w - 6 + k, round(20 * sy) - k, 'g')
        c.put(w - 6 + k, round(24 * sy) + k // 2, 'g')
    px = w // 3
    c.poly([(px, 2 * sy), (px + 14, 4 * sy), (px + 13, 18 * sy), (px - 1, 17 * sy)], 'P')
    c.poly([(px + 10, 3 * sy), (px + 14, 4 * sy), (px + 13, 18 * sy), (px + 10, 17 * sy)], 'p')
    for y in range(round(6 * sy), round(15 * sy), 2):
        c.span(y, px + 2, px + 9, 'g')
    if seal:
        c.oval([px + 5, 11 * sy, px + 11, 17 * sy], 'r')
        c.put(px + 8, round(14 * sy), 'K')
    else:
        c.span(round(4 * sy), px + 1, px + 12, 'T')


def paperworm():
    c = Canvas(40, 32)
    worm_body(c, 40, 32, False)
    return foe(c, WORM)


def paperworm_summon():
    c = Canvas(48, 40)
    worm_body(c, 48, 40, True)
    return outline(c.image(WORM))


ISAK = dict(FACE, **{'Y': (222, 188, 102), 'y': (168, 128, 62), 'u': (128, 94, 60), 'A': (160, 150, 140), 'a': (120, 110, 104)})


def isak_halmi():
    """이삭 할미: 밀짚을 엮어 두른 작은 할머니 — 흰 머리, 쭈글한 얼굴, 짚단 몸과 이삭 머리 장식."""
    c = Canvas(24, 32)
    c.poly([(4, 31), (6, 14), (18, 14), (21, 31)], 'Y')
    for x in range(5, 21, 2):
        c.poly([(x, 31), (x + 1, 31), (x + 1, 16), (x, 16)], 'y')
    c.span(22, 5, 19, 'u')
    c.span(23, 5, 19, 'u')
    c.oval([6, 4, 17, 15], 'A')
    c.oval([7, 6, 15, 15], 'S')
    c.row(8, 9, 'EE')
    c.put(10, 10, 's')
    c.row(9, 12, 'sms')
    c.row(13, 8, 'ss')
    for k in range(4):
        c.put(4 + k * 5, 2 - (k % 2), 'Y')
        c.put(5 + k * 5, 3, 'y')
        c.put(4 + k * 5, 3, 'Y')
    return foe(c, ISAK)


CARTW = {'w': (128, 94, 60), 'v': (88, 62, 40), 'x': (60, 42, 28), 'K': (176, 140, 60),
         'r': (126, 68, 62), 'R': (86, 46, 46), 'b': (140, 120, 104), 'B': (104, 92, 76), 'T': (146, 196, 232), 't': (96, 142, 194),
         'P': (206, 196, 170), 'p': (164, 150, 122), 'Q': (214, 204, 176), 'Y': (222, 188, 102), 'y': (168, 128, 62)}


def cart_frame(c):
    """짐수레(왼쪽으로 끌채): 판자 짐칸 · 큰 바퀴(살 여덟) · 땅에 내린 끌채."""
    c.poly([(1, 52), (20, 36), (22, 38), (4, 54)], 'v')
    c.poly([(14, 30), (78, 30), (78, 40), (14, 40)], 'w')
    c.span(30, 14, 78, 'K' if False else 'w')
    for y in (33, 36):
        c.span(y, 14, 78, 'v')
    for x in range(18, 78, 10):
        c.put(x, 31, 'x')
        c.put(x, 39, 'x')
    c.span(40, 14, 78, 'x')
    cx, cy = 50, 44
    c.oval([cx - 12, cy - 12, cx + 12, cy + 12], 'x')
    c.oval([cx - 10, cy - 10, cx + 10, cy + 10], 'w')
    c.oval([cx - 8, cy - 8, cx + 8, cy + 8], 'x')
    for a in range(0, 360, 45):
        for r in range(2, 9):
            c.put(round(cx + r * math.cos(math.radians(a))), round(cy + r * math.sin(math.radians(a))), 'v')
    c.oval([cx - 3, cy - 3, cx + 3, cy + 3], 'K')
    c.put(cx, cy, 'x')


def refugee_cart():
    """피란 수레: 보따리 · 바구니 · 냄비 · 하늘색 이불 보따리를 높이 실은 짐수레."""
    c = Canvas(80, 56)
    cart_frame(c)
    c.oval([18, 14, 36, 31], 'b')
    c.oval([20, 16, 30, 24], 'B')
    c.poly([(25, 12), (29, 8), (31, 14)], 'b')
    c.oval([34, 18, 52, 31], 'r')
    c.oval([36, 20, 46, 26], 'R')
    c.oval([50, 12, 70, 31], 'T')
    c.oval([52, 14, 62, 22], 't')
    c.span(22, 50, 70, 't')
    c.oval([56, 6, 66, 14], 'B')
    c.span(10, 56, 66, 'v')
    c.poly([(66, 24), (76, 22), (77, 30), (67, 30)], 'P')
    c.span(26, 66, 77, 'p')
    for x in range(18, 74, 8):
        c.put(x, 29, 'R')
    return outline(c.image(CARTW))


def mill_cart():
    """방앗간 수레: 밀가루 자루를 두 층으로 쌓은 짐수레 — 자루마다 묶은 주둥이와 노란 곡물청 표."""
    c = Canvas(80, 56)
    cart_frame(c)
    for row, (y0, xs) in enumerate(((18, (16, 32, 48, 64)), (6, (24, 40, 56)))):
        for x in xs:
            c.oval([x, y0, x + 15, y0 + 13], 'Q')
            c.oval([x + 9, y0 + 2, x + 15, y0 + 13], 'p')
            c.row(x + 6, y0, 'pp')
            c.row(x + 6, y0 - 1, 'p')
            c.oval([x + 4, y0 + 5, x + 9, y0 + 9], 'Y')
            c.put(x + 6, y0 + 7, 'y')
    return outline(c.image(CARTW))


# ───────── 공용: 우두머리 몸(80×80 칸 — 머리는 보통 사람 것을 써서 키가 크고 어깨가 넓어 보인다) ─────────

def big_body(c, head, coat_to=60, hx=27, hy=6, far_hand=True, near_hand=True, belt=48):
    """왼쪽을 보는 우두머리 몸: 다리 · 장화 · 웃옷(G 면) · 허리띠 · 두 팔. 머리 격자는 (hx, hy)."""
    for x0 in (29, 40):
        for y in range(coat_to, 72):
            tone_row(c, y, x0, x0 + 7, 'P', 'P', 'p', nl=0, nd=2)
        for y in range(72, 79):
            c.span(y, x0 - 1, x0 + 7, 'B')
            c.put(x0 - 1, y, 'R')
        c.span(79, x0 - 1, x0 + 7, 'o')
    torso = {22: (30, 44), 23: (28, 47), 24: (27, 49)}
    for y in range(25, coat_to):
        torso[y] = (26, 50)
    for y, (x0, x1) in torso.items():
        tone_row(c, y, x0, x1, 'G', 'Y', 'g', 'q', nl=2, nd=4)
    for y in range(25, coat_to):
        c.put(37, y, 'g')
    for y in range(27, coat_to - 2, 5):
        c.put(36, y, 'K')
    if belt:
        c.span(belt, 26, 50, 'B')
        c.span(belt + 1, 26, 50, 'R')
        c.row(35, belt, 'KKK')
    for y in range(24, 48):
        tone_row(c, y, 50, 54, 'G', 'G', 'g', 'q', nl=0, nd=2)
    c.span(48, 50, 54, 'g')
    if far_hand:
        c.oval([50, 48, 55, 54], 'S')
        c.row(51, 53, 'ss')
    for y in range(24, 42):
        tone_row(c, y, 22, 27, 'G', 'Y', 'g', nl=1, nd=1)
    c.span(42, 22, 27, 'g')
    if near_hand:
        c.oval([20, 42, 27, 48], 'S')
        c.row(21, 47, 'sss')
    c.grid(hx, hy, head)


# ───────── E4(7~8장 — 나루터 · 늪 · 징발대): 나루터 건달 · 갈고리 사공 · 거머리 떼 · 물뱀 · 늪 자라 · 징발 쇠뇌병 · 징발대 소대장 · 저울 수레 ─────────

TANNED = {'S': (204, 152, 112), 's': (166, 118, 84), 'z': (130, 90, 62), 'E': PALETTE['E'], 'w': (236, 232, 222), 'm': (130, 74, 60)}

BAND_HEAD = [
    '     hhhhhhhh       ',
    '   hhHHHhhhhhhh     ',
    '  hHHhhhhhhhhhhh    ',
    '  rrrrrrrrrrrrrrr   ',
    '  rrrrrrrrrrrrrrrr  ',
    '  SSSSSSSSSShhhh r  ',
    '  SbbbSSSbbbShhh rr ',
    '  SEwSSSSEwSShhh  r ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  bSSSmmmSSssh      ',
    '   bSSSSSSss        ',
    '    sSSSSss         ',
    '     ssss           ',
]

THUG = dict(TANNED, **{
    'h': (59, 42, 34), 'H': (90, 66, 50), 'b': (59, 42, 34), 'r': (150, 40, 36),
    'G': (100, 74, 50), 'Y': (128, 94, 60), 'g': (78, 54, 40), 'q': (56, 38, 28), 'K': (150, 112, 70),   # 짙은 갈색 조끼
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (70, 62, 52),
    'u': (128, 94, 60), 'v': (92, 66, 42),
})


def ferry_thug():
    """나루터 건달: 붉은 머리띠(뒤로 늘어진 매듭), 걷어붙인 소매에 볕에 탄 팔, 짙은 갈색 조끼, 걷어 올린 바짓단, 몽둥이."""
    c = Canvas()
    soldier(c, BAND_HEAD, coat_to=42, arms=False)
    for x0 in (23, 31):
        for y in range(50, 56):
            tone_row(c, y, x0, x0 + 5, 'S', 'S', 's', nl=0, nd=2)
        c.span(49, x0, x0 + 5, 'g')
    for x0, x1 in ((17, 21), (37, 41)):
        for y in range(20, 26):
            tone_row(c, y, x0, x1, 'K', 'K', 'g', nl=0, nd=1)
        for y in range(26, 38):
            tone_row(c, y, x0, x1, 'S', 'S', 's', 'z', nl=0, nd=2)
        c.oval([x0 - 1, 37, x1 + 1, 42], 'S')
    c.poly([(4, 18), (8, 16), (19, 38), (16, 40)], 'u')
    c.poly([(4, 18), (6, 17), (17, 39), (16, 40)], 'v')
    return foe(c, THUG)


STRAW_HAT = [
    '              yyyyyyyy                  ',
    '           yyYYYYYYYYyyy                ',
    '         yYYYYYYYYYYYYYYYy              ',
    '       yYYYYYYYYYYYYYYYYYYYy            ',
    '    yyYYYYYYYYYYYYYYYYYYYYYYYyy         ',
    ' yyyYYYYYYYYYYYYYYYYYYYYYYYYYYYYyy      ',
    'yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy     ',
]

BOAT_HEAD = [
    '  SSSSSSSSSShhhh    ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  bSSSszSSSbsshh    ',
    '  bbSSmmmSSbbsh     ',
    '  bbbbbbbbbbbbb     ',
    '   bbbbbbbbbbb      ',
    '    bbbbbbbbb       ',
    '      bbbbb         ',
]

BOATMAN = dict(THUG, **{
    'Y': (222, 188, 102), 'y': (168, 128, 62), 'h': (59, 42, 34), 'b': (70, 56, 46),
    'G': (100, 74, 50), 'g': (78, 54, 40), 'q': (56, 38, 28), 'K': (150, 112, 70),
    'n': (168, 146, 112), 'M': (146, 152, 162), 'j': (190, 196, 206), 'Q': (176, 140, 60),
})


def hook_boatman():
    """갈고리 사공(우두머리): 넓은 밀짚 삿갓, 거뭇한 수염, 굵은 팔, 새끼줄 허리띠, 앞손에 쇠갈고리 삿대."""
    c = Canvas(80, 80)
    big_body(c, BOAT_HEAD, coat_to=58, hy=14, near_hand=False, belt=0)
    for x in range(26, 51):
        c.put(x, 46, 'n')
        c.put(x, 47, 'y' if x % 3 else 'n')
    c.row(30, 48, 'nn')
    c.row(31, 49, 'n')
    for x0, x1 in ((21, 27), (50, 55)):
        for y in range(30, 44):
            tone_row(c, y, x0, x1, 'S', 'S', 's', 'z', nl=0, nd=2)
    # 삿대: 긴 나무대 · 황동 고리 · 쇠갈고리
    for y in range(4, 80):
        c.put(16, y, 'u')
        c.put(17, y, 'v')
    c.span(20, 15, 18, 'Q')
    c.poly([(15, 4), (16.5, -2), (18, 4)], 'M')
    c.poly([(17, 6), (23, 6), (24, 11), (22, 12), (21, 8), (17, 8)], 'M')
    c.put(18, 6, 'j')
    c.oval([13, 34, 22, 42], 'S')
    c.row(14, 41, 'sss')
    c.grid(17, 6, STRAW_HAT)
    return foe(c, BOATMAN)


LEECH = {'k': (46, 38, 40), 'd': (30, 24, 28), 'l': (104, 80, 72), 'm': (66, 60, 46), 'M': (108, 100, 76), 'r': (120, 30, 30), 'R': (170, 50, 46)}


def leech_swarm():
    """거머리 떼: 흙탕물에서 몸을 세운 거머리 넷 — 마디진 검붉은 몸, 둥근 빨판 입."""
    c = Canvas(64, 32)
    c.oval([0, 22, 64, 34], 'm')
    c.oval([4, 24, 60, 32], 'M')
    for k, (x, top, lean) in enumerate(((6, 8, 3), (20, 2, -2), (36, 6, 2), (50, 10, -3))):
        for t in range(0, 22):
            y = 26 - t
            if y < top:
                break
            cx = x + lean * math.sin(t / 5) + t * 0.15
            w = 4 - t / 12
            c.oval([cx - w, y - 2, cx + w, y + 2], 'k')
            if t % 4 == 0:
                c.span(y, round(cx - w + 1), round(cx + w - 1), 'd')
            c.put(round(cx - w + 1), y, 'l')
        hx = x + lean * math.sin((26 - top) / 5) + (26 - top) * 0.15
        c.oval([hx - 3, top - 2, hx + 3, top + 3], 'k')
        c.oval([hx - 2, top - 1, hx + 2, top + 2], 'r')
        c.put(round(hx), top, 'R')
    return outline(c.image(LEECH))


SNAKE = {'G': (112, 116, 64), 'g': (74, 80, 46), 'L': (184, 176, 124), 'k': (52, 56, 34), 'W': (62, 84, 86), 'w': (130, 156, 146),
         'Y': (255, 226, 120), 'K': (20, 18, 16), 'r': (180, 30, 30)}


def water_snake():
    """물뱀: 늪물 위에 똬리를 틀고 목을 S 자로 세웠다 — 등 무늬, 밝은 배, 노란 눈, 갈라진 붉은 혀."""
    c = Canvas(56, 60)
    c.oval([2, 46, 54, 60], 'W')
    c.oval([8, 50, 48, 58], 'w')
    c.oval([6, 40, 50, 56], 'g')
    c.oval([8, 40, 48, 52], 'G')
    c.oval([16, 44, 40, 50], 'g')
    c.oval([18, 45, 38, 49], 'L')
    pts = [(30 + 9 * math.sin(t / 7.5), 44 - t) for t in range(0, 34)]
    for i, (x, y) in enumerate(pts):
        w = 4 if i < 26 else 3.5
        c.oval([x - w, y - 2, x + w, y + 2], 'G')
        c.put(round(x + w - 1), round(y), 'L')
        if i % 5 == 0:
            c.put(round(x - 1), round(y), 'k')
            c.put(round(x), round(y), 'k')
    hx, hy = pts[-1]
    c.oval([hx - 6, hy - 5, hx + 7, hy + 3], 'G')
    c.poly([(hx + 5, hy - 3), (hx + 11, hy - 1), (hx + 6, hy + 2)], 'G')
    c.span(round(hy + 1), round(hx - 4), round(hx + 6), 'L')
    c.put(round(hx + 2), round(hy - 2), 'Y')
    c.put(round(hx + 3), round(hy - 2), 'K')
    for k in range(4):
        c.put(round(hx + 11 + k), round(hy), 'r')
    c.put(round(hx + 15), round(hy - 1), 'r')
    c.put(round(hx + 15), round(hy + 1), 'r')
    for x in range(12, 46, 6):
        c.put(x, 46, 'k')
        c.put(x + 1, 47, 'k')
    return outline(c.image(SNAKE))


TURTLE = {'m': (66, 60, 46), 'M': (100, 98, 72), 'G': (112, 116, 64), 'g': (74, 80, 46), 'L': (184, 176, 124), 'l': (140, 136, 98),
          'o': (106, 132, 66), 'O': (70, 88, 56), 'K': (26, 22, 20), 'n': (108, 100, 76)}


def swamp_turtle():
    """늪 자라: 이끼 덮인 넓은 등딱지(비늘 판 · 테), 길게 뺀 목과 대롱 같은 코, 진흙 위의 굵은 발."""
    c = Canvas(100, 48)
    c.oval([4, 36, 96, 48], 'm')
    c.oval([12, 38, 88, 46], 'n')
    for x in (20, 66):
        c.poly([(x, 30), (x + 10, 30), (x + 12, 42), (x - 2, 42)], 'g')
        c.row(x - 2, 42, 'KK K K')
    c.oval([8, 8, 82, 40], 'G')
    c.oval([10, 30, 80, 40], 'l')
    c.span(34, 10, 80, 'L')
    c.oval([14, 10, 76, 32], 'M')
    for cx, cy in ((26, 18), (44, 14), (62, 18), (34, 26), (54, 26)):
        c.oval([cx - 8, cy - 5, cx + 8, cy + 5], 'G')
        c.oval([cx - 6, cy - 4, cx + 4, cy + 2], 'l')
    for x, y, r in ((22, 12, 4), (40, 9, 5), (58, 12, 4), (70, 20, 3), (30, 22, 3), (50, 20, 3)):
        c.oval([x - r, y - r // 2, x + r, y + r // 2], 'o')
        c.put(x - r + 1, y - 1, 'O')
    c.poly([(80, 24), (96, 12), (99, 14), (86, 30)], 'g')
    c.oval([88, 6, 100, 16], 'g')
    c.oval([90, 8, 98, 13], 'G')
    c.put(93, 9, 'K')
    c.poly([(97, 11), (100, 12), (100, 13)], 'g')
    c.poly([(0, 26), (8, 24), (8, 28)], 'g')
    return outline(c.image(TURTLE))


LEVY = dict(FACE, **{
    'I': (36, 50, 92), 'j': (58, 76, 128), 'i': (24, 32, 62), 'b': (70, 56, 46), 'h': (78, 54, 40),
    'G': (36, 50, 92), 'Y': (58, 76, 128), 'g': (24, 32, 62), 'q': (18, 24, 46), 'K': (176, 140, 60),
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (40, 48, 70), 'p': (28, 34, 52),
    'M': (184, 194, 208), 'N': (146, 152, 162), 'u': (128, 94, 60), 'v': (92, 66, 42), 'n': (206, 204, 192),
    'U': (196, 172, 120), 'r': (160, 44, 40),
})


def levy_crossbow():
    """징발 쇠뇌병: 남색 챙모자(황동 단추) · 남색 군복 · 은색 깃, 등의 화살통, 두 손으로 앞으로 겨눈 쇠뇌."""
    c = Canvas()
    for y in range(18, 34):
        c.span(y, 37, 42, 'u')
        c.put(42, y, 'v')
    for x in (38, 40):
        for y in (15, 16, 17):
            c.put(x, y, 'n')
    soldier(c, CAP_HEAD, far_hand=False, near_hand=False)
    c.span(19, 24, 34, 'M')
    c.span(20, 23, 35, 'N')
    c.row(27, 7, 'K')
    c.poly([(2, 32), (34, 30), (34, 34), (2, 35)], 'u')
    c.span(35, 4, 34, 'v')
    c.poly([(4, 22), (7, 22), (8, 33), (7, 45), (4, 45), (6, 33)], 'N')
    c.poly([(4, 22), (5, 22), (6, 33), (5, 45), (4, 45)], 'M')
    for y in range(24, 44):
        c.put(9 + abs(y - 33) // 4, y, 'n')
    c.span(31, 0, 26, 'n')
    c.row(0, 31, 'M')
    c.oval([17, 30, 23, 36], 'S')
    c.oval([28, 30, 34, 36], 'S')
    return foe(c, LEVY)


CAPTAIN_HEAD = [
    '     iiiiiiiiii     ',
    '    iIIIIIIIIIIi    ',
    '    iIjjIIIIIIIi    ',
    '    iIIIIIIIIIIi    ',
    '    MMMMMMMMMMMM    ',
    '  iiiiiiiIIIIIi     ',
    '  SSSSSSSSSShhh     ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  ShhhhhhhSssh      ',
    '  SShSmmSShss       ',
    '   SSSSSSSSs        ',
    '    sSSSSss         ',
    '     ssss           ',
]


def levy_captain():
    """징발대 소대장: 은줄 두른 높은 챙모자, 콧수염, 은 견장, 무릎까지 오는 남색 외투, 앞손에 휜 군도, 뒷손에 말아 쥔 작전도."""
    c = Canvas(80, 80)
    big_body(c, CAPTAIN_HEAD, coat_to=64, hy=4)
    for x0 in (24, 48):
        c.oval([x0, 22, x0 + 8, 27], 'M')
        c.span(26, x0, x0 + 8, 'N')
    c.span(24, 31, 43, 'M')
    for y in range(50, 64):
        c.put(31 + (y - 50) // 5, y, 'g')
        c.put(44 - (y - 50) // 6, y, 'q')
    # 휜 군도
    for t in range(22):
        x = 19 - t * 0.55 + (t / 22) ** 2 * 4
        c.put(round(x), 47 + t, 'M')
        c.put(round(x) + 1, 47 + t, 'N')
    c.span(46, 17, 24, 'K')
    # 말아 쥔 작전도
    c.poly([(54, 40), (58, 40), (60, 58), (56, 58)], 'U')
    c.span(48, 54, 59, 'r')
    c.oval([53, 38, 59, 42], 'n')
    return foe(c, LEVY)


SCALE = {'w': (128, 94, 60), 'v': (88, 62, 40), 'x': (60, 42, 28), 'I': (92, 98, 108), 'j': (146, 152, 162), 'i': (60, 64, 74),
         'K': (176, 140, 60), 'M': (184, 194, 208)}


def scale_cart():
    """저울 수레: 쇠테 바퀴의 손수레에 큰 쇠 저울 — 가운데 기둥, 황동 굴대, 가로 대, 사슬에 매단 접시 둘. 움직이지 않는다."""
    c = Canvas(92, 76)
    c.poly([(0, 66), (18, 48), (21, 50), (4, 68)], 'v')
    c.poly([(14, 44), (90, 44), (90, 56), (14, 56)], 'w')
    for y in (47, 50, 53):
        c.span(y, 14, 90, 'v')
    c.span(56, 14, 90, 'x')
    cx, cy = 56, 62
    c.oval([cx - 13, cy - 13, cx + 13, cy + 13], 'i')
    c.oval([cx - 11, cy - 11, cx + 11, cy + 11], 'w')
    c.oval([cx - 9, cy - 9, cx + 9, cy + 9], 'x')
    for a in range(0, 360, 45):
        for r in range(3, 10):
            c.put(round(cx + r * math.cos(math.radians(a))), round(cy + r * math.sin(math.radians(a))), 'v')
    c.oval([cx - 3, cy - 3, cx + 3, cy + 3], 'K')
    # 저울: 기둥 · 굴대 · 가로 대 · 사슬 · 접시
    c.poly([(54, 8), (60, 8), (60, 44), (54, 44)], 'I')
    c.poly([(54, 8), (56, 8), (56, 44), (54, 44)], 'j')
    c.poly([(48, 40), (66, 40), (68, 44), (46, 44)], 'i')
    c.poly([(8, 10), (90, 10), (90, 14), (8, 14)], 'I')
    c.span(10, 8, 90, 'j')
    c.oval([52, 6, 62, 16], 'K')
    c.put(57, 11, 'x')
    for x0 in (10, 72):
        for t in range(14):
            c.put(x0 + t // 3, 14 + t, 'j' if t % 2 else 'i')
            c.put(x0 + 10 - t // 3, 14 + t, 'j' if t % 2 else 'i')
        c.poly([(x0 - 4, 28), (x0 + 14, 28), (x0 + 11, 34), (x0 - 1, 34)], 'I')
        c.span(28, x0 - 4, x0 + 14, 'M')
    return outline(c.image(SCALE))


# ───────── E5(9~10장 — 회색이 도는 땅): 앓는 늑대 · 앓는 멧돼지 · 사냥개 · 조사대 쇠뇌병 · 회색 외투 · 계급장 없는 지휘자 · 조사대 외골격 ─────────

SICK_SKIN, SORE = (196, 156, 134), (150, 52, 48)


def dots(img, pts, color):
    """다 그린 그림(오른쪽을 본다)에 점 몇 개를 찍는다 — 털 빠진 자리 · 헌데."""
    for x, y in pts:
        if 0 <= x < img.width and 0 <= y < img.height and img.getpixel((x, y))[3]:
            img.putpixel((x, y), color + (255,))
    return img


def sick_wolf():
    """앓는 늑대: 늑대를 잿빛으로 — 털이 빠진 자리, 앞다리의 젖은 헌데(맑고 흐르지 않는다)."""
    img = recolor(wolf(), {WOLF2['k']: (128, 126, 118), WOLF2['d']: (84, 82, 78), WOLF2['l']: (158, 156, 148), WOLF2['x']: (60, 58, 56)})
    dots(img, [(x, y) for x, y in ((26, 20), (27, 20), (26, 21), (36, 22), (37, 22), (37, 23), (44, 17), (45, 17), (30, 26), (31, 26))], SICK_SKIN)
    dots(img, [(54, 34), (55, 35), (54, 36), (52, 38), (56, 31)], SORE)
    return img


def sick_boar():
    """앓는 멧돼지: 멧돼지를 잿빛으로 — 갈기가 빠진 등, 다리의 헌데."""
    img = recolor(boar(), {BOAR['k']: (104, 94, 84), BOAR['d']: (72, 66, 60), BOAR['x']: (52, 48, 46), BOAR['l']: (158, 156, 148)})
    dots(img, [(x, y) for x, y in ((30, 14), (31, 14), (32, 15), (42, 12), (43, 12), (36, 22), (37, 22), (48, 26))], SICK_SKIN)
    dots(img, [(53, 38), (54, 40), (55, 37), (22, 40), (23, 42)], SORE)
    return img


HOUND = {'k': (108, 94, 82), 'd': (68, 60, 54), 'l': (156, 140, 118), 'x': (44, 38, 34), 'K': (20, 16, 18), 'E': (176, 140, 60),
         'U': (122, 78, 44), 'u': (88, 56, 32), 'Q': (176, 140, 60)}


def hound():
    """사냥개: 자플랜 추적대의 마른 사냥개 — 깊은 가슴, 들린 배, 늘어진 귀, 채찍 같은 꼬리, 가죽 목줄과 황동 고리."""
    c = Canvas(64, 40)
    for t in range(12):
        c.put(48 + t, 16 - round(4 * math.sin(t / 4)) - t // 3, 'k')
        c.put(48 + t, 17 - round(4 * math.sin(t / 4)) - t // 3, 'd')
    c.poly([(42, 22), (47, 22), (49, 38), (44, 38)], 'd')
    c.poly([(19, 24), (23, 24), (23, 38), (19, 38)], 'd')
    c.poly([(14, 14), (46, 14), (50, 22), (44, 26), (30, 25), (20, 30), (12, 26)], 'k')
    c.poly([(16, 14), (44, 14), (46, 17), (18, 17)], 'd')
    c.poly([(14, 22), (24, 22), (22, 30), (14, 28)], 'l')
    c.poly([(6, 6), (14, 4), (17, 16), (13, 22), (8, 18)], 'k')
    c.poly([(0, 8), (8, 4), (10, 10), (2, 12)], 'k')
    c.poly([(0, 9), (6, 9), (6, 12), (1, 12)], 'l')
    c.poly([(9, 4), (14, 3), (15, 13), (11, 12)], 'd')
    c.put(6, 6, 'E')
    c.put(7, 6, 'K')
    c.put(0, 8, 'K')
    c.poly([(10, 15), (17, 14), (18, 17), (11, 19)], 'U')
    c.span(18, 11, 17, 'u')
    c.oval([12, 18, 16, 22], 'Q')
    c.poly([(12, 26), (17, 26), (16, 38), (12, 38)], 'k')
    c.poly([(36, 22), (41, 22), (42, 38), (37, 38)], 'k')
    for x0 in (11, 18, 36, 43):
        c.span(39, x0, x0 + 6, 'x')
    for x in range(22, 42, 4):
        c.put(x, 17, 'd')
        c.put(x + 1, 22, 'l')
    return foe(c, HOUND)


SURVEY = dict(ZAFLAN, **{
    'G': (88, 88, 84), 'Y': (110, 110, 106), 'g': (62, 62, 60), 'q': (44, 44, 44), 'K': (96, 98, 100),   # 무늬 없는 짙은 회색
    'I': (88, 88, 84), 'j': (120, 120, 116), 'i': (62, 62, 60), 'r': (136, 134, 128), 'P': (66, 68, 70), 'p': (50, 50, 52),
    'c': (178, 176, 168), 'C': (136, 134, 128),
})


def survey_crossbow():
    """조사대 쇠뇌병: 자플랜 쇠뇌병에서 진홍 깃을 떼고(깃발 없음) 코와 입을 회색 천으로 감았다. 군복은 무늬 없는 짙은 회색."""
    return zaflan_crossbow(SURVEY, masked=True)


HAIR_HEAD = [
    '     hhhhhhhh       ',
    '   hhHHHhhhhhhh     ',
    '  hHHhhhhhhhhhhh    ',
    '  hhhhhhhhhhhhhhh   ',
    '  hSSSSSSSSShhhhh   ',
    '  SSSSSSSSSSShhhh   ',
    '  SbbbSSSbbbShhhh   ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  SSSSmmmSSSssh     ',
    '   SSSSSSSSss       ',
    '    sSSSSSss        ',
    '     sssss          ',
]

GREY_COAT = dict(FACE, **{
    'h': (66, 58, 52), 'H': (96, 86, 78), 'b': (66, 58, 52),
    'G': (124, 124, 120), 'Y': (150, 150, 146), 'g': (88, 88, 88), 'q': (62, 62, 62), 'K': (96, 84, 70),
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'c': (206, 204, 192), 'C': (178, 176, 168), 'W': (232, 230, 220), 'u': (128, 94, 60),
    'V': (190, 200, 206), 'v': (140, 150, 156), 'A': (150, 150, 146),
})


def grey_coat():
    """회색 외투(대공학원 기술자): 발목까지 오는 회색 외투, 코와 입을 감은 천, 등 뒤에 세운 눈금 막대, 앞손에 잿빛 물을 담은 유리병."""
    c = Canvas()
    for y in range(2, 64):
        c.put(40, y, 'W' if (y // 4) % 2 else 'u')
        c.put(41, y, 'W' if (y // 4) % 2 else 'u')
    soldier(c, HAIR_HEAD, coat_to=58, near_hand=False)
    for y in range(40, 58):
        c.put(25 + (y - 40) // 5, y, 'g')
        c.put(33 - (y - 40) // 7, y, 'q')
    cloth_mask(c, 20, 6)
    c.poly([(12, 24), (18, 24), (19, 34), (11, 34)], 'V')
    c.poly([(12, 29), (18, 29), (19, 34), (11, 34)], 'A')
    c.poly([(13, 20), (17, 20), (17, 24), (13, 24)], 'v')
    c.span(19, 13, 17, 'K')
    c.put(12, 26, 'W')
    c.oval([15, 30, 22, 37], 'S')
    c.row(16, 36, 'sss')
    return foe(c, GREY_COAT)


PLAIN_CHIEF = dict(LEVY, **{
    'I': (38, 40, 46), 'j': (56, 58, 64), 'i': (26, 28, 32), 'G': (56, 58, 64), 'Y': (78, 80, 88), 'g': (38, 40, 46), 'q': (26, 28, 32),
    'K': (56, 58, 64), 'P': (52, 44, 40), 'p': (38, 32, 30), 'h': (52, 44, 40), 'b': (52, 44, 40), 'L': (196, 192, 178), 'l': (160, 150, 140),
})


def survey_chief():
    """계급장 없는 지휘자: 징발대 소대장 틀에 무늬 없는 짙은 군복 — 모자 띠 · 견장 · 깃에 아무것도 없다. 가슴에 빈 천 조각, 칼."""
    c = Canvas(80, 80)
    big_body(c, [r.replace('M', 'I') for r in CAPTAIN_HEAD], coat_to=64, hy=4)
    for y in range(50, 64):
        c.put(31 + (y - 50) // 5, y, 'g')
        c.put(44 - (y - 50) // 6, y, 'q')
    c.poly([(40, 30), (47, 30), (47, 35), (40, 35)], 'L')
    c.span(35, 40, 47, 'l')
    for t in range(22):
        x = 19 - t * 0.55 + (t / 22) ** 2 * 4
        c.put(round(x), 47 + t, 'M')
        c.put(round(x) + 1, 47 + t, 'N')
    c.span(46, 17, 24, 'i')
    return foe(c, PLAIN_CHIEF)


SURVEY_EXO = dict(EXO, **{
    'D': (68, 68, 66), 'd': (44, 44, 44), 'x': (30, 30, 30), 'L': (98, 98, 96), 'H': (138, 138, 134), 'h': (176, 176, 172),
    'R': (88, 80, 74), 'r': (66, 60, 56), 'G': (78, 78, 76), 'g': (54, 54, 52), 'Z': (88, 80, 74),
    'c': (136, 134, 128), 'C': (100, 98, 94), 'a': (226, 224, 218),
})


def survey_exo():
    """조사대 외골격: 칠하지 않은 회색 쇠(진홍 표시 없음), 팔에 동여맨 회색 천, 둘레에 날리는 재."""
    def extra(c):
        c.poly([(14, 64), (30, 60), (32, 68), (16, 72)], 'c')
        c.poly([(16, 70), (30, 67), (31, 69), (17, 73)], 'C')
        c.poly([(10, 72), (15, 70), (12, 80)], 'c')
        for x, y in ((6, 30), (104, 96), (118, 40), (10, 60), (114, 110), (2, 90)):
            c.row(x, y, 'aa')
            c.put(x + 1, y + 1, 'a')
    return exoskeleton(SURVEY_EXO, extra)


# ───────── E6(11~12장 — 산 · 드란): 양치기 개 · 숫염소 · 산양 · 스라소니 · 까마귀 떼 · 굶은 탈영병 · 탈영 쇠뇌병 · 남색 코트 ─────────

HERD = {'k': (170, 164, 150), 'd': (92, 88, 82), 'l': (222, 218, 204), 'x': (60, 58, 56), 'K': (20, 18, 20), 'E': (90, 70, 50)}


def herd_dog():
    """양치기 개: 털이 길고 회백색 — 얼굴과 가슴은 희고 등은 잿빛, 늘어진 꼬리털, 반쯤 선 귀."""
    c = Canvas(64, 40)
    c.poly([(50, 14), (58, 18), (63, 28), (58, 30), (52, 22)], 'd')
    for t in range(6):
        c.put(56 + t, 24 + t // 2, 'l')
    c.poly([(42, 24), (47, 24), (48, 38), (43, 38)], 'd')
    c.poly([(20, 24), (24, 24), (24, 38), (20, 38)], 'd')
    c.oval([12, 10, 54, 30], 'k')
    c.poly([(16, 10), (50, 10), (54, 18), (18, 16)], 'd')
    for x in range(18, 52, 3):
        c.poly([(x, 26), (x + 2, 26), (x + 1, 32)], 'k')
    c.poly([(10, 14), (22, 12), (24, 30), (12, 32)], 'l')
    c.poly([(2, 8), (10, 2), (18, 4), (20, 12), (14, 16), (4, 14)], 'l')
    c.poly([(10, 3), (16, 1), (20, 10), (14, 8)], 'k')
    c.poly([(13, 2), (15, -2), (18, 3)], 'd')
    c.poly([(0, 10), (6, 9), (6, 13), (1, 13)], 'l')
    c.put(0, 10, 'K')
    c.put(8, 7, 'E')
    c.put(9, 7, 'K')
    c.poly([(13, 28), (18, 28), (18, 38), (13, 38)], 'l')
    c.poly([(36, 26), (41, 26), (41, 38), (36, 38)], 'k')
    for x0 in (12, 19, 35, 42):
        c.span(39, x0, x0 + 6, 'x')
    return foe(c, HERD)


GOAT = {'k': (214, 208, 190), 'l': (232, 228, 214), 'd': (150, 136, 112), 'x': (90, 80, 66), 'H': (170, 140, 70), 'K': (20, 18, 20),
        'E': (170, 140, 70), 'R': (232, 86, 44), 'r': (166, 50, 34)}


def billy_goat():
    """숫염소: 흰 털 · 짧게 뒤로 휜 뿔 · 턱수염, 입에 문 주홍 종이(부적)를 씹는다."""
    c = Canvas(64, 44)
    c.poly([(50, 14), (56, 10), (57, 16)], 'k')
    c.poly([(44, 26), (49, 26), (49, 42), (44, 42)], 'd')
    c.poly([(22, 26), (26, 26), (26, 42), (22, 42)], 'd')
    c.oval([16, 12, 56, 32], 'k')
    c.oval([18, 22, 54, 32], 'l')
    c.poly([(18, 14), (52, 14), (54, 18), (20, 18)], 'd')
    c.poly([(10, 12), (22, 10), (26, 26), (14, 28)], 'k')
    c.poly([(2, 10), (10, 4), (16, 6), (18, 16), (8, 18)], 'k')
    c.poly([(0, 12), (6, 11), (7, 18), (2, 18)], 'l')
    c.poly([(11, 4), (14, 0), (22, 2), (23, 6), (18, 5), (15, 7)], 'H')
    c.put(9, 9, 'E')
    c.put(10, 9, 'K')
    c.poly([(5, 17), (9, 17), (8, 26), (6, 26)], 'l')
    c.poly([(-1, 14), (5, 13), (6, 17), (0, 18)], 'R')
    c.span(15, 0, 4, 'r')
    c.put(1, 16, 'r')
    c.poly([(14, 28), (19, 28), (19, 42), (14, 42)], 'k')
    c.poly([(38, 28), (43, 28), (43, 42), (38, 42)], 'k')
    for x0 in (13, 21, 37, 43):
        c.span(43, x0, x0 + 6, 'x')
    return foe(c, GOAT)


IBEX = {'k': (146, 124, 96), 'd': (88, 72, 58), 'l': (196, 182, 156), 'm': (120, 104, 82), 'x': (40, 36, 34), 'H': (196, 180, 140),
        'h': (150, 136, 104), 'K': (20, 18, 20), 'E': (170, 140, 70)}


def ibex():
    """산양 수컷: 등 뒤로 크게 휜 마디진 뿔, 짙은 등줄기와 밝은 배, 짧은 턱수염, 바위를 딛는 굵은 다리."""
    c = Canvas(72, 48)
    c.poly([(54, 22), (60, 18), (60, 26)], 'k')
    c.poly([(48, 30), (53, 30), (53, 46), (48, 46)], 'd')
    c.poly([(26, 30), (30, 30), (30, 46), (26, 46)], 'd')
    c.oval([18, 16, 60, 36], 'k')
    c.oval([22, 28, 56, 37], 'l')
    c.poly([(20, 17), (56, 17), (58, 22), (22, 22)], 'd')
    c.poly([(12, 16), (24, 14), (28, 30), (16, 32)], 'k')
    c.poly([(16, 15), (24, 14), (26, 22), (18, 22)], 'm')
    c.poly([(4, 14), (12, 8), (18, 10), (20, 20), (10, 22)], 'k')
    c.poly([(2, 17), (8, 16), (9, 22), (3, 22)], 'l')
    c.poly([(6, 21), (9, 21), (8, 27)], 'm')
    c.put(10, 13, 'E')
    c.put(11, 13, 'K')
    # 크게 휜 뿔: 머리에서 등 위로
    for t in range(30):
        a = math.radians(196 + t * 4.6)
        x = 22 + 12 * math.cos(a)
        y = 16 + 14 * math.sin(a)
        w = 3 - t / 14
        c.oval([x - w, y - w, x + w, y + w], 'H')
        if t % 3 == 0:
            c.put(round(x), round(y), 'h')
    c.poly([(16, 30), (21, 30), (21, 46), (16, 46)], 'k')
    c.poly([(40, 32), (45, 32), (45, 46), (40, 46)], 'k')
    for x0 in (15, 25, 39, 47):
        c.span(47, x0, x0 + 6, 'x')
    return foe(c, IBEX)


LYNX = {'k': (190, 154, 106), 'l': (226, 210, 180), 'd': (118, 88, 58), 'x': (60, 44, 30), 'K': (20, 16, 14), 'E': (170, 140, 70)}


def lynx():
    """스라소니: 점박이 황갈색 털, 귀 끝의 검은 술, 볼의 갈기, 짧은 꼬리, 웅크려 노리는 자세."""
    c = Canvas(64, 36)
    c.poly([(52, 14), (58, 12), (59, 18), (53, 18)], 'k')
    c.put(58, 12, 'K')
    c.put(59, 13, 'K')
    c.poly([(46, 20), (51, 20), (52, 34), (47, 34)], 'd')
    c.poly([(22, 22), (26, 22), (26, 34), (22, 34)], 'd')
    c.oval([14, 10, 56, 28], 'k')
    c.oval([18, 20, 52, 28], 'l')
    for x, y in ((22, 14), (28, 18), (34, 13), (40, 17), (46, 13), (30, 23), (42, 22), (50, 18), (24, 20)):
        c.put(x, y, 'd')
        c.put(x + 1, y, 'd')
    c.poly([(2, 10), (10, 4), (18, 6), (20, 18), (14, 22), (4, 20)], 'k')
    c.poly([(0, 14), (8, 13), (10, 20), (3, 21)], 'l')
    c.poly([(10, 21), (16, 20), (13, 26)], 'l')
    c.poly([(8, 5), (10, -1), (13, 5)], 'k')
    c.poly([(14, 5), (17, -1), (19, 7)], 'k')
    c.put(10, -1 + 1, 'K')
    c.put(10, 0, 'K')
    c.put(17, 0, 'K')
    c.put(6, 10, 'E')
    c.put(7, 10, 'K')
    c.put(0, 14, 'K')
    c.poly([(12, 24), (17, 24), (17, 34), (12, 34)], 'k')
    c.poly([(36, 24), (41, 24), (41, 34), (36, 34)], 'k')
    for x0 in (11, 21, 35, 46):
        c.span(35, x0, x0 + 6, 'x')
    return foe(c, LYNX)


def crow_flock():
    """까마귀 떼: 셋이 한 덩이 — 크기와 높이가 다른 까마귀 셋."""
    one = crow()
    out = Image.new('RGBA', (80, 56), (0, 0, 0, 0))
    small = one.resize((30, 24), Image.NEAREST)
    out.alpha_composite(small, (8, 2))
    out.alpha_composite(one.resize((34, 27), Image.NEAREST), (46, 12))
    out.alpha_composite(one, (18, 24))
    return out


DESERTER = dict(FACE, **{
    'h': (118, 116, 110), 'H': (150, 148, 140), 'b': (96, 92, 86),
    'G': (44, 56, 92), 'Y': (66, 80, 120), 'g': (30, 38, 66), 'q': (20, 26, 46), 'K': (118, 116, 110),   # 낡은 남색 웃옷
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (118, 116, 110), 'p': (84, 82, 80),   # 자플랜 회색 바지
    'I': (92, 98, 108), 'j': (146, 152, 162), 'i': (60, 64, 74), 'r': (178, 176, 168), 'n': (206, 204, 192),
    'u': (128, 94, 60), 'v': (92, 66, 42), 'M': (184, 194, 208), 'c': (178, 176, 168), 'C': (118, 116, 110), 'z': (150, 112, 96),
})


def rags(c, pts):
    for x, y in pts:
        c.row(x, y, 'cC')
        c.row(x, y + 1, 'Cc')


def deserter():
    """굶은 탈영병: 자플랜 강철 회색과 벨류엔 남색이 섞인 누더기, 희끗한 짧은 머리, 패인 볼, 앞손에 든 낫."""
    c = Canvas()
    soldier(c, HAIR_HEAD, near_hand=False)
    rags(c, ((24, 24), (32, 30), (26, 41), (34, 46)))
    c.row(22, 14, 'zz')
    c.row(28, 14, 'zz')
    for t in range(18):
        c.put(14 + t // 6, 20 + t, 'u')
        c.put(15 + t // 6, 20 + t, 'v')
    for t in range(12):
        a = math.radians(200 + t * 12)
        c.put(round(18 + 9 * math.cos(a)), round(21 + 7 * math.sin(a)), 'M')
        c.put(round(18 + 8 * math.cos(a)), round(21 + 6 * math.sin(a)), 'j')
    c.oval([13, 30, 20, 36], 'S')
    return foe(c, DESERTER)


def deserter_xbow():
    """탈영 쇠뇌병: 찌그러진 철모, 누더기 군복, 패인 볼, 쇠뇌."""
    img = zaflan_crossbow(DESERTER)
    dots(img, [(41, 7), (42, 7), (43, 8), (40, 8)], (60, 64, 74))
    return img


NAVY_COAT = dict(FACE, **{
    'I': (40, 36, 50), 'j': (60, 50, 66), 'i': (26, 22, 32), 'h': (40, 36, 50), 'b': (60, 50, 66), 'z': (150, 112, 96),
    'G': (40, 52, 94), 'Y': (60, 76, 124), 'g': (26, 34, 64), 'q': (18, 24, 46), 'K': (184, 194, 208),
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (40, 52, 94), 'p': (26, 34, 64),
    'f': (88, 110, 196), 'F': (170, 200, 255), 'W': (232, 240, 255),
})

GAUNT_HEAD = [
    '     IIIIIIIII      ',
    '   IIjjIIIIIIIi     ',
    '  IjjIIIIIIIIIIi    ',
    '  IIIIIIIIIIIIIi    ',
    '  hSSSSSSSShhhhh    ',
    '  SSSSSSSSSShhhh    ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SzSSSzSSSzSshh    ',
    '  SzSSszSSSzsshh    ',
    '  SSSSmmmSSssh      ',
    '   SSSSSSSSss       ',
    '    sSSSSSss        ',
    '     sssss          ',
]


def navy_coat():
    """남색 코트(우두머리): 징발대 탈영 마법사 — 몸보다 큰 남색 코트를 목까지 채웠다(단추 하나는 실에 매달렸다), 패인 볼, 손바닥 위 푸른 불."""
    c = Canvas(80, 80)
    big_body(c, GAUNT_HEAD, coat_to=74, hy=6, near_hand=False, belt=0)
    for y in range(24, 75):
        c.put(25, y, 'G')
        c.put(51, y, 'g')
    for y in range(44, 75):
        c.put(31 + (y - 44) // 7, y, 'g')
        c.put(44 - (y - 44) // 8, y, 'q')
    for y in (28, 34, 40, 52, 58):
        c.put(36, y, 'K')
    c.put(35, 47, 'K')
    c.put(36, 46, 'h')
    for y in range(20, 26):
        c.span(y, 30, 44, 'G')
    c.span(20, 30, 44, 'Y')
    c.oval([18, 38, 26, 45], 'S')
    c.oval([12, 24, 26, 40], 'f')
    c.oval([15, 29, 23, 39], 'F')
    c.poly([(16, 26), (18, 18), (21, 28)], 'f')
    c.poly([(20, 26), (24, 20), (25, 30)], 'f')
    c.oval([17, 32, 21, 36], 'W')
    return foe(c, NAVY_COAT)


# ───────── 공용: 그림판을 옮겨 그리기(칸 크기가 다른 그림에 같은 몸을 쓴다) ─────────

class Shift:
    """Canvas 대리: 모든 좌표를 (dx, dy) 만큼 옮겨 그린다."""

    def __init__(self, c, dx, dy):
        self.c, self.dx, self.dy = c, dx, dy

    def put(self, x, y, ch):
        self.c.put(x + self.dx, y + self.dy, ch)

    def row(self, x, y, s):
        self.c.row(x + self.dx, y + self.dy, s)

    def grid(self, x, y, rows):
        self.c.grid(x + self.dx, y + self.dy, rows)

    def span(self, y, x0, x1, ch):
        self.c.span(y + self.dy, x0 + self.dx, x1 + self.dx, ch)

    def poly(self, pts, ch):
        self.c.poly([(x + self.dx, y + self.dy) for x, y in pts], ch)

    def oval(self, box, ch):
        x0, y0, x1, y1 = box
        self.c.oval([x0 + self.dx, y0 + self.dy, x1 + self.dx, y1 + self.dy], ch)

    def get(self, x, y):
        return self.c.get(x + self.dx, y + self.dy)


def sword(c, x0, y0, x1, y1, blade='M', edge='N', guard='K', grip='u', curve=0.0):
    """칼: 손잡이 (x0, y0) 에서 끝 (x1, y1) 까지 — curve 면 끝으로 갈수록 휜다. 코등이 · 자루."""
    n = max(abs(x1 - x0), abs(y1 - y0))
    for t in range(n + 1):
        f = t / max(1, n)
        x = x0 + (x1 - x0) * f
        y = y0 + (y1 - y0) * f - curve * f * f * n
        c.put(round(x), round(y), blade)
        c.put(round(x), round(y) + 1, edge)
    c.span(round(y0) - 2, round(x0) + 1, round(x0) + 1, guard)
    c.span(round(y0) + 2, round(x0) + 1, round(x0) + 1, guard)
    c.put(round(x0) + 1, round(y0) - 1, guard)
    c.put(round(x0) + 1, round(y0) + 1, guard)
    for k in range(1, 4):
        c.put(round(x0) + 1 + k, round(y0), grip)


# ───────── E7(13~14장 — 로엔 북부): 징발병 · 곡물청 인부 · 징발 기병 · 징발관 · 추적조 칼잡이 · 분필 사내 · 앞니 빠진 짐꾼 ·
#           주머니 많은 소년 · 그물잡이 · 위그 · 부두 칼잡이 · 현상금 칼잡이 ─────────

def levy_soldier():
    """징발병: 남색 챙모자(황동 단추) · 남색 군복 · 은색 깃, 뒷손에 작은 둥근 방패, 앞손에 세운 창."""
    c = Canvas()
    soldier(c, CAP_HEAD, far_hand=False)
    c.span(19, 24, 34, 'M')
    c.row(27, 7, 'K')
    c.oval([35, 28, 47, 42], 'u')
    c.oval([37, 30, 45, 40], 'v')
    c.oval([39, 33, 43, 37], 'K')
    for y in range(2, 64):
        c.put(14, y, 'u')
        c.put(15, y, 'v')
    c.poly([(12, 6), (14.5, -1), (17, 6), (14.5, 8)], 'N')
    c.put(14, 3, 'M')
    c.oval([12, 30, 19, 36], 'S')
    return foe(c, LEVY)


PORTER = dict(TANNED, **{
    'h': (59, 42, 34), 'H': (90, 66, 50), 'b': (59, 42, 34),
    'G': (212, 186, 120), 'Y': (232, 210, 150), 'g': (166, 140, 84), 'q': (128, 104, 60), 'K': (180, 152, 100),   # 밀짚 빛 셔츠
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (70, 62, 52),
    'n': (180, 152, 100), 'u': (128, 94, 60), 'v': (92, 66, 42), 'W': (206, 196, 170),
})

MESSY_HEAD = [
    '    h hhhhh h       ',
    '   hhHHhhhhhhh      ',
    '  hHHhhhHhhhhhh     ',
    '  hhhhhhhhhhhhhh    ',
    '  hhShhShhhShhhh    ',
    '  SSSSSSSSSShhhh    ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  SSSSmmmSSSssh     ',
    '   SSSSSSSSss       ',
    '    sSSSSSss        ',
    '     sssss          ',
]


def porter_club():
    """곡물청 인부: 스무 살 남짓 — 헝클어진 머리, 걷은 소매에 볕에 탄 팔, 밀짚 빛 셔츠, 새끼줄 허리띠, 걷어 올린 바짓단, 몽둥이."""
    c = Canvas()
    soldier(c, MESSY_HEAD, coat_to=42, belt=False, arms=False)
    for x in range(21, 38):
        c.put(x, 38, 'n')
        c.put(x, 39, 'u' if x % 3 == 0 else 'n')
    for x0 in (23, 31):
        for y in range(50, 56):
            tone_row(c, y, x0, x0 + 5, 'S', 'S', 's', nl=0, nd=2)
        c.span(49, x0, x0 + 5, 'W')
    for x0, x1 in ((17, 21), (37, 41)):
        for y in range(20, 27):
            tone_row(c, y, x0, x1, 'G', 'Y', 'g', nl=1, nd=1)
        c.span(27, x0, x1, 'W')
        for y in range(28, 38):
            tone_row(c, y, x0, x1, 'S', 'S', 's', 'z', nl=0, nd=2)
        c.oval([x0 - 1, 37, x1 + 1, 42], 'S')
    c.poly([(6, 24), (10, 22), (19, 39), (16, 41)], 'u')
    c.poly([(6, 24), (8, 23), (17, 40), (16, 41)], 'v')
    c.put(9, 27, 'v')
    c.put(11, 31, 'v')
    return foe(c, PORTER)


RIDER = dict(FACE, **{
    'I': (92, 98, 108), 'j': (146, 152, 162), 'i': (60, 64, 74), 'b': (70, 56, 46), 'h': (70, 56, 46),
    'G': (96, 116, 142), 'Y': (130, 150, 176), 'g': (64, 78, 102), 'q': (44, 54, 72), 'r': (150, 36, 44),
    'H': (132, 90, 58), 'J': (162, 116, 78), 'd': (92, 62, 42), 'x': (50, 38, 32), 'K': (176, 140, 60),   # 밤색 말 · 검은 갈기
    'u': (128, 94, 60), 'v': (92, 66, 42), 'M': (184, 194, 208), 'N': (146, 152, 162),
})


def levy_rider():
    """징발 기병: 작은 밤색 말(검은 갈기 · 꼬리), 각진 강철 철모, 강철 청색 웃옷에 진홍 깃, 안장 깔개, 앞으로 낮게 겨눈 창(붉은 술)."""
    c = Canvas(80, 72)
    # 말(왼쪽을 본다): 다리 · 몸 · 목 · 머리 · 갈기 · 꼬리
    for x0, dk in ((50, True), (24, True), (58, False), (30, False)):
        c.poly([(x0, 50), (x0 + 5, 50), (x0 + 5, 68), (x0, 68)], 'd' if dk else 'H')
        c.span(69, x0 - 1, x0 + 5, 'x')
        c.span(70, x0 - 1, x0 + 5, 'x')
    c.oval([20, 34, 66, 56], 'H')
    c.oval([24, 46, 62, 56], 'd')
    c.poly([(22, 36), (30, 34), (24, 52), (18, 50)], 'H')
    c.poly([(12, 18), (24, 26), (30, 40), (20, 44), (10, 30)], 'H')
    c.poly([(4, 18), (14, 14), (20, 22), (12, 30), (2, 28)], 'H')
    c.poly([(0, 24), (8, 22), (8, 29), (1, 30)], 'J')
    c.put(10, 19, 'x')
    c.poly([(12, 14), (14, 9), (17, 15)], 'H')
    c.poly([(14, 14), (22, 22), (28, 34), (24, 36), (18, 24)], 'x')
    c.poly([(64, 38), (70, 40), (72, 58), (66, 56)], 'x')
    c.put(1, 26, 'x')
    # 안장 깔개 · 기수
    c.poly([(34, 32), (56, 32), (56, 44), (34, 44)], 'G')
    c.span(43, 34, 56, 'r')
    c.poly([(38, 40), (46, 40), (44, 52), (38, 52)], 'P' if False else 'g')
    c.poly([(36, 14), (52, 14), (54, 36), (36, 36)], 'G')
    c.poly([(36, 14), (40, 14), (40, 36), (36, 36)], 'Y')
    c.poly([(48, 14), (52, 14), (54, 36), (50, 36)], 'g')
    c.span(14, 38, 50, 'r')
    c.span(15, 38, 50, 'r')
    c.oval([38, 2, 50, 14], 'S')
    c.oval([45, 3, 50, 14], 's')
    c.row(40, 7, 'Ew')
    c.row(41, 11, 'm')
    c.poly([(36, 0), (52, 0), (53, 6), (35, 6)], 'I')
    c.span(0, 37, 51, 'j')
    c.span(6, 34, 53, 'i')
    # 창
    for t in range(70):
        x = 78 - t
        y = 10 + t * 0.34
        c.put(round(x), round(y), 'u')
        c.put(round(x), round(y) + 1, 'v')
    c.poly([(0, 33), (6, 31), (6, 35)], 'M')
    c.poly([(8, 31), (12, 31), (10, 38)], 'r')
    c.oval([32, 22, 40, 30], 'S')
    return foe(c, RIDER)


OFFICER = dict(FACE, **{
    'I': (96, 116, 142), 'j': (130, 150, 176), 'i': (64, 78, 102), 'b': (66, 58, 52), 'h': (66, 58, 52), 'K': (196, 160, 72),
    'G': (206, 196, 170), 'Y': (228, 220, 198), 'g': (164, 150, 122), 'q': (128, 116, 92),   # 셔츠 바람
    'P': (96, 116, 142), 'p': (64, 78, 102), 'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28),
    'U': (110, 80, 58), 'W': (232, 230, 220), 't': (80, 70, 60), 'r': (150, 36, 44),
})

OFFICER_HEAD = [
    '     iiiiiiiiii     ',
    '    iIIIIIIIIIIi    ',
    '    iIjjIIKKIIIi    ',
    '    iIIIIIIIIIIi    ',
    '  iiiiiiiiIIIIi     ',
    '  SSSSSSSSSShhh     ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  ShhhhhhhSssh      ',
    '  SShSmmSShss       ',
    '   SSSSSSSSs        ',
    '    sSSSSss         ',
    '     ssss           ',
]


def levy_officer():
    """징발관(우두머리): 외투 없이 셔츠 바람(소매를 걷었다), 강철 청색 멜빵과 바지, 가죽 장갑, 황동 표 약모, 콧수염, 붉은 도장 찍은 징발 명령서."""
    c = Canvas(80, 80)
    big_body(c, OFFICER_HEAD, coat_to=52, hy=5, near_hand=False)
    for x in (30, 44):
        for y in range(24, 50):
            c.put(x, y, 'I')
            c.put(x + 1, y, 'i')
    for y in range(36, 48):
        c.span(y, 50, 54, 'S')
        c.put(54, y, 's')
        c.span(y, 22, 27, 'S' if y > 38 else 'G')
    c.oval([50, 47, 55, 53], 'U')
    c.oval([20, 40, 27, 47], 'U')
    c.poly([(6, 30), (22, 29), (23, 46), (7, 47)], 'W')
    for y in range(33, 43, 2):
        c.span(y, 9, 19, 't')
    c.oval([14, 40, 20, 46], 'r')
    return foe(c, OFFICER)


TRACKER = dict(FACE, **{
    'h': (66, 58, 52), 'H': (96, 86, 78), 'b': (66, 58, 52),
    'G': (118, 120, 124), 'Y': (146, 148, 152), 'g': (84, 86, 92), 'q': (60, 62, 68), 'K': (96, 84, 70),
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'c': (178, 176, 168), 'C': (136, 134, 128), 'M': (184, 194, 208), 'N': (146, 152, 162), 'u': (78, 54, 40),
})


def tracker_blade():
    """추적조 칼잡이: 엉덩이까지 오는 회색 외투, 목에 감은 회색 천, 짧게 친 머리, 무늬 없는 곧은 칼을 세워 들었다."""
    c = Canvas()
    soldier(c, HAIR_HEAD, coat_to=46, near_hand=False)
    for y in range(19, 23):
        c.span(y, 23, 35, 'c')
        c.put(35, y, 'C')
    c.row(33, 23, 'cC')
    c.row(34, 24, 'C')
    for y in range(8, 31):
        c.put(15, y, 'M')
        c.put(16, y, 'N')
    c.put(15, 7, 'M')
    c.span(31, 12, 19, 'K')
    c.span(32, 15, 16, 'u')
    c.span(33, 15, 16, 'u')
    c.oval([12, 32, 19, 38], 'S')
    return foe(c, TRACKER)


CHALK = dict(FACE, **{
    'I': (60, 54, 62), 'j': (96, 88, 96), 'i': (40, 36, 44), 'b': (96, 84, 70), 'h': (78, 54, 40),
    'G': (126, 68, 62), 'Y': (158, 92, 82), 'g': (86, 46, 46), 'q': (60, 30, 30), 'K': (176, 140, 60),
    'W': (206, 196, 170), 'V': (164, 150, 122), 'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28),
    'P': (96, 84, 70), 'p': (72, 62, 52), 'c': (240, 240, 236), 'n': (128, 126, 120), 'x': (60, 60, 66),
})

GRIN_HEAD = [
    '     IIIIIIII       ',
    '   IjjIIIIIIIII     ',
    '  IjIIIIIIIIIIIi    ',
    '  IIIIIIIIIIIIIi c  ',
    'iiiiiiiiIIIIIi  c   ',
    '  SSSSSSSSSShhh     ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  bSSSszSSSbsshh    ',
    '  bbmwwwwmbbsh      ',
    '   bbmmmmbbs        ',
    '    sbbbbss         ',
    '     ssss           ',
]


def chalk_man():
    """분필 사내(노름판 판쟁이): 납작모, 귀 뒤에 꽂은 분필, 거뭇한 수염, 씩 웃는 입, 붉은 조끼에 무명 셔츠, 쇠실 주사위 망."""
    c = Canvas()
    soldier(c, GRIN_HEAD, coat_to=44, near_hand=False)
    for y in range(20, 44):
        c.span(y, 26, 32, 'W')
        c.put(32, y, 'V')
    for y in (26, 31, 36):
        c.put(29, y, 'K')
    for y in range(20, 30):
        c.span(y, 18, 22, 'W')
        c.span(y, 37, 40, 'W')
    c.oval([4, 30, 18, 44], 'n')
    for k in range(0, 14, 3):
        for t in range(14):
            c.put(4 + k + t // 5, 30 + t, 'x')
            c.put(4 + t, 31 + k, 'x')
    c.oval([14, 32, 21, 38], 'S')
    return foe(c, CHALK)


BRUTE = dict(TANNED, **{
    'b': (70, 56, 46), 'h': (70, 56, 46),
    'G': (196, 186, 160), 'Y': (220, 212, 190), 'g': (164, 150, 122), 'q': (120, 110, 96), 'K': (180, 152, 100),
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'W': (232, 230, 220), 'V': (190, 186, 176), 'x': (40, 30, 30),
})

GAP_HEAD = [
    '      sSSSSSSs      ',
    '    sSSSSSSSSSSs    ',
    '   sSSSSSSSSSSSSs   ',
    '  sSSSSSSSSSSSSSSs  ',
    '  SSSSSSSSSSSSSSss  ',
    '  SSSSSSSSSSSSSss   ',
    '  SbbbSSSbbbSSsss   ',
    '  SEwSSSSEwSSsss    ',
    '  SSSSSzSSSSSss     ',
    '  bSSSszSSSbss      ',
    '  bbWWxWWbbbs       ',
    '  bbbmmmmbbbb       ',
    '   bbbbbbbbb        ',
    '     bbbbb          ',
]


def porter_brute():
    """앞니 빠진 짐꾼: 떡 벌어진 어깨, 민머리, 거뭇한 수염, 앞니 하나 빠진 웃음, 소매 없는 무명 웃옷, 붕대 감은 굵은 팔."""
    c = Canvas(72, 72)
    big_body(Shift(c, -4, -8), GAP_HEAD, coat_to=60, hy=8, belt=50)
    sh = Shift(c, -4, -8)
    for x0, x1 in ((19, 27), (50, 57)):
        for y in range(24, 46):
            tone_row(sh, y, x0, x1, 'S', 'S', 's', 'z', nl=0, nd=2)
        sh.oval([x0 - 1, 44, x1 + 1, 52], 'S')
    for y in range(32, 40, 2):
        sh.span(y, 50, 57, 'W')
        sh.span(y + 1, 50, 57, 'V')
    return foe(c, BRUTE)


BOY = dict(FACE, **{
    'h': (168, 110, 68), 'H': (200, 146, 96), 'b': (128, 80, 46),
    'G': (100, 74, 50), 'Y': (150, 112, 70), 'g': (70, 62, 52), 'W': (206, 196, 170), 'V': (164, 150, 122),
    'P': (96, 84, 70), 'p': (70, 62, 52), 'T': (204, 152, 112), 'B': (78, 54, 40), 'o': (52, 36, 28), 'n': (150, 146, 136), 'N': (110, 108, 100),
})


def pocket_boy():
    """주머니 많은 소년: 열넷쯤, 마른 몸 — 헝클어진 밤색 머리, 주머니가 잔뜩 달린 조끼, 짧은 바지에 맨 정강이, 앞손에 돌."""
    c = Canvas(56, 56)
    for x0 in (20, 27):
        for y in range(38, 44):
            c.span(y, x0, x0 + 4, 'P')
        for y in range(44, 52):
            c.span(y, x0 + 1, x0 + 3, 'T')
        c.span(52, x0, x0 + 4, 'B')
        c.span(53, x0, x0 + 4, 'B')
        c.span(54, x0 - 1, x0 + 4, 'B')
        c.span(55, x0 - 1, x0 + 4, 'o')
    for y in range(20, 39):
        tone_row(c, y, 19, 32, 'W', 'W', 'V', nl=0, nd=2)
    for y in range(21, 38):
        c.span(y, 19, 22, 'G')
        c.span(y, 29, 32, 'G')
    for x0, y0 in ((19, 24), (29, 24), (19, 31), (29, 31), (24, 34)):
        c.span(y0, x0, x0 + 3, 'Y')
        c.span(y0 + 1, x0, x0 + 3, 'Y')
        c.span(y0 + 2, x0, x0 + 3, 'g')
    for y in range(20, 34):
        c.span(y, 33, 35, 'T')
        c.span(y, 15, 17, 'T')
    c.oval([12, 30, 18, 36], 'T')
    c.oval([8, 27, 14, 32], 'n')
    c.put(9, 28, 'N')
    c.oval([18, 4, 33, 20], 'S')
    c.oval([28, 6, 33, 19], 's')
    c.row(20, 12, 'Ew')
    c.row(24, 12, 'E')
    c.row(21, 16, 'mm')
    for x, y in ((20, 14), (22, 14), (25, 14)):
        c.put(x, y, 'z')
    c.poly([(16, 6), (22, 1), (30, 1), (36, 6), (36, 14), (30, 9), (26, 10), (22, 8), (17, 11)], 'h')
    c.poly([(19, 3), (24, 1), (26, 4)], 'H')
    c.put(15, 9, 'h')
    c.put(34, 3, 'h')
    return foe(c, BOY)


NETTER = dict(FACE, **{
    'b': (96, 84, 70), 'h': (78, 54, 40),
    'G': (122, 78, 44), 'Y': (150, 100, 62), 'g': (88, 56, 32), 'q': (64, 40, 24), 'K': (176, 140, 60),
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'A': (104, 92, 76), 'a': (70, 62, 52), 'n': (180, 152, 100), 'm2': (0, 0, 0), 'x': (120, 110, 104), 'X': (146, 152, 162),
})
NETTER.pop('m2')

HAT_HEAD = [
    '      AAAAAAA         ',
    '    AAAAAAAAAAA       ',
    '    AAAAAAAAAAAa      ',
    'aaaaaaaaaaaaaaaaaaa   ',
    '  SSSSSSSSSShhh       ',
    '  SbbbSSSbbbShhh      ',
    '  SEwSSSSEwSShhh      ',
    '  SSSSSzSSSSSshh      ',
    '  bSSSszSSSbsshh      ',
    '  bbSSmmmSbbssh       ',
    '   bbbbbbbbbs         ',
    '    sbbbbbss          ',
    '     ssss             ',
]


def net_hunter():
    """그물잡이(현상금 사냥꾼): 챙 넓은 가죽 모자, 수염 그루, 어깨에 건 밧줄 타래, 갈색 가죽 웃옷, 앞손에 쇠실 그물 뭉치."""
    c = Canvas()
    soldier(c, HAT_HEAD, coat_to=46, near_hand=False)
    for r in (8, 6):
        c.oval([22 - r + 8, 28 - r, 22 + r + 8, 28 + r], 'n')
        c.oval([22 - r + 10, 28 - r + 2, 22 + r + 6, 28 + r - 2], 'G')
    c.oval([4, 30, 18, 46], 'x')
    for k in range(0, 14, 3):
        for t in range(16):
            c.put(4 + k + t // 6, 30 + t, 'X')
            c.put(4 + t * 14 // 16, 32 + k, 'X')
    c.oval([14, 32, 21, 38], 'S')
    return foe(c, NETTER)


WIEG = dict(TRACKER, **{'H': (84, 86, 92)})


def wieg():
    """위그(우두머리 · 벨류엔 추적조): 무릎까지 오는 회색 여행 외투(목에 젖힌 두건), 짧게 친 머리, 가는 눈, 숫자를 세는 입술, 앞으로 낮게 든 곧은 칼."""
    c = Canvas(80, 80)
    big_body(c, [r.replace('Ew', 'bb') for r in HAIR_HEAD], coat_to=66, hy=6, near_hand=False)
    for y in range(20, 26):
        c.span(y, 28, 48, 'g')
    c.span(20, 30, 46, 'Y')
    for y in range(50, 66):
        c.put(31 + (y - 50) // 5, y, 'g')
        c.put(44 - (y - 50) // 6, y, 'q')
    sword(c, 22, 46, 2, 56)
    c.oval([20, 42, 27, 48], 'S')
    return foe(c, WIEG)


DOCK = dict(TANNED, **{
    'b': (59, 42, 34), 'h': (59, 42, 34), 'T': (96, 142, 194), 't': (64, 100, 150),   # 푸른 두건
    'G': (104, 84, 62), 'Y': (132, 108, 80), 'g': (72, 58, 44), 'q': (48, 38, 30), 'K': (176, 140, 60),   # 거친 갈색 코트
    'W': (232, 230, 220), 'V': (96, 142, 194),                                                              # 흰 · 파랑 줄무늬 셔츠
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (48, 38, 32), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'M': (184, 194, 208), 'N': (146, 152, 162), 'u': (78, 54, 40),
})

KERCHIEF_HEAD = [
    '     TTTTTTTT       ',
    '   TTTTTTTTTTT      ',
    '  TTTTTTTTTTTTTt    ',
    '  tttttttttttttt T  ',
    '  SSSSSSSSSShhh TT  ',
    '  SbbbSSSbbbShhh T  ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  bSSSmmmSSssh      ',
    '   bbSSSSSbs        ',
    '    sbbbbss         ',
    '     ssss           ',
]


def dock_coat(c, coat_to):
    for y in range(20, coat_to):
        c.span(y, 27, 33, 'W' if (y // 2) % 2 else 'V')


def dock_blade():
    """부두 칼잡이: 바닷볕에 탄 얼굴, 푸른 두건, 흰 · 파랑 줄무늬 셔츠 위에 거친 갈색 코트, 앞으로 뻗은 휜 칼."""
    c = Canvas(72, 72)
    sh = Shift(c, 4, 8)
    soldier(sh, KERCHIEF_HEAD, coat_to=48, near_hand=False)
    dock_coat(sh, 44)
    sword(sh, 16, 34, -4, 30, curve=0.15)
    sh.oval([14, 31, 21, 37], 'S')
    return foe(c, DOCK)


def dock_boss():
    """현상금 칼잡이(갈대밭 우두머리): 부두 칼잡이를 더 크게 — 큰 휜 칼을 앞으로."""
    c = Canvas(88, 88)
    sh = Shift(c, 4, 8)
    big_body(sh, KERCHIEF_HEAD, coat_to=66, hy=6, near_hand=False)
    for y in range(24, 60):
        sh.span(y, 33, 41, 'W' if (y // 2) % 2 else 'V')
    sword(sh, 21, 44, -4, 38, curve=0.18)
    sword(sh, 21, 45, -4, 39, curve=0.18)
    sh.oval([19, 41, 27, 48], 'S')
    return foe(c, DOCK)


# ───────── E8(15~16장 — 하렌 하류): 자플랜 보병 · 패잔병 우두머리 · 벨류엔 보병 · 벨류엔 군마 · 수송대장 · 베린 · 수달 · 왜가리 · 젊은 집검관 /
#           지킬 것 화덕 · 케이와 사호 ─────────

def spear(c, x, top=2, bottom=64, shaft='u', dark='v', head='N', hi='M'):
    for y in range(top, bottom):
        c.put(x, y, shaft)
        c.put(x + 1, y, dark)
    c.poly([(x - 2, top + 4), (x + 0.5, top - 3), (x + 3, top + 4), (x + 0.5, top + 6)], head)
    c.put(x, top + 1, hi)


def zaflan_infantry():
    """자플랜 보병: 회색 군복 · 철모 · 진홍 깃, 세운 창."""
    c = Canvas()
    soldier(c, HELMET_HEAD, near_hand=False)
    c.span(19, 24, 34, 'r')
    c.span(20, 23, 35, 'r')
    spear(c, 14)
    c.oval([12, 30, 19, 36], 'S')
    return foe(c, ZAFLAN)


WET = dict(FACE, **{
    'h': (44, 32, 28), 'H': (70, 56, 48), 'b': (96, 84, 72), 'z': (150, 112, 96),
    'G': (40, 50, 80), 'Y': (58, 70, 104), 'g': (28, 34, 56), 'q': (18, 22, 38), 'K': (128, 104, 66),
    'c': (102, 102, 98), 'C': (78, 78, 76), 'n': (180, 152, 100), 'W': (178, 176, 168),
    'B': (136, 134, 128), 'R': (102, 102, 98), 'o': (70, 70, 68), 'P': (102, 102, 98), 'p': (78, 78, 76),
    'T': (150, 190, 220), 'u': (110, 80, 58),
})

WET_HEAD = [
    '     hhhhhhhh       ',
    '   hhHHhhhhhhh      ',
    '  hHhhhhhhhhhhh     ',
    '  hhhhhhhhhhhhhh    ',
    '  hShhShhhhShhhh    ',
    '  hSSShSSSSShhhh    ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SzSSSzSSSzSshh    ',
    '  bzSSszSSSzsshh    ',
    '  bbSSmmmSSssh      ',
    '   bbSSSSSbss       ',
    '    sbbbbbss        ',
    '     ssss           ',
]


def deserter_chief():
    """패잔병 우두머리(카르소): 흠뻑 젖은 누더기(바랜 남색 웃옷 · 회색 덧천), 이마에 붙은 젖은 머리, 패인 볼, 완장을 뜯은 자리,
    머리 위로 돌린 돌팔매."""
    c = Canvas(88, 88)
    sh = Shift(c, 4, 8)
    big_body(sh, WET_HEAD, coat_to=60, hy=6, near_hand=False, belt=0)
    for x in range(26, 51):
        sh.put(x, 50, 'n')
        sh.put(x, 51, 'u' if x % 3 else 'n')
    for x in range(26, 51, 3):
        sh.put(x, 60, 'g')
    for x0, y0 in ((30, 30), (40, 40), (28, 52)):
        sh.span(y0, x0, x0 + 6, 'c')
        sh.span(y0 + 1, x0, x0 + 6, 'C')
    sh.span(30, 50, 54, 'W')
    sh.span(31, 50, 54, 'W')
    # 머리 위로 든 팔과 돌팔매 끈
    sh.poly([(22, 26), (28, 26), (24, 8), (18, 8)], 'G')
    sh.poly([(18, 8), (24, 8), (23, 0), (17, 0)], 'S')
    sh.oval([16, -4, 25, 4], 'S')
    for t in range(16):
        sh.put(20 + t, -6 + t // 6, 'n')
        sh.put(20 + t, -4 - t // 5, 'n')
    sh.oval([34, -9, 40, -3], 'C')
    for x, y in ((30, 30), (46, 36), (34, 62), (44, 66)):
        sh.put(x, y, 'T')
    return foe(c, WET)


KETTLE_HEAD = [
    '      IIIIIIII      ',
    '    IjjjIIIIIIII    ',
    '   IjjIIIIIIIIIIi   ',
    'iiiiiiiiiiiiiiiiiiii',
    '  SSSSSSSSSShhhh    ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  SSSSmmmSSSssh     ',
    '   SSSSSSSSss       ',
    '    sSSSSSss        ',
    '     sssss          ',
]

BELLUEN = dict(LEVY, **{'I': (128, 126, 120), 'j': (176, 178, 180), 'i': (86, 86, 94), 'P': (128, 126, 120), 'p': (92, 92, 96)})


def belluen_foot():
    """벨류엔 보병: 챙 넓은 쇠 냄비 투구, 은 깃, 남색 군복, 회색 바지, 뒷손에 작은 둥근 방패(은 테 · 쇠 혹), 앞손에 세운 창."""
    c = Canvas()
    soldier(c, KETTLE_HEAD, far_hand=False, near_hand=False)
    c.span(19, 24, 34, 'M')
    c.oval([34, 26, 48, 42], 'M')
    c.oval([36, 28, 46, 40], 'G')
    c.oval([38, 30, 44, 38], 'Y')
    c.oval([39, 32, 43, 36], 'N')
    spear(c, 14)
    c.oval([12, 30, 19, 36], 'S')
    return foe(c, BELLUEN)


WARHORSE = {'H': (176, 178, 180), 'J': (220, 220, 216), 'h': (126, 128, 134), 'x': (70, 70, 74), 'K': (30, 28, 36),
            'G': (36, 50, 92), 'g': (24, 32, 62), 'M': (184, 194, 208), 'U': (78, 54, 40), 'u': (110, 80, 58), 'n': (180, 152, 100)}


def belluen_horse():
    """벨류엔 군마(짐승): 탄 사람 없이 뒷발로 선 회색 군마 — 얼룩 무늬, 남색 안장 깔개(은 테), 재갈에서 늘어진 끊어진 고삐."""
    c = Canvas(80, 80)
    # 꼬리 · 뒷다리(땅을 딛는다)
    c.poly([(58, 46), (66, 50), (72, 66), (68, 70), (62, 58)], 'x')
    c.poly([(46, 54), (54, 54), (52, 66), (54, 77), (48, 77), (46, 66)], 'h')
    c.poly([(54, 50), (62, 52), (62, 66), (64, 77), (58, 77), (56, 64)], 'H')
    c.span(78, 47, 55, 'x')
    c.span(79, 47, 55, 'x')
    c.span(78, 57, 65, 'x')
    c.span(79, 57, 65, 'x')
    # 몸통: 엉덩이에서 가슴으로 비스듬히 선다
    c.oval([40, 38, 64, 60], 'H')
    c.poly([(24, 20), (40, 18), (60, 40), (56, 58), (42, 56), (24, 36)], 'H')
    c.poly([(26, 20), (38, 19), (46, 28), (30, 28)], 'J')
    c.poly([(44, 50), (60, 46), (58, 58), (44, 58)], 'h')
    # 목 · 머리(왼쪽 위로 들었다)
    c.poly([(16, 4), (26, 2), (34, 18), (28, 28), (20, 22)], 'H')
    c.poly([(18, 4), (24, 3), (26, 12), (20, 14)], 'J')
    c.poly([(2, 10), (8, 2), (18, 0), (22, 8), (14, 16), (6, 18), (2, 16)], 'H')
    c.poly([(0, 12), (6, 11), (7, 18), (2, 18)], 'J')
    c.poly([(15, -1), (17, -7), (20, 1)], 'H')
    c.put(11, 5, 'K')
    c.put(1, 14, 'K')
    # 갈기: 목 뒤를 따라
    c.poly([(22, 0), (28, 2), (36, 18), (32, 22), (26, 8)], 'x')
    # 앞다리: 공중에서 접었다
    c.poly([(26, 30), (32, 30), (24, 40), (26, 48), (20, 49), (18, 40)], 'H')
    c.poly([(32, 34), (38, 36), (32, 44), (34, 52), (28, 53), (26, 44)], 'h')
    c.span(49, 19, 25, 'x')
    c.span(53, 27, 33, 'x')
    for x, y in ((36, 32), (44, 40), (50, 46), (40, 48), (30, 24), (52, 52)):
        c.put(x, y, 'h')
        c.put(x + 1, y, 'J')
    # 안장 깔개(은 테) · 안장
    c.poly([(32, 24), (46, 32), (40, 46), (28, 38)], 'G')
    c.poly([(32, 24), (46, 32), (45, 34), (31, 26)], 'M')
    c.poly([(28, 37), (40, 45), (39, 47), (27, 39)], 'M')
    c.poly([(36, 24), (44, 28), (42, 32), (34, 28)], 'U')
    # 재갈에서 늘어진 끊어진 고삐
    for t in range(16):
        c.put(6 + t // 3, 14 + t, 'u')
    c.put(6, 14, 'n')
    c.put(7, 15, 'n')
    return foe(c, WARHORSE)


CONVOY = dict(OFFICER, **{
    'G': (96, 116, 142), 'Y': (134, 154, 180), 'g': (64, 78, 102), 'q': (44, 54, 72), 'r': (150, 36, 44),
    'P': (96, 116, 142), 'p': (64, 78, 102), 'U': (122, 78, 44), 'K': (176, 140, 60), 'Q': (255, 226, 120), 'T': (160, 206, 236),
})

CONVOY_HEAD = [
    '     iiiiiiiiii     ',
    '    iIIIIIIIIIIi    ',
    '    iIjjIIKKIIIi    ',
    '    iiiiiiiiiiii    ',
    '  iiiiiiiiIIIIi     ',
    '  SSSSSSSSSShhh     ',
    '  SbbSSSSbbbShhhT   ',
    '  SEwSSSSEwSShhhT   ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  SSSmmmmSSssh      ',
    '   SSmSSSSss        ',
    '    sSSSSss         ',
    '     ssss           ',
]


def convoy_chief():
    """수송대장(우두머리): 강철 청색 군복에 진홍 깃, 황동 표 약모, 관자놀이의 땀방울, 「늦었다!」 벌린 입, 가슴의 가죽 끈,
    가죽 장갑에 뚜껑을 연 회중시계(사슬이 허리띠로)."""
    c = Canvas(88, 88)
    sh = Shift(c, 4, 8)
    big_body(sh, CONVOY_HEAD, coat_to=56, hy=5, near_hand=False)
    sh.span(21, 30, 44, 'r')
    sh.span(22, 29, 45, 'r')
    for t in range(24):
        sh.put(30 + t, 24 + t, 'U')
    sh.oval([12, 34, 24, 46], 'K')
    sh.oval([14, 36, 22, 44], 'W')
    sh.put(18, 40, 'q')
    sh.put(18, 38, 'q')
    sh.put(20, 40, 'q')
    sh.poly([(12, 30), (24, 30), (22, 34), (14, 34)], 'K')
    for t in range(10):
        sh.put(20 + t, 44 + t // 2, 'Q' if t % 2 else 'K')
    sh.oval([20, 40, 27, 47], 'U')
    return foe(c, CONVOY)


BERIN = dict(ZAFLAN, **WET)
BERIN.update({'G': (112, 112, 106), 'Y': (140, 140, 134), 'g': (80, 80, 78), 'q': (58, 58, 56), 'r': (120, 60, 56),
              'c': (178, 176, 168), 'C': (120, 110, 104), 'I': (92, 98, 108), 'j': (146, 152, 162), 'i': (60, 64, 74),
              'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 96, 100), 'p': (70, 70, 78), 'u': (128, 94, 60), 'v': (92, 66, 42),
              'M': (184, 194, 208), 'n': (206, 204, 192), 'K': (176, 140, 60)})


def berin():
    """베린(우두머리 · 카르소의 자플랜 낙오병): 젖어 이마에 붙은 머리, 수염 그루, 패인 볼, 해진 회색 웃옷에 바랜 진홍 깃,
    앞팔의 잿빛 완장, 등의 살통, 두 손으로 앞을 겨눈 쇠뇌."""
    c = Canvas(88, 88)
    sh = Shift(c, 4, 8)
    for y in range(22, 42):
        sh.span(y, 50, 56, 'u')
        sh.put(56, y, 'v')
    for x in (51, 53, 55):
        for y in (18, 19, 20, 21):
            sh.put(x, y, 'n')
    big_body(sh, WET_HEAD, coat_to=58, hy=6, far_hand=False, near_hand=False)
    sh.span(22, 30, 44, 'r')
    sh.span(23, 29, 45, 'r')
    sh.span(28, 22, 27, 'c')
    sh.span(29, 22, 27, 'C')
    sh.poly([(2, 40), (44, 37), (44, 42), (2, 43)], 'u')
    sh.span(43, 4, 44, 'v')
    sh.poly([(4, 27), (8, 27), (9, 41), (8, 55), (4, 55), (7, 41)], 'I')
    sh.poly([(4, 27), (5, 27), (6, 41), (5, 55), (4, 55)], 'j')
    for y in range(29, 54):
        sh.put(10 + abs(y - 41) // 4, y, 'n')
    sh.span(39, -2, 34, 'n')
    sh.row(-2, 39, 'MM')
    sh.oval([22, 37, 29, 44], 'S')
    sh.oval([38, 37, 45, 44], 'S')
    return foe(c, BERIN)


OTTER = {'k': (112, 80, 54), 'd': (72, 50, 36), 'l': (176, 146, 108), 'K': (30, 28, 36), 'M': (146, 152, 162), 'm': (92, 98, 108),
         'W': (220, 226, 230)}


def otter():
    """하렌 수달(짐승): 낮고 긴 젖은 몸, 둥근 머리 · 작은 귀, 굵게 가늘어지는 꼬리, 물고 달아나는 물고기 한 마리."""
    c = Canvas(56, 32)
    c.poly([(40, 18), (56, 24), (55, 27), (40, 26)], 'k')
    c.poly([(44, 24), (56, 25), (55, 27), (44, 26)], 'd')
    c.oval([10, 12, 46, 30], 'k')
    c.poly([(12, 13), (44, 14), (46, 18), (14, 17)], 'd')
    c.oval([16, 22, 40, 30], 'l')
    c.oval([2, 8, 18, 24], 'k')
    c.oval([1, 14, 11, 23], 'l')
    c.oval([12, 6, 16, 10], 'd')
    c.put(6, 12, 'K')
    c.put(1, 16, 'K')
    c.poly([(-2, 18), (6, 15), (10, 19), (4, 24)], 'M')
    c.poly([(-2, 18), (4, 16), (2, 20)], 'W')
    c.poly([(6, 15), (10, 13), (10, 23), (6, 22)], 'm')
    for x0 in (12, 22, 32, 38):
        c.span(30, x0, x0 + 4, 'd')
        c.span(31, x0, x0 + 4, 'K')
    for x in range(16, 44, 5):
        c.put(x, 15, 'l')
    return foe(c, OTTER)


HERON = {'G': (146, 154, 166), 'g': (94, 102, 116), 'W': (220, 220, 216), 'w': (180, 182, 184), 'Y': (226, 178, 72), 'K': (30, 28, 36)}


def heron():
    """왜가리(짐승): 잿빛 등, 흰 목에 검은 줄무늬, 뒤로 날리는 검은 댕기, 노란 단검 부리, 움츠린 S자 목, 가는 다리."""
    c = Canvas(64, 64)
    c.oval([20, 22, 54, 40], 'G')
    c.oval([22, 30, 50, 40], 'w')
    c.poly([(48, 26), (62, 34), (52, 38)], 'g')
    for k in range(4):
        c.poly([(28 + k * 6, 26), (34 + k * 6, 25), (32 + k * 6, 34)], 'g')
    pts = [(22 + 6 * math.sin(t / 4), 28 - t) for t in range(14)]
    for x, y in pts:
        c.oval([x - 3, y - 2, x + 3, y + 2], 'W')
    for x, y in pts[2::3]:
        c.put(round(x - 1), round(y), 'K')
    hx, hy = pts[-1]
    c.oval([hx - 5, hy - 6, hx + 5, hy + 2], 'W')
    c.poly([(hx - 4, hy - 2), (hx - 18, hy - 1), (hx - 4, hy)], 'Y')
    c.span(round(hy - 5), round(hx - 3), round(hx + 4), 'K')
    c.poly([(hx + 3, hy - 5), (hx + 14, hy - 4), (hx + 4, hy - 3)], 'K')
    c.put(round(hx - 1), round(hy - 3), 'Y')
    c.put(round(hx), round(hy - 3), 'K')
    with_legs = ((32, 0), (40, 1))
    for x0, d in with_legs:
        for y in range(40, 62):
            c.put(x0 + (1 if 48 < y < 54 else 0) + d, y, 'Y')
        c.row(x0 - 3, 62, 'YYYYYY')
    return foe(c, HERON)


INSPECTOR = dict(LEVY, **{
    'A': (92, 66, 48), 'a': (66, 46, 32), 'h': (52, 44, 42), 'H': (84, 74, 70), 'b': (52, 44, 42),
    'G': (31, 42, 74), 'Y': (52, 66, 108), 'g': (20, 28, 52), 'q': (14, 18, 36),
})

NEAT_HEAD = [
    '     hhhhhhhh       ',
    '   hhHhhhhhhhh      ',
    '  hHhhhhhhhhhhh     ',
    '  hhhShhhhhhhhhh    ',
    '  hSSSSSSSSShhhh    ',
    '  SSSSSSSSSSShhh    ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  SSSSmmmSSSssh     ',
    '   SSSSSSSSss       ',
    '    sSSSSSss        ',
    '     sssss          ',
]


def inspector():
    """젊은 집검관(우두머리 · 벨류엔 마법청): 단정히 깎은 짙은 머리, 굳은 입, 목까지 세운 은 깃, 몸에 맞춘 짙은 남색 코트,
    가죽 어깨받이, 은 소맷단, 가슴에 줄로 건 은 호루라기, 앞으로 비스듬히 든 곧은 칼."""
    c = Canvas(88, 88)
    sh = Shift(c, 4, 8)
    big_body(sh, NEAT_HEAD, coat_to=64, hy=6, near_hand=False)
    for y in range(20, 25):
        sh.span(y, 31, 43, 'M' if y in (20, 24) else 'G')
    for x0 in (24, 46):
        sh.oval([x0, 22, x0 + 9, 28], 'A')
        sh.span(27, x0, x0 + 9, 'a')
    for y in range(26, 64):
        sh.put(37, y, 'g')
    for t in range(6):
        sh.put(34 - t // 2, 26 + t, 'M')
    sh.oval([30, 31, 34, 34], 'M')
    sh.span(41, 22, 27, 'M')
    sh.span(47, 50, 54, 'M')
    sword(sh, 22, 44, 2, 22)
    sh.oval([20, 41, 27, 48], 'S')
    return foe(c, INSPECTOR)


HEARTH = {'C': (170, 104, 70), 'c': (118, 70, 48), 'L': (206, 146, 102), 'u': (128, 94, 60), 'v': (88, 62, 40),
          'n': (180, 152, 100), 'o': (250, 160, 56), 'O': (255, 226, 120), 'r': (206, 60, 52), 'x': (40, 24, 20),
          'W': (226, 216, 196), 'w': (178, 162, 136), 'R': (206, 60, 52), 'Y': (226, 178, 72)}


def hearth():
    """화덕 노인의 화덕(지킬 것): 지게에 얹은 둥근 흙 화덕 — 앞(왼쪽) 아궁이에서 숯불이 빛나고, 위에 닭 한 마리가 앉았다."""
    out = []
    for glow in (0, 1):
        c = Canvas(80, 56)
        for x0 in (50, 62):
            for t in range(54):
                c.put(x0 + t // 9, 2 + t, 'u')
                c.put(x0 + 1 + t // 9, 2 + t, 'v')
        for y in (16, 30, 44):
            c.span(y, 50, 70, 'n')
        c.oval([8, 16, 64, 56], 'c')
        c.oval([10, 16, 58, 52], 'C')
        c.oval([14, 18, 40, 36], 'L')
        for y in (28, 40):
            c.span(y, 12, 60, 'c')
        c.oval([12, 34, 32, 50], 'x')
        c.oval([14, 38, 30, 50], 'o' if glow == 0 else 'O')
        c.oval([17, 42, 27, 50], 'O' if glow == 0 else 'o')
        c.put(19, 46, 'r')
        c.put(24, 45, 'r')
        # 닭
        c.oval([24, 2, 46, 16], 'W')
        c.oval([26, 9, 44, 16], 'w')
        c.oval([20, 0, 30, 9], 'W')
        c.poly([(18, 4), (14, 5), (18, 6)], 'Y')
        c.poly([(22, -2), (24, -4), (26, -2), (25, 1)], 'R')
        c.put(21, 3, 'x')
        c.poly([(44, 4), (50, 0), (48, 8)], 'w')
        out.append(outline(c.image(HEARTH)))
    return out


KEI = dict(TANNED, **{
    'h': (30, 28, 36), 'b': (66, 58, 52), 'U': (122, 78, 44),
    'F': (178, 168, 142), 'f': (136, 126, 106), 'G': (130, 114, 94), 'g': (96, 84, 70), 'P': (104, 92, 76), 'p': (80, 70, 58),
    'X': (228, 216, 214), 'x': (196, 180, 186), 'K': (30, 28, 36), 'R': (178, 168, 142), 'r': (136, 126, 106), 'M': (200, 208, 220),
    'B': (78, 54, 40), 'o': (52, 36, 28),
})


def kei_saho():
    """케이와 사호(지킬 것): 드란 들것꾼 케이(가죽 머리띠 · 털 어깨걸이)가 왼쪽으로 걷고, 등에 키 크고 마른 사호를 뒤로 향하게 업었다
    — 사호의 긴 다리가 앞으로 늘어지고, 눈을 덮은 검은 앞머리, 누더기 저고리의 은빛 동그라미."""
    c = Canvas(80, 56)
    # 케이 다리(걷는다)
    c.poly([(18, 38), (24, 38), (20, 52), (14, 52)], 'P')
    c.poly([(26, 38), (32, 38), (34, 52), (28, 52)], 'p')
    c.span(53, 12, 20, 'B')
    c.span(54, 12, 20, 'o')
    c.span(53, 28, 36, 'B')
    c.span(54, 28, 36, 'o')
    # 케이 몸 · 털 어깨걸이 · 머리
    c.poly([(16, 18), (34, 18), (36, 40), (16, 40)], 'G')
    c.poly([(16, 18), (20, 18), (20, 40), (16, 40)], 'g')
    c.oval([12, 14, 40, 26], 'F')
    for x in range(14, 40, 3):
        c.put(x, 25, 'f')
    c.oval([14, 2, 30, 18], 'S')
    c.oval([24, 4, 30, 17], 's')
    c.span(6, 14, 30, 'U')
    c.span(7, 14, 30, 'U')
    c.poly([(14, 1), (30, 1), (30, 6), (14, 6)], 'h')
    c.put(18, 10, 'K')
    c.row(16, 14, 'bb')
    c.oval([10, 26, 17, 33], 'S')
    # 등에 업힌 사호(뒤로 — 오른쪽을 본다): 앉은 몸, 앞으로 늘어진 긴 다리
    c.poly([(36, 14), (56, 14), (58, 34), (38, 34)], 'R')
    c.poly([(36, 14), (40, 14), (40, 34), (38, 34)], 'r')
    c.oval([44, 20, 50, 26], 'M')
    c.oval([46, 22, 48, 24], 'R')
    c.poly([(48, 30), (74, 32), (76, 38), (50, 38)], 'R')
    c.poly([(60, 36), (66, 36), (68, 50), (62, 50)], 'X')
    c.poly([(70, 36), (76, 36), (78, 50), (72, 50)], 'x')
    c.span(51, 60, 68, 'K')
    c.span(51, 70, 78, 'K')
    c.oval([40, -2, 58, 16], 'X')
    c.oval([42, -2, 60, 10], 'h')
    for x in range(44, 60, 2):
        c.span(10, x, x, 'h')
        c.put(x + 1, 11, 'h')
    c.oval([58, 22, 64, 28], 'X')
    return outline(c.image(KEI))


# ───────── E9(17~19장 — 로엔 서쪽 · 아르베인): 노마 삼형제 · 노엘 · 비앙카 · 파스칼 · 메뚜기 떼 · 갈매기 떼 / 지킬 것 문서 뭉치 · 아르베인 관문 ─────────

NOMA = dict(FACE, **{
    'h': (46, 40, 38), 'H': (80, 72, 66), 'b': (66, 58, 52), 'x': (200, 140, 128),
    'G': (126, 132, 142), 'Y': (164, 170, 180), 'g': (86, 92, 104), 'q': (62, 66, 76), 'K': (206, 168, 76),   # 강철 회색 상의 · 놋쇠 단추
    'r': (150, 36, 44), 'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (66, 66, 74), 'p': (46, 46, 52),
    'M': (184, 194, 208), 'N': (146, 152, 162), 'u': (78, 54, 40), 'v': (110, 80, 58), 'n': (206, 204, 192),
    'U': (128, 94, 60), 'X': (42, 46, 58), 'f': (186, 126, 96), 'T': (160, 114, 84),
})

NOMA_HEAD = [
    '     hhhhhhhhh      ',
    '   hhhhhhhhhhhh     ',
    '  hhhhhhhhhhhhhh    ',
    '  hhhhhhhhhhhhhh    ',
    '  hSSSSSSSSShhhh    ',
    '  SSSSSSSSSSShhh    ',
    '  SbbbSSSbbbShhh    ',
    '  SEwSSSSEwSShhh    ',
    '  SSSSSzSSSSSshh    ',
    '  SSSSszSSSSsshh    ',
    '  SSSSSSSSSSssh     ',
    '  SSSmmmmSSss       ',
    '   SSSSSSSSs        ',
    '    sSSSSss         ',
    '     ssss           ',
]


def noma_coat(c, buttons, coat_to):
    """노마 가문 상의: 각지게 재단한 강철 회색, 진홍 깃, 왼 가슴(화면 오른쪽 — 뒤집으면 왼쪽)의 놋쇠 단추 순번."""
    c.span(21, 30, 44, 'r')
    c.span(22, 29, 45, 'r')
    c.span(23, 30, 44, 'r')
    for k in range(buttons):
        c.row(42, 28 + k * 4, 'KK')
    for y in range(24, coat_to):
        c.put(37, y, 'g')
    c.span(coat_to - 1, 26, 50, 'q')


def han_noma():
    """한 노마(장남): 짧게 친 평평한 머리, 각진 턱, 왼쪽 눈썹 끝을 가로지른 흉, 굳게 다문 입, 단추 하나, 빼 든 장검. 셋 가운데 가장 크다."""
    c = Canvas(88, 88)
    sh = Shift(c, 4, 4)
    head = [r.replace('mmmm', 'mmmm') for r in NOMA_HEAD]
    big_body(sh, head, coat_to=62, hy=4, near_hand=False)
    for y in range(62, 76):
        pass
    noma_coat(sh, 1, 62)
    sh.put(27 + 2, 4 + 5, 'x')
    sh.put(27 + 3, 4 + 6, 'x')
    sh.put(27 + 2, 4 + 7, 'x')
    sword(sh, 22, 44, 2, 6)
    sh.oval([20, 40, 27, 47], 'S')
    return foe(c, NOMA)


def i_noma():
    """이 노마(차남): 형과 엇비슷한 얼굴(흉 없음), 더 마르고 목이 길다, 셈하느라 벌린 입, 단추 둘, 공방제 연발 쇠뇌(살 다섯 든 나무 상자), 등의 살통."""
    c = Canvas(88, 88)
    sh = Shift(c, 6, 8)
    for y in range(20, 42):
        sh.span(y, 48, 54, 'U')
        sh.put(54, y, 'u')
    for x in (49, 51, 53):
        for y in (16, 17, 18, 19):
            sh.put(x, y, 'n')
    head = [r.replace('mmmm', 'mXXm') for r in NOMA_HEAD]
    big_body(sh, head, coat_to=60, hy=2, far_hand=False, near_hand=False)
    noma_coat(sh, 2, 60)
    sh.poly([(2, 38), (42, 36), (42, 41), (2, 42)], 'U')
    sh.span(42, 4, 42, 'u')
    sh.poly([(12, 28), (28, 28), (28, 36), (12, 36)], 'U')
    sh.span(28, 12, 28, 'u')
    for x in range(14, 28, 3):
        sh.put(x, 26, 'n')
        sh.put(x, 27, 'n')
    sh.poly([(2, 30), (5, 30), (6, 40), (5, 50), (2, 50), (4, 40)], 'N')
    sh.span(39, -2, 30, 'n')
    sh.oval([20, 37, 27, 44], 'S')
    sh.oval([36, 37, 43, 44], 'S')
    return foe(c, NOMA)


def yo_noma():
    """요 노마(막내, 열여덟쯤): 형들보다 머리 하나 작다 — 뻗친 머리, 볼의 주근깨, 단추 셋, 빼 든 단검, 짝짝이 장화(앞발은 경비대의 검은 장화)."""
    c = Canvas(88, 88)
    sh = Shift(c, 14, 24)
    head = [r.replace('SEwSSSSEwSS', 'SEwSSSSEwSS') for r in NOMA_HEAD]
    head[0] = '   h hhhhhhhh h     '
    head[10] = '  SfSfSSSSfSssh     '
    soldier(sh, head, coat_to=46, near_hand=False)
    sh.span(19, 24, 34, 'r')
    sh.span(20, 23, 35, 'r')
    for k in range(3):
        sh.row(34, 23 + k * 4, 'KK')
    for y in range(56, 63):
        sh.span(y, 22, 28, 'X')
    sh.span(58, 22, 28, 'N')
    for x0 in (22, 33):
        sh.poly([(x0, 44), (x0 + 3, 44), (x0 + 3, 50), (x0, 50)], 'u')
    sword(sh, 16, 34, 4, 36, guard='u', grip='u')
    sh.oval([14, 31, 21, 37], 'S')
    return foe(c, NOMA)


NOEL = dict(FACE, **{
    'h': (128, 106, 84), 'H': (160, 136, 110), 'b': (128, 106, 84), 'S': (232, 214, 200), 's': (200, 182, 170), 'z': (176, 150, 140),
    'u': (150, 112, 112), 'm': (170, 120, 116),
    'G': (118, 120, 124), 'Y': (152, 154, 158), 'g': (84, 86, 92), 'q': (62, 64, 70), 'K': (96, 84, 70),
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (52, 36, 28), 'P': (96, 84, 70), 'p': (72, 62, 52),
    'Q': (214, 190, 110), 'A': (200, 220, 240), 'a': (170, 196, 224),
})

NOEL_HEAD = [
    '     hhhhhhhh       ',
    '   hhHHhhhhhhh      ',
    '  hHHhhhhhhhhhh     ',
    '  hhhhhhhhhhhhhh    ',
    '  hhSSSSSShhhhhh    ',
    '  hSSSSSSSShhhhh    ',
    '  hSbbSSSbbShhhh    ',
    '  hEwSSSSEwShhhh    ',
    '  huuSSSSuuShhhh    ',
    '  hSSSSzSSSShhhh    ',
    '  hSSSSzSSSshhhh    ',
    '  hSSSmmSSssHhhh    ',
    '  hhSSSSSSs hhhh    ',
    '  hh sSSSs   hhh    ',
    '  hh  ss      hh    ',
]


def noel():
    """노엘(우두머리 · 벨류엔 회수과 결계형 술사): 어깨에 닿는 바랜 갈색 머리, 창백하고 마른 얼굴, 눈 밑 그늘, 얕은 숨에 벌어진 입,
    무릎까지 오는 회색 여행 외투(목 뒤로 젖힌 두건), 앞으로 편 누런 손바닥과 그 앞의 옅은 결계 막 — 둘째 칸은 막이 일렁인다."""
    out = []
    for f in (0, 1):
        c = Canvas(88, 88)
        sh = Shift(c, 4, 8)
        big_body(sh, NOEL_HEAD, coat_to=66, hy=4, near_hand=False)
        for y in range(19, 25):
            sh.span(y, 28, 48, 'g')
        sh.span(19, 30, 46, 'Y')
        for y in range(50, 66):
            sh.put(31 + (y - 50) // 5, y, 'g')
        sh.poly([(22, 26), (27, 26), (14, 36), (10, 34)], 'G')
        sh.oval([4, 30, 13, 39], 'Q')
        sh.row(3, 32, 'QQ')
        sh.row(3, 35, 'QQ')
        for y in range(10, 66):
            w = 3 + round(2 * math.sin(y / 6 + f * 2))
            for x in range(-1 + (f % 2), -1 + w):
                if (x + y) % 2 == 0:
                    sh.put(x, y, 'A' if y % 5 else 'a')
        out.append(foe(c, NOEL))
    return out


BIANCA = dict(FACE, **{
    'h': (30, 28, 36), 'H': (60, 56, 70), 'b': (30, 28, 36), 'E': (120, 140, 160),
    'G': (36, 50, 92), 'Y': (58, 76, 128), 'g': (24, 32, 62), 'q': (16, 20, 40), 'K': (184, 194, 208),
    'A': (122, 78, 44), 'a': (88, 56, 32), 'W': (236, 236, 232), 'w2': (0, 0, 0),
    'B': (78, 54, 40), 'R': (110, 80, 58), 'o': (40, 30, 26), 'P': (36, 50, 92), 'p': (24, 32, 62),
    'M': (184, 194, 208), 'N': (146, 152, 162), 'u': (40, 30, 26), 'V': (92, 98, 108),
})
BIANCA.pop('w2')

BIANCA_HEAD = [
    '     hhhhhhhh       ',
    '   hhHHhhhhhhh      ',
    '  hHhhhhhhhhhhh     ',
    '  hhhhhhhhhhhhhh    ',
    '  hSSSSSSSShhhhh    ',
    '  SSSSSSSSSShhhhh   ',
    '  SbbbSSSbbbShhhhh  ',
    '  SEwSSSSEwSShhhhhh ',
    '  SSSSSzSSSSShh  hh ',
    '  SSSSszSSSSsh      ',
    '  SSSSSSSSSSs       ',
    '  SSSmmmSSSs        ',
    '   SSSSSSSs         ',
    '    sSSSSs          ',
    '     ssss           ',
]


def bianca():
    """비앙카 세렌(특무 집검관): 몸에 맞춘 남색 코트(가운데 여밈선), 가죽 어깨 갑주와 가슴 갑주, 가슴의 작은 은 문장, 소매 끝 은색 선 두 줄,
    흰 장갑, 목덜미에서 짧게 묶은 검은 머리, 곧은 실용 장검 — 꼿꼿이 섰다."""
    c = Canvas(88, 88)
    sh = Shift(c, 4, 6)
    big_body(sh, BIANCA_HEAD, coat_to=64, hy=4, near_hand=False, far_hand=False)
    for x0 in (24, 46):
        sh.oval([x0, 22, x0 + 9, 28], 'A')
        sh.span(27, x0, x0 + 9, 'a')
    sh.poly([(30, 26), (44, 26), (44, 38), (30, 38)], 'A')
    sh.span(38, 30, 44, 'a')
    sh.oval([39, 29, 42, 32], 'K')
    for y in range(24, 64):
        sh.put(37, y, 'g')
    for yy in (38, 40):
        sh.span(yy, 22, 27, 'K')
        sh.span(yy + 6, 50, 54, 'K')
    sh.oval([50, 48, 55, 54], 'W')
    sword(sh, 22, 44, 2, 10, guard='V')
    sh.oval([20, 41, 27, 48], 'W')
    return foe(c, BIANCA)


PASCAL = dict(RIDER, **{
    'h': (120, 78, 50), 'b': (120, 78, 50), 'G': (118, 120, 124), 'Y': (152, 154, 158), 'g': (84, 86, 92), 'q': (62, 64, 70),
    'N2': (0, 0, 0), 'C': (36, 50, 92), 'c': (184, 194, 208), 'W': (236, 230, 210), 'U': (128, 94, 60), 'V': (92, 66, 42),
})
PASCAL.pop('N2')


def pascal():
    """파스칼(우두머리 · 회수과 서기): 갈색 말 위에서 회색 외투 속 나무 상자(소문 카드)를 끌어안았다 — 헝클어진 밤색 머리, 놀라 벌린 입,
    남색 안장 깔개(은 테), 손에서 미끄러져 늘어진 고삐, 뒤로 날리는 카드 두 장. 둘째 칸은 카드가 더 날린다."""
    out = []
    for f in (0, 1):
        c = Canvas(88, 88)
        sh = Shift(c, 4, 14)
        for x0, dk in ((52, True), (26, True), (60, False), (32, False)):
            sh.poly([(x0, 52), (x0 + 5, 52), (x0 + 5 + (3 if f and not dk else 0), 70), (x0 + (3 if f and not dk else 0), 70)], 'd' if dk else 'H')
            sh.span(71, x0 - 1, x0 + 6, 'x')
            sh.span(72, x0 - 1, x0 + 6, 'x')
        sh.oval([22, 36, 68, 58], 'H')
        sh.oval([26, 48, 64, 58], 'd')
        sh.poly([(14, 20), (26, 28), (32, 42), (22, 46), (12, 32)], 'H')
        sh.poly([(4, 20), (16, 16), (22, 24), (14, 32), (2, 30)], 'H')
        sh.poly([(0, 26), (8, 24), (8, 31), (1, 32)], 'J')
        sh.put(10, 21, 'x')
        sh.poly([(14, 16), (16, 11), (19, 17)], 'H')
        sh.poly([(16, 16), (24, 24), (30, 36), (26, 38), (20, 26)], 'x')
        sh.poly([(66, 40), (74, 44), (76, 60), (70, 58)], 'x')
        sh.poly([(34, 34), (58, 34), (58, 46), (34, 46)], 'C')
        sh.span(34, 34, 58, 'c')
        sh.span(46, 34, 58, 'c')
        # 기수: 회색 외투 · 끌어안은 나무 상자
        sh.poly([(36, 12), (52, 12), (54, 38), (36, 38)], 'G')
        sh.poly([(36, 12), (40, 12), (40, 38), (36, 38)], 'Y')
        sh.poly([(48, 12), (52, 12), (54, 38), (50, 38)], 'g')
        sh.poly([(34, 22), (48, 22), (48, 34), (34, 34)], 'U')
        sh.span(22, 34, 48, 'V')
        sh.span(28, 34, 48, 'V')
        sh.oval([32, 26, 38, 32], 'S')
        sh.oval([38, 0, 50, 12], 'S')
        sh.oval([45, 1, 50, 12], 's')
        sh.row(40, 5, 'Ew')
        sh.row(41, 9, 'K')
        sh.poly([(36, -1), (44, -4), (52, -1), (52, 4), (46, 2), (40, 3), (36, 6)], 'h')
        for t in range(14):
            sh.put(14 + t, 24 + t // 2, 'U')
        for k, (x, y) in enumerate(((60, 4), (68, -2)) if f == 0 else ((64, 0), (74, -8))):
            sh.poly([(x, y), (x + 6, y + 1), (x + 5, y + 8), (x - 1, y + 7)], 'W')
            sh.put(x + 2, y + 3, 'V')
        out.append(foe(c, PASCAL))
    return out


LOCUST = {'G': (172, 184, 70), 'g': (110, 124, 46), 'W': (222, 224, 150), 'Y': (222, 188, 102), 'y': (168, 128, 62), 'K': (30, 34, 20)}


def locust(c, x, y, s, wings):
    """메뚜기 한 마리(왼쪽을 본다): 몸 · 머리 · 더듬이 · 접은 뒷다리, wings 면 펼친 날개."""
    c.oval([x, y, x + 8 * s, y + 3 * s], 'G')
    c.oval([x - 2 * s, y - s, x + 2 * s, y + 2.5 * s], 'G')
    c.put(round(x - s), round(y), 'K')
    c.put(round(x - 2 * s), round(y - 2 * s), 'g')
    c.put(round(x - 3 * s), round(y - 3 * s), 'g')
    c.poly([(x + 3 * s, y + 2 * s), (x + 7 * s, y - 2 * s), (x + 9 * s, y + 3 * s)], 'g')
    if wings:
        c.poly([(x + 2 * s, y), (x + 6 * s, y - 4 * s), (x + 9 * s, y - 1 * s)], 'W')


def locusts():
    """메뚜기 떼(짐승): 황록색 메뚜기 구름 — 앞쪽 큰 메뚜기 둘과 뒤의 작은 메뚜기들, 사이사이 뜯긴 밀 이삭 조각. 둘째 칸은 날갯짓."""
    out = []
    for f in (0, 1):
        rnd = __import__('random').Random(1201)
        c = Canvas(80, 56)
        for _ in range(26):
            x, y = rnd.uniform(4, 72), rnd.uniform(4, 50)
            locust(c, x, y, 1, (f + int(x)) % 2 == 0)
        for _ in range(10):
            x, y = rnd.uniform(4, 74), rnd.uniform(6, 52)
            c.row(round(x), round(y), 'Yy')
            c.put(round(x) + 1, round(y) - 1, 'Y')
        locust(c, 14, 30 + f, 2, f == 0)
        locust(c, 44, 18 - f, 2, f == 1)
        out.append(ImageOps.mirror(outline(c.image(LOCUST))))
    return out


GULL = {'W': (220, 220, 216), 'w': (180, 182, 184), 'G': (146, 154, 166), 'g': (94, 102, 116), 'K': (30, 28, 36), 'Y': (226, 178, 72),
        'F': (176, 146, 108), 'f': (112, 80, 54)}


def gull(c, x, y, up, fish=False):
    """갈매기 한 마리(왼쪽을 본다): 흰 몸, 회색 날개와 검은 날개 끝, 노란 부리. up 이면 날개를 들었다."""
    c.oval([x, y, x + 16, y + 8], 'W')
    c.oval([x + 4, y + 4, x + 16, y + 8], 'w')
    c.oval([x - 4, y - 3, x + 4, y + 4], 'W')
    c.poly([(x - 4, y), (x - 10, y + 1), (x - 4, y + 2)], 'Y')
    c.put(x - 1, y - 1, 'K')
    c.poly([(x + 16, y + 2), (x + 22, y), (x + 20, y + 6)], 'W')
    if up:
        c.poly([(x + 4, y + 2), (x + 10, y - 12), (x + 16, y - 10), (x + 12, y + 2)], 'G')
        c.poly([(x + 10, y - 12), (x + 16, y - 10), (x + 14, y - 7)], 'K')
    else:
        c.poly([(x + 4, y + 2), (x + 20, y + 4), (x + 24, y + 12), (x + 8, y + 7)], 'G')
        c.poly([(x + 20, y + 4), (x + 24, y + 12), (x + 20, y + 10)], 'K')
    if fish:
        c.poly([(x - 10, y + 2), (x - 20, y + 4), (x - 22, y + 1), (x - 20, y + 7), (x - 10, y + 5)], 'F')
        c.span(y + 4, x - 19, x - 11, 'f')


def gulls():
    """갈매기 떼(짐승): 날개를 든 놈, 내린 놈, 앞에서 마른 생선을 문 놈. 둘째 칸은 날개가 바뀐다."""
    out = []
    for f in (0, 1):
        c = Canvas(80, 56)
        gull(c, 12, 12, f == 0)
        gull(c, 50, 8, f == 1)
        gull(c, 34, 38, f == 0, fish=True)
        out.append(ImageOps.mirror(outline(c.image(GULL))))
    return out


DOCS = {'F': (156, 130, 72), 'f': (110, 92, 52), 'G': (118, 120, 124), 'g': (84, 86, 92), 'M': (160, 150, 140), 'm': (120, 110, 104),
        'N': (36, 50, 92), 'n': (24, 32, 62), 'R': (180, 152, 100), 'u': (130, 114, 94), 'v': (94, 80, 66), 'S': (110, 96, 82),
        'T': (150, 180, 214), 'K': (66, 62, 60)}


def documents():
    """문서 뭉치(지킬 것): 「사람 지붕」 — 지팡이 둘에 회색 외투 · 털가죽 · 남색 망토를 겹쳐 덮었다. 그 밑 납작한 돌 위에 기름천으로 싸서
    새끼줄로 묶은 종이 뭉치. 비가 오고 처마 끝마다 빗물이 떨어진다 — 둘째 칸은 빗방울 자리가 바뀐다."""
    out = []
    for f in (0, 1):
        c = Canvas(80, 56)
        c.poly([(10, 46), (70, 46), (74, 54), (6, 54)], 'S')
        c.span(46, 10, 70, 'M')
        c.poly([(22, 32), (58, 32), (60, 46), (20, 46)], 'F')
        c.poly([(22, 32), (58, 32), (58, 35), (22, 35)], 'R')
        c.span(44, 20, 60, 'f')
        for x in (32, 46):
            for y in range(32, 46):
                c.put(x, y, 'R')
        c.span(39, 22, 58, 'R')
        for x0 in (8, 70):
            for y in range(10, 54):
                c.put(x0, y, 'u')
                c.put(x0 + 1, y, 'v')
        c.poly([(2, 20), (36, 4), (40, 12), (6, 26)], 'G')
        c.poly([(28, 8), (56, 6), (60, 16), (30, 16)], 'M')
        for x in range(30, 58, 3):
            c.put(x, 15, 'm')
        c.poly([(42, 10), (78, 18), (76, 26), (44, 18)], 'N')
        c.poly([(44, 16), (76, 24), (76, 26), (44, 18)], 'n')
        c.poly([(2, 20), (36, 4), (36, 7), (3, 23)], 'g')
        for x, y in ((4, 28), (40, 20), (76, 30), (22, 14)):
            c.put(x, y + 2 * f, 'T')
            c.put(x, y + 3 + 2 * f, 'T')
        out.append(outline(c.image(DOCS)))
    return out


GATE = {'R': (160, 150, 140), 'r': (120, 110, 104), 'B': (112, 138, 168), 'b': (78, 98, 128), 'L': (156, 178, 200),
        'w': (128, 94, 60), 'v': (88, 62, 40), 'i': (70, 62, 52), 'K': (42, 46, 58), 'x': (30, 28, 36),
        'W': (226, 216, 196), 'Y': (226, 178, 72), 'E': (206, 60, 52), 'S': (234, 200, 176), 'H': (232, 228, 220), 'c': (178, 162, 136)}


def hen(c, x, y, peck):
    c.oval([x, y, x + 9, y + 6], 'W')
    c.oval([x + 3, y + 3, x + 9, y + 6], 'c')
    hy = y + (3 if peck else -3)
    c.oval([x - 3, hy, x + 2, hy + 4], 'W')
    c.put(x - 4, hy + 2, 'Y')
    c.put(x - 1, hy - 1, 'E')
    c.put(x - 2, hy + 1, 'x')
    c.poly([(x + 9, y + 1), (x + 12, y - 2), (x + 11, y + 3)], 'W')
    c.put(x + 3, y + 7, 'Y')
    c.put(x + 6, y + 7, 'Y')


def arbein_gate():
    """아르베인 국경 관문(지킬 것): 지붕이 꺼진 낡은 문루(돌 기둥 위 바랜 청색 회벽, 벽의 칼자국), 왼쪽으로 활짝 열린 두꺼운 문짝(쇠띠),
    문 앞의 닭 셋, 왼쪽 끝에 날 없는 창 자루를 든 작은 할머니(바랜 청색 숄 · 흰 머리). 둘째 칸은 닭이 모이를 쫀다."""
    out = []
    for f in (0, 1):
        c = Canvas(80, 56)
        for x0 in (32, 70):
            c.poly([(x0, 20), (x0 + 8, 20), (x0 + 8, 54), (x0, 54)], 'R')
            c.poly([(x0 + 6, 20), (x0 + 8, 20), (x0 + 8, 54), (x0 + 6, 54)], 'r')
            for y in range(24, 54, 6):
                c.span(y, x0, x0 + 8, 'r')
        c.poly([(30, 8), (80, 6), (80, 22), (30, 22)], 'B')
        c.poly([(30, 8), (80, 6), (80, 9), (30, 11)], 'L')
        c.span(21, 30, 80, 'b')
        c.poly([(28, 8), (44, 2), (52, 7), (62, 0), (80, 4), (80, 7), (30, 10)], 'i')
        for x in range(32, 80, 6):
            c.put(x, 3 + (x % 4), 'v')
        for x, y in ((50, 12), (54, 14), (66, 13)):
            c.put(x, y, 'b')
            c.put(x + 1, y + 1, 'b')
        c.poly([(40, 22), (70, 22), (70, 54), (40, 54)], 'x')
        c.poly([(16, 24), (40, 22), (40, 54), (16, 52)], 'w')
        for x in range(18, 40, 5):
            c.poly([(x, 24), (x + 1, 24), (x + 1, 52), (x, 52)], 'v')
        for y in (30, 46):
            c.span(y, 16, 40, 'K')
        for x, y, peck in ((44, 46, f == 0), (56, 48, f == 1), (66, 45, f == 0)):
            hen(c, x, y, peck)
        # 할머니와 날 없는 창 자루
        for y in range(16, 56):
            c.put(4, y, 'w')
        c.oval([5, 28, 14, 36], 'H')
        c.oval([6, 30, 12, 36], 'S')
        c.put(8, 32, 'x')
        c.poly([(4, 36), (14, 36), (15, 54), (3, 54)], 'B')
        c.poly([(4, 36), (14, 36), (14, 40), (4, 40)], 'L')
        c.oval([2, 40, 6, 44], 'S')
        out.append(outline(c.image(GATE)))
    return out


# (그림 함수, 파일, 팔레트, 숨 쉴 때 내려가는 윗몸의 끝 줄)
SPRITES = [
    (kelly, 'party/kelly_battle.png', 52),
    (kelly_free, 'party/kelly_free_battle.png', 52),
    (bart, 'party/bart_battle.png', 46),
    (nika, 'party/nika_battle.png', 53),
    (obel, 'party/obel_battle.png', 54),
    (rin, 'party/rin_battle.png', 53),
    (gosh, 'party/gosh_battle.png', 45),
    (yuan, 'party/yuan_battle.png', 52),
    (gosh_wolf, 'party/gosh_wolf_battle.png', 46),
    (gavril, 'party/gavril_battle.png', 47),
    (horn, 'party/horn_battle.png', 45),
    # 적 — E1
    (wild_dog, 'enemy/wild_dog.png', 26),
    (dog_leader, 'enemy/dog_leader.png', 26),
    (ruin_bandit, 'enemy/ruin_bandit.png', 44),
    (bandit_boss, 'enemy/bandit_boss.png', 44),
    (crossbow_cart, 'enemy/crossbow_cart.png', 28),
    # 적 — E2
    (wolf, 'enemy/wolf.png', 30),
    (wolf_leader, 'enemy/wolf_leader.png', 32),
    (marauder, 'enemy/marauder.png', 46),
    (battle_mage, 'enemy/battle_mage.png', 40),
    (wisp, 'enemy/wisp.png', 0),
    (seogi, 'summon/seogi.png', 40),
    (eye, 'summon/eye.png', 0),
    (gulim, 'summon/gulim.png', 30),
    (ttuksae, 'summon/ttuksae.png', 42),
    (soemeogi, 'summon/soemeogi.png', 26),
    (exoskeleton, 'enemy/exoskeleton.png', 104),
    # 적 — E3
    (zaflan_crossbow, 'enemy/zaflan_crossbow.png', 46),
    (casino_guard, 'enemy/casino_guard.png', 46),
    (collector, 'enemy/collector.png', 50),
    (collector_chief, 'enemy/collector_chief.png', 68),
    (boar, 'enemy/boar.png', 34),
    (crow, 'enemy/crow.png', 24),
    (rat, 'enemy/rat.png', 18),
    (paperworm, 'enemy/paperworm.png', 26),
    (paperworm_summon, 'summon/paperworm.png', 32),
    (isak_halmi, 'enemy/isak_halmi.png', 22),
    (refugee_cart, 'escort/refugee_cart.png', 30),
    (mill_cart, 'escort/mill_cart.png', 30),
    # 적 — E4
    (ferry_thug, 'enemy/ferry_thug.png', 46),
    (hook_boatman, 'enemy/hook_boatman.png', 58),
    (leech_swarm, 'enemy/leech_swarm.png', 24),
    (water_snake, 'enemy/water_snake.png', 44),
    (swamp_turtle, 'enemy/swamp_turtle.png', 34),
    (levy_crossbow, 'enemy/levy_crossbow.png', 46),
    (levy_captain, 'enemy/levy_captain.png', 64),
    (scale_cart, 'enemy/scale_cart.png', 76),
    # 적 — E5
    (sick_wolf, 'enemy/sick_wolf.png', 30),
    (sick_boar, 'enemy/sick_boar.png', 34),
    (hound, 'enemy/hound.png', 24),
    (survey_crossbow, 'enemy/survey_crossbow.png', 46),
    (grey_coat, 'enemy/grey_coat.png', 58),
    (survey_chief, 'enemy/survey_chief.png', 64),
    (survey_exo, 'enemy/survey_exo.png', 104),
    # 적 — E6
    (herd_dog, 'enemy/herd_dog.png', 24),
    (billy_goat, 'enemy/billy_goat.png', 26),
    (ibex, 'enemy/ibex.png', 30),
    (lynx, 'enemy/lynx.png', 22),
    (crow_flock, 'enemy/crow_flock.png', 40),
    (deserter, 'enemy/deserter.png', 46),
    (deserter_xbow, 'enemy/deserter_xbow.png', 46),
    (navy_coat, 'enemy/navy_coat.png', 74),
    # 적 — E7
    (levy_soldier, 'enemy/levy_soldier.png', 46),
    (porter_club, 'enemy/porter_club.png', 46),
    (levy_rider, 'enemy/levy_rider.png', 40),
    (levy_officer, 'enemy/levy_officer.png', 60),
    (tracker_blade, 'enemy/tracker_blade.png', 46),
    (chalk_man, 'enemy/chalk_man.png', 46),
    (porter_brute, 'enemy/porter_brute.png', 52),
    (pocket_boy, 'enemy/pocket_boy.png', 38),
    (net_hunter, 'enemy/net_hunter.png', 46),
    (wieg, 'enemy/wieg.png', 66),
    (dock_blade, 'enemy/dock_blade.png', 56),
    (dock_boss, 'enemy/dock_boss.png', 74),
    # 적 — E8
    (zaflan_infantry, 'enemy/zaflan_infantry.png', 46),
    (deserter_chief, 'enemy/deserter_chief.png', 68),
    (belluen_foot, 'enemy/belluen_foot.png', 46),
    (belluen_horse, 'enemy/belluen_horse.png', 50),
    (convoy_chief, 'enemy/convoy_chief.png', 64),
    (berin, 'enemy/berin.png', 66),
    (otter, 'enemy/otter.png', 20),
    (heron, 'enemy/heron.png', 40),
    (inspector, 'enemy/inspector.png', 72),
    (hearth, 'escort/hearth.png', 0),
    (kei_saho, 'escort/kei_saho.png', 38),
    # 적 — E9
    (han_noma, 'enemy/han_noma.png', 66),
    (i_noma, 'enemy/i_noma.png', 68),
    (yo_noma, 'enemy/yo_noma.png', 70),
    (noel, 'enemy/noel.png', 0),
    (bianca, 'enemy/bianca.png', 70),
    (pascal, 'enemy/pascal.png', 0),
    (locusts, 'enemy/locusts.png', 0),
    (gulls, 'enemy/gulls.png', 0),
    (documents, 'escort/documents.png', 0),
    (arbein_gate, 'escort/arbein_gate.png', 0),
]


def frames(fn, legs_from):
    """대기 두 칸: 숨(윗몸 1칸 내림). 그림 함수가 두 칸을 직접 돌려주면(떠다님 · 불빛 · 눈동자) 그대로."""
    base = fn()
    if isinstance(base, list):
        return base
    return [base, breathe(base, legs_from)]


def float_frames(a, b, w, h, gap):
    """떠 있는 두 칸: 바닥에서 gap 칸, 둘째 칸은 2칸 더 위."""
    out = []
    for f, up in ((a, 0), (b, 2)):
        cell = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        box = f.getbbox()
        f = f.crop(box)
        cell.alpha_composite(f, ((w - f.width) // 2, h - gap - up - f.height))
        out.append(cell)
    return out


def build():
    for fn, path, legs_from in SPRITES:
        save(strip(frames(fn, legs_from)), IMG / path)


def preview(out, scale=8):
    """지금(1배 — gen_battle 의 격자) · 새로(2배) 를 같은 크기로 나란히: 대기 두 칸."""
    from gen_battle import KELLY_SIDE, two_frames

    old = two_frames(KELLY_SIDE, 'kelly_side', 32, 32, 27)
    new = strip(frames(kelly, 52))
    w = 64 * scale
    board = Image.new('RGBA', (w * 4 + 36, w), (60, 66, 84, 255))
    for i in range(2):
        board.alpha_composite(old.crop((i * 32, 0, i * 32 + 32, 32)).resize((w, w), Image.NEAREST), (i * (w + 12), 0))
        board.alpha_composite(new.crop((i * 64, 0, i * 64 + 64, 64)).resize((w, w), Image.NEAREST), ((i + 2) * (w + 12), 0))
    board.save(out)
    print(out, board.size)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 2 and sys.argv[1] == 'preview':
        preview(sys.argv[2])
    else:
        build()
