"""대화창 초상화: 48×48 가슴 위 도트, 표정 넷(0 보통 · 1 웃음 · 2 성남·굳음 · 3 놀람)을 가로로 이은 시트.

원작 10_외형설정.md 를 따른다 — 켈리(짙은 갈색 단발·회녹색 눈·눈 밑 그늘·남색 로브와 은실 문장),
바르트(크고 넓적·희끗한 짧은 머리와 수염·목의 각질·가죽 앞치마·시약병 끈), 니카(검은 후드·눈을 덮는 앞머리·붕대),
오벨(둥근 쇠테 안경·뒤로 넘긴 머리에 한 가닥·회색 코트·끝까지 채운 셔츠), 린(밤색 땋은 머리에 구슬·연두와 하늘색),
고슈(갈기 같은 회색 머리와 수염·눈만 보인다·송곳니·모피·뼈와 깃털 끈), 가브릴(벨류엔 집검관 남색 코트·은줄).
얼굴 틀은 같고(가운데 줄 = x 23|24), 머리·옷·소품만 사람마다 그린다. 바깥 테두리는 자동으로 두른다.
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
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
        self.img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        self.px = self.img.load()

    def dot(self, x, y, c):
        if 0 <= x < W and 0 <= y < H and c:
            self.px[x, y] = c + (255,)

    def clear(self, x, y):
        if 0 <= x < W and 0 <= y < H:
            self.px[x, y] = (0, 0, 0, 0)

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
        return self.px[x, y] if 0 <= x < W and 0 <= y < H else (0, 0, 0, 0)

    def outline(self, color=OUT):
        """불투명한 그림 둘레의 투명 칸에 테두리(아래 끝 줄은 몸이 잘린 자리라 두르지 않는다)."""
        src = self.img.copy().load()
        for y in range(H):
            for x in range(W):
                if src[x, y][3]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H and src[nx, ny][3]:
                        self.dot(x, y, color)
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


def eyes(cv, expr, iris, lash=OUT, y=21, x=17, gap=0, hide=()):
    """눈 한 쌍(왼쪽 x..x+3, 오른쪽 거울). hide 에 'L'·'R' 를 넣으면 그 눈은 그리지 않는다(앞머리에 가림)."""
    pupil = shade(iris, 0.55)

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
    cv.dot(24, y, shade(skin, 0.8))
    cv.dot(24, y + 1, shade(skin, 0.72))


# ───────── 사람마다 ─────────

KELLY = dict(skin=(234, 200, 176), hair=(59, 42, 34), hair_hi=(92, 66, 50), eye=(126, 150, 132),
             robe=(36, 50, 92), robe_dk=(24, 32, 62), robe_hi=(58, 76, 128), inner=(128, 126, 120), silver=(184, 194, 208))


def kelly(expr):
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
    neck(cv, p['skin'])
    face(cv, p['skin'], [5, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4, 3])
    # 눈 밑 그늘(만성)
    cv.sym(24, 17, 19, shade(p['skin'], 0.86))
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
    cv.img = recolor(kelly(expr), FREE)
    cv.px = cv.img.load()
    for y in range(40, 48):
        cv.span(y, 17, 22, (196, 166, 92))
        cv.span(y, 23, 24, (150, 120, 64) if y % 2 else (196, 166, 92))
    cv.sym(36, 18, 23, (168, 72, 60))
    cv.sym(37, 17, 21, (168, 72, 60))
    cv.dot(20, 38, (140, 56, 48)), cv.dot(21, 39, (140, 56, 48))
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
    for y in range(H):
        for x in range(W):
            if src[x, y][3]:
                continue
            if any(0 <= x + dx < W and 0 <= y + dy < H and src[x + dx, y + dy][3] == 255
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


def sheet(fn):
    return strip([fn(e) for e in EXPRS])


def build():
    for name, fn in PEOPLE.items():
        save(sheet(fn), IMG / 'portrait' / f'{name}.png')


def preview(out, scale=4):
    rows = [sheet(fn) for fn in PEOPLE.values()]
    w = rows[0].width * scale
    h = H * scale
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
