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
