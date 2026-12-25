"""대화창 초상화: 48×48 가슴 위 도트, 표정 넷(0 보통 · 1 웃음 · 2 성남·굳음 · 3 놀람)을 가로로 이은 시트.

M9(드란 산간): 유안·잉가·레크·그렌·호른·망루 노인·남색 코트·타르실 중개인·보른·케이 — 아래쪽 「M9」 칸.
M11(하렌 하류): 나루 아낙·화덕 노인·뱃사공 할머니·젊은 집검관·아르노 키스·사호·수송대장 — 아래쪽 「M11」 칸.

원작 10_외형설정.md 를 따른다 — 켈리(짙은 갈색 단발·회녹색 눈·눈 밑 그늘·남색 로브와 은실 문장),
바르트(크고 넓적·희끗한 짧은 머리와 수염·목의 각질·가죽 앞치마·시약병 끈), 니카(검은 후드·눈을 덮는 앞머리·붕대),
오벨(둥근 쇠테 안경·뒤로 넘긴 머리에 한 가닥·회색 코트·끝까지 채운 셔츠), 린(밤색 땋은 머리에 구슬·연두와 하늘색),
고슈(갈기 같은 회색 머리와 수염·눈만 보인다·송곳니·모피·뼈와 깃털 끈), 가브릴(벨류엔 집검관 남색 코트·은줄).
얼굴 틀은 같고(가운데 줄 = x 23|24), 머리·옷·소품만 사람마다 그린다. 바깥 테두리는 자동으로 두른다.

2배(설계서 24.6): 좌표는 설계 48칸 그대로 쓰고 그림은 96×96(hd_draw.scale(2)) — 칸 하나가 2×2 텍셀. 공용 얼굴 도구(눈 · 눈썹 · 입 ·
코 · 얼굴 틀)는 2배에서 텍셀 단위로 그린다(눈 빛점 · 동공 · 홍채 명암, 가는 눈썹, 은은한 코 · 입술). 테두리는 1텍셀.
1배로 그리면 예전 그림과 똑같다.
"""
import inspect
import random
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hd_draw  # noqa: E402
from pixel import IMG, recolor, save, strip  # noqa: E402

W = H = 48
OUT = (26, 20, 32)
WHITE = (236, 234, 226)
LIP = (150, 84, 80)
EXPRS = ['normal', 'smile', 'angry', 'surprised']


def mx(x):
    return 47 - x


class Canvas:
    def __init__(self):
        self.s = hd_draw.current()
        self.img = Image.new('RGBA', (W * self.s, H * self.s), (0, 0, 0, 0))
        self.px = self.img.load()

    def dot(self, x, y, c):
        if 0 <= x < W and 0 <= y < H and c:
            s = self.s
            for dy in range(s):
                for dx in range(s):
                    self.px[x * s + dx, y * s + dy] = c + (255,)

    def clear(self, x, y):
        if 0 <= x < W and 0 <= y < H:
            s = self.s
            for dy in range(s):
                for dx in range(s):
                    self.px[x * s + dx, y * s + dy] = (0, 0, 0, 0)

    def tex(self, tx, ty, c):
        """텍셀 하나(2배 그림의 반 칸)."""
        if 0 <= tx < self.img.width and 0 <= ty < self.img.height and c:
            self.px[tx, ty] = c + (255,)

    def texget(self, tx, ty):
        return self.px[tx, ty] if 0 <= tx < self.img.width and 0 <= ty < self.img.height else (0, 0, 0, 0)

    def mtx(self, tx):
        """텍셀의 거울 자리."""
        return self.img.width - 1 - tx

    def grid(self, tx, ty, rows, colors, mirror=False):
        """텍셀 격자: rows 의 글자마다 colors 의 색(callable 이면 그 자리의 지금 색을 받아 새 색). '.' 는 건너뛴다."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == '.' or ch == ' ':
                    continue
                x = self.mtx(tx + i) if mirror else tx + i
                c = colors[ch]
                if callable(c):
                    old = self.texget(x, ty + j)
                    c = c(old[:3]) if old[3] else None
                self.tex(x, ty + j, c)

    def span(self, y, x0, x1, c):
        for x in range(x0, x1 + 1):
            self.dot(x, y, c)

    def sym(self, y, x0, x1, c):
        """왼쪽 x0..x1 과 거울 자리를 함께 칠한다."""
        self.span(y, x0, x1, c)
        self.span(y, mx(x1), mx(x0), c)

    def sdot(self, x, y, c):
        self.dot(x, y, c)
        self.dot(mx(x), y, c)

    def rows(self, spec, c, mirror=True):
        """{y: [(x0, x1), ...]} 를 칠한다."""
        for y, spans in spec.items():
            for x0, x1 in spans:
                (self.sym if mirror else self.span)(y, x0, x1, c)

    def get(self, x, y):
        return self.px[x * self.s, y * self.s] if 0 <= x < W and 0 <= y < H else (0, 0, 0, 0)

    def outline(self, color=OUT):
        """불투명한 그림 둘레의 투명 칸에 테두리(2배면 1텍셀 — 아래 끝 줄은 몸이 잘린 자리라 두르지 않는다)."""
        src = self.img.copy().load()
        w, h = self.img.size
        for y in range(h):
            for x in range(w):
                if src[x, y][3]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3]:
                        self.px[x, y] = color + (255,)
                        break


def shade(c, k):
    return tuple(max(0, min(255, round(v * k))) for v in c)


# ───────── 얼굴 틀 ─────────

def face(cv, skin, rows, top=12):
    """rows = 위에서부터 줄마다 반폭(가운데에서 한쪽 너비). 오른쪽 끝 두 칸·턱 아래는 그늘."""
    dark = shade(skin, 0.84)
    for i, hw in enumerate(rows):
        y = top + i
        cv.span(y, 24 - hw, 23 + hw, skin)
        cv.span(y, 22 + hw, 23 + hw, dark)
    # 귀
    for y in range(top + 9, top + 13):
        cv.dot(24 - rows[9] - 1, y, skin)
        cv.dot(23 + rows[9] + 1, y, dark)
    if cv.s > 1:
        # 2배: 그늘 경계에 사이 색 한 텍셀, 왼쪽 가장자리 빛 한 텍셀, 턱 밑 그늘, 귓속
        mid, light = shade(skin, 0.92), shade(skin, 1.05)
        for i, hw in enumerate(rows):
            ty = (top + i) * 2
            for k in (0, 1):
                cv.tex((22 + hw) * 2 - 1, ty + k, mid)
                cv.tex((24 - hw) * 2, ty + k, light)
        last = len(rows) - 1
        for i in (last - 1, last):
            hw = rows[i]
            for tx in range((24 - hw) * 2, (24 + hw) * 2):
                cv.tex(tx, (top + i) * 2 + 1, shade(skin, 0.9) if i == last else None)
        for ty in range((top + 10) * 2, (top + 12) * 2):
            cv.tex((24 - rows[9] - 1) * 2 + 1, ty, shade(skin, 0.86))


def neck(cv, skin, x0=21, y0=30, y1=38):
    dark = shade(skin, 0.8)
    for y in range(y0, y1 + 1):
        cv.span(y, x0, mx(x0), skin)
    cv.span(y0, x0, mx(x0), dark)
    cv.span(y0 + 1, x0, mx(x0), dark)


def torso(cv, cloth, top=36):
    """어깨선: 위가 좁고 아래로 넓어진다."""
    widths = [6, 9, 12, 14, 15, 16, 16, 16, 17, 17, 17, 17]
    for i, hw in enumerate(widths):
        y = top + i
        if y >= H:
            break
        cv.span(y, 24 - hw, 23 + hw, cloth)


EYE2 = {
    # 2배 눈(왼쪽 눈, 8×6 텍셀 — 바깥 눈꼬리가 왼쪽). k 속눈썹 · w 흰자 · d 홍채 위(눈꺼풀 그늘) · i 홍채 · l 홍채 아래 빛 ·
    # p 동공 · h 빛점 · s 아래 눈꺼풀 그늘(그 자리 색을 조금 어둡게)
    'normal': ['.kkkkkk.',
               'kwddddwk',
               '.wdhpdw.',
               '.wippiw.',
               '..llll..',
               '...ss...'],
    'smile': ['........',
              '..kkkk..',
              '.k....k.',
              'k......k',
              '.s....s.',
              '........'],
    'angry': ['........',
              'kkk.....',
              '.wkkkkkk',
              '.wdhpdw.',
              '..ippi..',
              '...ss...'],
    'surprised': ['..kkkk..',
                  '.kwwwwk.',
                  'kwwddwwk',
                  '.wdhpdw.',
                  '.wippiw.',
                  '.wwllww.',
                  '..wwww..',
                  '...ss...'],
}


def eyes(cv, expr, iris, lash=OUT, y=21, x=17, gap=0, hide=()):
    """눈 한 쌍(왼쪽 x..x+3, 오른쪽 거울). hide 에 'L'·'R' 를 넣으면 그 눈은 그리지 않는다(앞머리에 가림)."""
    pupil = shade(iris, 0.55)
    if cv.s > 1:
        colors = {'k': lash, 'w': WHITE, 'd': shade(iris, 0.74), 'i': iris, 'l': shade(iris, 1.2), 'p': shade(iris, 0.42),
                  'h': (252, 252, 246), 's': lambda c: shade(c, 0.88)}
        rows = EYE2.get(expr, EYE2['normal'])
        ty = (y - (1 if expr == 'surprised' else 0)) * 2
        tx = (x - gap) * 2
        if 'L' not in hide:
            cv.grid(tx, ty, rows, colors)
        if 'R' not in hide:
            cv.grid(tx, ty, rows, colors, mirror=True)
        return

    def one(side, put):
        if side in hide:
            return
        if expr == 'smile':
            # 웃는 눈: 아래로 휜 선
            put(0, 1, lash), put(1, 0, lash), put(2, 0, lash), put(3, 1, lash)
            return
        if expr == 'surprised':
            put(0, -1, lash), put(1, -1, lash), put(2, -1, lash), put(3, -1, lash)
            for r in (0, 1):
                put(0, r, WHITE), put(1, r, iris), put(2, r, pupil), put(3, r, WHITE)
            put(1, 2, iris), put(2, 2, iris)
            return
        top = 1 if expr == 'angry' else 0
        put(0, top, lash), put(1, top, lash), put(2, top, lash), put(3, top, lash)
        put(1, 1, iris), put(2, 1, pupil), put(0, 1, WHITE) if top == 0 else None
        put(3, 1, WHITE)
        put(1, 2, iris), put(2, 2, iris)

    one('L', lambda dx, dy, c: cv.dot(x + dx - gap, y + dy, c))
    one('R', lambda dx, dy, c: cv.dot(mx(x + dx - gap), y + dy, c))


def brows(cv, expr, color, y=18, x=17, w=4):
    if cv.s > 1:
        # 2배: 한 텍셀 굵기의 가는 눈썹, 안쪽 끝만 두 텍셀(바깥 → 안쪽)
        n = w * 2
        for k in range(n):
            if expr == 'angry':
                ty = y * 2 + round(k * 3 / max(1, n - 1))
            elif expr == 'surprised':
                ty = y * 2 - 2 + (1 if k < 2 or k >= n - 1 else 0)
            else:
                ty = y * 2 + (1 if k < 2 else 0)
            tx = x * 2 + k
            for t in (tx, cv.mtx(tx)):
                cv.tex(t, ty, color)
                if k >= n - 3:
                    cv.tex(t, ty + 1, color)
        return
    for i in range(w):
        if expr == 'angry':
            dy = 1 if i >= w - 2 else 0
        elif expr == 'surprised':
            dy = -1
        elif expr == 'smile':
            dy = 0
        else:
            dy = 0
        cv.sdot(x + i, y + dy, color)


def mouth(cv, expr, y=29, lip=LIP, w=2, open_=OUT):
    """가운데 기준 반폭 w."""
    if cv.s > 1:
        # 2배: 한 텍셀 입선 — 가운데가 짙고, 웃으면 끝이 올라가고, 놀라면 작은 둥근 입
        c0, c1 = 48 - 2 * w, 47
        dark = shade(lip, 0.78)
        if expr == 'surprised':
            for j, row in enumerate(('.ll.', 'looo', 'looo', '.ll.')):
                for i, ch in enumerate(row):
                    c = {'l': lip, 'o': open_}.get(ch)
                    for t in (45 + i, cv.mtx(45 + i)):
                        cv.tex(t, y * 2 + j, c)
            return
        ty = y * 2 + 1
        start = c0 + (0 if expr == 'smile' else 2)
        for tx in range(start, c1 + 1):
            near = c1 - tx
            yy = ty
            if expr == 'smile' and tx - start < 2:
                yy = ty - (2 - (tx - start))
            if expr == 'angry' and tx - start < 2:
                yy = ty + (2 - (tx - start))
            for t in (tx, cv.mtx(tx)):
                cv.tex(t, yy, dark if near < 2 else lip)
        for t in (46, 47, cv.mtx(46), cv.mtx(47)):
            cv.tex(t, ty + 1, shade(lip, 1.18) if expr != 'angry' else None)
        return
    if expr == 'smile':
        cv.sym(y, 24 - w, 23, lip)
        cv.sdot(23 - w, y - 1, lip)
    elif expr == 'angry':
        cv.sym(y, 24 - w, 23, lip)
        cv.sdot(23 - w, y + 1, lip)
    elif expr == 'surprised':
        cv.sym(y, 23, 23, open_)
        cv.sym(y + 1, 23, 23, open_)
    else:
        cv.sym(y, 24 - w + 1, 23, lip)


def nose(cv, skin, y=25):
    if cv.s > 1:
        # 2배: 콧등 옆 그늘 두 텍셀과 콧방울 하나 — 은은하게
        cv.tex(48, y * 2 + 1, shade(skin, 0.86))
        cv.tex(48, y * 2 + 2, shade(skin, 0.82))
        cv.tex(49, y * 2 + 3, shade(skin, 0.76))
        cv.tex(47, y * 2 + 3, shade(skin, 0.9))
        return
    cv.dot(24, y, shade(skin, 0.8))
    cv.dot(24, y + 1, shade(skin, 0.72))


# ───────── 사람마다 ─────────

KELLY = dict(skin=(234, 200, 176), hair=(59, 42, 34), hair_hi=(92, 66, 50), eye=(126, 150, 132),
             robe=(36, 50, 92), robe_dk=(24, 32, 62), robe_hi=(58, 76, 128), inner=(128, 126, 120), silver=(184, 194, 208))


def emblem2(cv, cx, cy, silver, inner, dim):
    """2배 벨류엔 문장(텍셀 좌표 가운데 cx, cy): 은실 원과 그 안에서 뻗어 나온 아홉 가닥의 실 — 실 끝은 조금 흐리다."""
    import math
    for a in range(0, 360, 6):
        t = math.radians(a)
        cv.tex(round(cx + 3.5 * math.cos(t)), round(cy + 3.5 * math.sin(t)), silver)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cv.tex(cx + dx, cy + dy, inner)
    cv.tex(cx, cy, silver)
    for k in range(9):
        t = math.radians(-90 + k * 40)
        for r in range(5, 11):
            cv.tex(round(cx + r * math.cos(t)), round(cy + r * math.sin(t)), silver if r < 9 else dim)


def kelly(expr, emblem=True):
    p = KELLY
    cv = Canvas()
    # 뒷머리(턱선 단발, 끝이 거칠다)
    for y in range(11, 31):
        cv.sym(y, 13, 23, p['hair'])
    for x, y in ((13, 31), (14, 31), (16, 31), (17, 32), (18, 31)):
        cv.sdot(x, y, p['hair'])
    torso(cv, p['robe'])
    # 회색 내의 둥근 목깃
    cv.sym(36, 20, 23, p['inner'])
    cv.sym(37, 19, 21, p['inner'])
    # 로브 깃 그늘·밝은 면
    cv.sym(37, 13, 16, p['robe_hi'])
    cv.sym(38, 11, 14, p['robe_hi'])
    for y in range(39, 48):
        cv.span(y, 37, 40, p['robe_dk'])
    # 은실 문장: 원 안에서 뻗는 아홉 가닥
    ring = [(22, 42), (23, 41), (24, 41), (25, 42), (26, 43), (26, 44), (25, 45), (24, 46), (23, 46), (22, 45), (21, 44), (21, 43)]
    for x, y in ring:
        cv.dot(x + 0, y, p['silver'])
    for x, y in ((23, 43), (24, 44), (23, 44), (24, 43)):
        cv.dot(x, y, p['robe_hi'])
    for x, y in ((23, 39), (20, 41), (27, 41), (19, 44), (28, 44), (20, 47), (27, 47), (23, 47), (24, 39)):
        cv.dot(x, y, p['silver'])
    if cv.s > 1:
        # 2배: 점으로 찍은 문장을 지우고 가는 은실 문장으로(갈색 옷은 문장 없이)
        for ty in range(76, 96):
            for tx in range(36, 60):
                if cv.texget(tx, ty)[:3] in (p['silver'], p['robe_hi']):
                    cv.tex(tx, ty, p['robe'])
        if emblem:
            emblem2(cv, 47, 87, p['silver'], p['robe_hi'], shade(p['silver'], 0.78))
    neck(cv, p['skin'])
    face(cv, p['skin'], [5, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4, 3])
    eyes(cv, expr, p['eye'])
    brows(cv, expr, p['hair'], y=19)
    nose(cv, p['skin'])
    mouth(cv, expr, y=28)
    # 앞머리: 이마를 덮고 끝이 들쭉날쭉
    for y in range(9, 17):
        cv.sym(y, 15 if y > 11 else 17 - (11 - y), 23, p['hair'])
    for x, y0 in ((15, 17), (16, 18), (18, 17), (20, 18), (21, 17), (23, 18)):
        for y in range(17, y0 + 1):
            cv.dot(x, y, p['hair'])
    for x, y0 in ((32, 17), (30, 18), (28, 17), (26, 17), (25, 18)):
        for y in range(17, y0 + 1):
            cv.dot(x, y, p['hair'])
    # 옆머리(턱선까지 얼굴 옆을 덮는다)
    for y in range(17, 30):
        cv.span(y, 14, 15, p['hair'])
        cv.span(y, 32, 33, p['hair'])
    cv.dot(16, 26, p['hair'])
    cv.dot(31, 27, p['hair'])
    # 머리 윤기
    for x, y in ((18, 10), (19, 10), (20, 11), (17, 11), (26, 10), (27, 11)):
        cv.dot(x, y, p['hair_hi'])
    cv.span(8, 19, 28, p['hair'])
    cv.outline()
    return cv.img


BART = dict(skin=(214, 168, 132), hair=(150, 140, 128), hair_dk=(110, 100, 92), beard=(128, 118, 108), eye=(92, 64, 44),
            shirt=(176, 160, 138), apron=(122, 78, 44), apron_dk=(88, 56, 32), brass=(176, 140, 60), keratin=(140, 120, 104))


def bart(expr):
    p = BART
    cv = Canvas()
    torso(cv, p['shirt'], top=35)
    # 가죽 앞치마 조끼(가운데가 트였다) + 어깨끈
    for y in range(38, 48):
        cv.sym(y, 9, 19, p['apron'])
        cv.sym(y, 9, 10, p['apron_dk'])
    cv.sym(37, 16, 19, p['apron'])
    cv.sym(36, 18, 19, p['apron'])
    # 비스듬한 시약병 끈과 병
    for i in range(10):
        cv.dot(14 + i * 2, 39 + i, p['apron_dk'])
        cv.dot(15 + i * 2, 39 + i, p['apron_dk'])
    for x, y, c in ((17, 41, (120, 200, 190)), (21, 43, (200, 120, 160)), (25, 45, (120, 200, 190)), (29, 47, (176, 140, 60))):
        cv.dot(x, y - 1, c), cv.dot(x, y - 2, c)
    cv.sdot(19, 44, p['brass'])
    # 굵은 목, 각질 혹
    neck(cv, p['skin'], x0=19, y0=31)
    for x, y in ((19, 33), (20, 34), (27, 35), (28, 33)):
        cv.dot(x, y, p['keratin'])
    face(cv, p['skin'], [6, 8, 9, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 9, 9, 8, 7, 6], top=11)
    eyes(cv, expr, p['eye'], y=21)
    brows(cv, expr, p['hair_dk'], y=19, x=16, w=5)
    brows(cv, expr, p['hair_dk'], y=18, x=17, w=3)
    nose(cv, p['skin'], y=24)
    cv.sym(26, 22, 23, shade(p['skin'], 0.8))
    # 짧은 수염(턱·뺨 아래)
    for y in range(27, 32):
        cv.sym(y, 15 + max(0, y - 29), 23, p['beard'])
    mouth(cv, expr, y=28, lip=(96, 60, 52), w=3)
    if expr == 'smile':
        cv.sym(29, 21, 23, (230, 226, 214))
    # 짧게 민 희끗한 머리
    for y in range(8, 13):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    cv.sym(13, 14, 16, p['hair'])
    cv.sym(14, 14, 14, p['hair'])
    for x, y in ((18, 9), (21, 8), (25, 9), (28, 10), (16, 11)):
        cv.dot(x, y, p['hair_dk'])
    cv.outline()
    return cv.img


NIKA = dict(skin=(228, 216, 214), hair=(30, 28, 38), hair_hi=(70, 64, 88), cloak=(40, 36, 50), cloak_hi=(70, 64, 88),
            lining=(106, 58, 124), eye=(60, 56, 70), bandage=(232, 226, 210), bruise=(176, 140, 168))


def nika(expr):
    p = NIKA
    cv = Canvas()
    # 깊은 후드(머리를 감싼다)
    for y in range(7, 34):
        hw = min(13, 6 + (y - 7) * 2) if y < 12 else 13 if y < 30 else 13 - (y - 30)
        cv.span(y, 24 - hw, 23 + hw, p['cloak'])
    torso(cv, p['cloak'], top=34)
    # 망토 자주 안감이 앞섶에 비친다
    for y in range(36, 48):
        cv.span(y, 22, 25, p['lining'])
    cv.sym(35, 19, 21, p['lining'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    # 목 붕대
    cv.sym(33, 21, 23, p['bandage'])
    cv.sym(34, 21, 23, shade(p['bandage'], 0.85))
    face(cv, p['skin'], [5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    # 후드 안쪽 자주 안감이 턱 아래 여밈에 비친다
    cv.sym(31, 15, 19, p['lining'])
    cv.sym(32, 16, 20, p['lining'])
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=28, lip=(140, 104, 110), w=2)
    # 뺨의 멍
    cv.dot(29, 25, p['bruise'])
    cv.dot(30, 25, p['bruise'])
    # 검은 직모, 눈을 덮는 긴 앞머리(오른쪽 눈 자리만 틈)
    for y in range(10, 23):
        cv.span(y, 16, 31, p['hair'])
    for x, y0 in ((16, 24), (17, 25), (18, 24), (19, 25), (20, 24), (21, 23), (22, 24), (23, 23), (24, 22), (25, 21)):
        for y in range(22, y0 + 1):
            cv.dot(x, y, p['hair'])
    for x in range(26, 31):
        for y in range(20, 23):
            cv.dot(x, y, p['skin'])
    # 오른쪽 눈만 앞머리 사이로 보인다
    eyes(cv, expr, p['eye'], y=21, hide=('L',))
    cv.span(19, 26, 31, p['hair'])
    for x, y in ((18, 12), (19, 13), (20, 14), (22, 12)):
        cv.dot(x, y, p['hair_hi'])
    for x in (31, 30):
        for y in range(23, 27):
            cv.dot(x, y, p['hair'])
    cv.outline()
    return cv.img


OBEL = dict(skin=(226, 190, 164), hair=(150, 118, 84), hair_dk=(118, 90, 62), eye=(90, 110, 130), coat=(96, 96, 104),
            coat_dk=(70, 70, 78), coat_hi=(124, 124, 132), shirt=(222, 220, 212), frame=(178, 180, 190))


def obel(expr):
    p = OBEL
    cv = Canvas()
    torso(cv, p['coat'])
    # 높은 코트 깃, 끝까지 채운 셔츠
    cv.sym(36, 19, 23, p['shirt'])
    cv.sym(37, 20, 23, p['shirt'])
    for y in range(38, 48):
        cv.sym(y, 22, 23, p['shirt'])
    for y in range(36, 44):
        cv.sym(y, 16 + (y - 36) // 2, 19 + (y - 36) // 2, p['coat_hi'])
    for y in (39, 42, 45):
        cv.dot(24, y, p['coat_dk'])
    # 가슴 주머니의 수첩
    cv.span(42, 12, 15, (196, 182, 150))
    cv.span(43, 12, 15, p['coat_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    eyes(cv, expr, p['eye'], y=21)
    # 둥근 쇠테 안경
    for side in (lambda x, y: cv.dot(x, y, p['frame']), lambda x, y: cv.dot(mx(x), y, p['frame'])):
        for x, y in ((16, 21), (16, 22), (16, 23), (17, 20), (18, 20), (19, 20), (20, 20), (21, 21), (21, 22), (21, 23),
                     (17, 24), (18, 24), (19, 24), (20, 24)):
            side(x, y)
    cv.span(21, 22, 25, p['frame'])
    cv.sdot(17, 21, (230, 236, 244))
    brows(cv, expr, p['hair_dk'], y=18)
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=29, lip=(160, 110, 100))
    # 뒤로 넘긴 옅은 갈색 머리(빗질 결) + 이마로 삐져나온 한 가닥
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 11 - y), 23, p['hair'])
    for y in range(15, 21):
        cv.span(y, 15, 15, p['hair'])
        cv.span(y, 32, 32, p['hair'])
    for x0, y in ((17, 10), (19, 12), (26, 11), (24, 13)):
        cv.span(y, x0, x0 + 3, p['hair_dk'])
    for x, y in ((24, 14), (25, 15), (25, 16), (26, 16), (26, 17), (27, 18)):
        cv.dot(x, y, p['hair'])
    cv.outline()
    return cv.img


RIN = dict(skin=(238, 204, 170), hair=(168, 110, 68), hair_dk=(130, 82, 48), hair_hi=(200, 142, 92), eye=(150, 100, 50),
           green=(172, 212, 150), green_dk=(118, 164, 112), sky=(146, 196, 232), sky_dk=(96, 142, 194))
BEADS = [(146, 196, 232), (172, 212, 150), (236, 226, 200), (206, 96, 80), (240, 200, 90)]


def rin(expr):
    p = RIN
    cv = Canvas()
    # 땋은 머리 다발이 어깨로 내려온다(뒤)
    for y in range(12, 40):
        cv.sym(y, 12, 14, p['hair'] if y % 3 else p['hair_dk'])
    torso(cv, p['green'], top=37)
    # 하늘색 겉옷이 겹친다, 가슴께 천 띠
    for y in range(40, 48):
        cv.sym(y, 8, 15, p['sky'])
        cv.sym(y, 8, 9, p['sky_dk'])
    cv.sym(37, 20, 23, p['green_dk'])
    cv.span(46, 16, 31, p['green_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=38)
    face(cv, p['skin'], [5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    # 볼 홍조
    cv.sym(25, 17, 18, (236, 170, 150))
    eyes(cv, expr, p['eye'], y=21, x=18)
    brows(cv, expr, p['hair_dk'], y=19, x=18, w=3)
    nose(cv, p['skin'], y=25)
    mouth(cv, 'smile' if expr == 'normal' else expr, y=28)
    # 가운데 가르마, 이마 위로 넘긴 앞머리
    for y in range(8, 17):
        cv.sym(y, 15 + max(0, 10 - y) + (1 if y > 13 else 0), 22, p['hair'])
    cv.span(9, 23, 24, p['hair_dk'])
    for y in range(14, 30):
        cv.sym(y, 14, 15, p['hair'])
    # 구슬 꿴 땋은 머리 끝
    for i, y in enumerate((18, 23, 28, 33, 38)):
        cv.sdot(13, y, BEADS[i % len(BEADS)])
        cv.sdot(14, y + 1, BEADS[(i + 2) % len(BEADS)])
    for x, y in ((18, 10), (19, 9), (20, 10), (27, 10), (28, 11)):
        cv.dot(x, y, p['hair_hi'])
    cv.outline()
    return cv.img


GOSH = dict(skin=(196, 150, 112), hair=(150, 148, 140), hair_dk=(108, 106, 100), hair_hi=(190, 188, 180), eye=(184, 152, 60),
            hide=(120, 90, 60), hide_dk=(88, 64, 42), fur=(150, 136, 112), bone=(226, 220, 200), feather=(70, 88, 56))


def gosh(expr):
    p = GOSH
    cv = Canvas()
    # 헝클어진 갈기(뒤) — 어깨까지
    for y in range(8, 38):
        hw = 12 if 12 <= y <= 32 else 10
        cv.span(y, 24 - hw - (y % 2), 23 + hw + ((y + 1) % 2), p['hair'])
    torso(cv, p['skin'], top=37)
    # 맨어깨 위 모피·가죽
    for y in range(38, 48):
        cv.sym(y, 7, 13, p['fur'])
        cv.sym(y, 14, 17, p['hide'])
    for y in range(41, 48):
        cv.span(y, 18, 29, p['hide_dk'] if y > 44 else p['hide'])
    # 뼈와 깃털 끈
    for i, x in enumerate(range(17, 31, 2)):
        y = 39 + min(i, 6 - i)
        cv.dot(x, y, p['bone'])
    cv.dot(24, 43, p['feather'])
    cv.dot(24, 44, p['feather'])
    face(cv, p['skin'], [5, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    eyes(cv, expr, p['eye'], y=21)
    brows(cv, expr, p['hair_dk'], y=19, w=5, x=16)
    nose(cv, p['skin'], y=24)
    # 수염이 얼굴 아래를 덮는다(입은 수염 틈) — 세로로 엉킨 결
    tangle = [p['hair'], p['hair'], p['hair_dk'], p['hair'], p['hair_hi'], p['hair']]
    for y in range(26, 37):
        hw = 9 if y < 31 else 9 - (y - 31) + (y % 2)
        for x in range(24 - hw, 24 + hw):
            cv.dot(x, y, tangle[(x * 3 + y // 2) % len(tangle)])
    for x in range(16, 32, 3):
        cv.dot(x, 37 + (x % 2), p['hair'])
    if expr == 'smile' or expr == 'angry':
        cv.span(28, 21, 26, OUT)
        cv.dot(21, 29, p['bone']), cv.dot(26, 29, p['bone'])  # 긴 송곳니
    elif expr == 'surprised':
        cv.span(28, 23, 24, OUT), cv.span(29, 23, 24, OUT)
    else:
        cv.span(28, 22, 25, p['hair_dk'])
    # 이마를 덮는 갈기
    for y in range(8, 19):
        cv.span(y, 14, 33, p['hair'])
    for x, y0 in ((15, 21), (17, 20), (19, 19), (22, 19), (25, 20), (28, 19), (30, 20), (32, 21)):
        for y in range(18, y0 + 1):
            cv.dot(x, y, p['hair'])
    for x, y in ((16, 10), (19, 9), (23, 11), (27, 9), (30, 11), (18, 14), (26, 13)):
        cv.dot(x, y, p['hair_hi'])
        cv.dot(x + 1, y + 1, p['hair_dk'])
    cv.outline()
    return cv.img


GAVRIL = dict(skin=(220, 184, 156), hair=(70, 60, 52), eye=(80, 90, 110), coat=(31, 42, 74), coat_dk=(20, 28, 52), silver=(184, 194, 208))


def gavril(expr):
    p = GAVRIL
    cv = Canvas()
    torso(cv, p['coat'])
    cv.sym(36, 20, 23, p['coat_dk'])
    for y in range(38, 48):
        cv.span(y, 23, 24, p['coat_dk'])
    # 어깨 가죽 갑주, 은줄
    for y in range(38, 44):
        cv.sym(y, 9, 13, (88, 66, 50))
    cv.span(42, 26, 28, p['silver'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    face(cv, p['skin'], [6, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    eyes(cv, 'angry' if expr == 'normal' else expr, p['eye'], y=21)
    brows(cv, 'angry', p['hair'], y=18, w=5, x=16)
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=29)
    # 눈 밑 흉터 하나
    cv.dot(30, 24, (176, 120, 110)), cv.dot(31, 25, (176, 120, 110))
    # 짧게 친 검은 머리
    for y in range(8, 16):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(16, 22):
        cv.dot(15, y, p['hair']), cv.dot(32, y, p['hair'])
    cv.outline()
    return cv.img


PEOPLE = {'kelly': kelly, 'bart': bart, 'nika': nika, 'obel': obel, 'rin': rin, 'gosh': gosh, 'gavril': gavril}

# 비앙카 세렌(10_외형설정): 검은 머리를 목덜미에서 짧게 묶었다(한 올도 흐트러짐 없이), 옅은 회청색 눈, 표정이 적다.
# 몸에 맞게 재단한 남색 집검관 코트, 어깨 가죽 갑주, 가슴에 작은 은색 문장(켈리 것의 4분의 1).
BIANCA = dict(skin=(232, 206, 188), hair=(28, 26, 34), hair_hi=(62, 60, 76), eye=(150, 170, 186), coat=(31, 42, 74), coat_dk=(20, 28, 52),
              coat_hi=(52, 66, 108), leather=(92, 66, 48), silver=(184, 194, 208))


def bianca(expr):
    p = BIANCA
    cv = Canvas()
    torso(cv, p['coat'])
    # 높이 여민 깃과 가운데 여밈선
    cv.sym(36, 20, 23, p['coat_dk'])
    cv.sym(37, 19, 22, p['coat_hi'])
    for y in range(38, 48):
        cv.span(y, 23, 24, p['coat_dk'])
    # 어깨 가죽 갑주
    for y in range(38, 45):
        cv.sym(y, 9, 14, p['leather'])
    cv.sym(38, 10, 13, shade(p['leather'], 1.2))
    # 작은 은색 문장(계급장) — 켈리의 큰 문장과 달리 두 칸 남짓
    cv.dot(28, 42, p['silver']), cv.dot(29, 42, p['silver']), cv.dot(28, 43, p['silver']), cv.dot(29, 41, p['silver'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    face(cv, p['skin'], [5, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    # 표정이 적다 — 웃음 칸도 보통 얼굴 그대로
    eyes(cv, 'normal' if expr == 'smile' else expr, p['eye'], y=21)
    brows(cv, expr, p['hair'], y=18, w=4)
    nose(cv, p['skin'], y=25)
    mouth(cv, 'normal' if expr == 'smile' else expr, y=28, w=2)
    # 뒤로 단정히 넘겨 목덜미에서 묶은 머리: 이마가 드러나고 옆선이 곧다
    for y in range(8, 14):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(14, 17):
        cv.sym(y, 14, 16, p['hair'])
    for y in range(17, 27):
        cv.dot(14, y, p['hair']), cv.dot(33, y, p['hair'])
    # 가르마와 머리 윤기
    cv.dot(20, 9, p['hair_hi']), cv.dot(21, 10, p['hair_hi']), cv.dot(26, 9, p['hair_hi']), cv.dot(27, 10, p['hair_hi'])
    # 목덜미의 묶은 머리 끝(왼쪽 뒤로 살짝 보인다)
    for x, y in ((12, 27), (12, 28), (13, 28), (12, 29), (13, 29), (13, 30)):
        cv.dot(x, y, p['hair'])
    cv.outline()
    return cv.img


PEOPLE['bianca'] = bianca

# 에필로그 뒤 켈리: 짝이 안 맞는 옷 — 갈색 외투, 황토 조끼, 붉은 목수건, 녹색 속옷 깃
FREE = {
    KELLY['robe']: (128, 96, 62),
    KELLY['robe_dk']: (92, 68, 44),
    KELLY['robe_hi']: (156, 122, 84),
    KELLY['inner']: (104, 124, 86),
    KELLY['silver']: (196, 166, 92),
}


def kelly_free(expr):
    cv = Canvas()
    cv.img = recolor(kelly(expr, emblem=cv.s == 1), FREE)
    cv.px = cv.img.load()
    for y in range(40, 48):
        cv.span(y, 17, 22, (196, 166, 92))
        cv.span(y, 23, 24, (150, 120, 64) if y % 2 else (196, 166, 92))
    cv.sym(36, 18, 23, (168, 72, 60))
    cv.sym(37, 17, 21, (168, 72, 60))
    cv.dot(20, 38, (140, 56, 48)), cv.dot(21, 39, (140, 56, 48))
    if cv.s > 1:
        # 2배: 덧댄 조각의 오른쪽 · 아래 그늘과 위 · 왼쪽 둘레의 바늘땀, 붉은 목수건의 주름
        for ty in range(80, 96):
            cv.tex(49, ty, (150, 120, 64))
        for tx in range(34, 50, 2):
            cv.tex(tx, 79, (92, 68, 44))
        for ty in range(81, 96, 2):
            cv.tex(33, ty, (92, 68, 44))
        for tx in (40, 44):
            cv.tex(tx, 73, (140, 56, 48)), cv.tex(cv.mtx(tx), 73, (140, 56, 48))
    return cv.img


PEOPLE['kelly_free'] = kelly_free


def arm_up(cv, x0, skin, sleeve, top=40, width=6, cuff=None):
    """아래 테두리에서 올라온 팔뚝과 주먹(가슴 앞). 몸 위에 겹치므로 둘레 선을 직접 긋는다. cuff 를 주면 손목에 구슬 팔찌."""
    dark = shade(skin, 0.76)
    wrist = top + 4
    for y in range(top, H):
        bead_row = cuff and wrist <= y <= wrist + 1
        cv.span(y, x0, x0 + width - 1, skin if y < wrist else (OUT if bead_row else sleeve))
        cv.dot(x0 - 1, y, OUT)
        cv.dot(x0 + width, y, OUT)
    # 둥근 주먹 끝, 손가락 마디, 안쪽으로 감은 엄지
    cv.span(top - 1, x0 + 1, x0 + width - 2, OUT)
    cv.dot(x0, top, OUT), cv.dot(x0 + width - 1, top, OUT)
    for x in range(x0 + 1, x0 + width - 1, 2):
        cv.dot(x, top + 1, dark)
    cv.span(top + 3, x0, x0 + 2, dark)
    cv.dot(x0 - 1, top + 2, skin), cv.dot(x0 - 2, top + 2, OUT)
    if cuff:
        for i, x in enumerate(range(x0, x0 + width)):
            cv.dot(x, wrist + i % 2, cuff[i % len(cuff)])


# 오나(소아레의 원로, 린의 할머니): 구슬 꿴 회색 땋은 머리(린과 같은 결), 볕에 그을린 주름진 갈색 피부, 차분하고 엄한 눈,
# 흙빛 녹색 숄과 갈색 속옷. 가슴께로 올린 손목에 구슬 팔찌 하나.
ONA = dict(skin=(178, 126, 94), hair=(178, 174, 166), hair_dk=(132, 128, 122), hair_hi=(216, 214, 206), eye=(78, 56, 40),
           wrap=(98, 112, 70), wrap_dk=(70, 82, 50), wrap_hi=(128, 140, 92), inner=(124, 90, 58))


def ona(expr):
    p = ONA
    cv = Canvas()
    line = shade(p['skin'], 0.78)
    for y in range(12, 42):
        cv.sym(y, 12, 14, p['hair'] if y % 3 else p['hair_dk'])
    torso(cv, p['wrap'], top=37)
    for y in range(37, 48):
        cv.span(y, 21, 26, p['inner'])
    for y in range(38, 48):
        cv.sym(y, 15 + (y - 38) // 3, 18 + (y - 38) // 3, p['wrap_hi'])
        cv.sym(y, 8, 9, p['wrap_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=38)
    cv.span(34, 22, 25, line)
    face(cv, p['skin'], [5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    # 주름: 이마 한 줄, 눈꼬리, 팔자, 입가
    cv.sym(15, 19, 22, line)
    cv.sdot(16, 22, line)
    cv.sdot(19, 26, line), cv.sdot(19, 27, line)
    cv.sdot(20, 29, line)
    eyes(cv, expr, p['eye'], y=21, x=17)
    # 무거운 눈꺼풀: 보통일 때도 눈 위를 한 줄 덮는다
    if expr == 'normal':
        cv.sym(21, 17, 20, shade(p['skin'], 0.6))
    brows(cv, 'angry' if expr == 'normal' else expr, p['hair_dk'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=29, lip=(132, 78, 66))
    # 가운데 가르마, 뒤로 단정히 넘긴 머리
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y) + (1 if y > 12 else 0), 22, p['hair'])
    cv.span(9, 23, 24, p['hair_dk'])
    for y in range(15, 30):
        cv.sym(y, 14, 15, p['hair'])
    for x, y in ((18, 10), (19, 9), (21, 11), (26, 10), (28, 11), (17, 12)):
        cv.dot(x, y, p['hair_hi'])
    for i, y in enumerate((17, 22, 27, 32, 37)):
        cv.sdot(13, y, BEADS[i % len(BEADS)])
        cv.sdot(14, y + 2, BEADS[(i + 2) % len(BEADS)])
    # 가슴께로 올린 오른손, 손목에 구슬 팔찌 하나
    arm_up(cv, 30, p['skin'], p['wrap'], top=40, cuff=BEADS)
    cv.outline()
    return cv.img


# 하벨(실베인에서 단 하나, 편지를 쓰는 사람): 단정히 다듬은 수염, 뒤로 빗은 짙은 갈색 머리, 수수한 회청색 웃옷,
# 먹물 든 손가락이 쥔 붓.
HAVEL = dict(skin=(216, 174, 138), hair=(78, 60, 46), hair_hi=(112, 88, 66), beard=(92, 72, 56), eye=(84, 74, 60),
             tunic=(112, 126, 140), tunic_dk=(84, 96, 110), tunic_hi=(142, 156, 170), ink=(36, 36, 52), brush=(180, 150, 96))


def havel(expr):
    p = HAVEL
    cv = Canvas()
    torso(cv, p['tunic'])
    cv.sym(36, 20, 23, p['tunic_dk'])
    for y in range(37, 48):
        cv.span(y, 23, 24, p['tunic_dk'])
    for y in range(37, 44):
        cv.sym(y, 15 + (y - 37) // 2, 17 + (y - 37) // 2, p['tunic_hi'])
    for y in range(40, 48):
        cv.sym(y, 8, 9, p['tunic_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    face(cv, p['skin'], [5, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4, 3], top=12)
    eyes(cv, expr, p['eye'], y=21)
    brows(cv, expr, p['hair'], y=18)
    nose(cv, p['skin'], y=24)
    # 단정한 수염: 턱과 입 둘레, 뺨 위는 깨끗이
    for y in range(27, 33):
        lo = 17 + max(0, y - 30) * 2
        cv.sym(y, lo, 23, p['beard'])
    cv.sym(27, 17, 19, p['skin'])
    mouth(cv, expr, y=29, lip=(150, 96, 84), w=2)
    if expr != 'surprised':
        cv.sym(28, 21, 23, p['beard'])
    # 뒤로 빗어 넘긴 머리, 옆은 짧게
    for y in range(8, 16):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(16, 24):
        cv.dot(15, y, p['hair']), cv.dot(32, y, p['hair'])
    for x0, y in ((17, 10), (20, 9), (26, 10), (22, 12)):
        cv.span(y, x0, x0 + 2, p['hair_hi'])
    # 붓 쥔 손: 붓대가 비스듬히 위로, 손가락 끝에 먹물
    for i in range(9):
        cv.dot(37 - i // 2, 32 + i, p['brush'])
    cv.dot(38, 31, p['ink']), cv.dot(38, 30, p['ink']), cv.dot(39, 29, p['ink'])
    arm_up(cv, 30, p['skin'], p['tunic'], top=40)
    cv.dot(31, 40, p['ink']), cv.dot(33, 40, p['ink']), cv.dot(30, 42, p['ink'])
    cv.outline()
    return cv.img


# 모라의 외는 이: 바람과 볕에 깎인 마른 노인. 바랜 붉은 머릿수건 아래 희끗한 머리 몇 올, 움푹한 뺨,
# 노에 맞춰 굵어진 두 손이 노 자루를 쥐었다.
MORA = dict(skin=(168, 118, 86), scarf=(148, 88, 66), scarf_dk=(108, 62, 48), scarf_hi=(178, 116, 88), hair=(190, 186, 178),
            eye=(72, 56, 44), cloth=(110, 100, 84), cloth_dk=(82, 74, 62), oar=(150, 118, 78))


def mora_reciter(expr):
    p = MORA
    cv = Canvas()
    line = shade(p['skin'], 0.74)
    # 머릿수건 꼬리(뒤로 늘어진다)
    for y in range(24, 38):
        cv.span(y, 12, 14, p['scarf_dk'])
    torso(cv, p['cloth'], top=37)
    for y in range(38, 48):
        cv.sym(y, 8, 10, p['cloth_dk'])
    cv.sym(37, 19, 23, p['cloth_dk'])
    neck(cv, p['skin'], x0=22, y0=30, y1=38)
    cv.sym(33, 22, 23, line)
    face(cv, p['skin'], [5, 6, 7, 7, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 7, 6, 6, 5, 4, 3], top=12)
    # 움푹한 뺨과 깊은 주름
    for y in (25, 26, 27):
        cv.sdot(17, y, line)
    cv.sdot(19, 27, line), cv.sdot(20, 28, line)
    cv.sym(23, 17, 19, line)
    cv.sdot(16, 21, line)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, (122, 112, 100), y=19, x=17, w=4)
    nose(cv, p['skin'], y=24)
    mouth(cv, expr, y=29, lip=(120, 74, 62), w=2)
    # 머릿수건: 이마까지 덮고 귀 뒤로 묶었다(잔 무늬 천), 관자놀이로 흰 머리 몇 올
    for y in range(7, 17):
        cv.sym(y, 14 + max(0, 10 - y), 23, p['scarf'])
    for y in range(17, 25):
        cv.sym(y, 14, 15, p['scarf'])
    for y in range(8, 16, 3):
        for x in range(16 + (y % 2), 32, 4):
            cv.dot(x, y, p['scarf_hi'])
    cv.span(16, 15, 32, p['scarf_dk'])
    cv.span(15, 16, 31, p['scarf'])
    for y in (17, 18, 19):
        cv.sdot(16, y, p['hair'])
    # 귀 뒤 매듭과 늘어진 끝
    for x, y in ((11, 20), (12, 20), (11, 21), (12, 21), (13, 21), (10, 22), (11, 22), (12, 22)):
        cv.dot(x, y, p['scarf'])
    cv.dot(11, 21, p['scarf_hi'])
    # 노 자루를 쥔 굵은 두 손(노에 맞춰 마디가 굵다)
    for x in range(3, 45):
        y = 43 - (x - 3) // 12
        cv.dot(x, y, p['oar']), cv.dot(x, y + 1, shade(p['oar'], 0.72))
    for hx in (12, 28):
        top = 38
        for y in range(top, top + 8):
            cv.span(y, hx, hx + 7, p['skin'])
        cv.span(top - 1, hx + 1, hx + 6, OUT)
        cv.dot(hx, top, OUT), cv.dot(hx + 7, top, OUT)
        for y in range(top, top + 8):
            cv.dot(hx - 1, y, OUT), cv.dot(hx + 8, y, OUT)
        for x in range(hx + 1, hx + 7, 2):
            cv.dot(x, top + 1, shade(p['skin'], 1.12))
        for x in (hx + 2, hx + 4, hx + 6):
            for y in range(top + 3, top + 7):
                cv.dot(x, y, line)
        cv.span(top + 7, hx, hx + 7, shade(p['skin'], 0.8))
    cv.outline()
    return cv.img


# 숲지기: 오래된 숲의 정령(여자 모습). 마른 가지 같은 살결과 팔, 늘어진 이끼 같은 긴 머리, 옅은 물빛(푸른 녹색) 둘레 빛.
# 낯설지만 얼굴은 부드럽고 고요하다.
KEEPER = dict(skin=(170, 160, 136), skin_dk=(124, 114, 94), crack=(96, 88, 74), moss=(112, 136, 94), moss_dk=(80, 100, 70),
              moss_hi=(156, 178, 128), eye=(150, 236, 220), glow=(170, 240, 220), rim=(30, 78, 90))


def keeper(expr):
    p = KEEPER
    cv = Canvas()
    # 긴 이끼 머리(뒤): 어깨 아래까지 가닥가닥 늘어진다
    for x in range(10, 38):
        top = 8 if 14 <= x <= 33 else 12
        bottom = 47 - (x * 7) % 5
        for y in range(top, bottom):
            if (x + y // 4) % 5 == 0 and y > 30:
                continue
            cv.dot(x, y, p['moss'] if (x + y // 3) % 3 else p['moss_dk'])
    # 마른 가지 같은 가는 어깨와 가슴
    widths = [4, 6, 8, 10, 11, 12, 12, 12, 12, 12, 12]
    for i, hw in enumerate(widths):
        cv.span(37 + i, 24 - hw, 23 + hw, p['skin'])
    for y in range(38, 48):
        cv.dot(24 - widths[min(10, y - 37)], y, p['skin_dk'])
        cv.dot(23 + widths[min(10, y - 37)], y, p['skin_dk'])
    for x, y in ((18, 40), (19, 41), (19, 42), (28, 39), (29, 40), (30, 42), (23, 44), (24, 45), (14, 44), (33, 45)):
        cv.dot(x, y, p['crack'])
    # 어깨에서 돋은 잔가지
    for (x, y), d in (((12, 39), -1), ((35, 39), 1)):
        for k in range(4):
            cv.dot(x + d * k, y - k, p['skin_dk'])
        cv.dot(x + d * 3, y - 4, p['moss_hi'])
    neck(cv, p['skin'], x0=22, y0=30, y1=38)
    for y in (32, 35):
        cv.dot(22, y, p['crack'])
    face(cv, p['skin'], [4, 5, 6, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 6, 6, 5, 4, 3, 3, 2], top=12)
    # 나뭇결: 이마와 뺨의 가는 금
    for x, y in ((19, 14), (20, 15), (28, 14), (17, 26), (30, 26), (29, 27)):
        cv.dot(x, y, shade(p['skin'], 0.86))
    # 빛나는 눈(눈동자 없이 물빛)
    if expr == 'smile':
        eyes(cv, 'smile', p['eye'], lash=p['rim'], y=21, x=18)
    else:
        for side in (lambda x, y, c: cv.dot(x, y, c), lambda x, y, c: cv.dot(mx(x), y, c)):
            top = 22 if expr == 'angry' else 21
            for x in range(18, 21):
                side(x, top - (1 if expr == 'surprised' else 0), p['rim'])
                side(x, top + 1, p['eye'])
                if expr != 'angry':
                    side(x, top + 2 if expr == 'surprised' else top + 1, p['eye'])
            side(19, top + 1, (236, 255, 250))
    brows(cv, 'normal' if expr == 'angry' else expr, p['skin_dk'], y=19, x=18, w=3)
    if expr == 'angry':
        # 성내기보다 슬퍼한다: 눈썹 안쪽이 올라간다
        cv.sdot(20, 18, p['skin_dk']), cv.sdot(18, 19, p['skin_dk'])
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=28, lip=(140, 118, 104), w=2)
    # 앞머리 이끼: 이마를 가르고 얼굴 양옆으로 늘어진다
    for y in range(7, 15):
        cv.sym(y, 14 + max(0, 10 - y), 22 - max(0, y - 11), p['moss'])
    for y in range(13, 34):
        cv.sym(y, 15, 16 + (1 if y % 4 == 0 else 0), p['moss_dk'] if y % 2 else p['moss'])
    for x, y in ((17, 9), (19, 8), (27, 9), (29, 10), (15, 18), (32, 22), (21, 11), (26, 12)):
        cv.dot(x, y, p['moss_hi'])
    # 물방울 빛
    for x, y in ((11, 30), (36, 26), (13, 44), (34, 42)):
        cv.dot(x, y, p['glow'])
    cv.outline(p['rim'])
    # 둘레 빛: 테두리 바깥 한 칸에 반투명 물빛
    src = cv.img.copy().load()
    w, h = cv.img.size
    for y in range(h):
        for x in range(w):
            if src[x, y][3]:
                continue
            if any(0 <= x + dx < w and 0 <= y + dy < h and src[x + dx, y + dy][3] == 255
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                cv.px[x, y] = p['glow'] + (90,)
    return cv.img


PEOPLE['ona'] = ona
PEOPLE['havel'] = havel
PEOPLE['mora_reciter'] = mora_reciter
PEOPLE['keeper'] = keeper


def folded_hands(cv, skin, cloth, y=40):
    """무릎 위에 모아 포갠 두 손(가슴 아래 가운데) — 오른손이 왼손 위에. 둘레 선을 직접 긋는다."""
    line, dark = shade(skin, 0.74), shade(skin, 0.86)
    for x0, top, w in ((14, y + 1, 13), (21, y, 13)):
        cv.span(top - 1, x0 + 1, x0 + w - 2, OUT)
        for yy in range(top, H):
            cv.span(yy, x0, x0 + w - 1, skin)
            cv.dot(x0 - 1, yy, OUT), cv.dot(x0 + w, yy, OUT)
        cv.dot(x0, top, OUT), cv.dot(x0 + w - 1, top, OUT)
        cv.span(top + 1, x0 + 1, x0 + w - 2, shade(skin, 1.08))
        for x in range(x0 + 3, x0 + w - 2, 3):
            cv.dot(x, top + 3, line), cv.dot(x, top + 4, line)
        cv.span(H - 1, x0, x0 + w - 1, dark)
    # 소매 끝(양쪽 바깥에서 손목을 덮는다)
    for yy in range(y + 3, H):
        cv.span(yy, 9, 13, cloth), cv.span(yy, 35, 38, cloth)


# 윗늪의 외는 이: 늪 북쪽 끝 마을의 늙은 외는 이. 정수리가 벗어지고 옆머리·턱수염이 희고 성글다. 물들이지 않은 삼베옷,
# 두 손은 늘 무릎 위에 모아 포갰다. 고요한 얼굴 — 보통 칸은 외는 사람처럼 눈꺼풀을 반쯤 내렸다.
UPPER = dict(skin=(180, 134, 100), hair=(218, 216, 208), hair_dk=(170, 166, 158), eye=(70, 58, 48),
             cloth=(168, 156, 130), cloth_dk=(128, 118, 96), cloth_hi=(196, 186, 160))


def upper_reciter(expr):
    p = UPPER
    cv = Canvas()
    line = shade(p['skin'], 0.76)
    torso(cv, p['cloth'], top=37)
    # 여민 깃(왼쪽 섶이 위로)
    for y in range(37, 48):
        cv.dot(24 - (y - 37) // 2 + 4, y, p['cloth_dk'])
        cv.sym(y, 9, 10, p['cloth_dk'])
    for y in range(37, 41):
        cv.sym(y, 18 + (y - 37), 20 + (y - 37), p['cloth_hi'])
    neck(cv, p['skin'], x0=21, y0=30, y1=38)
    cv.span(34, 22, 25, line)
    # 벗어진 정수리까지 이어진 둥근 머리
    face(cv, p['skin'], [3, 5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=9)
    cv.sym(10, 21, 22, shade(p['skin'], 1.12)), cv.sym(11, 19, 21, shade(p['skin'], 1.08))
    # 주름: 이마 두 줄, 눈꼬리, 팔자
    cv.sym(15, 19, 22, line), cv.sym(17, 18, 21, line)
    cv.sdot(16, 22, line), cv.sdot(19, 26, line), cv.sdot(19, 27, line)
    if expr == 'normal':
        # 반쯤 내린 눈꺼풀: 윗줄은 살갗 그늘, 아래로 눈동자 한 줄만
        cv.sym(21, 17, 20, shade(p['skin'], 0.62))
        cv.sym(22, 17, 20, OUT)
        cv.sdot(18, 23, p['eye']), cv.sdot(19, 23, p['eye'])
    else:
        eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair_dk'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    # 성근 흰 콧수염과 가는 턱수염(입은 보인다) — 아래로 늘어진 올
    cv.sym(27, 20, 22, p['hair'])
    mouth(cv, expr, y=28, lip=(132, 86, 70), w=2)
    for y in range(30, 37):
        hw = max(0, 3 - (y - 30) // 2)
        for x in range(23 - hw, 24):
            cv.sdot(x, y, p['hair'] if (x + y) % 2 else p['hair_dk'])
    # 귀 위·뒤로 남은 흰 머리(성글다)
    for y in range(14, 26):
        cv.sdot(15, y, p['hair'] if y % 3 else p['hair_dk'])
        if y % 2 and y < 23:
            cv.sdot(14, y, p['hair'])
    folded_hands(cv, p['skin'], p['cloth'])
    cv.outline()
    return cv.img


# 윗늪의 사냥꾼: 마흔쯤 된 여자. 볕에 그을린 얼굴, 뒤로 바짝 묶은 짙은 갈색 머리(흰 올 몇), 무두질한 가죽 웃옷.
# 등에 멘 활(어깨 너머로 위 끝이 보이고 시위가 가슴을 비스듬히 가른다). 왼 아래팔에 이끼와 천을 겹쳐 감아 가슴께에 붙였다(천이 젖었다).
HUNTER = dict(skin=(194, 148, 112), hair=(70, 54, 42), hair_hi=(104, 84, 66), grey=(160, 152, 142), eye=(66, 50, 38),
              leather=(124, 98, 68), leather_dk=(92, 72, 50), shirt=(82, 96, 68), bow=(120, 86, 52), string=(214, 206, 180),
              wrap=(198, 188, 160), wet=(150, 142, 120), moss=(108, 130, 78))


def hunter(expr):
    p = HUNTER
    cv = Canvas()
    line = shade(p['skin'], 0.8)
    # 등의 활: 오른쪽 어깨 너머로 휘어 오른 위 끝
    for i, (x, y) in enumerate(((38, 34), (39, 31), (40, 28), (40, 25), (40, 22), (40, 19), (39, 16), (39, 13), (38, 10), (37, 8))):
        cv.dot(x, y, p['bow']), cv.dot(x + 1, y, shade(p['bow'], 0.75))
    cv.dot(36, 7, p['string'])
    torso(cv, p['leather'], top=36)
    for y in range(37, 48):
        cv.span(y, 21, 26, p['shirt'])
        cv.sym(y, 8, 9, p['leather_dk'])
    cv.sym(36, 20, 23, p['shirt'])
    # 시위: 오른쪽 어깨에서 왼쪽 옆구리로
    for i in range(14):
        cv.dot(35 - i, 36 + i, p['string'])
    neck(cv, p['skin'], x0=21, y0=30, y1=37)
    face(cv, p['skin'], [5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    # 눈 밑 그늘과 팔자 주름(마흔)
    cv.sdot(18, 24, line), cv.sdot(19, 24, line)
    cv.sdot(19, 27, line)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, 'angry' if expr == 'normal' else expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=29, lip=(140, 86, 72), w=2)
    # 뒤로 바짝 넘겨 묶은 머리, 관자놀이의 흰 올, 뒤통수 묶음
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 24):
        cv.sym(y, 15, 15, p['hair'])
    for x0, y in ((17, 10), (20, 9), (26, 10), (29, 12)):
        cv.span(y, x0, x0 + 2, p['hair_hi'])
    cv.dot(16, 15, p['grey']), cv.dot(16, 16, p['grey']), cv.dot(31, 14, p['grey'])
    for x, y in ((11, 13), (12, 12), (12, 13), (11, 14), (12, 14), (10, 15), (11, 15)):
        cv.dot(x, y, p['hair'])
    # 가슴께에 붙인 왼 아래팔: 이끼와 천을 겹쳐 감았다(젖은 얼룩)
    arm_up(cv, 27, p['skin'], p['wrap'], top=40, width=7)
    for y in range(43, 48):
        for x in range(27, 34):
            c = p['wrap']
            if (x + y) % 5 == 0:
                c = p['moss']
            elif (x * 3 + y) % 7 == 0:
                c = p['wet']
            cv.dot(x, y, c)
    cv.span(43, 27, 33, p['moss'])
    cv.outline()
    return cv.img


# 계급장 없는 지휘자(조사대): 전투 그림과 같은 사람. 무늬 없는 짙은 모자(띠·표 없음), 짧게 친 머리에 희끗한 옆머리,
# 낮게 깐 곧은 눈썹, 다문 입. 목까지 내린 회색 천, 높은 깃의 짙은 군복 — 단추도 같은 천빛, 가슴에 빈 천 조각 하나.
# 웃음 칸도 거의 그대로다(입꼬리 한쪽만), 놀람 칸은 눈썹 하나만 움직인다(원작 ch46 「눈썹 하나 정도」).
CHIEF = dict(skin=(212, 174, 144), hair=(52, 48, 46), grey=(150, 148, 142), eye=(70, 74, 80), cap=(56, 58, 64), cap_dk=(36, 38, 44),
             coat=(56, 58, 64), coat_dk=(38, 40, 46), coat_hi=(78, 80, 88), patch=(196, 192, 178), cloth=(178, 176, 168), cloth_dk=(136, 134, 128))


def survey_chief(expr):
    p = CHIEF
    cv = Canvas()
    torso(cv, p['coat'])
    for y in range(36, 48):
        cv.span(y, 23, 24, p['coat_dk'])
    for y in range(37, 44):
        cv.sym(y, 16 + (y - 37) // 2, 18 + (y - 37) // 2, p['coat_hi'])
    for y in (40, 43, 46):
        cv.dot(24, y, p['coat_dk'])
    # 빈 천 조각(왼쪽 가슴, 보는 쪽 오른편): 무늬도 글씨도 없다
    for y in range(40, 45):
        cv.span(y, 28, 33, p['patch'])
    cv.span(45, 28, 33, shade(p['patch'], 0.82))
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    # 높은 깃 위로 목까지 내린 회색 천
    cv.sym(33, 19, 23, p['cloth'])
    cv.sym(34, 18, 23, p['cloth_dk'])
    cv.sym(35, 18, 23, p['cloth'])
    cv.sym(36, 17, 20, p['coat_dk'])
    face(cv, p['skin'], [6, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4, 3], top=12)
    cv.sym(27, 18, 19, shade(p['skin'], 0.84))
    if expr == 'surprised':
        eyes(cv, 'normal', p['eye'], y=21)
        brows(cv, 'normal', p['hair'], y=19, x=16, w=5)
        cv.span(19, 28, 32, p['skin']), cv.span(18, 27, 31, p['hair'])  # 오른쪽 눈썹 하나만 올라간다
    else:
        eyes(cv, 'normal' if expr == 'smile' else expr, p['eye'], y=21)
        brows(cv, 'angry', p['hair'], y=19, x=16, w=5)
    nose(cv, p['skin'], y=25)
    # 다문 입: 곧은 한 줄. 웃음은 한쪽 입꼬리만
    cv.sym(29, 21, 23, (140, 96, 84))
    if expr == 'smile':
        cv.dot(27, 28, (140, 96, 84))
    elif expr == 'angry':
        cv.sdot(20, 30, (140, 96, 84))
    # 짧게 친 머리(모자 아래 옆머리만 보인다, 관자놀이가 희끗하다)
    for y in range(14, 22):
        cv.sym(y, 15, 15, p['grey'] if y > 16 else p['hair'])
    # 무늬 없는 군모: 납작한 윗면, 같은 천의 띠(표 없음), 이마를 가리는 짧은 챙
    cv.sym(5, 16, 23, p['cap'])
    for y in range(6, 12):
        cv.sym(y, 14, 23, p['cap'])
    cv.sym(6, 15, 23, shade(p['cap'], 1.14))
    cv.sym(12, 14, 23, p['cap_dk'])
    cv.sym(13, 14, 23, p['cap'])
    cv.sym(14, 13, 23, p['cap_dk'])
    cv.sym(15, 14, 23, shade(p['cap_dk'], 0.8))
    cv.outline()
    return cv.img


# 회색 외투(대공학원 기술자): 단정히 가른 잿빛 갈색 머리, 창백한 얼굴, 궁금한 것이 숫자인 밝은 눈(눈썹이 조금 들렸다).
# 코·입을 가리던 회색 천을 턱 아래로 내렸다. 높은 깃의 회색 외투, 가슴 주머니에 작은 유리병.
TECH = dict(skin=(230, 204, 184), hair=(96, 84, 72), hair_hi=(128, 114, 100), eye=(110, 138, 128), coat=(124, 124, 120),
            coat_dk=(92, 92, 90), coat_hi=(150, 150, 146), shirt=(214, 212, 204), cloth=(178, 176, 168), cloth_dk=(136, 134, 128))


def grey_coat(expr):
    p = TECH
    cv = Canvas()
    torso(cv, p['coat'])
    cv.sym(36, 20, 23, p['coat_hi'])
    for y in range(37, 48):
        cv.sym(y, 22, 23, p['shirt'] if y < 41 else p['coat_dk'])
    for y in range(37, 45):
        cv.sym(y, 16 + (y - 37) // 2, 19 + (y - 37) // 2, p['coat_hi'])
    # 가슴 주머니의 유리병(잿빛 물)
    cv.span(41, 13, 16, p['coat_dk'])
    cv.dot(14, 38, (60, 50, 40)), cv.dot(14, 39, (176, 196, 196)), cv.dot(14, 40, (176, 196, 196))
    cv.dot(15, 39, (150, 150, 144)), cv.dot(15, 40, (130, 132, 128))
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    # 턱 아래로 내린 회색 천
    cv.sym(32, 19, 23, p['cloth'])
    cv.sym(33, 18, 23, p['cloth'])
    cv.sym(34, 18, 23, p['cloth_dk'])
    cv.sym(35, 19, 23, p['cloth'])
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    eyes(cv, 'normal' if expr == 'smile' else expr, p['eye'], y=21)
    if expr in ('normal', 'smile'):
        cv.sdot(19, 22, (250, 250, 246))  # 눈동자의 밝은 점 — 궁금해하는 눈
    brows(cv, 'surprised' if expr == 'normal' else expr, p['hair'], y=18)
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=29, lip=(170, 118, 108))
    # 단정히 옆으로 가른 머리
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 22):
        cv.sym(y, 15, 15, p['hair'])
    cv.span(9, 18, 19, p['hair_hi']), cv.span(10, 19, 21, p['hair_hi'])
    cv.dot(19, 11, shade(p['hair'], 0.7)), cv.dot(19, 12, shade(p['hair'], 0.7))
    for x0, y in ((24, 10), (27, 11)):
        cv.span(y, x0, x0 + 2, p['hair_hi'])
    cv.outline()
    return cv.img


PEOPLE['upper_reciter'] = upper_reciter
PEOPLE['hunter'] = hunter
PEOPLE['survey_chief'] = survey_chief
PEOPLE['grey_coat'] = grey_coat


# ───────── M9: 드란 산간(11~12장) ─────────

def fur_shoulders(cv, fur, fur_dk, fur_hi, top=36, open_hw=7, hang=7):
    """드란 회갈색 털 어깨걸이: 어깨를 덮고, 가슴 가운데(open_hw)는 열려 속옷이 보인다. 아랫단은 들쭉날쭉하다."""
    widths = [8, 11, 14, 16, 17, 18, 18, 18, 18, 18, 18, 18]
    for i, hw in enumerate(widths):
        y = top + i
        if y >= H:
            break
        for x in range(24 - hw, 24 + hw):
            off = abs(x - 23.5)
            if off < open_hw and y > top + 1:
                continue
            if off < 14 and y > top + hang + (x * 5) % 3:
                continue
            c = fur if (x * 3 + y) % 5 else fur_dk
            if (x * 7 + y * 3) % 13 == 0:
                c = fur_hi
            cv.dot(x, y, c)


def fist(cv, x0, top, skin, w=7, callus=None):
    """아래에서 올라와 무언가(자루)를 쥔 주먹: 마디 그늘, 엄지 아래 굳은살(callus)."""
    line = shade(skin, 0.74)
    for y in range(top, H):
        cv.span(y, x0, x0 + w - 1, skin)
        cv.dot(x0 - 1, y, OUT), cv.dot(x0 + w, y, OUT)
    cv.span(top - 1, x0 + 1, x0 + w - 2, OUT)
    cv.dot(x0, top, OUT), cv.dot(x0 + w - 1, top, OUT)
    for x in range(x0 + 1, x0 + w - 1, 2):
        cv.dot(x, top + 1, shade(skin, 1.12))
    for x in (x0 + 2, x0 + 4):
        cv.dot(x, top + 3, line), cv.dot(x, top + 4, line)
    if callus:
        cv.dot(x0 + w - 2, top + 5, callus), cv.dot(x0 + w - 3, top + 6, callus)


def spear_shaft(cv, x, y0, wood, iron, head=True):
    """곧게 세운 창: 나무 자루 두 칸, 위 끝에 쇠 창날."""
    for y in range(y0, H):
        cv.dot(x, y, wood), cv.dot(x + 1, y, shade(wood, 0.72))
    if head:
        for k, hw in enumerate((0, 1, 1, 2, 1)):
            cv.span(y0 - 5 + k, x - hw + (1 if hw == 0 else 0), x + 1 + hw - (1 if hw == 0 else 0), iron)
        cv.dot(x, y0 - 4, shade(iron, 1.2))


# 유안(10_외형설정 「6. 유안」): 정수리에 높이 묶은 검은 머리(흰 끈), 드러난 이마, 날카로운 눈매, 흰 장포의 여민 깃(먹색 깃 띠),
# 품에서 삐져나온 주홍 부적, 오른 어깨 너머 등의 종이 두루마리 끝.
YUAN = dict(skin=(232, 202, 172), hair=(30, 28, 36), hair_hi=(70, 68, 82), eye=(52, 44, 42), robe=(232, 230, 220), robe_dk=(188, 186, 176),
            ink=(46, 44, 56), red=(232, 86, 44), red_dk=(166, 50, 34), paper=(214, 204, 178))


def yuan(expr):
    p = YUAN
    cv = Canvas()
    # 등의 두루마리 다발: 굵은 두루마리 셋을 거의 곧게(높이가 다르고 사이가 뜬다) 세워 먹색 노끈으로 묶었다 — 끝은 몸통과 같은 폭의
    # 말린 단면. 비스듬히 펼친 짧은 두루마리는 붕대 감은 주먹처럼 보였다(사용자).
    paper, paper_dk, paper_hi = p['paper'], shade(p['paper'], 0.8), shade(p['paper'], 1.1)
    for x, top in ((32, 23), (37, 27), (42, 25)):
        for y in range(top + 1, 40):
            lean = (40 - y) // 9
            cv.dot(x + lean, y, paper_hi)
            cv.span(y, x + 1 + lean, x + 2 + lean, paper)
            cv.dot(x + 3 + lean, y, paper_dk)
        lean = (40 - top) // 9
        cv.span(top, x + lean, x + 3 + lean, paper_hi)
        cv.span(top + 1, x + lean, x + 3 + lean, paper)
        cv.dot(x + 1 + lean, top, paper_dk), cv.dot(x + 2 + lean, top, paper_dk)
        if cv.s > 1:
            # 2배: 단면의 소용돌이(먹빛 가운데)
            cv.grid((x + lean) * 2, top * 2, ['.hhhh...', 'hhddhh..', 'hdhkdh..', 'hhddhh..'],
                    {'h': paper_hi, 'd': paper_dk, 'k': p['ink']})
    for y in (31, 35):
        cv.span(y, 32, 46, p['ink'])
    torso(cv, p['robe'])
    for y in range(40, 48):
        cv.sym(y, 7, 9, p['robe_dk'])
    # 여민 깃: 먹색 깃 띠 둘이 목에서 비스듬히 내려와 엇갈린다(왼섶이 위)
    for y in range(36, 41):
        x = int(28 - (y - 36) * 0.7)
        cv.span(y, x, x + 1, p['ink'])
    for y in range(36, 48):
        x = int(19 + (y - 36) * 0.6)
        cv.span(y, x, x + 1, p['ink'])
    # 두루마리를 멘 멜빵: 오른 어깨에서 비스듬히 내려온다(가죽)
    for k in range(5):
        cv.dot(33 - k, 37 + k, (110, 80, 52))
        cv.dot(34 - k, 37 + k, (140, 104, 70))
    # 품의 주홍 부적(먹 글씨 두 점)
    for y in range(40, 47):
        cv.span(y, 30, 31, p['red'])
    cv.span(47, 30, 31, p['red_dk'])
    cv.dot(30, 42, p['ink']), cv.dot(31, 44, p['ink'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    face(cv, p['skin'], [5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    eyes(cv, expr, p['eye'], y=21, x=17)
    if expr in ('normal', 'angry'):
        cv.sdot(16, 20, OUT)  # 눈꼬리가 올라간 날카로운 눈매
    brows(cv, 'angry' if expr == 'normal' else expr, p['hair'], y=18, x=17, w=4)
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=28, lip=(150, 96, 86), w=2)
    # 뒤로 바짝 넘긴 머리: 이마가 드러나고 옆선이 곧다
    for y in range(8, 14):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(14, 24):
        cv.sym(y, 15, 15, p['hair'])
    cv.dot(20, 9, p['hair_hi']), cv.dot(21, 10, p['hair_hi']), cv.dot(27, 10, p['hair_hi'])
    # 정수리 상투와 흰 끈
    for y, (a, b) in zip(range(1, 8), ((22, 25), (21, 26), (20, 27), (20, 27), (21, 26), (22, 25), (22, 25))):
        cv.span(y, a, b, p['hair'])
    cv.dot(22, 2, p['hair_hi']), cv.dot(21, 3, p['hair_hi'])
    cv.span(6, 22, 25, WHITE)
    cv.outline()
    return cv.img


# 잉가(드란 어머니, 쉰 남짓): 짙은 녹색 머릿수건 아래로 회색 섞인 한 갈래 땋은 머리, 볕에 그을린 각진 얼굴, 걷어붙인 소매의
# 굵은 팔뚝이 도리깨 장대를 비스듬히 쥐었다. 회갈색 모직 옷에 가죽 앞치마.
INGA = dict(skin=(194, 146, 106), scarf=(70, 92, 66), scarf_dk=(50, 66, 48), scarf_hi=(96, 120, 88), hair=(112, 104, 96), grey=(176, 170, 160),
            eye=(70, 52, 40), dress=(122, 106, 88), dress_dk=(92, 78, 64), apron=(150, 124, 92), pole=(150, 118, 76))


def inga(expr):
    p = INGA
    cv = Canvas()
    line = shade(p['skin'], 0.76)
    torso(cv, p['dress'])
    for y in range(40, 48):
        cv.span(y, 17, 30, p['apron'])
    cv.span(40, 17, 30, shade(p['apron'], 0.8))
    for y in range(37, 48):
        cv.sym(y, 8, 10, p['dress_dk'])
    neck(cv, p['skin'], x0=20, y0=30, y1=37)
    face(cv, p['skin'], [6, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5], top=12)
    cv.sym(24, 17, 19, line), cv.sdot(16, 22, line), cv.sdot(19, 27, line), cv.sdot(20, 28, line)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    mouth(cv, 'normal' if expr == 'smile' else expr, y=29, lip=(140, 86, 70), w=2)
    if expr == 'smile':
        cv.sdot(21, 28, (140, 86, 70))  # 짧은 웃음 — 입꼬리만
    # 한 갈래로 땋은 회색 섞인 머리(보는 쪽 왼어깨로 넘겼다)
    for y in range(22, 45):
        for x in (13, 14, 15):
            cv.dot(x, y, p['grey'] if (x + y) % 3 == 0 else p['hair'])
        if y % 3 == 0:
            cv.dot(12, y, p['hair']), cv.dot(16, y, p['hair'])
    cv.span(45, 13, 15, p['scarf_dk'])
    # 머릿수건: 이마까지 덮고 얼굴 옆을 감싼다
    for y in range(6, 18):
        cv.sym(y, 14 + max(0, 10 - y), 23, p['scarf'])
    for y in range(18, 23):
        cv.sym(y, 14, 15, p['scarf'])
    cv.span(17, 16, 31, p['scarf_dk'])
    for y in range(8, 16, 3):
        for x in range(17 + (y % 2), 31, 4):
            cv.dot(x, y, p['scarf_hi'])
    cv.dot(16, 18, p['hair']), cv.dot(31, 18, p['grey'])
    # 도리깨 장대를 쥔 굵은 팔뚝(걷어붙인 소매)
    for x in range(2, 46):
        y = 46 - (x - 2) // 5
        cv.dot(x, y, p['pole']), cv.dot(x, y + 1, shade(p['pole'], 0.72))
    fist(cv, 30, 37, p['skin'], w=8)
    cv.span(46, 30, 37, p['dress_dk']), cv.span(47, 30, 37, p['dress_dk'])
    cv.outline()
    return cv.img


# 레크(열여섯, 드란 소년): 헝클어진 짧은 갈색 머리, 이마를 감은 붕대(핏자국 한 점), 뺨의 작은 붕대, 앳된 둥근 얼굴.
# 회갈색 웃옷에 짙은 녹색 목도리, 곧게 세운 창.
LEK = dict(skin=(216, 172, 132), hair=(100, 72, 50), hair_hi=(136, 102, 72), eye=(74, 56, 40), tunic=(118, 104, 84), tunic_dk=(86, 76, 62),
           green=(62, 80, 58), green_dk=(44, 58, 42), bandage=(228, 222, 206), bandage_dk=(186, 178, 160), blood=(150, 66, 56),
           wood=(130, 100, 66), iron=(164, 170, 180))


def lek(expr):
    p = LEK
    cv = Canvas()
    torso(cv, p['tunic'])
    for y in range(37, 48):
        cv.sym(y, 8, 10, p['tunic_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    for y in range(34, 39):
        cv.sym(y, 17 + (y - 34) // 2, 23, p['green'])
    cv.sym(38, 19, 23, p['green_dk'])
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 8, 7, 6, 5, 4, 3], top=12)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=17, w=3)
    nose(cv, p['skin'], y=25)
    if expr == 'smile':
        cv.sym(28, 21, 23, OUT), cv.sym(29, 22, 23, (190, 110, 100)), cv.sdot(20, 27, OUT)  # 활짝 웃는다
    else:
        mouth(cv, expr, y=28, lip=(160, 96, 86), w=2)
    # 뺨의 작은 붕대
    cv.span(24, 28, 30, p['bandage']), cv.span(25, 28, 30, p['bandage_dk'])
    # 헝클어진 머리
    for y in range(7, 16):
        cv.sym(y, 14 + max(0, 10 - y), 23, p['hair'])
    for y in range(16, 22):
        cv.sym(y, 14, 15, p['hair'])
    for x, y in ((15, 6), (19, 5), (24, 5), (28, 6), (32, 7), (13, 10), (34, 11)):
        cv.dot(x, y, p['hair'])
    for x, y in ((18, 8), (22, 7), (27, 8), (30, 10)):
        cv.dot(x, y, p['hair_hi'])
    # 이마를 감은 붕대와 핏자국
    cv.span(15, 14, 33, p['bandage'])
    cv.span(16, 14, 33, p['bandage_dk'])
    cv.dot(19, 15, p['blood']), cv.dot(20, 15, p['blood'])
    for x, y in ((12, 15), (11, 16), (12, 17), (11, 18)):
        cv.dot(x, y, p['bandage_dk'])
    # 세운 창과 쥔 손
    spear_shaft(cv, 38, 8, p['wood'], p['iron'])
    fist(cv, 35, 40, p['skin'], w=7)
    cv.outline()
    return cv.img


# 그렌 보르크(산군, 일흔): 노인인데 거대하다. 회갈색 모피가 어깨를 다 덮고 산양 뿔 고리 둘, 가슴까지 땋아 내린 흰 수염(뿔 고리로
# 묶었다), 뒤로 넘긴 흰 머리, 눈을 덮는 짙은 흰 눈썹. 돌아앉은 산처럼 굳은 얼굴 — 웃음 칸도 수염 끝만 조금 올라간다.
GREN = dict(skin=(186, 142, 108), hair=(228, 226, 218), hair_dk=(184, 180, 170), eye=(60, 50, 40), fur=(130, 114, 94), fur_dk=(94, 80, 66),
            fur_hi=(170, 156, 132), horn=(206, 192, 156), horn_dk=(150, 136, 104))


def gren(expr):
    p = GREN
    cv = Canvas()
    line = shade(p['skin'], 0.74)
    # 거대한 모피(어깨가 칸을 다 채운다)
    for y in range(30, H):
        hw = min(24, 10 + (y - 30) * 3)
        for x in range(24 - hw, 24 + hw):
            c = p['fur'] if (x * 3 + y) % 5 else p['fur_dk']
            if (x * 7 + y * 3) % 13 == 0:
                c = p['fur_hi']
            cv.dot(x, y, c)
    # 산양 뿔 고리 둘(어깨)
    for cx in (9, 38):
        for dx, dy in ((0, -2), (1, -2), (2, -1), (2, 0), (2, 1), (1, 2), (0, 2), (-1, 1), (-1, 0), (-1, -1)):
            cv.dot(cx + dx, 40 + dy, p['horn'] if dy < 1 else p['horn_dk'])
    neck(cv, p['skin'], x0=19, y0=29, y1=33)
    face(cv, p['skin'], [7, 8, 9, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 9, 9, 8, 7, 6], top=11)
    cv.sym(15, 17, 22, line), cv.sym(17, 18, 21, line)
    cv.sdot(15, 23, line), cv.sdot(16, 24, line), cv.sdot(18, 26, line)
    # 눈: 짙은 눈썹 그늘 아래 — 보통은 가늘게만 보인다
    if expr == 'surprised':
        eyes(cv, 'surprised', p['eye'], y=21, x=17)
    elif expr == 'smile':
        eyes(cv, 'smile', p['eye'], y=21, x=17)
    else:
        cv.sym(21, 17, 20, shade(p['skin'], 0.6))
        cv.sym(22, 17, 20, OUT)
        cv.sdot(18, 22, p['eye'] if expr == 'normal' else (220, 210, 190))
    by = {'angry': 20, 'surprised': 17}.get(expr, 19)
    for x in range(14, 22):
        cv.sdot(x, by + (1 if expr == 'angry' and x > 18 else 0), p['hair'])
        cv.sdot(x, by - 1, p['hair_dk'] if x % 2 else p['hair'])
    nose(cv, p['skin'], y=24)
    cv.sdot(23, 26, line)
    # 콧수염과 가슴까지 땋아 내린 흰 수염(뿔 고리로 묶었다)
    lift = 1 if expr == 'smile' else 0
    for y in range(27, 33):
        hw = 7 - (y - 27) // 2
        for x in range(24 - hw, 24 + hw):
            cv.dot(x, y, p['hair'] if (x + y) % 3 else p['hair_dk'])
    cv.sdot(16, 27 - lift, p['hair']), cv.sdot(17, 27 - lift, p['hair'])
    if expr == 'surprised':
        cv.span(29, 23, 24, OUT)
    elif expr == 'angry':
        cv.span(29, 21, 26, OUT)
    for y in range(33, 47):
        for x in range(21, 27):
            cv.dot(x, y, p['hair'] if (x + y) % 4 in (0, 1) else p['hair_dk'])
        cv.dot(20, y, OUT), cv.dot(27, y, OUT)
    cv.span(39, 21, 26, p['horn']), cv.span(40, 21, 26, p['horn_dk'])
    cv.span(47, 22, 25, p['hair_dk'])
    # 뒤로 넘긴 흰 머리
    for y in range(6, 13):
        cv.sym(y, 13 + max(0, 9 - y), 23, p['hair'])
    for y in range(13, 28):
        cv.sym(y, 13, 13, p['hair_dk'])
    for x in range(16, 32, 3):
        cv.dot(x, 8 + x % 2, p['hair_dk'])
    cv.outline()
    return cv.img


# 호른 가르(드란 용병 대장, 마흔 남짓): 전투 그림(party.horn.battle)과 같은 사람. 짧게 깎은 희끗한 머리, 턱의 희끗한 수염,
# 비뚤게 붙은 코, 눈썹을 가른 흉터. 회갈색 털 어깨걸이 아래 가죽 갑옷과 짙은 녹색 속옷, 곧게 세운 창.
HORN = dict(skin=(200, 154, 118), hair=(126, 118, 110), grey=(184, 178, 170), eye=(72, 78, 70), stubble=(132, 120, 110),
            fur=(130, 114, 94), fur_dk=(94, 80, 66), fur_hi=(170, 156, 132), leather=(122, 82, 50), leather_dk=(88, 58, 36),
            green=(62, 80, 58), wood=(124, 94, 62), iron=(160, 166, 176), scar=(170, 112, 96))


def horn(expr):
    p = HORN
    cv = Canvas()
    line = shade(p['skin'], 0.76)
    torso(cv, p['leather'])
    for y in range(37, 48):
        cv.span(y, 21, 26, p['green'])
    for y in range(40, 48):
        cv.dot(16 + (y - 40), y, p['leather_dk'])
    fur_shoulders(cv, p['fur'], p['fur_dk'], p['fur_hi'], open_hw=6)
    neck(cv, p['skin'], x0=20, y0=30, y1=36)
    face(cv, p['skin'], [6, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 7, 6, 5], top=12)
    cv.sdot(16, 22, line), cv.sdot(19, 27, line)
    eyes(cv, 'normal' if expr == 'smile' else expr, p['eye'], y=21, x=17)
    brows(cv, 'angry' if expr == 'normal' else expr, p['hair'], y=19, x=17, w=4)
    cv.dot(29, 18, p['scar']), cv.dot(29, 19, p['scar']), cv.dot(30, 20, p['scar'])
    # 비뚤게 붙은 코(콧등이 한쪽으로 꺾였다)
    cv.dot(24, 23, shade(p['skin'], 0.86)), cv.dot(25, 24, shade(p['skin'], 0.8)), cv.dot(25, 25, shade(p['skin'], 0.72))
    cv.dot(24, 26, line)
    # 희끗한 턱수염(짧게 깎은 그루 — 입 둘레까지)
    for y in range(26, 32):
        hw = 9 - max(0, y - 28)
        for x in range(24 - hw, 24 + hw):
            if y == 26 and abs(x - 23.5) < 6:
                continue
            c = p['stubble']
            if (x * 7 + y * 3) % 5 == 0:
                c = p['grey']
            cv.dot(x, y, c)
    if expr == 'smile':
        cv.span(29, 22, 25, (140, 90, 76)), cv.dot(26, 28, (140, 90, 76))  # 한쪽만 올라간 웃음
    else:
        mouth(cv, expr, y=29, lip=(140, 90, 76), w=2)
    # 짧게 깎은 희끗한 머리
    for y in range(8, 16):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(16, 21):
        cv.sym(y, 15, 15, p['hair'])
    for x, y in ((17, 10), (20, 9), (23, 11), (26, 9), (29, 11), (31, 13), (16, 14), (21, 12)):
        cv.dot(x, y, p['grey'])
    spear_shaft(cv, 40, 10, p['wood'], p['iron'])
    cv.outline()
    return cv.img


# 망루 노인(할름 망루지기): 다리를 저는 늙은 사내 — 초상화에는 지팡이 대신 횃불. 벗어진 정수리에 희고 성근 옆머리, 흰 수염 그루,
# 깊은 주름과 가늘게 뜬 눈. 회갈색 모직 망토(두건은 젖혔다). 횃불 빛이 오른뺨에 붉게 비친다.
ELDER = dict(skin=(184, 138, 104), hair=(216, 214, 206), hair_dk=(170, 166, 158), eye=(70, 58, 48), cloak=(118, 106, 90), cloak_dk=(86, 78, 66),
             wood=(110, 82, 56), flame=(250, 168, 72), flame_hi=(255, 232, 160), lit=(214, 150, 104))


def tower_elder(expr):
    p = ELDER
    cv = Canvas()
    line = shade(p['skin'], 0.72)
    torso(cv, p['cloak'], top=37)
    for y in range(36, 40):
        cv.sym(y, 12, 22, p['cloak_dk'])  # 젖힌 두건
    for y in range(40, 48):
        cv.dot(24, y, p['cloak_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=37)
    cv.span(33, 22, 25, line)
    face(cv, p['skin'], [3, 5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=10)
    cv.sym(14, 19, 22, line), cv.sym(16, 18, 21, line)
    cv.sdot(16, 21, line), cv.sdot(16, 23, line), cv.sdot(18, 26, line), cv.sdot(19, 27, line)
    if expr == 'normal':
        cv.sym(21, 17, 20, shade(p['skin'], 0.62)), cv.sym(22, 17, 20, OUT)
        cv.sdot(18, 22, p['eye'])
    else:
        eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair_dk'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=24)
    # 흰 수염 그루(입 둘레)
    for y in range(27, 32):
        hw = 7 - (y - 27)
        for x in range(24 - hw, 24 + hw):
            if (x + y) % 2:
                cv.dot(x, y, p['hair'])
    if expr == 'smile':
        cv.span(28, 21, 26, OUT), cv.dot(22, 29, (200, 190, 170))  # 이가 성근 웃음
    else:
        mouth(cv, expr, y=28, lip=(132, 84, 70), w=2)
    for y in range(13, 25):
        cv.sdot(15, y, p['hair'] if y % 3 else p['hair_dk'])
        cv.sdot(14, y, p['hair'] if y % 4 else p['hair_dk'])
    cv.sym(11, 20, 22, shade(p['skin'], 1.1))
    # 횃불 빛이 오른뺨(보는 쪽 오른쪽)에
    for x, y in ((30, 22), (31, 23), (30, 24), (31, 25), (29, 26)):
        cv.dot(x, y, p['lit'])
    # 횃불: 쥔 손과 자루, 불꽃
    for y in range(18, H):
        cv.dot(39, y, p['wood']), cv.dot(40, y, shade(p['wood'], 0.7))
    cv.span(18, 37, 42, shade(p['wood'], 0.6))
    for y, (a, b) in zip(range(8, 18), ((40, 40), (39, 41), (39, 41), (38, 42), (38, 42), (37, 42), (37, 43), (37, 43), (38, 42), (38, 42))):
        cv.span(y, a, b, p['flame'])
    for y in range(12, 17):
        cv.span(y, 39, 41, p['flame_hi'])
    fist(cv, 36, 38, p['skin'], w=7)
    cv.outline()
    return cv.img


# 남색 코트(징발대 탈영 마법사, 우두머리): 패인 볼과 눈 밑 그늘, 이마로 흘러내린 헝클어진 검은 머리 몇 가닥, 거뭇한 수염 그늘.
# 몸보다 큰 남색 코트의 높은 깃을 턱 밑까지 채웠다(황동 단추, 하나는 실에 매달려 비뚤다). 어깨선이 흘러내렸다. 손 위의 남색 불.
NAVYC = dict(skin=(212, 184, 160), hair=(34, 30, 40), hair_hi=(66, 60, 78), eye=(60, 66, 80), coat=(40, 52, 94), coat_dk=(26, 34, 64),
             coat_hi=(60, 76, 124), brass=(176, 140, 60), flame=(88, 110, 196), flame_dk=(60, 50, 66), flame_hi=(186, 204, 255))


def navy_coat(expr):
    p = NAVYC
    cv = Canvas()
    hollow = shade(p['skin'], 0.78)
    widths = [9, 13, 16, 18, 19, 19, 19, 19, 19, 19, 19, 19, 19]
    for i, hw in enumerate(widths):
        cv.span(35 + i, 24 - hw, 23 + hw, p['coat'])
    for y in range(38, 48):
        cv.sym(y, 5, 7, p['coat_dk'])
        cv.dot(23, y, p['coat_dk']), cv.dot(24, y, p['coat_hi'])
    for y in (39, 42):
        cv.dot(26, y, p['brass'])
    cv.dot(27, 46, p['brass']), cv.dot(26, 45, (150, 150, 150))  # 실에 매달린 단추
    neck(cv, p['skin'], x0=21, y0=30, y1=34)
    # 턱 밑까지 채운 높은 깃
    for y in range(32, 37):
        cv.sym(y, 17, 23, p['coat'])
    cv.sym(32, 17, 23, p['coat_hi'])
    cv.dot(24, 34, p['brass'])
    face(cv, p['skin'], [5, 6, 7, 7, 8, 8, 8, 8, 8, 8, 7, 7, 7, 7, 6, 6, 5, 4, 3, 3], top=12)
    for y in (25, 26, 27):
        cv.sdot(17, y, hollow)
    cv.sym(24, 17, 19, hollow)
    for x, y in ((20, 29), (27, 29), (22, 30), (25, 30), (19, 28), (28, 28)):
        cv.dot(x, y, shade(p['skin'], 0.84))
    eyes(cv, 'normal' if expr == 'smile' else expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    if expr == 'smile':
        cv.span(28, 22, 25, (140, 96, 90)), cv.dot(26, 27, (140, 96, 90))  # 비뚤게 올라간 얇은 웃음
    else:
        mouth(cv, expr, y=28, lip=(140, 96, 90), w=2)
    # 헝클어진 검은 머리
    for y in range(7, 15):
        cv.sym(y, 14 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 23):
        cv.sym(y, 14, 15, p['hair'])
    for x, y0, y1 in ((18, 15, 18), (21, 15, 17), (27, 15, 19), (29, 15, 17)):
        for y in range(y0, y1):
            cv.dot(x, y, p['hair'])
    for x, y in ((17, 8), (22, 7), (26, 8), (30, 10)):
        cv.dot(x, y, p['hair_hi'])
    # 손 위의 남색 불(오른 아래)
    for y, (a, b) in zip(range(35, 44), ((41, 41), (40, 42), (39, 42), (38, 43), (38, 44), (38, 44), (38, 44), (39, 43), (40, 42))):
        cv.span(y, a, b, p['flame'])
    cv.span(36, 40, 40, p['flame_dk']), cv.span(37, 43, 43, p['flame_dk'])
    for y in range(39, 43):
        cv.span(y, 40, 42, p['flame_hi'])
    cv.outline()
    return cv.img


# 타르실 중개인(마흔쯤): 붉은 챙 모자에 금빛 띠, 단정히 다듬은 짧은 수염, 늘 웃는 듯한 눈. 남색 웃옷 소매에 바다 쪽 흰·파랑 줄무늬,
# 귀에 꽂은 펜, 품에 안은 장부.
BROKER = dict(skin=(214, 172, 132), hair=(80, 60, 44), beard=(96, 72, 52), eye=(70, 56, 44), hat=(150, 56, 48), hat_dk=(104, 38, 34),
              band=(214, 180, 90), coat=(70, 104, 140), coat_dk=(48, 74, 104), stripe=(236, 232, 220), ledger=(120, 84, 52), page=(232, 222, 196))


def broker(expr):
    p = BROKER
    cv = Canvas()
    torso(cv, p['coat'])
    for y in range(38, 48):
        for x in list(range(7, 12)) + list(range(36, 41)):
            cv.dot(x, y, p['stripe'] if y % 3 == 0 else p['coat'])
    for y in range(36, 48):
        cv.span(y, 23, 24, p['coat_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    face(cv, p['skin'], [5, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    eyes(cv, expr, p['eye'], y=21, x=17)
    if expr == 'normal':
        cv.sdot(17, 23, shade(p['skin'], 0.82)), cv.sdot(20, 23, shade(p['skin'], 0.82))  # 웃는 듯한 눈 밑
    brows(cv, expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    for y in range(27, 32):
        hw = 7 - max(0, y - 29)
        for x in range(24 - hw, 24 + hw):
            cv.dot(x, y, p['beard'])
    mouth(cv, 'smile' if expr == 'normal' else expr, y=28, lip=(170, 110, 96), w=2)
    for y in range(14, 22):
        cv.sym(y, 15, 15, p['hair'])
    # 챙 모자
    for y in range(5, 13):
        cv.sym(y, 15 + max(0, 8 - y), 23, p['hat'])
    cv.sym(11, 15, 23, p['band']), cv.sym(12, 15, 23, shade(p['band'], 0.8))
    cv.span(13, 9, 38, p['hat_dk']), cv.span(14, 10, 37, p['hat'])
    cv.dot(18, 6, shade(p['hat'], 1.2)), cv.dot(19, 6, shade(p['hat'], 1.2))
    # 귀에 꽂은 펜
    for k in range(5):
        cv.dot(34 + k // 2, 17 + k, (226, 222, 210))
    cv.dot(36, 21, (40, 40, 50))
    # 품에 안은 장부
    for y in range(37, 48):
        cv.span(y, 12, 22, p['ledger'])
    cv.span(37, 12, 22, shade(p['ledger'], 1.2))
    for y in range(38, 48):
        cv.dot(22, y, p['page'])
    cv.span(41, 12, 21, shade(p['ledger'], 0.7))
    fist(cv, 18, 42, p['skin'], w=6)
    cv.outline()
    return cv.img


# 보른·케이(드란 용병 형제): 같은 얼굴(같은 눈·코·턱), 엄지 아래 같은 굳은살. 회갈색 털 어깨걸이, 가슴 끈에 접어 꽂은 푸른 테 계약지.
# 보른(형): 짙은 녹색 머리띠, 턱의 수염 그루, 눈 밑 잔주름. 케이(아우): 가죽 머리띠, 매끈한 턱, 옆머리가 조금 길다.
BROTHER = dict(skin=(200, 154, 116), hair=(78, 62, 50), hair_hi=(110, 90, 72), eye=(82, 68, 52), fur=(130, 114, 94), fur_dk=(94, 80, 66),
               fur_hi=(170, 156, 132), tunic=(92, 82, 70), strap=(110, 74, 46), paper=(234, 230, 216), blue=(96, 142, 194),
               wood=(124, 94, 62), callus=(236, 210, 170))


def dran_brother(expr, older):
    p = BROTHER
    cv = Canvas()
    line = shade(p['skin'], 0.78)
    torso(cv, p['tunic'])
    for k in range(14):
        cv.dot(30 - k, 36 + k, p['strap']), cv.dot(31 - k, 36 + k, shade(p['strap'], 0.8))
    # 가슴 끈에 접어 꽂은 푸른 테 계약지
    for y in range(39, 44):
        cv.span(y, 26, 30, p['paper'])
    cv.span(39, 26, 30, p['blue']), cv.span(43, 26, 30, p['blue'])
    cv.dot(26, 41, p['blue']), cv.dot(30, 41, p['blue'])
    fur_shoulders(cv, p['fur'], p['fur_dk'], p['fur_hi'], open_hw=8, hang=5)
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    face(cv, p['skin'], [5, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=28, lip=(150, 92, 78), w=2)
    if older:
        cv.sdot(17, 24, line), cv.sdot(18, 24, line)
        for y in range(27, 32):
            hw = 8 - max(0, y - 29)
            for x in range(24 - hw, 24 + hw):
                if (x + y) % 2 == 0 and not (y in (28, 29) and 21 <= x <= 26):
                    cv.dot(x, y, shade(p['hair'], 1.1))
    for y in range(8, 16):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    side = 24 if older else 27
    for y in range(16, side):
        cv.sym(y, 14, 15, p['hair'])
    cv.dot(20, 9, p['hair_hi']), cv.dot(27, 10, p['hair_hi'])
    band = (62, 80, 58) if older else (138, 96, 62)
    cv.sym(14, 14, 23, band), cv.sym(15, 14, 23, shade(band, 0.78))
    tail = ((12, 15), (11, 16), (12, 17), (11, 18), (10, 19)) if older else ((35, 15), (36, 16), (36, 17), (37, 18))
    for x, y in tail:
        cv.dot(x, y, band)
    # 창 자루를 쥔 손(엄지 아래 굳은살)
    spear_shaft(cv, 9, 30, p['wood'], (160, 166, 176), head=False)
    fist(cv, 6, 40, p['skin'], w=7, callus=p['callus'])
    cv.outline()
    return cv.img


def born(expr):
    return dran_brother(expr, older=True)


def kei(expr):
    return dran_brother(expr, older=False)


for _name, _fn in (('yuan', yuan), ('inga', inga), ('lek', lek), ('gren', gren), ('horn', horn), ('tower_elder', tower_elder),
                   ('navy_coat', navy_coat), ('broker', broker), ('born', born), ('kei', kei)):
    PEOPLE[_name] = _fn


# ───────── M10: 로엔 북부(13~14장) ─────────

def paper_sheet(cv, x0, y0, w, h, paper, ink, seal=None):
    """손에 든 종이 한 장: 글줄 몇, 아래 귀퉁이에 도장(seal)."""
    for y in range(y0, y0 + h):
        cv.span(y, x0, x0 + w - 1, paper)
    for y in range(y0 + 2, y0 + h - 2, 2):
        cv.span(y, x0 + 1, x0 + w - 2 - (y % 3), ink)
    cv.span(y0 + h - 1, x0, x0 + w - 1, shade(paper, 0.8))
    if seal:
        cv.span(y0 + h - 3, x0 + w - 3, x0 + w - 2, seal), cv.span(y0 + h - 2, x0 + w - 3, x0 + w - 2, seal)


# 헤델(곡물청 북부 수송대장, 마흔 남짓): 볕과 바람에 그은 얼굴의 잔주름, 희끗한 관자놀이의 짧은 갈색 머리, 거뭇한 턱 그루,
# 무명 셔츠 위 밀짚 빛 조끼, 귀 뒤에 꽂은 숯 막대, 앞손에 쥔 종이 한 장(「부탁하러 왔소!」).
HEDEL = dict(skin=(204, 158, 120), hair=(108, 86, 64), grey=(170, 160, 144), eye=(78, 62, 48), stubble=(150, 124, 100),
             shirt=(214, 204, 180), vest=(212, 186, 120), vest_dk=(166, 140, 84), paper=(236, 230, 212), ink=(90, 84, 78),
             charcoal=(40, 38, 42))


def hedel(expr):
    p = HEDEL
    cv = Canvas()
    line = shade(p['skin'], 0.76)
    torso(cv, p['shirt'])
    widths = [6, 9, 12, 14, 15, 16, 16, 16, 17, 17, 17, 17]
    for i, hw in enumerate(widths):
        y = 36 + i
        v = max(0, 5 - i * 0.5)
        for x in range(24 - hw, 24 + hw):
            if abs(x - 23.5) > v + 0.5:
                cv.dot(x, y, p['vest'] if (x - 24 + hw) > 2 and (24 + hw - x) > 2 else p['vest_dk'])
    for y in (41, 44, 47):
        cv.dot(21, y, (120, 96, 60))
    cv.span(42, 12, 16, p['vest_dk'])
    neck(cv, p['skin'], x0=20, y0=30, y1=36)
    face(cv, p['skin'], [6, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5], top=12)
    cv.sdot(15, 21, line), cv.sdot(15, 22, line), cv.sdot(16, 23, line)  # 눈가 잔주름
    cv.sdot(19, 27, line), cv.span(16, 20, 27, line)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=16, w=5)
    nose(cv, p['skin'], y=25)
    for y in range(27, 32):
        hw = 8 - max(0, y - 29)
        for x in range(24 - hw, 24 + hw):
            if (x * 3 + y) % 4 == 0:
                cv.dot(x, y, p['stubble'])
    if expr == 'angry':
        cv.sym(28, 22, 23, OUT), cv.sym(29, 21, 23, OUT), cv.sym(30, 22, 23, (170, 90, 80))  # 소리치는 입
    else:
        mouth(cv, expr, y=29, lip=(150, 92, 76), w=3)
    # 짧은 머리, 희끗한 관자놀이
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 21):
        cv.sym(y, 15, 15, p['grey'])
    for x, y in ((18, 9), (22, 8), (26, 9), (30, 11), (16, 12)):
        cv.dot(x, y, p['grey'])
    # 귀 뒤의 숯 막대
    for k in range(5):
        cv.dot(33 + k // 2, 16 + k, p['charcoal'])
    # 앞손에 쥔 종이
    paper_sheet(cv, 33, 30, 10, 12, p['paper'], p['ink'])
    fist(cv, 34, 40, p['skin'], w=7)
    cv.outline()
    return cv.img


# 위그(벨류엔 추적조): 짧게 친 짙은 머리, 창백한 얼굴, 가는 눈(한 줄 — 놀라야 뜬다), 숫자를 세는 입술(살짝 벌어졌다).
# 목까지 채운 회색 여행 외투, 목 뒤로 젖힌 두건의 두툼한 테.
WIEG = dict(skin=(220, 194, 170), hair=(66, 56, 50), hair_hi=(96, 84, 74), eye=(70, 76, 84), coat=(118, 120, 124), coat_dk=(84, 86, 92),
            coat_hi=(152, 154, 158), lip=(160, 112, 104))


def wieg(expr):
    p = WIEG
    cv = Canvas()
    torso(cv, p['coat'])
    for y in range(37, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
        cv.dot(23, y, p['coat_dk']), cv.dot(24, y, p['coat_hi'])
    # 젖힌 두건: 목 둘레의 두툼한 테
    for y in range(31, 37):
        cv.sym(y, 14 + (y - 31) // 3, 19, p['coat_dk'] if y in (31, 36) else p['coat'])
    neck(cv, p['skin'], x0=21, y0=30, y1=34)
    cv.sym(33, 20, 23, p['coat_hi']), cv.sym(34, 19, 23, p['coat'])
    face(cv, p['skin'], [5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    if expr in ('normal', 'angry'):
        cv.sym(21 + (expr == 'angry'), 17, 20, OUT)
        cv.sdot(18, 22, p['eye'])
        cv.sym(23, 17, 19, shade(p['skin'], 0.88))
    else:
        eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    if expr == 'normal':
        cv.span(28, 22, 25, p['lip']), cv.dot(24, 28, OUT)  # 입술이 숫자를 센다
    else:
        mouth(cv, expr, y=28, lip=p['lip'], w=2)
    # 짧게 친 머리
    for y in range(9, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 20):
        cv.sym(y, 15, 15, p['hair'])
    for x, y in ((19, 10), (23, 9), (27, 10)):
        cv.dot(x, y, p['hair_hi'])
    cv.outline()
    return cv.img


# 징발관(자플랜 징발대, 서른 남짓): 강철 청색 약모에 황동 표, 단정히 가른 짙은 머리, 가는 콧수염, 반쯤 내리뜬 눈과 한쪽만 올라간
# 정중한 웃음. 외투 없이 셔츠 바람(깃을 열었다), 강철 청색 멜빵, 가죽 장갑 낀 손이 접힌 징발 문서를 가슴께에 든다.
OFFICER = dict(skin=(222, 190, 162), hair=(52, 44, 40), eye=(70, 80, 96), cap=(96, 116, 142), cap_dk=(64, 78, 102), brass=(196, 160, 72),
               shirt=(226, 220, 204), shirt_dk=(184, 178, 164), brace=(64, 78, 102), glove=(92, 64, 44), glove_hi=(124, 90, 62),
               paper=(238, 234, 222), ink=(96, 96, 104), seal=(160, 40, 44))


def levy_officer(expr):
    p = OFFICER
    cv = Canvas()
    torso(cv, p['shirt'])
    for y in range(38, 48):
        cv.sym(y, 9, 11, p['shirt_dk'])
        cv.sym(y, 17, 18, p['brace'])
    cv.sym(36, 20, 23, p['shirt_dk']), cv.sym(37, 21, 22, p['shirt_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=37)
    cv.sym(37, 22, 23, p['skin'])
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    if expr == 'normal':
        cv.sym(21, 17, 20, OUT), cv.sym(22, 18, 19, p['eye'])  # 반쯤 내리뜬 눈
        cv.sdot(17, 22, WHITE), cv.sdot(20, 22, WHITE)
    else:
        eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    cv.sym(27, 20, 23, p['hair'])  # 가는 콧수염
    if expr in ('normal', 'smile'):
        cv.span(29, 22, 25, (160, 104, 96)), cv.dot(26, 28, (160, 104, 96))  # 한쪽만 올라간 정중한 웃음
        if expr == 'smile':
            cv.dot(21, 28, (160, 104, 96))
    else:
        mouth(cv, expr, y=29, lip=(160, 104, 96), w=2)
    # 단정히 가른 머리와 약모
    for y in range(13, 22):
        cv.sym(y, 15, 15, p['hair'])
    for y in range(4, 13):
        cv.sym(y, 15 + max(0, 7 - y), 23, p['cap'])
    cv.sym(11, 15, 23, p['cap_dk']), cv.sym(12, 15, 23, p['cap_dk'])
    cv.span(13, 22, 36, p['cap_dk'])
    cv.span(7, 23, 24, p['brass']), cv.span(8, 23, 24, shade(p['brass'], 0.8))
    cv.dot(18, 5, shade(p['cap'], 1.2)), cv.dot(19, 5, shade(p['cap'], 1.2))
    # 장갑 낀 손이 든 징발 문서(진홍 밀랍 도장)
    paper_sheet(cv, 30, 32, 10, 11, p['paper'], p['ink'], seal=p['seal'])
    for y in range(41, 48):
        cv.span(y, 31, 38, p['glove'])
        cv.dot(30, y, OUT), cv.dot(39, y, OUT)
    cv.span(40, 31, 38, OUT)
    for x in (32, 34, 36):
        cv.dot(x, 42, p['glove_hi'])
    cv.outline()
    return cv.img


# 정보부 사자(자플랜 정보부 연락관): 기억에 남지 않는 얼굴 — 고른 눈썹, 보통 코, 다문 입, 단정히 빗은 갈색 머리. 목까지 세운 짙은
# 강철빛 외투 깃, 가슴에 손톱만 한 진홍 왕관 표. 품에 가죽 끼우개.
ENVOY = dict(skin=(222, 196, 172), hair=(104, 86, 70), hair_hi=(132, 112, 94), eye=(96, 92, 86), coat=(62, 68, 80), coat_dk=(44, 48, 58),
             coat_hi=(90, 96, 110), crimson=(160, 40, 48), folder=(96, 70, 50), folder_dk=(66, 48, 34))


def envoy(expr):
    p = ENVOY
    cv = Canvas()
    torso(cv, p['coat'])
    for y in range(37, 48):
        cv.dot(23, y, p['coat_dk'])
    for y in range(31, 38):
        cv.sym(y, 17, 22, p['coat'])
        cv.sdot(17, y, p['coat_hi'])
    cv.sym(31, 17, 23, p['coat_hi'])
    cv.span(40, 29, 30, p['crimson']), cv.dot(29, 39, p['crimson']), cv.dot(30, 39, (196, 160, 72))
    neck(cv, p['skin'], x0=21, y0=30, y1=31)
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, shade(p['hair'], 0.9), y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    mouth(cv, 'normal' if expr == 'smile' else expr, y=28, lip=(170, 120, 110), w=2)
    if expr == 'smile':
        cv.sdot(21, 27, (170, 120, 110))  # 자리로만 짓는 웃음
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 21):
        cv.sym(y, 15, 15, p['hair'])
    cv.dot(19, 9, p['hair_hi']), cv.dot(20, 9, p['hair_hi']), cv.dot(20, 10, shade(p['hair'], 0.7)), cv.dot(20, 11, shade(p['hair'], 0.7))
    # 품에 안은 가죽 끼우개
    for y in range(39, 48):
        cv.span(y, 10, 19, p['folder'])
    cv.span(39, 10, 19, shade(p['folder'], 1.2)), cv.span(43, 10, 19, p['folder_dk'])
    cv.dot(19, 41, (196, 160, 72))
    cv.outline()
    return cv.img


# 분필 사내(타르실 노름판 판쟁이): 숯빛 납작모, 귀 뒤에 꽂은 분필, 거뭇한 수염 그루, 늘 씩 웃는 입(이가 보인다), 붉은 조끼와 무명 셔츠.
CHALK = dict(skin=(214, 170, 132), hair=(70, 58, 48), eye=(70, 56, 44), stubble=(104, 86, 72), cap=(60, 54, 62), cap_hi=(96, 88, 96),
             vest=(126, 68, 62), vest_dk=(86, 46, 46), shirt=(206, 196, 170), brass=(176, 140, 60), chalk=(244, 242, 232))


def chalk_man(expr):
    p = CHALK
    cv = Canvas()
    torso(cv, p['shirt'])
    widths = [6, 9, 12, 14, 15, 16, 16, 16, 17, 17, 17, 17]
    for i, hw in enumerate(widths):
        y = 36 + i
        for x in range(24 - hw, 24 + hw):
            if abs(x - 23.5) > max(0.5, 4 - i * 0.4) and abs(x - 23.5) < hw - 3:
                cv.dot(x, y, p['vest'] if x < 37 else p['vest_dk'])
    cv.dot(26, 44, p['brass']), cv.dot(21, 44, p['brass'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    face(cv, p['skin'], [5, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, 'angry' if expr == 'smile' else expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    for y in range(26, 33):
        hw = 8 - max(0, y - 28)
        for x in range(24 - hw, 24 + hw):
            if 27 <= y <= 30 and 19 <= x <= 28:
                continue
            if (x + y * 2) % 3 == 0:
                cv.dot(x, y, p['stubble'])
    if expr in ('normal', 'smile'):
        cv.span(28, 20, 27, OUT), cv.span(29, 21, 26, WHITE), cv.span(30, 22, 25, OUT)  # 씩 웃는 입(이가 보인다)
        cv.dot(19, 27, OUT), cv.dot(28, 27, OUT)
    else:
        mouth(cv, expr, y=29, lip=(150, 92, 80), w=2)
    for y in range(14, 22):
        cv.sym(y, 15, 15, p['hair'])
    # 납작모(챙이 앞으로)
    for y in range(7, 14):
        cv.sym(y, 14 + max(0, 9 - y), 23, p['cap'])
    cv.span(13, 14, 37, p['cap']), cv.span(14, 24, 38, shade(p['cap'], 0.7))
    cv.span(8, 18, 24, p['cap_hi'])
    # 귀 뒤의 분필
    for k in range(4):
        cv.dot(33 + (k + 1) // 2, 15 + k, p['chalk'])
    cv.outline()
    return cv.img


# 장터 감고(장터를 맡은 늙은이): 챙 넓은 펠트 모자, 희끗한 긴 머리를 뒤로 묶었고 짙은 흰 눈썹, 깊은 주름, 짧은 흰 수염. 굳은 얼굴 —
# 웃음 칸도 입꼬리만. 갈색 모직 외투, 짚은 장대. 왼쪽 아래에서 횃불 빛이 비친다(얼굴·어깨 왼쪽이 주황).
WARDEN = dict(skin=(190, 146, 112), hair=(206, 202, 194), hair_dk=(160, 156, 148), eye=(64, 54, 46), hat=(92, 74, 58), hat_dk=(62, 50, 40),
              coat=(110, 86, 64), coat_dk=(80, 62, 46), wood=(128, 98, 64), lit=(236, 160, 96), lit_coat=(170, 110, 64))


def warden(expr):
    p = WARDEN
    cv = Canvas()
    line = shade(p['skin'], 0.72)
    torso(cv, p['coat'])
    for y in range(37, 48):
        cv.dot(24, y, p['coat_dk']), cv.dot(25, y, p['coat_dk'])
    for y in range(38, 48):
        for x in range(7, 11 + (y - 38) // 3):
            cv.dot(x, y, p['lit_coat'])
    neck(cv, p['skin'], x0=21, y0=30, y1=37)
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    cv.sym(16, 19, 22, line)
    cv.sdot(16, 22, line), cv.sdot(16, 24, line), cv.sdot(18, 27, line), cv.sdot(19, 28, line)
    if expr == 'smile':
        cv.sym(21, 17, 20, shade(p['skin'], 0.62)), cv.sym(22, 17, 20, OUT)
        cv.sdot(18, 22, p['eye'])
    else:
        eyes(cv, expr, p['eye'], y=21, x=17)
    by = {'angry': 20, 'surprised': 18}.get(expr, 19)
    for x in range(15, 21):
        cv.sdot(x, by + (1 if expr == 'angry' and x > 18 else 0), p['hair'])
    nose(cv, p['skin'], y=25)
    for y in range(27, 32):
        hw = 7 - max(0, y - 29)
        for x in range(24 - hw, 24 + hw):
            if (x + y) % 2:
                cv.dot(x, y, p['hair'])
    if expr == 'smile':
        cv.span(29, 22, 25, (130, 84, 70)), cv.sdot(21, 28, (130, 84, 70))
    else:
        mouth(cv, 'angry' if expr == 'normal' else expr, y=29, lip=(130, 84, 70), w=2)
    # 횃불 빛: 얼굴 왼쪽 가장자리
    for y in range(18, 30):
        cv.dot(15 + (1 if y > 26 else 0), y, p['lit'])
    # 뒤로 묶은 긴 흰 머리
    for y in range(14, 30):
        cv.sym(y, 14, 14, p['hair'] if y % 3 else p['hair_dk'])
    # 챙 넓은 펠트 모자
    for y in range(4, 12):
        cv.sym(y, 16 + max(0, 6 - y), 23, p['hat'])
    cv.sym(10, 16, 23, p['hat_dk'])
    cv.span(12, 8, 39, p['hat_dk']), cv.span(13, 10, 37, p['hat'])
    cv.dot(9, 12, p['lit']), cv.dot(10, 12, p['lit'])
    # 짚은 장대
    for y in range(6, H):
        cv.dot(40, y, p['wood']), cv.dot(41, y, shade(p['wood'], 0.7))
    fist(cv, 37, 38, p['skin'], w=7)
    cv.outline()
    return cv.img


for _name, _fn in (('hedel', hedel), ('wieg', wieg), ('levy_officer', levy_officer), ('envoy', envoy), ('chalk_man', chalk_man),
                   ('warden', warden)):
    PEOPLE[_name] = _fn


# ───────── M11: 하렌 하류(15~16장) ─────────

# 나루 아낙(하렌 나루 마을, 피란 의뢰를 내는 이): 볕에 그은 얼굴, 짙은 눈썹, 뒤로 틀어 올린 머리를 무명 수건으로 동였다(정수리의 매듭),
# 바랜 푸른 저고리, 목에 건 흰 앞치마, 걷어붙인 소매 — 가슴께로 올린 손에 젖은 행주.
WIFE = dict(skin=(206, 160, 124), hair=(64, 48, 38), hair_hi=(96, 74, 58), eye=(70, 54, 42), cloth=(108, 124, 146), cloth_dk=(80, 92, 112),
            apron=(222, 214, 192), apron_dk=(184, 176, 156), towel=(228, 222, 204), towel_dk=(180, 172, 152), rag=(170, 176, 170))


def ferry_wife(expr):
    p = WIFE
    cv = Canvas()
    line = shade(p['skin'], 0.8)
    # 틀어 올린 머리 덩이(정수리 뒤로 조금 보인다)
    for y in range(4, 9):
        cv.sym(y, 18 + max(0, 6 - y), 23, p['hair'])
    torso(cv, p['cloth'])
    for y in range(37, 48):
        cv.sym(y, 8, 10, p['cloth_dk'])
    # 흰 앞치마와 목끈
    for y in range(39, 48):
        cv.sym(y, 24 - min(9, 5 + (y - 39)), 23, p['apron'])
    cv.sym(39, 19, 23, p['apron_dk'])
    for y in range(33, 39):
        cv.sdot(19, y, p['apron_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=37)
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    cv.sdot(16, 23, line)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=16, w=5)
    brows(cv, expr, p['hair'], y=18, x=17, w=3)
    nose(cv, p['skin'], y=25)
    mouth(cv, expr, y=28, lip=(160, 96, 84), w=2)
    # 가운데 가르마로 뒤로 넘긴 머리, 귀를 덮는 옆머리
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 24):
        cv.sym(y, 15, 15, p['hair'])
    cv.span(9, 23, 24, shade(p['hair'], 0.7))
    cv.dot(19, 10, p['hair_hi']), cv.dot(28, 10, p['hair_hi'])
    # 머리를 동인 무명 수건과 정수리 매듭
    cv.sym(11, 16, 23, p['towel']), cv.sym(12, 15, 23, p['towel_dk'])
    cv.span(6, 22, 25, p['towel']), cv.span(7, 21, 26, p['towel_dk'])
    cv.dot(20, 5, p['towel']), cv.dot(27, 5, p['towel'])
    # 가슴께로 올린 손(걷어붙인 소매)과 젖은 행주
    arm_up(cv, 31, p['skin'], p['cloth'], top=40)
    for y in range(36, 41):
        cv.span(y, 36, 39, p['rag'])
    cv.span(41, 37, 38, p['rag'])
    cv.outline()
    return cv.img


# 화덕 노인(피란 행렬 맨 앞, 사십 년 된 불): 볕과 그을음에 검붉은 얼굴, 깊은 주름, 성긴 흰 머리를 감은 낡은 수건, 짧은 흰 수염 그루,
# 뺨·이마의 그을음 자국. 어깨의 지게 멜빵, 머리 뒤로 지게에 얹은 둥근 흙 화덕(숯불이 비친다)과 양옆의 지게 뿔.
HEARTH_ELDER = dict(skin=(186, 136, 102), hair=(214, 210, 200), eye=(64, 50, 40), soot=(78, 68, 64), towel=(128, 114, 94),
                    coat=(112, 98, 82), coat_dk=(82, 72, 60), strap=(150, 128, 88), clay=(170, 104, 70), clay_dk=(118, 70, 48),
                    clay_hi=(206, 146, 102), ember=(250, 150, 60), ember_hi=(255, 226, 140), wood=(110, 84, 58))


def hearth_elder(expr):
    p = HEARTH_ELDER
    # 뒤 칸: 지게 뿔 둘과, 보는 쪽 오른 어깨 너머로 솟은 둥근 흙 화덕(위 테의 숯불, 옆 아궁이의 불빛)
    back = Canvas()
    for y in range(6, 40):
        back.dot(9, y, p['wood']), back.dot(10, y, shade(p['wood'], 0.7))
        back.dot(40, y, p['wood']), back.dot(41, y, shade(p['wood'], 0.7))
    cx, cy, rx, ry = 33, 17, 9, 12
    for y in range(cy - ry, cy + ry + 1):
        hw = round(rx * max(0.0, 1 - ((y - cy) / ry) ** 2) ** 0.5)
        back.span(y, cx - hw, cx + hw, p['clay'])
        back.dot(cx + hw, y, p['clay_dk']), back.dot(cx + hw - 1, y, p['clay_dk'])
        back.dot(cx - hw + 1, y, p['clay_hi'])
    back.span(cy - ry, cx - 3, cx + 3, p['clay_hi'])
    for x in range(cx - 4, cx + 5, 2):
        back.dot(x, cy - ry + 1, p['ember'] if x % 4 else p['ember_hi'])
    for y in range(cy + 1, cy + 6):
        back.span(y, cx + 2, cx + 6, p['ember'] if y % 2 else (200, 70, 40))
    back.span(cy + 3, cx + 3, cx + 5, p['ember_hi'])
    back.outline()
    cv = Canvas()
    line = shade(p['skin'], 0.7)
    torso(cv, p['coat'])
    for y in range(37, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
    # 지게 멜빵(양 어깨에서 겨드랑이로)
    for y in range(36, 48):
        cv.sdot(14 + (y - 36) // 3, y, p['strap']), cv.sdot(15 + (y - 36) // 3, y, shade(p['strap'], 0.75))
    neck(cv, p['skin'], x0=21, y0=30, y1=37)
    cv.sym(33, 22, 23, line)
    face(cv, p['skin'], [5, 6, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3], top=12)
    # 벗어진 정수리(검버섯 두 점)
    for y in range(8, 12):
        cv.sym(y, 16 + max(0, 10 - y), 23, p['skin'])
    cv.dot(20, 9, line), cv.dot(27, 10, line)
    # 깊은 주름
    cv.sym(15, 19, 22, line), cv.sym(17, 20, 22, line)
    cv.sdot(16, 21, line), cv.sdot(16, 23, line)
    cv.sdot(19, 26, line), cv.sdot(19, 27, line), cv.sdot(20, 28, line)
    if expr == 'normal':
        cv.sym(21, 17, 20, OUT), cv.sdot(18, 22, p['eye']), cv.sdot(19, 22, p['eye'])  # 실눈(불을 오래 본 눈)
    else:
        eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=16, w=5)
    nose(cv, p['skin'], y=24)
    # 짧은 흰 수염 그루
    for y in range(27, 32):
        hw = 7 - max(0, y - 29)
        for x in range(24 - hw, 24 + hw):
            if (x * 3 + y) % 3 == 0:
                cv.dot(x, y, p['hair'])
    mouth(cv, expr, y=29, lip=(130, 80, 66), w=2)
    # 그을음 자국: 이마·뺨·코끝
    for x, y in ((18, 14), (19, 14), (29, 16), (16, 25), (17, 26), (31, 24), (30, 25), (26, 13), (24, 26)):
        cv.dot(x, y, p['soot'])
    # 관자놀이의 성긴 흰 머리, 이마에 질끈 감은 낡은 수건(옆 매듭)
    for y in range(14, 20, 2):
        cv.sdot(15, y, p['hair'])
    cv.sym(11, 15, 23, p['towel']), cv.sym(12, 15, 23, shade(p['towel'], 0.8))
    for x, y in ((14, 12), (13, 13), (12, 13), (13, 14)):
        cv.dot(x, y, p['towel'])
    cv.outline()
    back.img.alpha_composite(cv.img)
    out = Canvas()
    out.img, out.px = back.img, back.img.load()
    out.outline()
    return out.img


# 뱃사공 할머니(하류 둑길, 배 없는 사공): 바람과 볕에 깎인 검게 그은 얼굴, 깊은 주름, 꼿꼿한 목과 차분히 내리뜬 눈(하오체의 위엄).
# 바랜 쪽빛 머릿수건을 턱 아래로 묶었고 이마에 흰 머리 몇 올. 짙은 갈색 겉옷. 앞에 든 손에 끝이 반듯하게 잘린 밧줄 매듭.
GRANNY = dict(skin=(160, 112, 82), hair=(222, 218, 208), eye=(60, 48, 40), scarf=(70, 84, 112), scarf_dk=(50, 60, 82), scarf_hi=(98, 114, 142),
              coat=(98, 78, 62), coat_dk=(72, 56, 44), rope=(204, 180, 128), rope_dk=(150, 126, 84), cut=(240, 224, 184))


def boat_granny(expr):
    p = GRANNY
    cv = Canvas()
    line = shade(p['skin'], 0.74)
    torso(cv, p['coat'], top=37)
    for y in range(38, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
        cv.sym(y, 22, 23, p['coat_dk'])
    neck(cv, p['skin'], x0=22, y0=30, y1=38)
    cv.sym(34, 22, 23, line)
    face(cv, p['skin'], [5, 6, 7, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3], top=12)
    # 깊은 주름: 이마 두 줄, 눈꼬리, 팔자, 입가
    cv.sym(15, 19, 22, line), cv.sym(17, 20, 22, line)
    cv.sdot(16, 22, line), cv.sdot(16, 21, line)
    cv.sdot(18, 26, line), cv.sdot(19, 27, line), cv.sdot(20, 29, line), cv.sdot(20, 30, line)
    if expr == 'normal':
        cv.sym(21, 17, 20, shade(p['skin'], 0.6)), cv.sym(22, 17, 20, OUT), cv.sdot(18, 22, p['eye'])  # 차분히 내리뜬 눈
    else:
        eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=24)
    mouth(cv, 'normal' if expr == 'smile' else expr, y=29, lip=(118, 72, 60), w=2)
    if expr == 'smile':
        cv.sdot(21, 28, (118, 72, 60))
    # 쪽빛 머릿수건: 이마까지 덮고 얼굴 옆을 감싸 턱 아래에서 묶었다, 이마 밑으로 흰 머리 몇 올
    for y in range(6, 17):
        cv.sym(y, 14 + max(0, 10 - y), 23, p['scarf'])
    for y in range(17, 31):
        cv.sym(y, 14, 15 if y < 28 else 16 + (y - 28), p['scarf'])
    cv.span(16, 16, 31, p['scarf_dk'])
    for y in range(8, 16, 3):
        for x in range(17 + (y % 2), 31, 4):
            cv.dot(x, y, p['scarf_hi'])
    for x in (17, 20, 27, 30):
        cv.dot(x, 17, p['hair'])
    cv.sym(31, 20, 23, p['scarf_dk']), cv.sym(32, 21, 23, p['scarf'])
    cv.span(33, 22, 25, p['scarf']), cv.dot(21, 34, p['scarf_dk']), cv.dot(26, 34, p['scarf_dk']), cv.dot(20, 35, p['scarf_dk'])
    # 앞에 든 손과 잘린 밧줄 매듭(끝 셋이 반듯하다)
    for y in range(39, 44):
        cv.span(y, 31, 36, p['rope'] if (y + 31) % 2 else p['rope_dk'])
    cv.span(38, 32, 35, p['rope'])
    for k, (x, y) in enumerate(((37, 44), (32, 44), (34, 45))):
        cv.dot(x, y, p['rope']), cv.dot(x, y + 1, p['rope_dk']), cv.dot(x, y + 2, p['cut'])
    fist(cv, 29, 41, p['skin'], w=7)
    cv.outline()
    return cv.img


# 젊은 집검관(벨류엔 마법청): 스물 남짓. 단정히 깎은 짙은 머리(옆 가르마), 앳된 얼굴에 굳은 입, 몸에 맞춘 짙은 남색 코트(목까지 세운
# 은 깃), 두 어깨의 가죽 어깨받이, 가슴에 줄로 건 은 호루라기. 웃음 칸도 입꼬리만 — 조문을 읽듯 말한다.
INSPECTOR = dict(skin=(228, 198, 172), hair=(52, 44, 42), hair_hi=(84, 74, 70), eye=(76, 86, 104), coat=(31, 42, 74), coat_dk=(20, 28, 52),
                 coat_hi=(52, 66, 108), leather=(92, 66, 48), silver=(184, 194, 208), silver_hi=(232, 236, 242))


def inspector(expr):
    p = INSPECTOR
    cv = Canvas()
    torso(cv, p['coat'])
    for y in range(38, 48):
        cv.span(y, 23, 24, p['coat_dk'])
    for y in range(38, 44):
        cv.sym(y, 9, 13, p['leather'])
    cv.sym(38, 10, 12, shade(p['leather'], 1.2))
    # 은 호루라기: 깃에서 내려온 줄 끝
    for k in range(6):
        cv.dot(20 - k // 2, 37 + k, p['silver'])
    cv.span(43, 16, 18, p['silver_hi']), cv.span(44, 16, 18, p['silver']), cv.dot(15, 44, p['silver'])
    neck(cv, p['skin'], x0=21, y0=30, y1=33)
    # 목까지 세운 은 깃
    for y in range(33, 37):
        cv.sym(y, 19, 23, p['coat'])
    cv.sym(33, 19, 23, p['silver']), cv.sym(36, 19, 23, p['silver'])
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 7, 6, 5, 4], top=12)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, 'normal' if expr == 'smile' else expr, p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    if expr == 'smile':
        cv.sym(28, 22, 23, (168, 112, 104)), cv.sdot(21, 27, (168, 112, 104))  # 입꼬리만
    else:
        mouth(cv, expr, y=28, lip=(168, 112, 104), w=2)
    # 단정한 옆 가르마
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 21):
        cv.sym(y, 15, 15, p['hair'])
    cv.span(9, 19, 19, p['skin'])
    for x in range(20, 31):
        cv.dot(x, 10, p['hair_hi'] if x % 3 else p['hair'])
    cv.outline()
    return cv.img


# 아르노 키스(벨류엔 장교, 원작 삽화 71 오른쪽): 쉰 남짓. 뒤로 넘긴 짧은 잿빛 머리, 숱 많은 잿빛 턱수염, 깊이 팬 눈두덩과 굵은 눈썹,
# 볕에 탄 주름진 얼굴. 짙은 남색 군복 외투(높은 깃·놋쇠 단추), 놋쇠 테 견장, 어깨에서 가슴으로 내려오는 가죽 띠.
ARNO = dict(skin=(200, 158, 128), hair=(150, 146, 140), hair_dk=(110, 106, 100), beard=(164, 160, 154), beard_dk=(122, 118, 112),
            eye=(70, 76, 84), coat=(30, 38, 62), coat_dk=(20, 26, 44), coat_hi=(52, 62, 94), brass=(186, 150, 70), strap=(110, 76, 50))


def arno(expr):
    p = ARNO
    cv = Canvas()
    line = shade(p['skin'], 0.74)
    torso(cv, p['coat'])
    for y in range(37, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
    for y in range(40, 48, 3):
        cv.dot(25, y, p['brass'])
    for y in range(37, 48):
        cv.dot(24, y, p['coat_hi'])
    # 놋쇠 테 견장
    for y in range(37, 40):
        cv.sym(y, 9, 14, p['coat_hi'])
    cv.sym(37, 9, 14, p['brass']), cv.sym(40, 9, 14, p['brass'])
    # 가죽 띠(보는 쪽 오른 어깨에서 가슴으로)
    for k in range(11):
        cv.dot(33 - k, 37 + k, p['strap']), cv.dot(34 - k, 37 + k, shade(p['strap'], 0.8))
    neck(cv, p['skin'], x0=21, y0=30, y1=34)
    for y in range(32, 37):
        cv.sym(y, 18, 23, p['coat'])
    cv.sym(32, 18, 23, p['coat_hi'])
    face(cv, p['skin'], [6, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5], top=12)
    cv.sym(15, 19, 22, line), cv.sdot(16, 21, line), cv.sdot(16, 22, line)
    # 깊이 팬 눈두덩
    cv.sym(20, 17, 20, shade(p['skin'], 0.78))
    eyes(cv, 'angry' if expr == 'normal' else expr, p['eye'], y=21, x=17)
    brows(cv, 'angry' if expr in ('normal', 'angry') else expr, p['hair_dk'], y=19, x=16, w=5)
    brows(cv, 'angry' if expr in ('normal', 'angry') else expr, p['hair'], y=18, x=16, w=4)
    nose(cv, p['skin'], y=24)
    # 숱 많은 턱수염: 뺨 아래부터 턱까지 덮는다
    for y in range(25, 35):
        hw = 9 if y < 31 else 9 - (y - 30) * 2
        for x in range(24 - hw, 24 + hw):
            if y < 27 and abs(x - 23.5) < 6:
                continue
            cv.dot(x, y, p['beard'] if (x + y) % 3 else p['beard_dk'])
    cv.sym(27, 20, 23, p['beard_dk'])
    mouth(cv, 'normal' if expr == 'smile' else expr, y=29, lip=(120, 82, 72), w=2)
    if expr == 'smile':
        cv.sdot(21, 28, (120, 82, 72))
    # 뒤로 넘긴 짧은 잿빛 머리
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 22):
        cv.sym(y, 15, 15, p['hair_dk'])
    for x, y in ((18, 10), (21, 9), (26, 9), (29, 10), (23, 11)):
        cv.dot(x, y, p['hair_dk'])
    cv.outline()
    return cv.img


# 사호(결계형 아이, 열여섯쯤 — 원작 삽화 71 가운데): 키 크고 마른 몸, 긴 목, 눈을 덮은 헝클어진 검은 앞머리(놀랄 때만 한쪽 눈이
# 비친다), 창백하고 패인 볼, 누렇게 바랜 누더기 저고리(해진 깃), 가슴에 은빛 동그라미.
SAHO = dict(skin=(222, 204, 188), hair=(36, 32, 40), hair_hi=(70, 66, 80), eye=(110, 120, 130), rag=(176, 166, 140), rag_dk=(136, 126, 106),
            rag_hi=(204, 196, 172), silver=(200, 208, 220), silver_dk=(150, 158, 172))


def saho(expr):
    p = SAHO
    cv = Canvas()
    line = shade(p['skin'], 0.84)
    torso(cv, p['rag'], top=38)
    for y in range(39, 48):
        cv.sym(y, 8, 10, p['rag_dk'])
    for x, y in ((12, 41), (14, 44), (33, 43), (35, 46), (17, 47), (30, 46)):
        cv.dot(x, y, p['rag_dk'])
    for x, y in ((10, 40), (36, 40), (38, 44)):
        cv.dot(x, y, p['rag_hi'])
    # 해진 깃(V)
    for k in range(5):
        cv.sdot(21 - k // 2, 38 + k, p['rag_dk'])
    # 가슴의 은빛 동그라미
    for x, y in ((28, 41), (29, 41), (30, 42), (30, 43), (29, 44), (28, 44), (27, 43), (27, 42)):
        cv.dot(x, y, p['silver'])
    cv.dot(30, 41, p['silver_dk']), cv.dot(27, 44, p['silver_dk'])
    neck(cv, p['skin'], x0=21, y0=29, y1=38)
    face(cv, p['skin'], [5, 6, 7, 7, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 7, 6, 5, 4, 3], top=11)
    cv.sdot(17, 24, line), cv.sdot(17, 25, line)  # 패인 볼
    nose(cv, p['skin'], y=24)
    lip = (170, 128, 122)
    if expr == 'smile':
        cv.sym(28, 22, 23, lip), cv.sdot(21, 27, lip)
    elif expr == 'surprised':
        cv.sym(27, 23, 23, OUT), cv.sym(28, 23, 23, OUT)
    elif expr == 'angry':
        cv.sym(28, 21, 23, lip), cv.sdot(20, 29, lip)
    else:
        cv.sym(28, 22, 23, lip)
    # 눈을 덮은 헝클어진 앞머리: 놀랄 때만 왼쪽 눈 하나가 틈으로 비친다
    for y in range(6, 15):
        cv.sym(y, 14 + max(0, 9 - y), 23, p['hair'])
    for y in range(15, 24):
        cv.sym(y, 14, 23 if y < 22 else 15, p['hair'])
    for x, y0 in ((16, 24), (18, 23), (20, 24), (22, 23), (25, 24), (27, 23), (29, 24), (31, 23)):
        for y in range(22, y0 + 1):
            cv.dot(x, y, p['hair'])
    for y in range(22, 30):
        cv.sdot(15, y, p['hair'])
        if y % 2:
            cv.sdot(14, y, p['hair'])
    if expr == 'surprised':
        for x in (18, 19):
            cv.dot(x, 20, WHITE), cv.dot(x, 21, p['eye'])
        cv.dot(19, 21, shade(p['eye'], 0.5))
    for x, y in ((18, 8), (22, 7), (27, 8), (30, 11), (16, 12), (25, 16), (20, 18)):
        cv.dot(x, y, p['hair_hi'])
    for x, y in ((13, 9), (12, 12), (34, 10), (35, 13), (21, 5), (26, 5)):
        cv.dot(x, y, p['hair'])
    cv.outline()
    return cv.img


# 수송대장(자플랜 기름 수송대, 서른쯤): 강철 청색 약모(황동 표), 짧은 갈색 머리, 찡그린 눈썹과 관자놀이의 땀방울, 진홍 깃의 강철 청색
# 웃옷, 가죽 장갑 낀 손에 뚜껑을 연 회중시계(사슬이 늘어졌다) — 늘 늦었다.
CONVOY = dict(skin=(220, 186, 156), hair=(96, 74, 56), eye=(70, 80, 96), cap=(96, 116, 142), cap_dk=(64, 78, 102), brass=(196, 160, 72),
              brass_hi=(255, 226, 120), coat=(96, 116, 142), coat_dk=(64, 78, 102), coat_hi=(134, 154, 180), crimson=(150, 36, 44),
              glove=(92, 64, 44), watch=(236, 232, 214), sweat=(160, 206, 236))


def convoy_chief(expr):
    p = CONVOY
    cv = Canvas()
    torso(cv, p['coat'])
    for y in range(37, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
        cv.dot(24, y, p['coat_hi'])
    for y in range(40, 48, 3):
        cv.dot(23, y, p['brass'])
    neck(cv, p['skin'], x0=21, y0=30, y1=34)
    for y in range(33, 37):
        cv.sym(y, 19, 23, p['crimson'])
    cv.sym(33, 19, 23, shade(p['crimson'], 1.25))
    face(cv, p['skin'], [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4], top=12)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, 'angry' if expr in ('normal', 'angry') else expr, p['hair'], y=19, x=17, w=4)
    cv.sym(18, 22, 23, shade(p['skin'], 0.8))  # 찡그린 미간
    nose(cv, p['skin'], y=25)
    if expr == 'angry':
        cv.sym(28, 21, 23, OUT), cv.sym(29, 21, 23, OUT), cv.sym(30, 22, 23, (170, 90, 80))  # 「늦었다!」
    elif expr == 'smile':
        cv.sym(28, 22, 23, (160, 104, 96)), cv.sdot(21, 27, (160, 104, 96))
    else:
        mouth(cv, 'angry' if expr == 'normal' else expr, y=28, lip=(160, 104, 96), w=2)
    # 관자놀이의 땀방울
    cv.dot(33, 18, p['sweat']), cv.dot(33, 19, p['sweat']), cv.dot(34, 20, p['sweat'])
    # 짧은 머리와 약모(황동 표, 짙은 띠, 챙)
    for y in range(13, 21):
        cv.sym(y, 15, 15, p['hair'])
    for y in range(4, 12):
        cv.sym(y, 15 + max(0, 7 - y), 23, p['cap'])
    cv.sym(11, 15, 23, p['cap_dk']), cv.sym(12, 15, 23, p['cap_dk'])
    cv.span(13, 14, 33, p['cap_dk'])
    cv.span(7, 23, 24, p['brass']), cv.span(8, 23, 24, shade(p['brass'], 0.8))
    cv.dot(18, 5, shade(p['cap'], 1.2)), cv.dot(19, 5, shade(p['cap'], 1.2))
    # 장갑 낀 손에 든 뚜껑 연 회중시계와 늘어진 사슬
    for y in range(31, 35):
        cv.span(y, 35, 40, p['brass'])
    cv.span(31, 36, 39, p['brass_hi'])
    for y in range(35, 41):
        cv.span(y, 34, 41, p['brass'])
    for y in range(36, 40):
        cv.span(y, 35, 40, p['watch'])
    cv.dot(37, 37, OUT), cv.dot(37, 38, OUT), cv.dot(38, 38, OUT)
    for x, y in ((33, 41), (32, 42), (31, 43), (30, 44)):
        cv.dot(x, y, p['brass'])
    for y in range(41, 48):
        cv.span(y, 34, 41, p['glove'])
        cv.dot(33, y, OUT), cv.dot(42, y, OUT)
    for x in (35, 37, 39):
        cv.dot(x, 42, shade(p['glove'], 1.3))
    cv.outline()
    return cv.img


for _name, _fn in (('ferry_wife', ferry_wife), ('hearth_elder', hearth_elder), ('boat_granny', boat_granny), ('inspector', inspector),
                   ('arno', arno), ('saho', saho), ('convoy_chief', convoy_chief)):
    PEOPLE[_name] = _fn


# ───────── M12(17~19장 — 로엔 서쪽에서 아르베인 관문까지) ─────────

M12_FACE = [5, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 7, 6, 5, 4]
M12_THIN = [5, 6, 7, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3]


def m12_head(cv, expr, p, rows=M12_FACE, top=12, wrinkles=False, lip=LIP, mouth_expr=None, brow=None):
    """얼굴 · 눈 · 눈썹 · 코 · 입(눈 21줄 기준). wrinkles 면 이마 · 눈꼬리 · 팔자 주름."""
    face(cv, p['skin'], rows, top=top)
    if wrinkles:
        line = shade(p['skin'], 0.74)
        cv.sym(15, 19, 22, line), cv.sym(17, 20, 22, line)
        cv.sdot(16, 22, line), cv.sdot(18, 26, line), cv.sdot(19, 27, line), cv.sdot(20, 29, line)
    eyes(cv, expr, p['eye'], y=21, x=17)
    brows(cv, expr, brow or p['hair'], y=19, x=17, w=4)
    nose(cv, p['skin'], y=25)
    mouth(cv, mouth_expr or expr, y=28, lip=lip, w=2)


def m12_short_hair(cv, color, hi=None, top=9, side=20):
    """짧게 친 머리: 위가 평평하고 옆머리가 귀 위까지."""
    for y in range(top, 15):
        cv.sym(y, 15 + (1 if y == top else 0), 23, color)
    for y in range(15, side):
        cv.sym(y, 15, 15, color)
    if hi:
        for x in range(18, 31, 3):
            cv.dot(x, top + 1, hi)


# 노마 삼형제(자플랜 무가 노마 가문): 각지게 재단한 강철 회색 상의(가운데 여밈선), 진홍 깃, 왼 가슴의 놋쇠 단추 — 순번대로 하나 · 둘 · 셋.
NOMA = dict(coat=(126, 132, 142), coat_dk=(86, 92, 104), coat_hi=(164, 170, 180), crimson=(150, 36, 44), brass=(206, 168, 76),
            skin=(220, 184, 150), hair=(46, 40, 38), hair_hi=(80, 72, 66), eye=(70, 66, 60), scar=(200, 140, 128))


def noma_body(cv, p, buttons, top=37, neck_top=30):
    torso(cv, p['coat'], top=top)
    for y in range(top + 1, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
        cv.dot(23, y, p['coat_dk'])
    cv.sym(top + 1, 12, 15, p['coat_hi'])
    for k in range(buttons):
        cv.dot(30, top + 3 + k * 3, p['brass']), cv.dot(31, top + 3 + k * 3, shade(p['brass'], 0.75))
    neck(cv, p['skin'], x0=21, y0=neck_top, y1=top - 3)
    for y in range(top - 4, top):
        cv.sym(y, 18, 23, p['crimson'])
    cv.sym(top - 4, 18, 23, shade(p['crimson'], 1.3))


def han_noma(expr):
    """한 노마(장남): 짧게 친 평평한 머리, 각진 턱, 왼쪽 눈썹 끝을 가로지른 흉, 굳게 다문 입. 단추 하나."""
    p = NOMA
    cv = Canvas()
    noma_body(cv, p, 1)
    m12_head(cv, 'angry' if expr == 'normal' else expr, p, rows=[6, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6],
             mouth_expr='normal' if expr in ('normal', 'smile') else expr, lip=(150, 100, 90))
    cv.dot(30, 18, p['scar']), cv.dot(31, 19, p['scar']), cv.dot(29, 20, p['scar']), cv.dot(32, 18, p['scar'])
    m12_short_hair(cv, p['hair'], p['hair_hi'])
    cv.outline()
    return cv.img


def i_noma(expr):
    """이 노마(차남): 형과 엇비슷한 얼굴(흉 없음), 더 마르고 목이 길다, 셈하느라 살짝 벌린 입. 단추 둘."""
    p = NOMA
    cv = Canvas()
    noma_body(cv, p, 2, top=39)
    m12_head(cv, expr, p, rows=M12_THIN, lip=(150, 100, 90), mouth_expr='surprised' if expr == 'normal' else expr)
    m12_short_hair(cv, p['hair'], p['hair_hi'])
    cv.outline()
    return cv.img


def yo_noma(expr):
    """요 노마(막내, 열여덟쯤): 정수리에 뻗친 짧은 머리, 볼의 주근깨, 아직 각이 없는 둥근 턱. 단추 셋."""
    p = dict(NOMA, skin=(228, 192, 160))
    cv = Canvas()
    noma_body(cv, p, 3)
    m12_head(cv, expr, p, rows=[6, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4, 3], lip=(170, 104, 96))
    for x, y in ((18, 24), (19, 25), (20, 24), (17, 25)):
        cv.sdot(x, y, (186, 126, 96))
    m12_short_hair(cv, p['hair'], p['hair_hi'], top=10)
    for x, y in ((18, 8), (19, 9), (22, 7), (23, 8), (26, 8), (27, 9), (30, 9)):
        cv.dot(x, y, p['hair'])
    cv.outline()
    return cv.img


# 노엘(벨류엔 회수과 결계형 술사, 스물여덟): 어깨에 닿는 바랜 갈색 머리, 창백하고 마른 얼굴, 눈 밑 그늘, 얕은 숨에 벌어진 입.
# 회색 여행 외투(목 뒤로 젖힌 두건).
NOEL = dict(skin=(232, 212, 196), hair=(132, 104, 82), hair_hi=(162, 134, 108), eye=(96, 104, 92), coat=(118, 120, 122), coat_dk=(86, 88, 92),
            hood=(98, 100, 104))


def noel(expr):
    p = NOEL
    cv = Canvas()
    for y in range(33, 40):
        cv.sym(y, 11, 18, p['hood'])
    torso(cv, p['coat'], top=37)
    for y in range(38, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
        cv.dot(23, y, p['coat_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=37)
    m12_head(cv, expr, p, rows=M12_THIN, lip=(168, 120, 116), mouth_expr='surprised' if expr == 'normal' else expr)
    cv.sym(23, 17, 20, shade(p['skin'], 0.84))
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 35):
        cv.sym(y, 13, 15 if y < 30 else 16, p['hair'])
    for x in (17, 21, 26, 30):
        cv.dot(x, 10, p['hair_hi'])
    cv.outline()
    return cv.img


# 파스칼(회수과 서기, 스물 남짓): 헝클어진 밤색 머리, 놀라 벌린 입이 잦다, 회색 외투, 손에 쥔 소문 카드 한 장.
PASCAL = dict(skin=(230, 198, 170), hair=(120, 78, 50), hair_hi=(156, 106, 70), eye=(92, 80, 64), coat=(112, 114, 118), coat_dk=(80, 82, 88),
              card=(236, 230, 210), ink=(80, 70, 60))


def pascal(expr):
    p = PASCAL
    cv = Canvas()
    torso(cv, p['coat'], top=37)
    for y in range(38, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
        cv.dot(23, y, p['coat_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    m12_head(cv, expr, p, lip=(170, 112, 100))
    for y in range(7, 15):
        cv.sym(y, 14 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 21):
        cv.sym(y, 14, 15, p['hair'])
    for x, y in ((16, 6), (20, 5), (25, 6), (29, 5), (33, 7), (13, 11), (34, 12), (19, 15), (27, 15)):
        cv.dot(x, y, p['hair'])
    for x in (18, 23, 28):
        cv.dot(x, 9, p['hair_hi'])
    for y in range(34, 44):
        cv.span(y, 33, 40, p['card'])
    for y in (36, 38, 40):
        cv.span(y, 35, 38, p['ink'])
    fist(cv, 32, 42, p['skin'], w=7)
    cv.outline()
    return cv.img


# 곡물청 관문지기(예순 남짓): 성긴 흰 머리, 흰 수염 그루터기, 깊은 주름, 밀짚 빛 조끼에 갈색 웃옷, 허리에 열쇠 꾸러미(칼은 없다).
KEEPER12 = dict(skin=(196, 150, 116), hair=(218, 214, 204), eye=(66, 56, 46), stubble=(196, 190, 180), vest=(206, 176, 110),
                vest_dk=(166, 136, 80), shirt=(120, 92, 70), key=(176, 166, 140), key_dk=(120, 110, 92))


def grain_keeper(expr):
    p = KEEPER12
    cv = Canvas()
    torso(cv, p['shirt'], top=37)
    for y in range(38, 48):
        cv.sym(y, 7, 17, p['vest'])
        cv.sym(y, 7, 8, p['vest_dk'])
    for x, y in ((34, 43), (36, 44), (35, 46), (37, 46), (34, 47)):
        cv.dot(x, y, p['key']), cv.dot(x + 1, y, p['key_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    m12_head(cv, expr, p, wrinkles=True, lip=(140, 92, 80))
    for y in range(26, 33):
        for x in range(17, 31):
            if (x + y) % 2 and cv.get(x, y)[3] and not (y in (28, 29) and 21 <= x <= 26):
                cv.dot(x, y, p['stubble'])
    for y in range(10, 13):
        cv.sym(y, 17 + max(0, 11 - y), 23, p['hair'])
    for y in range(13, 22):
        cv.sym(y, 15, 15, p['hair'])
    cv.outline()
    return cv.img


# 수레꾼(곡물청): 볕에 검게 탄 얼굴, 이마에 맨 땀수건, 헝클어진 갈색 머리, 단추 하나 없는 밀짚 빛 조끼.
CARTER = dict(skin=(176, 124, 88), hair=(92, 66, 46), eye=(60, 48, 40), band=(176, 160, 128), vest=(204, 172, 104), vest_dk=(160, 130, 76),
              shirt=(140, 120, 96))


def carter(expr):
    p = CARTER
    cv = Canvas()
    torso(cv, p['shirt'], top=37)
    for y in range(38, 48):
        cv.sym(y, 7, 18, p['vest'])
        cv.sym(y, 7, 8, p['vest_dk'])
    cv.dot(30, 41, (120, 96, 60)), cv.dot(30, 47, (120, 96, 60))
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    m12_head(cv, expr, p, lip=(130, 80, 66))
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 20):
        cv.sym(y, 15, 15, p['hair'])
    cv.span(14, 15, 32, p['band']), cv.span(15, 15, 32, shade(p['band'], 0.8))
    cv.dot(14, 15, p['band']), cv.dot(13, 16, p['band']), cv.dot(13, 17, shade(p['band'], 0.8))
    cv.outline()
    return cv.img


# 밀밭 노인(로엔 들): 챙 넓은 밀짚모자, 볕에 탄 주름진 얼굴, 흰 수염, 밀색 웃옷, 어깨에 걸친 낫.
WHEAT_ELDER = dict(skin=(190, 140, 100), hair=(220, 216, 206), eye=(64, 54, 44), hat=(226, 196, 120), hat_dk=(180, 150, 84), shirt=(196, 170, 120),
                   shirt_dk=(150, 126, 86), blade=(190, 194, 198), handle=(120, 90, 60))


def wheat_elder(expr):
    p = WHEAT_ELDER
    cv = Canvas()
    torso(cv, p['shirt'], top=37)
    for y in range(38, 48):
        cv.sym(y, 8, 10, p['shirt_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    m12_head(cv, expr, p, wrinkles=True, lip=(130, 84, 70))
    for y in range(27, 35):
        hw = 8 if y < 31 else 8 - (y - 30) * 2
        for x in range(24 - hw, 24 + hw):
            if y < 29 and abs(x - 23.5) < 4:
                continue
            cv.dot(x, y, p['hair'] if (x + y) % 3 else shade(p['hair'], 0.85))
    mouth(cv, expr, y=28, lip=(130, 84, 70), w=2)
    for y in range(3, 12):
        cv.sym(y, 15 + max(0, 6 - y), 23, p['hat'])
    cv.sym(10, 15, 23, p['hat_dk']), cv.sym(11, 15, 23, p['hat_dk'])
    cv.span(12, 5, 42, p['hat']), cv.span(13, 6, 41, p['hat_dk'])
    for x in range(8, 40, 3):
        cv.dot(x, 12, shade(p['hat'], 1.08))
    for k in range(12):
        cv.dot(38 - k // 3, 47 - k, p['handle'])
    for x, y in ((35, 35), (36, 34), (38, 33), (40, 33), (42, 34), (43, 36), (44, 38)):
        cv.dot(x, y, p['blade'])
    cv.outline()
    return cv.img


# 상주 여자(세관 마을): 흰 삼베 상복 머릿수건(이마까지 덮어 턱 아래로), 흰 삼베 저고리, 울어서 붉은 눈가.
MOURNER = dict(skin=(226, 196, 172), hair=(50, 42, 40), eye=(80, 66, 56), hemp=(230, 224, 206), hemp_dk=(190, 182, 160), hemp_hi=(246, 242, 230))


def mourner(expr):
    p = MOURNER
    cv = Canvas()
    torso(cv, p['hemp'], top=37)
    for y in range(38, 48):
        cv.sym(y, 8, 10, p['hemp_dk'])
    for k in range(6):
        cv.sdot(21 - k // 2, 37 + k, p['hemp_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    if expr == 'normal':
        face(cv, p['skin'], M12_FACE, top=12)
        cv.sym(21, 17, 20, shade(p['skin'], 0.62)), cv.sym(22, 17, 20, OUT), cv.sdot(18, 22, p['eye'])
        cv.sym(23, 17, 20, (210, 150, 140))
        brows(cv, 'normal', p['hair'], y=19, x=17, w=4)
        nose(cv, p['skin'], y=25)
        mouth(cv, 'normal', y=28, lip=(170, 120, 112), w=2)
    else:
        m12_head(cv, expr, p, lip=(170, 120, 112))
    for y in range(5, 17):
        cv.sym(y, 13 + max(0, 10 - y), 23, p['hemp'])
    for y in range(17, 33):
        cv.sym(y, 13, 15, p['hemp'])
    cv.span(16, 15, 32, p['hemp_dk'])
    for x in range(16, 32, 4):
        cv.dot(x, 9, p['hemp_hi'])
    cv.dot(18, 17, p['hair']), cv.dot(29, 17, p['hair'])
    cv.span(33, 20, 27, p['hemp']), cv.span(34, 22, 25, p['hemp_dk'])
    cv.outline()
    return cv.img


# 세관장(타르실 세관): 마흔 남짓. 여러 빛깔 천을 이은 다채색 옷(타르실), 가슴에 놋쇠 저울 문장, 다듬은 콧수염, 납작한 모자(푸른 테).
CUSTOMS = dict(skin=(214, 172, 136), hair=(70, 54, 44), eye=(70, 60, 50), stripes=((170, 60, 52), (70, 120, 96), (200, 160, 70), (64, 96, 150)),
               brass=(206, 168, 76), cap=(56, 70, 100), rim=(90, 140, 200))


def customs_chief(expr):
    p = CUSTOMS
    cv = Canvas()
    torso(cv, p['stripes'][0], top=37)
    for y in range(37, 48):
        for x in range(4, 44):
            if cv.get(x, y)[3]:
                cv.dot(x, y, p['stripes'][(x // 4) % 4])
    for x, y in ((21, 41), (22, 40), (23, 39), (24, 39), (25, 40), (26, 41), (23, 42), (24, 42), (23, 43), (24, 43)):
        cv.dot(x, y, p['brass'])
    cv.dot(20, 42, p['brass']), cv.dot(27, 42, p['brass'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    m12_head(cv, expr, p, lip=(150, 96, 84))
    cv.sym(27, 19, 23, p['hair']), cv.sdot(18, 28, p['hair'])
    for y in range(13, 21):
        cv.sym(y, 15, 15, p['hair'])
    for y in range(6, 12):
        cv.sym(y, 16 + max(0, 8 - y), 23, p['cap'])
    cv.span(12, 14, 33, p['rim']), cv.span(13, 14, 33, shade(p['rim'], 0.7))
    cv.outline()
    return cv.img


# 바닷가 할머니(둑 아래): 바람에 검게 그은 얼굴과 깊은 주름, 갈색 머릿수건, 등에 진 곡식 자루 둘(어깨 너머로 보인다),
# 앞에 든 손 — 엄지 끝이 검다(곡식 자루를 꿰매던 손).
SHORE = dict(skin=(158, 110, 80), hair=(220, 216, 206), eye=(60, 48, 40), scarf=(120, 92, 66), scarf_dk=(88, 66, 48), coat=(96, 100, 98),
             coat_dk=(70, 74, 72), sack=(186, 160, 112), sack_dk=(140, 116, 76))


def shore_granny(expr):
    p = SHORE
    cv = Canvas()
    for y in range(26, 42):
        cv.sym(y, 3, 11, p['sack'])
        cv.sym(y, 3, 4, p['sack_dk'])
    cv.sym(25, 5, 9, p['sack_dk']), cv.sym(24, 6, 8, p['sack'])
    torso(cv, p['coat'], top=37)
    for y in range(38, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
    for y in range(36, 48):
        cv.sym(y, 13, 14, p['scarf_dk'])
    neck(cv, p['skin'], x0=22, y0=30, y1=37)
    m12_head(cv, expr, p, wrinkles=True, lip=(118, 72, 60))
    for y in range(6, 17):
        cv.sym(y, 14 + max(0, 10 - y), 23, p['scarf'])
    for y in range(17, 30):
        cv.sym(y, 14, 15, p['scarf'])
    cv.span(16, 16, 31, p['scarf_dk'])
    for x in (17, 21, 27, 30):
        cv.dot(x, 17, p['hair'])
    fist(cv, 30, 41, p['skin'], w=7)
    cv.dot(30, 41, (30, 26, 28)), cv.dot(31, 41, (30, 26, 28)), cv.dot(30, 42, (40, 34, 34))
    cv.outline()
    return cv.img


# 관문 할머니(아르베인 국경): 작고 꼿꼿하다. 틀어 올린 흰 머리, 깊은 주름, 바랜 청색 숄, 손에 날 없는 창 자루(키보다 길다).
GATE_GRANNY = dict(skin=(188, 140, 108), hair=(232, 228, 220), hair_dk=(190, 186, 178), eye=(60, 50, 44), shawl=(112, 138, 168),
                   shawl_dk=(78, 98, 128), shawl_hi=(156, 178, 200), coat=(110, 92, 74), pole=(140, 104, 66), pole_dk=(96, 70, 44))


def gate_granny(expr):
    p = GATE_GRANNY
    cv = Canvas()
    for y in range(2, 48):
        cv.span(y, 38, 39, p['pole'])
        cv.dot(39, y, p['pole_dk'])
    torso(cv, p['coat'], top=38)
    for y in range(36, 48):
        cv.sym(y, 8, 18 if y < 42 else 14, p['shawl'])
    for y in range(37, 48, 3):
        for x in range(9, 18, 3):
            cv.sdot(x, y, p['shawl_hi'])
    cv.sym(36, 14, 23, p['shawl_dk'])
    neck(cv, p['skin'], x0=22, y0=30, y1=36)
    m12_head(cv, expr, p, wrinkles=True, lip=(130, 84, 72), mouth_expr='normal' if expr == 'smile' else expr)
    if expr == 'smile':
        cv.sdot(21, 27, (130, 84, 72))
    for y in range(9, 15):
        cv.sym(y, 15 + max(0, 11 - y), 23, p['hair'])
    for y in range(15, 21):
        cv.sym(y, 15, 15, p['hair_dk'])
    for y in range(4, 9):
        cv.sym(y, 20 + (1 if y in (4, 8) else 0), 23, p['hair'])
    cv.sym(6, 21, 23, p['hair_dk'])
    fist(cv, 35, 38, p['skin'], w=6)
    cv.outline()
    return cv.img


# 회계원(타르실 세관): 서른 남짓. 단정한 옆 가르마, 동그란 철테 안경, 귀에 꽂은 깃펜, 짙은 녹색 웃옷, 잉크 묻은 손가락에 장부.
CLERK12 = dict(skin=(224, 192, 164), hair=(84, 66, 52), hair_hi=(116, 94, 76), eye=(70, 76, 70), coat=(58, 84, 72), coat_dk=(40, 60, 52),
               wire=(150, 150, 156), ledger=(140, 70, 54), page=(232, 224, 200), ink=(40, 50, 80), quill=(240, 236, 226))


def accountant(expr):
    p = CLERK12
    cv = Canvas()
    torso(cv, p['coat'], top=37)
    for y in range(38, 48):
        cv.sym(y, 8, 10, p['coat_dk'])
        cv.dot(23, y, p['coat_dk'])
    neck(cv, p['skin'], x0=21, y0=30, y1=36)
    for y in range(33, 37):
        cv.sym(y, 19, 23, p['page'])
    m12_head(cv, expr, p, lip=(160, 106, 96))
    for x in range(16, 22):
        cv.sdot(x, 19 if expr != 'surprised' else 18, p['wire'])
        cv.sdot(x, 24, p['wire'])
    for y in range(19, 25):
        cv.sdot(16, y, p['wire']), cv.sdot(21, y, p['wire'])
    cv.span(21, 22, 25, p['wire'])
    for y in range(8, 15):
        cv.sym(y, 15 + max(0, 10 - y), 23, p['hair'])
    for y in range(15, 21):
        cv.sym(y, 15, 15, p['hair'])
    cv.span(9, 19, 19, p['skin'])
    for x in range(20, 31, 2):
        cv.dot(x, 10, p['hair_hi'])
    for k in range(7):
        cv.dot(33 + k // 2, 12 + k, p['quill'])
    for y in range(38, 46):
        cv.span(y, 30, 40, p['ledger'])
    cv.span(38, 31, 39, p['page'])
    fist(cv, 29, 43, p['skin'], w=6)
    cv.dot(30, 43, p['ink']), cv.dot(31, 44, p['ink'])
    cv.outline()
    return cv.img


for _name, _fn in (('han_noma', han_noma), ('i_noma', i_noma), ('yo_noma', yo_noma), ('noel', noel), ('pascal', pascal),
                   ('grain_keeper', grain_keeper), ('carter', carter), ('wheat_elder', wheat_elder), ('mourner', mourner),
                   ('customs_chief', customs_chief), ('shore_granny', shore_granny), ('gate_granny', gate_granny), ('accountant', accountant)):
    PEOPLE[_name] = _fn


# 2배 결(설계서 24.6): 머리 · 수염 · 털 · 이끼 색 위에 반 칸 가닥, 옷감 색 위에 드문 주름. 그 색의 텍셀에만 칠하므로 얼굴은 그대로.
# 난수 자리는 표정 넷이 같다(표정을 바꿔도 가닥이 흔들리지 않는다).
STRAND_KEYS = ('hair', 'beard', 'fur', 'moss')
CLOTH_KEYS = ('coat', 'robe', 'cloak', 'tunic', 'shirt', 'vest', 'dress', 'shawl', 'scarf', 'cloth', 'hood', 'apron')
PALETTE_OF = {'kelly_free': 'KELLY', 'born': 'BROTHER', 'kei': 'BROTHER', 'yo_noma': 'NOMA'}


def palette(name, fn):
    if name in PALETTE_OF:
        return globals()[PALETTE_OF[name]]
    m = re.search(r'\bp = ([A-Z_0-9]+)\b', inspect.getsource(fn))
    return globals()[m.group(1)] if m else {}


def strands(img, base, hi, dk, seed, every=10, length=(2, 5), lean=(-1, 0, 0, 1), light=0.45, hi_bias=0.25):
    px = img.load()
    w, h = img.size
    r = random.Random(seed)
    for _ in range(w * h // every):
        x, y = r.randrange(w), r.randrange(h)
        ln, dx = r.randint(*length), r.choice(lean)
        c = hi if (x < w * light and r.random() < 0.6) or r.random() < hi_bias else dk
        if px[x, y][3] != 255 or px[x, y][:3] != base:
            continue
        for k in range(ln):
            tx, ty = x + round(dx * k / max(1, ln - 1)), y + k
            if not (0 <= tx < w and 0 <= ty < h) or px[tx, ty][3] != 255 or px[tx, ty][:3] != base:
                break
            px[tx, ty] = c + (255,)


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def texture(img, p, seed):
    for i, key in enumerate(STRAND_KEYS):
        if key in p:
            base = p[key]
            hi, dk = p.get(key + '_hi') or shade(base, 1.22), p.get(key + '_dk') or shade(base, 0.78)
            strands(img, base, mix(base, hi, 0.6), mix(base, dk, 0.7), seed + i, every=12)
    for i, key in enumerate(CLOTH_KEYS):
        if key in p:
            base = p[key]
            strands(img, base, shade(base, 1.1), shade(base, 0.86), seed + 50 + i, every=60, length=(4, 10), lean=(0, 0, 1, -1),
                    hi_bias=0.1)


def sheet(fn):
    frames = [fn(e) for e in EXPRS]
    if hd_draw.current() > 1:
        name = next((k for k, v in PEOPLE.items() if v is fn), fn.__name__)
        p = palette(name, fn)
        seed = sum(map(ord, name))
        for f in frames:
            texture(f, p, seed)
    return strip(frames)


def build():
    # 2배(설계서 24.6): 96×96 칸 넷 — manifest 의 portrait.* 에 density 2. 게임은 fitScale 로 같은 크기에 깐다.
    with hd_draw.scale(2):
        for name, fn in PEOPLE.items():
            save(sheet(fn), IMG / 'portrait' / f'{name}.png')


def preview(out, scale=4):
    rows = [sheet(fn) for fn in PEOPLE.values()]
    w = rows[0].width * scale
    h = rows[0].height * scale
    board = Image.new('RGBA', (w, h * len(rows)), (31, 42, 74, 255))
    for i, r in enumerate(rows):
        board.alpha_composite(r.resize((r.width * scale, h), Image.NEAREST), (0, i * h))
    board.save(out)
    print(out, board.size)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        preview(sys.argv[2])
    else:
        build()
