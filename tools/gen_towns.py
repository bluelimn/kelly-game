"""마을 거리: 옆에서 보는 걷는 마을(타르실·로엔·실베인·소아레·윗늪).

data/towns.json 의 street(폭·대문 자리·시설마다 문 자리)를 읽어 건물을 문 자리에 맞춰 그린다 — 게임(TownScene)도 같은 자리를
쓰므로 자리를 바꾸면 이 스크립트를 다시 돌린다. 간판은 판자만 그리고 글씨는 게임이 그 위에 쓴다(STREET.signY = SIGN_Y).
결과: img/town/street_<마을>.png (높이 270, 폭은 마을마다). 나중에 더 좋은 그림이 생기면 같은 파일을 덮어쓰면 된다.
"""
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_m4_bg import crate, finish, gradient, lantern, lerp, sack, shade  # noqa: E402
from pixel import IMG, ROOT, save  # noqa: E402

H = 270
BASE = 200  # 건물이 서는 줄(길의 안쪽 끝)
SIGN_Y = 152  # 간판 가운데 — code/src/scenes/TownScene.ts STREET.signY 와 같아야 한다
GATE_SIGN_Y = 112  # 대문 간판 가운데 — STREET.gateSignY


def towns():
    return json.loads((ROOT / 'data' / 'towns.json').read_text(encoding='utf-8'))


# ───────── 공용 조각 ─────────


def speck(d, box, color, rnd, n, tones=(0.9, 0.95, 1.05, 1.1)):
    x0, y0, x1, y1 = box
    for _ in range(n):
        d.point((rnd.randrange(x0, x1), rnd.randrange(y0, y1)), fill=shade(color, rnd.choice(tones)))


def wall(d, box, color, rnd, kind):
    """벽: plaster 회벽 · stone 돌 · plank 판자 · timber 회벽+나무 뼈대."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=color)
    if kind in ('plaster', 'timber'):
        speck(d, box, color, rnd, (x1 - x0) * (y1 - y0) // 40)
        for k in range(8):
            d.line([(x0, y1 - 8 + k), (x1, y1 - 8 + k)], fill=shade(color, 0.86 + k * 0.012))
    elif kind == 'stone':
        y, row = y0, 0
        while y < y1:
            x = x0 - (row % 2) * 7
            while x < x1:
                w = rnd.randint(10, 15)
                d.rectangle([max(x0, x), y, min(x1, x + w - 2), min(y1, y + 4)], fill=shade(color, rnd.choice((0.88, 0.95, 1.0, 1.07))))
                x += w
            y += 6
            row += 1
    elif kind == 'plank':
        x = x0
        while x < x1:
            w = rnd.randint(5, 8)
            d.rectangle([x, y0, min(x1, x + w), y1], fill=shade(color, rnd.choice((0.9, 0.97, 1.04))))
            d.line([(x, y0), (x, y1)], fill=shade(color, 0.6))
            for _ in range(2):
                d.point((x + w // 2, rnd.randint(y0, y1)), fill=shade(color, 0.7))
            x += w


def timber_frame(d, box, wood):
    x0, y0, x1, y1 = box
    dark = shade(wood, 0.8)
    for x in (x0, x1 - 3, (x0 + x1) // 2 - 1):
        d.rectangle([x, y0, x + 3, y1], fill=wood)
        d.line([(x + 3, y0), (x + 3, y1)], fill=dark)
    mid = y0 + (y1 - y0) // 2 - 6
    for y in (y0, mid):
        d.rectangle([x0, y, x1, y + 3], fill=wood)
        d.line([(x0, y + 3), (x1, y + 3)], fill=dark)
    # 가새: 위층 칸마다 X 자 한 쌍
    cx = (x0 + x1) // 2
    for a, b in ((x0 + 3, cx - 1), (cx + 3, x1 - 3)):
        d.line([(a, y0 + 4), (b, mid)], fill=wood, width=2)
        d.line([(b, y0 + 4), (a, mid)], fill=wood, width=2)


def roof(d, x0, x1, top, bottom, color, style, rnd, over=6):
    """지붕: 처마가 벽보다 over 만큼 나온 사다리꼴. tile 기와 · thatch 초가 · moss 이끼 · slate 판석."""
    inset = (x1 - x0) * 0.2
    left = lambda y: (x0 - over) + (inset + over) * (bottom - y) / max(1, bottom - top)  # noqa: E731
    right = lambda y: (x1 + over) - (inset + over) * (bottom - y) / max(1, bottom - top)  # noqa: E731
    d.polygon([(x0 - over, bottom), (x1 + over, bottom), (x1 - inset, top), (x0 + inset, top)], fill=color)
    for y in range(int(top), bottom):
        a, b = left(y), right(y)
        if style == 'tile':
            if (y - top) % 4 == 3:
                d.line([(a, y), (b, y)], fill=shade(color, 0.7))
            elif (y - top) % 4 == 0:
                d.line([(a, y), (b, y)], fill=shade(color, 1.12))
            if (y - top) % 4 == 2:
                off = ((y - int(top)) // 4) % 2 * 3
                for x in range(int(a) + off, int(b), 6):
                    d.point((x, y), fill=shade(color, 0.78))
        elif style == 'thatch':
            for _ in range(int(b - a) // 3):
                x = rnd.uniform(a, b)
                d.line([(x, y), (x, y + rnd.randint(1, 3))], fill=shade(color, rnd.choice((0.78, 0.88, 1.1, 1.18))))
        elif style == 'moss':
            for _ in range(int(b - a) // 4):
                d.point((rnd.uniform(a, b), y), fill=shade(color, rnd.choice((0.75, 0.85, 1.15, 1.25))))
        elif style == 'slate':
            if (y - top) % 5 == 4:
                d.line([(a, y), (b, y)], fill=shade(color, 0.72))
    # 처마 끝선과 아래 그늘
    d.line([(x0 - over, bottom), (x1 + over, bottom)], fill=shade(color, 0.55), width=2)
    if style == 'thatch':
        for x in range(x0 - over, x1 + over, 2):
            d.line([(x, bottom), (x, bottom + rnd.randint(1, 3))], fill=shade(color, 0.8))
    if style == 'moss':
        for x in range(x0 - over, x1 + over, 5):
            if rnd.random() < 0.5:
                d.line([(x, bottom), (x, bottom + rnd.randint(2, 7))], fill=shade(color, 0.85))


def window(d, x, y, w=10, h=12, lit=False, frame=(70, 50, 36), shutters=None):
    d.rectangle([x - 1, y - 1, x + w, y + h], fill=frame)
    glass = (250, 200, 110) if lit else (44, 48, 60)
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=glass)
    if lit:
        d.rectangle([x, y, x + w - 1, y + 2], fill=(255, 232, 170))
    d.line([(x + w // 2, y), (x + w // 2, y + h - 1)], fill=frame)
    d.line([(x, y + h // 2), (x + w - 1, y + h // 2)], fill=frame)
    d.line([(x - 2, y + h + 1), (x + w + 1, y + h + 1)], fill=shade(frame, 1.3))
    if shutters:
        d.rectangle([x - 5, y - 1, x - 2, y + h], fill=shutters, outline=shade(shutters, 0.6))
        d.rectangle([x + w + 1, y - 1, x + w + 4, y + h], fill=shutters, outline=shade(shutters, 0.6))


def door(d, cx, base, w=16, h=27, color=(92, 62, 40), frame=(70, 60, 52), arch=False, open_glow=None):
    x0, y0 = cx - w // 2, base - h
    d.rectangle([x0 - 2, y0 - 2, x0 + w + 1, base], fill=frame)
    if arch:
        d.ellipse([x0 - 2, y0 - 8, x0 + w + 1, y0 + 6], fill=frame)
    if open_glow:
        for k in range(h):
            d.line([(x0, y0 + k), (x0 + w - 1, y0 + k)], fill=lerp(shade(open_glow, 0.45), open_glow, k / h))
        if arch:
            d.ellipse([x0, y0 - 6, x0 + w - 1, y0 + 4], fill=shade(open_glow, 0.45))
        return
    d.rectangle([x0, y0, x0 + w - 1, base], fill=color)
    if arch:
        d.ellipse([x0, y0 - 6, x0 + w - 1, y0 + 4], fill=color)
    for x in range(x0 + 3, x0 + w - 1, 4):
        d.line([(x, y0 - (3 if arch else 0)), (x, base)], fill=shade(color, 0.75))
    d.point((x0 + w - 4, y0 + h // 2), fill=(214, 190, 120))
    d.line([(x0 - 3, base), (x0 + w + 2, base)], fill=shade(frame, 0.7))


def signboard(d, cx, cy, w=54, h=14, wood=(92, 62, 40), hang=7):
    """간판 판자(글씨는 게임이 쓴다): 쇠줄 두 가닥에 매달린 짙은 나무판."""
    x0, y0 = cx - w // 2, cy - h // 2
    for x in (x0 + 6, x0 + w - 6):
        d.line([(x, y0 - hang), (x, y0)], fill=(48, 42, 38))
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=shade(wood, 0.6))
    d.rectangle([x0 + 1, y0 + 1, x0 + w - 1, y0 + h - 1], fill=wood)
    d.line([(x0 + 2, y0 + 2), (x0 + w - 2, y0 + 2)], fill=shade(wood, 1.25))


def barrel(d, x, y, color=(118, 80, 50)):
    d.rounded_rectangle([x, y, x + 11, y + 15], radius=3, fill=color, outline=shade(color, 0.5))
    for yy in (y + 3, y + 11):
        d.line([(x, yy), (x + 11, yy)], fill=(70, 66, 64))
    d.line([(x + 3, y + 1), (x + 3, y + 14)], fill=shade(color, 1.18))


def lamp_post(img, d, x, base, top=128, color=(250, 186, 92)):
    d.rectangle([x - 1, top, x + 1, base], fill=(46, 44, 46))
    d.rectangle([x - 3, base - 3, x + 3, base], fill=(46, 44, 46))
    d.line([(x, top), (x + 7, top)], fill=(46, 44, 46), width=2)
    lantern(img, d, x + 7, top + 10, color, glow=12)


def smoke(img, x, y, rnd, n=6, color=(170, 168, 166)):
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    for k in range(n):
        r = 3 + k * 1.6
        cx, cy = x + k * 3 + rnd.randint(-1, 1), y - k * 8
        od.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (max(30, 130 - k * 18),))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))


def glow(img, x, y, r, color, alpha=60):
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    for k, a in ((r, alpha // 2), (r * 0.6, alpha)):
        od.ellipse([x - k, y - k, x + k, y + k], fill=color + (a,))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))


def mist(img, y0, y1, color, alpha, rnd, blobs=30):
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    for _ in range(blobs):
        x, y = rnd.randrange(0, img.width), rnd.randrange(y0, y1)
        w, h = rnd.randint(60, 160), rnd.randint(6, 14)
        od.ellipse([x - w, y - h, x + w, y + h], fill=color + (alpha,))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))


# ───────── 건물 ─────────


class Style:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def house(img, d, cx, s, rnd, w=96, wall_h=84, kind=None, roof_h=26, windows=2, lit=False, arch=False, door_color=None, open_glow=None, wall_color=None):
    x0, x1 = cx - w // 2, cx + w // 2
    top = BASE - wall_h
    if s.raised:
        # 늪 위 집: 기둥 위에 선다
        for x in range(x0 + 4, x1, 18):
            d.rectangle([x, BASE - 6, x + 3, BASE + 2], fill=shade(s.wood, 0.7))
    color = wall_color or rnd.choice(s.walls)
    wall(d, (x0, top, x1, BASE), color, rnd, kind or s.wall_kind)
    if (kind or s.wall_kind) == 'timber':
        timber_frame(d, (x0, top, x1, BASE - 8), s.wood)
    if s.foundation:
        d.rectangle([x0, BASE - 6, x1, BASE], fill=s.foundation)
        for x in range(x0, x1, 9):
            d.line([(x, BASE - 6), (x, BASE)], fill=shade(s.foundation, 0.7))
    d.rectangle([x0, top, x1, top + 3], fill=shade(color, 0.7))
    roof(d, x0, x1, top - roof_h, top, s.roof, s.roof_style, rnd)
    # 위층 창
    if windows:
        gap = (w - 24) // max(1, windows)
        for i in range(windows):
            wx = x0 + 12 + gap // 2 + i * gap - 5
            window(d, wx, top + 10, lit=lit or rnd.random() < 0.3, frame=s.frame, shutters=s.shutters)
    door(d, cx, BASE, color=door_color or s.door, frame=s.frame, arch=arch, open_glow=open_glow)
    return x0, x1, top


def shop(img, d, cx, s, rnd):
    """잡화점·시장: 줄무늬 차양 아래 좌판, 자루·상자·바구니."""
    x0, x1, top = house(img, d, cx, s, rnd, w=100, wall_h=82, windows=2)
    ay = SIGN_Y + 10
    for i, x in enumerate(range(x0 - 4, x1 + 4, 8)):
        d.polygon([(x, ay), (x + 8, ay), (x + 9, ay + 9), (x - 1, ay + 9)], fill=s.awning[i % 2])
    d.line([(x0 - 5, ay + 9), (x1 + 5, ay + 9)], fill=shade(s.awning[0], 0.6))
    # 좌판
    d.rectangle([x0 + 4, BASE - 16, cx - 12, BASE - 10], fill=s.wood)
    d.rectangle([cx + 12, BASE - 16, x1 - 4, BASE - 10], fill=s.wood)
    for x in range(x0 + 6, cx - 12, 6):
        d.ellipse([x, BASE - 21, x + 5, BASE - 16], fill=rnd.choice(s.produce))
    for x in range(cx + 14, x1 - 6, 6):
        d.ellipse([x, BASE - 21, x + 5, BASE - 16], fill=rnd.choice(s.produce))
    sack(d, x0 - 2, BASE - 14, 11, 13, (196, 176, 130))
    crate(d, x1 - 8, BASE - 12, 11, s.wood)


def smith(img, d, cx, s, rnd):
    """대장간: 굴뚝 연기, 붉게 달아오른 화덕 입구, 모루."""
    x0, x1, top = house(img, d, cx, s, rnd, w=100, wall_h=78, windows=1, kind='stone', wall_color=s.stone,
                        open_glow=(250, 140, 60))
    chx = x1 - 22
    d.rectangle([chx, top - 40, chx + 9, top - 6], fill=shade(s.stone, 0.85), outline=shade(s.stone, 0.55))
    smoke(img, chx + 4, top - 46, rnd)
    glow(img, cx, BASE - 12, 26, (250, 140, 60), 50)
    # 모루와 망치
    ax = x0 + 12
    d.rectangle([ax, BASE - 9, ax + 14, BASE - 6], fill=(60, 62, 70))
    d.rectangle([ax + 4, BASE - 6, ax + 10, BASE], fill=(48, 50, 56))
    d.line([(ax + 16, BASE - 14), (ax + 22, BASE - 8)], fill=s.wood, width=2)
    # 걸어 둔 연장
    for i in range(3):
        x = x1 - 30 + i * 8
        d.line([(x, top + 24), (x, top + 36)], fill=(70, 72, 80), width=2)


def workshop(img, d, cx, s, rnd):
    """숲 공방(실베인): 앞이 트인 나무 공방 — 걸어 둔 지팡이·도롱이, 장작더미, 깃털 장식."""
    x0, x1, top = house(img, d, cx, s, rnd, w=100, wall_h=80, windows=1, open_glow=(170, 130, 80))
    for i in range(4):
        x = x0 + 8 + i * 5
        d.line([(x, BASE - 46), (x + 1, BASE - 8)], fill=shade(s.wood, 1.25 - i * 0.08), width=2)
    # 사초 도롱이
    d.polygon([(x1 - 26, BASE - 46), (x1 - 12, BASE - 46), (x1 - 8, BASE - 22), (x1 - 30, BASE - 22)], fill=(150, 140, 88))
    for x in range(x1 - 29, x1 - 8, 2):
        d.line([(x, BASE - 40), (x, BASE - 22)], fill=(120, 112, 66))
    # 장작
    for k in range(3):
        for j in range(4 - k):
            d.ellipse([x1 + 2 + j * 5 + k * 2, BASE - 6 - k * 5, x1 + 7 + j * 5 + k * 2, BASE - k * 5 - 1], fill=(130, 96, 62), outline=(84, 60, 40))
    # 흰 깃
    d.line([(cx + 16, SIGN_Y - 10), (cx + 20, SIGN_Y - 18)], fill=(236, 236, 226), width=2)


def clinic(img, d, cx, s, rnd):
    """의원·약방: 녹색 문, 처마 밑에 말린 약초 다발, 화분."""
    x0, x1, top = house(img, d, cx, s, rnd, w=92, wall_h=82, windows=2, door_color=(64, 104, 70))
    for x in range(x0 + 6, x1 - 4, 9):
        d.line([(x, top + 1), (x, top + 5)], fill=(60, 50, 40))
        d.polygon([(x - 3, top + 5), (x + 3, top + 5), (x + 1, top + 14), (x - 1, top + 14)], fill=rnd.choice(((96, 130, 70), (120, 140, 80), (140, 110, 70))))
    for x in (x0 + 6, x1 - 16):
        d.rectangle([x, BASE - 8, x + 9, BASE], fill=(150, 88, 60), outline=(100, 58, 40))
        d.ellipse([x - 2, BASE - 18, x + 11, BASE - 7], fill=(78, 120, 62))
    # 약사발
    d.pieslice([cx + 16, SIGN_Y - 4, cx + 26, SIGN_Y + 6], 0, 180, fill=(180, 176, 166))


def inn(img, d, cx, s, rnd):
    """여관: 2층, 불 켜진 창, 난간, 등불, 술통."""
    x0, x1, top = house(img, d, cx, s, rnd, w=108, wall_h=104, windows=3, lit=True, roof_h=28)
    for i in range(2):
        wx = x0 + 10 + i * (x1 - x0 - 30)
        window(d, wx, BASE - 52, lit=True, frame=s.frame, shutters=s.shutters)
    # 2층 난간
    ry = top + 30
    d.rectangle([x0 + 4, ry, x1 - 4, ry + 2], fill=s.wood)
    for x in range(x0 + 6, x1 - 4, 5):
        d.line([(x, ry + 2), (x, ry + 9)], fill=s.wood)
    d.line([(x0 + 4, ry + 9), (x1 - 4, ry + 9)], fill=shade(s.wood, 0.8))
    lantern(img, d, cx - 18, BASE - 34, glow=14)
    barrel(d, x1 - 16, BASE - 15)
    barrel(d, x1 - 3, BASE - 15)


def board(img, d, cx, s, rnd, building=True):
    """의뢰소: (타르실) 건물 옆 벽 게시판과 저울 문장 / (작은 마을) 지붕 얹은 기둥 게시판."""
    if building:
        x0, x1, top = house(img, d, cx, s, rnd, w=96, wall_h=88, windows=2, arch=True, kind='stone', wall_color=s.stone)
        px0, py0 = x0 + 4, BASE - 44
        d.rectangle([px0, py0, px0 + 26, py0 + 30], fill=(96, 70, 46), outline=(60, 44, 30))
        # 저울 문장
        sx, sy = cx, top + 8
        d.line([(sx - 9, sy + 4), (sx + 9, sy + 4)], fill=(214, 180, 90))
        d.line([(sx, sy), (sx, sy + 10)], fill=(214, 180, 90))
        for ox in (-9, 9):
            d.arc([sx + ox - 4, sy + 4, sx + ox + 4, sy + 10], 0, 180, fill=(214, 180, 90))
    else:
        px0, py0 = cx - 22, BASE - 46
        for x in (cx - 26, cx + 23):
            d.rectangle([x, BASE - 92, x + 3, BASE], fill=s.wood, outline=shade(s.wood, 0.6))
        d.polygon([(cx - 32, BASE - 90), (cx + 32, BASE - 90), (cx + 26, BASE - 100), (cx - 26, BASE - 100)], fill=s.roof)
        d.line([(cx - 32, BASE - 90), (cx + 32, BASE - 90)], fill=shade(s.roof, 0.6), width=2)
        d.rectangle([px0, py0, px0 + 44, py0 + 34], fill=(96, 70, 46), outline=(60, 44, 30))
    # 붙은 종이들
    for _ in range(9):
        w, h = rnd.randint(6, 9), rnd.randint(7, 10)
        x = rnd.randint(px0 + 2, px0 + (22 if building else 40) - w)
        y = rnd.randint(py0 + 2, py0 + (28 if building else 32) - h)
        d.rectangle([x, y, x + w, y + h], fill=rnd.choice(((226, 218, 196), (210, 200, 176), (196, 214, 226))))
        d.line([(x + 1, y + 2), (x + w - 2, y + 2)], fill=(140, 130, 120))


def gamble(img, d, cx, s, rnd):
    """도박장: 어두운 벽, 붉은 등 둘, 주사위 문장."""
    dark = tuple(shade(c, 0.62) for c in s.walls[0:1])[0]
    x0, x1, top = house(img, d, cx, s, rnd, w=100, wall_h=86, windows=2, wall_color=dark, door_color=(70, 30, 34), open_glow=(150, 60, 60))
    for x in (x0 + 12, x1 - 12):
        lantern(img, d, x, BASE - 40, (220, 70, 60), glow=12)
    for k, (ox, oy) in enumerate(((-12, 0), (8, 3))):
        bx, by = cx + ox, top + 8 + oy
        d.rectangle([bx, by, bx + 8, by + 8], fill=(232, 226, 214), outline=(60, 50, 50))
        for px, py in ((2, 2), (5, 5)) if k == 0 else ((2, 2), (4, 4), (6, 6)):
            d.point((bx + px, by + py), fill=(160, 40, 40))


def craft(img, d, cx, s, rnd):
    """조합대(바르트): 앞이 트인 헛간 — 작업대, 화덕 위 솥, 시약병."""
    x0, x1 = cx - 42, cx + 42
    roof_y = SIGN_Y - 22
    for x in (x0, x1 - 4):
        d.rectangle([x, roof_y, x + 4, BASE], fill=s.wood, outline=shade(s.wood, 0.6))
    d.polygon([(x0 - 8, roof_y + 2), (x1 + 8, roof_y + 2), (x1 + 2, roof_y - 12), (x0 - 2, roof_y - 12)], fill=s.roof)
    roof(d, x0 - 2, x1 + 2, roof_y - 12, roof_y + 2, s.roof, s.roof_style, rnd, over=6)
    d.rectangle([x0 + 4, roof_y + 3, x1 - 4, BASE], fill=shade(s.walls[0], 0.45))
    # 작업대
    d.rectangle([x0 + 6, BASE - 18, cx - 4, BASE - 15], fill=s.wood)
    for x in (x0 + 8, cx - 8):
        d.rectangle([x, BASE - 15, x + 2, BASE], fill=shade(s.wood, 0.7))
    for i, c in enumerate(((120, 200, 190), (200, 120, 160), (230, 200, 120), (120, 200, 190))):
        bx = x0 + 9 + i * 7
        d.rectangle([bx, BASE - 25, bx + 3, BASE - 18], fill=c, outline=shade(c, 0.5))
    # 화덕과 솥
    fx = cx + 18
    glow(img, fx, BASE - 6, 16, (250, 150, 60), 70)
    d.rectangle([fx - 12, BASE - 8, fx + 12, BASE], fill=(90, 84, 80), outline=(60, 56, 54))
    d.ellipse([fx - 10, BASE - 22, fx + 10, BASE - 6], fill=(46, 46, 52), outline=(30, 30, 34))
    d.rectangle([fx - 6, BASE - 8, fx + 6, BASE - 2], fill=(250, 150, 60))
    smoke(img, fx, BASE - 28, rnd, n=4, color=(196, 200, 200))


FACILITY_DRAW = {'shop': shop, 'smith': smith, 'clinic': clinic, 'inn': inn, 'board': board, 'gamble': gamble, 'craft': craft}


# ───────── 마을별 ─────────


def tarsil_bg(img, d, width, rnd):
    gradient(d, 0, BASE, (120, 130, 146), (198, 194, 184), steps=10, x1=width)
    # 먼 지붕선과 종탑
    for layer, (color, y_lo, y_hi) in enumerate((((150, 152, 160), 96, 140), ((128, 130, 140), 116, 160))):
        x = -20
        while x < width:
            w = rnd.randint(28, 56)
            top = rnd.randint(y_lo, y_hi)
            d.rectangle([x, top, x + w, BASE], fill=color)
            d.polygon([(x - 3, top), (x + w + 3, top), (x + w // 2, top - rnd.randint(8, 16))], fill=shade(color, 0.92))
            for _ in range(3):
                wx, wy = rnd.randint(x + 3, x + w - 4), rnd.randint(top + 6, BASE - 10)
                d.rectangle([wx, wy, wx + 2, wy + 3], fill=shade(color, 0.8))
            x += w + rnd.randint(-6, 4)
        if layer == 0:
            for tx in (width * 0.3, width * 0.78):
                tx = int(tx)
                d.rectangle([tx - 10, 44, tx + 10, BASE], fill=(158, 160, 168))
                d.rectangle([tx - 7, 30, tx + 7, 44], fill=(150, 152, 160))
                d.ellipse([tx - 8, 20, tx + 8, 36], fill=(150, 152, 160))
                d.line([(tx, 8), (tx, 20)], fill=(140, 142, 150), width=2)
                for wy in (56, 80, 104):
                    d.rectangle([tx - 3, wy, tx + 2, wy + 8], fill=(118, 120, 130))


def tarsil_ground(img, d, width, rnd):
    d.rectangle([0, BASE, width, H], fill=(92, 88, 84))
    d.rectangle([0, BASE, width, BASE + 4], fill=(150, 144, 134))
    d.line([(0, BASE + 4), (width, BASE + 4)], fill=(80, 76, 72))
    y, row = BASE + 5, 0
    while y < H:
        h = 4 + (y - BASE) // 14
        x = -((row % 2) * h)
        while x < width:
            w = h + rnd.randint(2, 6)
            c = shade((128, 122, 114), rnd.choice((0.86, 0.94, 1.0, 1.06, 1.12)))
            d.rounded_rectangle([x + 1, y + 1, x + w - 1, y + h - 1], radius=2, fill=c)
            d.point((x + 2, y + 1), fill=shade(c, 1.15))
            x += w
        y += h
        row += 1


def tarsil_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    # 빨랫줄: 이웃한 건물 벽 사이를 길 위로 가로지른다(원작 삽화의 타르실 골목)
    for a, b in zip(xs, xs[1:]):
        if rnd.random() < 0.75:
            ax, bx = a + 34, b - 34
            y0 = rnd.randint(118, 124)
            pts = [(ax + (bx - ax) * t / 10, y0 + 6 * math.sin(math.pi * t / 10)) for t in range(11)]
            d.line(pts, fill=(64, 58, 54))
            for t in (3, 5, 7):
                px, py = pts[t]
                c = rnd.choice(((150, 146, 140), (110, 112, 120), (160, 120, 100), (120, 130, 116), (196, 190, 176)))
                d.rectangle([px - 4, py, px + 4, py + rnd.randint(8, 13)], fill=c, outline=shade(c, 0.7))
    for a, b in zip(xs, xs[1:]):
        mid = (a + b) // 2
        if rnd.random() < 0.6:
            lamp_post(img, d, mid, BASE + 2)
        else:
            barrel(d, mid - 6, BASE - 15)


def roen_bg(img, d, width, rnd):
    gradient(d, 0, BASE, (104, 146, 196), (238, 218, 172), steps=10, x1=width)
    for k, (base_y, amp, color) in enumerate(((150, 8, (152, 164, 96)), (164, 6, (128, 148, 78)))):
        phase = rnd.random() * 6
        for x in range(width):
            y = base_y + amp * math.sin(x / (70 + k * 30) + phase)
            d.line([(x, round(y)), (x, BASE)], fill=color)
    # 밀밭 띠
    d.rectangle([0, 176, width, BASE], fill=(212, 182, 102))
    for _ in range(width * 3):
        x, y = rnd.randrange(width), rnd.randrange(176, BASE)
        d.line([(x, y), (x, y - 3)], fill=rnd.choice(((232, 204, 120), (184, 152, 80), (220, 190, 104))))
    # 먼 풍차: 지붕들 위로 날개가 보이게 높이 세운다(의뢰소 게시판과 의원 사이)
    wx = int(width * 0.64)
    hub = 64
    d.polygon([(wx - 10, 176), (wx + 10, 176), (wx + 6, hub + 4), (wx - 6, hub + 4)], fill=(176, 160, 138))
    d.polygon([(wx - 8, hub + 4), (wx + 8, hub + 4), (wx, hub - 8)], fill=(132, 88, 62))
    for ang in (20, 110, 200, 290):
        a = math.radians(ang)
        d.line([(wx, hub), (wx + 32 * math.cos(a), hub + 32 * math.sin(a))], fill=(110, 90, 70), width=2)
        b = math.radians(ang + 12)
        d.polygon([(wx + 9 * math.cos(a), hub + 9 * math.sin(a)), (wx + 31 * math.cos(a), hub + 31 * math.sin(a)),
                   (wx + 31 * math.cos(b), hub + 31 * math.sin(b)), (wx + 9 * math.cos(b), hub + 9 * math.sin(b))], fill=(222, 214, 196))


def roen_ground(img, d, width, rnd):
    d.rectangle([0, BASE, width, H], fill=(152, 122, 84))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(BASE, H)
        d.point((x, y), fill=rnd.choice(((132, 104, 70), (170, 140, 98), (140, 112, 78))))
    # 바퀴 자국: 끊기고 굵기가 들쭉날쭉한 두 줄
    for ry in (221, 245):
        x = 0
        while x < width:
            w = rnd.randint(20, 70)
            dy = rnd.choice((-1, 0, 0, 1))
            d.rectangle([x, ry + dy, x + w, ry + dy + rnd.randint(1, 2)], fill=(126, 100, 68))
            d.line([(x, ry + dy - 1), (x + w, ry + dy - 1)], fill=(166, 138, 98))
            x += w + rnd.randint(4, 26)
    for x in range(0, width, 3):
        if rnd.random() < 0.7:
            d.line([(x, BASE), (x + rnd.randint(-1, 1), BASE - rnd.randint(2, 6))], fill=rnd.choice(((112, 140, 66), (90, 120, 56))))
        if rnd.random() < 0.5:
            d.line([(x, H), (x, H - rnd.randint(2, 7))], fill=rnd.choice(((112, 140, 66), (90, 120, 56))))


def roen_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    # 방앗간 물레바퀴: 잡화점(방앗간 주인) 옆
    wx, wy = doors['shop'] - 62, BASE - 22
    d.ellipse([wx - 20, wy - 20, wx + 20, wy + 20], outline=(96, 66, 42), width=3)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        d.line([(wx, wy), (wx + 19 * math.cos(a), wy + 19 * math.sin(a))], fill=(110, 78, 50), width=2)
    d.ellipse([wx - 4, wy - 4, wx + 4, wy + 4], fill=(80, 56, 36))
    for a, b in zip(xs, xs[1:]):
        x0, x1 = a + 52, b - 52
        for x in range(x0, x1, 9):
            d.rectangle([x, BASE - 14, x + 2, BASE], fill=(120, 86, 56))
        for y in (BASE - 11, BASE - 5):
            d.line([(x0, y), (x1, y)], fill=(136, 100, 64), width=2)
    # 짚단
    hx = doors['craft'] + 54
    d.ellipse([hx - 12, BASE - 18, hx + 12, BASE + 2], fill=(214, 182, 96), outline=(160, 128, 66))
    for x in range(hx - 9, hx + 10, 3):
        d.line([(x, BASE - 14), (x, BASE - 2)], fill=(186, 152, 78))


def sylvain_bg(img, d, width, rnd):
    gradient(d, 0, BASE, (40, 54, 54), (110, 128, 118), steps=10, x1=width)
    # 큰 나무 기둥과 우거진 잎
    for x in range(-10, width + 40, 58):
        x += rnd.randint(-12, 12)
        w = rnd.randint(14, 24)
        c = rnd.choice(((44, 56, 50), (52, 64, 56), (38, 50, 44)))
        d.rectangle([x, 0, x + w, BASE], fill=c)
        for _ in range(12):
            yy = rnd.randint(0, BASE)
            d.line([(x + rnd.randint(2, w - 2), yy), (x + rnd.randint(2, w - 2), yy + 6)], fill=shade(c, 0.8))
        d.polygon([(x - 6, BASE), (x + w + 6, BASE), (x + w, BASE - 10), (x, BASE - 10)], fill=c)
    for _ in range(70):
        x, y = rnd.randrange(-20, width + 20), rnd.randrange(-20, 60)
        r = rnd.randint(16, 34)
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=rnd.choice(((34, 52, 40), (42, 62, 46), (30, 46, 36))))
    for _ in range(40):
        x = rnd.randrange(width)
        d.line([(x, rnd.randint(30, 60)), (x + rnd.randint(-1, 1), rnd.randint(70, 110))], fill=(78, 100, 70))
    # 집 뒤 물
    gradient(d, 184, BASE, (52, 72, 72), (44, 62, 64), steps=3, x1=width)
    mist(img, 120, 180, (190, 206, 196), 28, rnd, blobs=26)


def sylvain_ground(img, d, width, rnd):
    gradient(d, BASE, H, (46, 66, 68), (34, 52, 56), steps=5, x1=width)
    # 널빤지 길
    top, bottom = BASE + 2, 240
    d.rectangle([0, top, width, bottom], fill=(126, 100, 70))
    y = top
    while y < bottom:
        h = rnd.randint(5, 7)
        d.rectangle([0, y, width, min(bottom, y + h)], fill=shade((126, 100, 70), rnd.choice((0.9, 0.97, 1.04))))
        d.line([(0, y), (width, y)], fill=(84, 64, 44))
        y += h
    for x in range(0, width, 24):
        d.line([(x, top), (x, bottom)], fill=(96, 74, 52))
    d.rectangle([0, bottom, width, bottom + 3], fill=(84, 64, 44))
    for x in range(6, width, 40):
        d.rectangle([x, bottom + 3, x + 4, H], fill=(66, 52, 40))
    for _ in range(width // 6):
        x, y = rnd.randrange(width), rnd.randrange(bottom + 6, H)
        d.line([(x, y), (x + rnd.randint(4, 12), y)], fill=(86, 112, 110))
    for x in range(0, width, 4):
        if rnd.random() < 0.4:
            d.line([(x, H), (x + rnd.randint(-2, 2), H - rnd.randint(8, 20))], fill=rnd.choice(((92, 116, 70), (70, 94, 58))))


def sylvain_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    for a, b in zip(xs, xs[1:]):
        mid = (a + b) // 2
        d.rectangle([mid - 1, 138, mid + 1, BASE + 2], fill=(70, 56, 42))
        lantern(img, d, mid, 148, (220, 236, 150), glow=12)
    mist(img, 248, 266, (196, 214, 204), 22, rnd, blobs=14)


# ───────── 소아레(물 위 장대 집 마을, 린의 고향) ─────────

BEAD_COLORS = ((146, 196, 232), (172, 212, 150), (236, 226, 200), (206, 96, 80), (240, 200, 90))


def hall(img, d, cx, s, rnd):
    """마을의 청: 벽 없이 기둥과 큰 초가 지붕만 있는 넓은 마루 — 외는 이들이 모이는 곳. 기둥 하나에 알림 판."""
    x0, x1 = cx - 52, cx + 52
    floor_y, eave = BASE - 12, 124
    # 벽이 없어 뒤 물이 비친다: 지붕 그늘만 옅게 드리운다
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(over).rectangle([x0 + 2, eave, x1 - 2, floor_y], fill=(46, 40, 34, 120))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))
    d.line([(x0 + 2, floor_y - 9), (x1 - 2, floor_y - 9)], fill=shade(s.wood, 0.8), width=2)
    for x in range(x0 + 8, x1 - 4, 9):
        d.line([(x, floor_y - 8), (x, floor_y)], fill=shade(s.wood, 0.8))
    # 마루와 그 밑 기둥·디딤판
    d.rectangle([x0 - 2, floor_y, x1 + 2, floor_y + 3], fill=shade(s.wood, 1.2))
    d.line([(x0 - 2, floor_y + 4), (x1 + 2, floor_y + 4)], fill=shade(s.wood, 0.6))
    for x in range(x0, x1, 13):
        d.rectangle([x, floor_y + 5, x + 2, BASE], fill=shade(s.wood, 0.7))
    for k in range(2):
        d.rectangle([cx - 12 + k * 2, floor_y + 5 + k * 3, cx + 11 - k * 2, floor_y + 7 + k * 3], fill=shade(s.wood, 1.1 - k * 0.1))
    # 마루 위 방석과 낮은 상, 매단 등
    for x in (x0 + 12, x0 + 30, x1 - 34, x1 - 16):
        d.ellipse([x, floor_y - 3, x + 9, floor_y + 1], fill=rnd.choice(((150, 90, 70), (110, 130, 90), (170, 150, 100))))
    d.rectangle([cx - 10, floor_y - 6, cx + 10, floor_y - 4], fill=s.wood)
    d.line([(cx - 8, floor_y - 4), (cx - 8, floor_y)], fill=s.wood)
    d.line([(cx + 8, floor_y - 4), (cx + 8, floor_y)], fill=s.wood)
    # 기둥, 처마 보, 간판 다는 보
    for x in (x0, x0 + 33, x1 - 36, x1 - 3):
        d.rectangle([x, eave, x + 3, floor_y], fill=s.wood)
        d.line([(x + 3, eave), (x + 3, floor_y)], fill=shade(s.wood, 0.65))
    d.rectangle([x0 - 4, eave - 2, x1 + 4, eave + 2], fill=shade(s.wood, 0.85))
    d.line([(cx - 30, SIGN_Y - 14), (cx + 30, SIGN_Y - 14)], fill=shade(s.wood, 0.85), width=2)
    roof(d, x0 - 4, x1 + 4, eave - 34, eave - 2, s.roof, s.roof_style, rnd, over=10)
    # 지붕 꼭대기 장식 끈과 구슬
    d.line([(cx - 8, eave - 36), (cx + 8, eave - 36)], fill=shade(s.roof, 0.6), width=2)
    for i, x in enumerate(range(x0 + 6, x1, 12)):
        d.line([(x, eave + 3), (x, eave + 9)], fill=(80, 70, 60))
        d.point((x, eave + 10), fill=BEAD_COLORS[i % len(BEAD_COLORS)])
    lantern(img, d, x0 + 18, eave + 14, (240, 200, 120), glow=5)
    lantern(img, d, x1 - 20, eave + 14, (240, 200, 120), glow=5)
    # 알림 판(의뢰): 왼쪽 기둥
    px0, py0 = x0 + 6, floor_y - 30
    d.rectangle([px0, py0, px0 + 18, py0 + 20], fill=(96, 70, 46), outline=(60, 44, 30))
    for _ in range(4):
        x, y = rnd.randint(px0 + 2, px0 + 10), rnd.randint(py0 + 2, py0 + 11)
        d.rectangle([x, y, x + 6, y + 7], fill=rnd.choice(((226, 218, 196), (210, 200, 176))))


def laundry(img, d, cx, s, rnd):
    """빨래터: 물가로 낸 너른 빨래 마루. 장대 사이 줄에 마르는 홑청, 빨래 돌판, 함지, 기대 세운 방망이."""
    x0, x1 = cx - 50, cx + 50
    # 물로 내려가는 마루(뒤쪽, 물 위)
    d.rectangle([x0 - 4, BASE - 16, x1 + 4, BASE - 13], fill=shade(s.wood, 1.1))
    for x in range(x0, x1 + 1, 12):
        d.rectangle([x, BASE - 13, x + 2, BASE], fill=shade(s.wood, 0.6))
    for x in (x0 + 40, x0 + 46):
        d.line([(x, BASE - 16), (x + 4, BASE - 4)], fill=shade(s.wood, 0.9), width=2)
    # 장대 둘, 빨랫줄, 간판 보
    for x in (x0 + 2, x1 - 5):
        d.rectangle([x, 98, x + 3, BASE], fill=s.wood)
        d.line([(x + 3, 98), (x + 3, BASE)], fill=shade(s.wood, 0.65))
        d.ellipse([x - 1, 94, x + 4, 99], fill=shade(s.wood, 1.2))
    pts = [(x0 + 5 + (x1 - x0 - 10) * t / 12, 106 + 6 * math.sin(math.pi * t / 12)) for t in range(13)]
    d.line(pts, fill=(70, 62, 56))
    for i, t in enumerate((1, 3, 5, 7, 9, 11)):
        px, py = pts[t]
        c = ((228, 226, 214), (170, 196, 214), (214, 190, 120), (236, 232, 220), (160, 112, 96), (200, 214, 196))[i]
        h = rnd.randint(18, 24)
        w = rnd.randint(9, 12)
        d.rectangle([px - w // 2, py, px + w // 2, py + h], fill=c)
        d.line([(px - w // 2 + 2, py + 1), (px - w // 2 + 2, py + h)], fill=shade(c, 0.86))
        d.line([(px - w // 2, py + h), (px + w // 2, py + h)], fill=shade(c, 0.78))
        d.line([(px - 1, py - 1), (px + 1, py - 1)], fill=(110, 90, 70))
    d.line([(x0 + 2, SIGN_Y - 14), (x1 - 2, SIGN_Y - 14)], fill=shade(s.wood, 0.85), width=2)
    # 빨래 돌판 셋, 함지, 바구니, 방망이
    for x in (x0 + 4, x0 + 30, x1 - 26):
        d.polygon([(x, BASE - 6), (x + 22, BASE - 8), (x + 24, BASE), (x - 2, BASE)], fill=(150, 150, 140), outline=(96, 96, 92))
        d.line([(x + 2, BASE - 6), (x + 20, BASE - 8)], fill=(186, 186, 176))
    for x, c in ((x0 + 10, (226, 224, 210)), (x1 - 18, (170, 196, 214))):
        d.rectangle([x, BASE - 10, x + 6, BASE - 7], fill=c)
    tub = (cx - 9, BASE - 14)
    d.rounded_rectangle([tub[0], tub[1], tub[0] + 18, tub[1] + 12], radius=3, fill=(128, 94, 60), outline=(70, 50, 34))
    d.line([(tub[0], tub[1] + 4), (tub[0] + 18, tub[1] + 4)], fill=(70, 66, 64))
    d.rectangle([tub[0] + 2, tub[1] + 1, tub[0] + 16, tub[1] + 2], fill=(150, 178, 186))
    d.ellipse([cx + 14, BASE - 12, cx + 30, BASE], fill=(176, 150, 96), outline=(120, 96, 58))
    for x in range(cx + 16, cx + 29, 3):
        d.line([(x, BASE - 11), (x, BASE - 1)], fill=(150, 124, 76))
    d.rectangle([cx + 17, BASE - 15, cx + 27, BASE - 11], fill=(214, 190, 120))
    for k, x in enumerate((x1 - 10, x1 - 6)):
        d.line([(x, BASE - 2), (x + 3, BASE - 24 + k * 2)], fill=(176, 140, 96), width=2)
        d.line([(x + 3, BASE - 24 + k * 2), (x + 4, BASE - 28 + k * 2)], fill=(120, 90, 60), width=1)


FACILITY_DRAW['laundry'] = laundry


def boatwright(img, d, cx, s, rnd):
    """소아레 공방: 배 짓는 헛간 — 활짝 트인 칸 안에 늑골이 드러난 짓다 만 배, 기대 세운 노와 널빤지, 밧줄 사리."""
    x0, x1 = cx - 50, cx + 50
    top = BASE - 80
    color = s.walls[0]
    wall(d, (x0, top, x1, BASE), color, rnd, 'plank')
    d.rectangle([x0, top, x1, top + 3], fill=shade(color, 0.7))
    roof(d, x0, x1, top - 26, top, s.roof, s.roof_style, rnd)
    # 트인 칸(안은 어둡고 등불 빛)
    bx0, bx1, by0 = x0 + 10, x1 - 10, top + 20
    d.rectangle([bx0 - 2, by0 - 2, bx1 + 2, BASE], fill=s.frame)
    d.rectangle([bx0, by0, bx1, BASE], fill=shade(color, 0.36))
    glow(img, cx - 20, by0 + 14, 18, (230, 170, 90), 40)
    d = ImageDraw.Draw(img)
    for i, x in enumerate(range(bx0 + 6, bx1 - 4, 10)):
        d.line([(x, by0 + 4), (x, by0 + 14 + (i % 2) * 4)], fill=(120, 116, 110), width=2)
    # 짓다 만 배: 받침대 위, 오른쪽이 이물
    hull = [(bx0 - 4, BASE - 24), (bx1 + 8, BASE - 30), (bx1 + 2, BASE - 20), (bx1 - 10, BASE - 13), (bx0 + 8, BASE - 12), (bx0 - 2, BASE - 17)]
    d.polygon(hull, fill=(148, 112, 72))
    d.line(hull[:2], fill=(176, 140, 96), width=2)
    for y in (BASE - 20, BASE - 16):
        d.line([(bx0, y), (bx1, y - 3)], fill=(116, 86, 56))
    for x in range(bx0 + 2, bx1 + 4, 7):
        t = (x - bx0) / (bx1 - bx0)
        d.line([(x, BASE - 25 - round(5 * t)), (x, BASE - 37 - round(6 * t))], fill=(134, 100, 64), width=2)
    d.polygon([(bx0 + 30, BASE - 24), (bx1 - 2, BASE - 29), (bx1 - 2, BASE - 20), (bx0 + 30, BASE - 15)], fill=shade(color, 0.36))
    for x in range(bx0 + 30, bx1, 7):
        t = (x - bx0) / (bx1 - bx0)
        d.line([(x, BASE - 15 - round(2 * t)), (x, BASE - 24 - round(5 * t))], fill=(134, 100, 64), width=2)
    for x in (bx0 + 6, bx1 - 14):
        d.line([(x, BASE), (x + 4, BASE - 12)], fill=shade(s.wood, 0.8), width=2)
        d.line([(x + 8, BASE), (x + 4, BASE - 12)], fill=shade(s.wood, 0.8), width=2)
    # 기대 세운 노와 널빤지, 밧줄 사리
    for k in range(3):
        x = x1 + 2 + k * 3
        d.line([(x, BASE), (x - 4, BASE - 48 + k * 4)], fill=shade(s.wood, 1.2 - k * 0.1), width=2)
    d.ellipse([x1 - 6, BASE - 46, x1 + 2, BASE - 38], fill=shade(s.wood, 1.2))
    d.ellipse([x0 - 8, BASE - 9, x0 + 6, BASE - 1], outline=(176, 150, 100), width=2)
    d.ellipse([x0 - 6, BASE - 7, x0 + 4, BASE - 3], outline=(150, 124, 80))


def ona_house(img, d, cx, s, rnd):
    """오나네: 린의 할머니 오나의 집. 따뜻한 창, 처마에 매단 구슬 끈과 말린 풀, 문 앞 돗자리와 걸상, 화분."""
    x0, x1, top = house(img, d, cx, s, rnd, w=104, wall_h=88, windows=2, lit=True, roof_h=30)
    for i, x in enumerate(range(x0 + 4, x1 - 2, 6)):
        n = 3 + (i * 7) % 4
        for k in range(n):
            d.point((x, top + 2 + k * 2), fill=BEAD_COLORS[(i + k) % len(BEAD_COLORS)])
    for x in (x0 + 18, x1 - 24):
        d.line([(x, top + 30), (x, top + 34)], fill=(70, 60, 50))
        d.polygon([(x - 3, top + 34), (x + 3, top + 34), (x + 1, top + 44), (x - 1, top + 44)], fill=rnd.choice(((120, 140, 80), (150, 120, 70))))
    window(d, x0 + 10, BASE - 50, lit=True, frame=s.frame)
    window(d, x1 - 20, BASE - 50, lit=True, frame=s.frame)
    d.rectangle([cx - 14, BASE - 2, cx + 14, BASE], fill=(176, 150, 96))
    d.rectangle([x0 + 4, BASE - 8, x0 + 22, BASE - 6], fill=s.wood)
    for x in (x0 + 6, x0 + 20):
        d.line([(x, BASE - 6), (x, BASE)], fill=shade(s.wood, 0.7))
    for x in (x1 - 14, x1 - 4):
        d.rectangle([x, BASE - 7, x + 7, BASE], fill=(150, 88, 60), outline=(100, 58, 40))
        d.ellipse([x - 2, BASE - 16, x + 9, BASE - 6], fill=(84, 126, 66))
    lantern(img, d, cx + 16, BASE - 36, (240, 200, 120), glow=5)


def soare_bg(img, d, width, rnd):
    gradient(d, 0, BASE, (96, 126, 134), (212, 206, 182), steps=10, x1=width)
    for _ in range(width // 60):
        x, y = rnd.randrange(-40, width), rnd.randrange(16, 80)
        d.line([(x, y), (x + rnd.randint(40, 120), y)], fill=(214, 216, 206))
    # 먼 숲과 물 건너 장대 집
    x = -10
    while x < width + 20:
        r = rnd.randint(6, 14)
        top = 146 - rnd.randint(0, 12)
        d.ellipse([x - r, top, x + r, 160], fill=(118, 136, 124))
        x += r + rnd.randint(2, r)
    gradient(d, 152, BASE, (156, 170, 160), (100, 122, 118), steps=6, x1=width)
    for x in range(30, width, rnd.randint(110, 150)):
        x += rnd.randint(-20, 20)
        w = rnd.randint(18, 28)
        for px in range(x + 2, x + w, 6):
            d.line([(px, 166), (px, 154)], fill=(104, 108, 100))
        d.rectangle([x, 146, x + w, 153], fill=(122, 122, 110))
        d.polygon([(x - 4, 147), (x + w // 2, 136), (x + w + 4, 147)], fill=(150, 144, 118))
        d.line([(x - 2, 167), (x + w + 2, 167)], fill=(170, 182, 172))
    for _ in range(width // 8):
        x, y = rnd.randrange(width), rnd.randrange(156, BASE)
        d.line([(x, y), (x + rnd.randint(4, 14), y)], fill=rnd.choice(((176, 190, 180), (90, 112, 108))))
    # 멀리 떠 있는 쪽배
    for x in (int(width * 0.36),):
        d.polygon([(x, 177), (x + 16, 177), (x + 13, 180), (x + 3, 180)], fill=(100, 98, 88))
        d.line([(x + 7, 177), (x + 10, 166)], fill=(100, 98, 88))
        d.rectangle([x + 5, 173, x + 8, 176], fill=(120, 116, 104))
    mist(img, 140, 176, (214, 222, 214), 30, rnd, blobs=width // 30)


def soare_ground(img, d, width, rnd):
    gradient(d, BASE, H, (78, 100, 98), (54, 74, 74), steps=5, x1=width)
    # 널빤지 길(물 위 마루)
    top, bottom = BASE + 2, 240
    plank = (146, 122, 90)
    d.rectangle([0, top, width, bottom], fill=plank)
    y = top
    while y < bottom:
        h = rnd.randint(5, 7)
        d.rectangle([0, y, width, min(bottom, y + h)], fill=shade(plank, rnd.choice((0.9, 0.96, 1.03))))
        d.line([(0, y), (width, y)], fill=(96, 78, 56))
        y += h
    for x in range(0, width, 30):
        d.line([(x + rnd.randint(-2, 2), top), (x + rnd.randint(-2, 2), bottom)], fill=(112, 92, 66))
    for _ in range(width // 4):
        d.point((rnd.randrange(width), rnd.randrange(top, bottom)), fill=(104, 86, 62))
    d.rectangle([0, bottom, width, bottom + 3], fill=(92, 74, 52))
    for x in range(10, width, 36):
        d.rectangle([x, bottom + 3, x + 4, H], fill=(70, 56, 42))
        d.line([(x - 2, H - 6), (x + 6, H - 6)], fill=(110, 136, 132))
    for _ in range(width // 6):
        x, y = rnd.randrange(width), rnd.randrange(bottom + 6, H)
        d.line([(x, y), (x + rnd.randint(4, 12), y)], fill=(104, 130, 126))
    for x in range(0, width, 5):
        if rnd.random() < 0.3:
            d.line([(x, H), (x + rnd.randint(-2, 2), H - rnd.randint(6, 16))], fill=rnd.choice(((110, 128, 74), (88, 108, 62))))


def soare_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    # 이웃 건물 사이: 등불 장대, 말리는 그물
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        mid = (a + b) // 2
        d.rectangle([mid - 1, 132, mid + 1, BASE + 2], fill=(84, 68, 50))
        lantern(img, d, mid, 142, (240, 200, 120), glow=10)
        if i % 2 == 0:
            for k in range(5):
                d.line([(mid + 3, 150 + k * 3), (mid + 8, 152 + k * 3)], fill=(150, 140, 112))
            for k in range(3):
                d.line([(mid + 3 + k * 2, 150), (mid + 4 + k * 2, 164)], fill=(150, 140, 112))
    # 오른쪽 끝: 마루 뒤 물에 매어 둔 쪽배 둘(말뚝에 밧줄), 갈대
    jx = xs[-1] + 74
    for k, bx in enumerate((jx + 18, jx + 96)):
        by = BASE - 1 - k * 5
        d.rectangle([bx - 10, by - 16, bx - 8, BASE + 1], fill=(84, 66, 48))
        d.line([(bx - 8, by - 12), (bx + 2, by - 5)], fill=(70, 60, 50))
        d.polygon([(bx, by - 7), (bx + 46, by - 9), (bx + 40, by - 1), (bx + 6, by)], fill=(92, 70, 50))
        d.line([(bx, by - 7), (bx + 46, by - 9)], fill=(150, 118, 80))
        d.line([(bx + 8, by - 4), (bx + 38, by - 5)], fill=(72, 54, 40))
        d.line([(bx + 12, by - 8), (bx + 34, by - 18)], fill=(160, 130, 90), width=2)
        d.line([(bx + 2, by + 1), (bx + 40, by)], fill=(120, 146, 140))
    for _ in range(26):
        x = rnd.choice((rnd.randint(jx - 10, width), rnd.randint(0, 20)))
        base = rnd.randint(BASE - 6, BASE + 1)
        for _ in range(5):
            bx = x + rnd.randint(-4, 4)
            h = rnd.randint(10, 24)
            d.line([(bx, base), (bx + rnd.randint(-1, 3), base - h)], fill=rnd.choice(((110, 128, 74), (130, 132, 80), (88, 106, 62))))
    mist(img, 248, 266, (196, 214, 204), 20, rnd, blobs=12)


# ───────── 윗늪(늪 북쪽 끝, 장대 집 아홉) ─────────
# 원작 ch44: 소아레보다 장대가 높고 지붕이 낮은 집 아홉 채. 산에서 내려온 맑은 개울이 집들 사이로 늪에 든다 —
# 개울 양쪽 한 뼘씩 누렇게 누운 풀(자를 대고 그은 듯 곧은 선). 외는 이의 작고 낮은 배는 뱃전 칠이 다 벗어졌다.
UPPER_LIFT = 16  # 마루가 길보다 높은 만큼(장대가 높다) — 문 위 끝이 간판(SIGN_Y) 아래에 오도록 문은 낮게


def stilts(d, x0, x1, floor, wood, step=15):
    """높은 장대: 마루 밑 기둥들과 엇갈린 버팀대, 디딤 사다리는 따로."""
    xs = list(range(x0 + 2, x1 - 3, step)) + [x1 - 3]
    for x in xs:
        d.rectangle([x, floor, x + 2, BASE + 3], fill=shade(wood, 0.72))
        d.line([(x + 2, floor), (x + 2, BASE + 3)], fill=shade(wood, 0.5))
    for a, b in zip(xs, xs[1:]):
        d.line([(a + 2, floor + 3), (b, BASE - 3)], fill=shade(wood, 0.62))


def upper_floor(d, x0, x1, floor, wood):
    d.rectangle([x0 - 4, floor - 3, x1 + 4, floor], fill=shade(wood, 1.15))
    d.line([(x0 - 4, floor + 1), (x1 + 4, floor + 1)], fill=shade(wood, 0.5))


def upper_steps(d, cx, floor, wood, w=16):
    """마루에서 길로 내려오는 디딤 사다리."""
    d.line([(cx - w // 2, floor), (cx - w // 2 - 3, BASE)], fill=shade(wood, 0.8), width=2)
    d.line([(cx + w // 2, floor), (cx + w // 2 + 3, BASE)], fill=shade(wood, 0.8), width=2)
    for k in range(1, 4):
        y = floor + k * (BASE - floor) // 4
        spread = 3 * k / 4
        d.line([(cx - w // 2 - spread, y), (cx + w // 2 + spread, y)], fill=shade(wood, 1.1), width=2)


def upper_house(img, d, cx, s, rnd, w=60, wall_h=44, roof_h=14, lit=False, door_h=22):
    """윗늪 장대 집: 높은 장대 위 마루, 판자 벽, 낮은 초가 지붕, 낮은 문, 디딤 사다리."""
    x0, x1 = cx - w // 2, cx + w // 2
    floor = BASE - UPPER_LIFT
    stilts(d, x0, x1, floor, s.wood)
    upper_floor(d, x0, x1, floor, s.wood)
    top = floor - 3 - wall_h
    color = rnd.choice(s.walls)
    wall(d, (x0, top, x1, floor - 3), color, rnd, 'plank')
    d.rectangle([x0, top, x1, top + 2], fill=shade(color, 0.7))
    roof(d, x0, x1, top - roof_h, top, s.roof, s.roof_style, rnd, over=9)
    door(d, cx, floor - 3, w=14, h=door_h, color=s.door, frame=s.frame)
    upper_steps(d, cx, floor, s.wood)
    if w >= 60:
        for wx in (x0 + 6, x1 - 16):
            window(d, wx, top + 9, w=9, h=9, lit=lit or rnd.random() < 0.3, frame=s.frame)
    return x0, x1, top, floor


def basket(d, x, y, w, h, color=(176, 146, 92)):
    """광주리: 둥근 테에 엮은 결."""
    d.chord([x, y - h, x + w, y + h], 0, 180, fill=color, outline=shade(color, 0.6))
    d.line([(x, y), (x + w, y)], fill=shade(color, 1.18), width=2)
    for k in range(x + 2, x + w - 1, 3):
        d.line([(k, y + 1), (k, y + h - 2)], fill=shade(color, 0.8))


def basket_shop(img, d, cx, s, rnd):
    """잡화점(광주리): 장대 집 마루에 광주리를 늘어놓고 처마 밑에 광주리·말린 생선 줄을 매달았다. 식량·회복약·시약을 판다."""
    x0, x1, top, floor = upper_house(img, d, cx, s, rnd, w=96, wall_h=44, roof_h=15)
    # 처마 밑에 매단 광주리와 말린 생선 줄
    for x in (x0 + 8, x1 - 20):
        d.line([(x + 6, top + 1), (x + 6, top + 6)], fill=(70, 60, 50))
        basket(d, x, top + 7, 12, 6)
    for x in range(x0 + 26, x0 + 38, 4):
        d.line([(x, top + 1), (x, top + 16)], fill=(80, 70, 56))
        for y in range(top + 4, top + 16, 4):
            d.polygon([(x - 2, y), (x + 2, y), (x, y + 3)], fill=(150, 148, 132))
    # 마루 위 좌판: 광주리 더미(곡식·덩이뿌리·약풀), 작은 시약병 둘
    for x, c, fill in ((x0 - 2, (176, 146, 92), (200, 180, 110)), (x0 + 14, (160, 132, 82), (150, 110, 80)), (x1 - 28, (176, 146, 92), (110, 140, 80)), (x1 - 12, (166, 138, 86), (204, 190, 150))):
        basket(d, x, floor - 9, 13, 6, c)
        d.ellipse([x + 2, floor - 13, x + 11, floor - 8], fill=fill)
    basket(d, x0 + 2, floor - 17, 10, 5, (186, 156, 100))
    for k, c in enumerate(((120, 200, 190), (200, 120, 160))):
        bx = x1 - 34 - k * 5
        d.rectangle([bx, floor - 12, bx + 3, floor - 4], fill=c, outline=shade(c, 0.5))
    # 길 위 큰 광주리 둘(쌓아 둔 것)
    basket(d, x1 + 6, BASE - 6, 16, 8, (170, 140, 88))
    basket(d, x1 + 9, BASE - 13, 11, 5, (184, 154, 98))


def reciter_floor(img, d, cx, s, rnd):
    """여관(외는 이의 마루): 장대 위에 벽 없이 지붕만 얹은 너른 마루. 뒤쪽에만 판자 가림벽, 돗자리와 말아 둔 이불,
    낮은 등잔 하나 — 외는 이가 등잔 빛이 겨우 닿는 자리에 앉는다(방석 하나가 등잔에서 조금 떨어져 있다)."""
    x0, x1 = cx - 52, cx + 52
    floor = BASE - UPPER_LIFT
    eave = 120
    stilts(d, x0, x1, floor, s.wood, step=17)
    # 뒤 가림벽(낮은 판자)과 그 위로 비치는 하늘·물
    back = shade(s.walls[1], 0.62)
    wall(d, (x0 + 2, floor - 34, x1 - 2, floor - 3), back, rnd, 'plank')
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(over).rectangle([x0 + 2, eave, x1 - 2, floor - 34], fill=(40, 36, 30, 90))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))
    d = ImageDraw.Draw(img)
    upper_floor(d, x0, x1, floor, s.wood)
    # 돗자리, 말아 둔 이불, 방석, 낮은 등잔
    d.rectangle([x0 + 8, floor - 5, cx - 10, floor - 3], fill=(176, 156, 106))
    d.rectangle([cx + 12, floor - 5, x1 - 8, floor - 3], fill=(170, 150, 100))
    for k, x in enumerate((x0 + 10, x0 + 22)):
        d.rounded_rectangle([x, floor - 12, x + 10, floor - 5], radius=3, fill=((150, 132, 110), (126, 120, 104))[k], outline=(80, 70, 60))
        d.line([(x + 5, floor - 12), (x + 5, floor - 5)], fill=(96, 86, 74))
    d.ellipse([x1 - 24, floor - 7, x1 - 14, floor - 3], fill=(120, 110, 92))
    d.rectangle([cx + 22, floor - 9, cx + 24, floor - 5], fill=(80, 70, 60))
    d.rectangle([cx + 21, floor - 12, cx + 25, floor - 9], fill=(255, 220, 150), outline=(90, 70, 50))
    glow(img, cx + 23, floor - 12, 7, (250, 190, 110), 44)
    d = ImageDraw.Draw(img)
    # 기둥, 처마 보, 간판 보, 낮은 초가 지붕
    for x in (x0, x0 + 34, x1 - 37, x1 - 3):
        d.rectangle([x, eave, x + 3, floor - 3], fill=s.wood)
        d.line([(x + 3, eave), (x + 3, floor - 3)], fill=shade(s.wood, 0.65))
    d.rectangle([x0 - 4, eave - 2, x1 + 4, eave + 2], fill=shade(s.wood, 0.85))
    d.line([(cx - 30, SIGN_Y - 14), (cx + 30, SIGN_Y - 14)], fill=shade(s.wood, 0.85), width=2)
    roof(d, x0 - 4, x1 + 4, eave - 22, eave - 2, s.roof, s.roof_style, rnd, over=10)
    upper_steps(d, cx, floor, s.wood, w=20)


def upper_bg(img, d, width, rnd):
    gradient(d, 0, BASE, (128, 146, 152), (210, 208, 196), steps=10, x1=width)
    for _ in range(width // 70):
        x, y = rnd.randrange(-40, width), rnd.randrange(14, 70)
        d.line([(x, y), (x + rnd.randint(40, 110), y)], fill=(216, 216, 208))
    # 오른쪽 먼 산(산허리에 허연 흙), 왼쪽 먼 숲(곧게 선 나무) — 둘이 가운데쯤에서 맞닿는다
    pts = [(int(width * 0.42), 152)] + [(x, 152 - 64 * math.sin(min(1.0, (x - width * 0.42) / (width * 0.5)) * math.pi / 2) + 3 * math.sin(x / 19))
                                         for x in range(int(width * 0.42), width + 10, 8)] + [(width + 10, 152)]
    d.polygon(pts, fill=(118, 130, 118))
    for _ in range(9):
        x = rnd.randint(int(width * 0.55), width - 8)
        y = rnd.randint(104, 144)
        if img.getpixel((x, y)) != (118, 130, 118):
            continue
        w = rnd.randint(4, 9)
        d.polygon([(x - w, y), (x - w // 2, y - 1), (x + w // 2, y - 1), (x + w, y + 1), (x + w // 3, y + 4), (x - w // 2, y + 3)], fill=(160, 162, 148))
        d.line([(x - w // 2, y + 3), (x + w // 3, y + 4)], fill=(132, 140, 126))
    for x in range(-4, int(width * 0.5), 6):
        h = rnd.randint(20, 32) * (1 - 0.6 * max(0.0, (x - width * 0.3) / (width * 0.2)))
        d.line([(x, 152), (x, 152 - h)], fill=(64, 74, 66))
        for k in range(4):
            yk = 152 - h * (0.25 + 0.2 * k)
            half = h * 0.22 * (1 - k * 0.2)
            d.polygon([(x - half, yk + 5), (x, yk - 4), (x + half, yk + 5)], fill=(76, 92, 80))
    # 늪물(집들 뒤)과 먼 장대 집 다섯 — 장대가 높고 지붕이 낮다
    gradient(d, 150, BASE, (150, 160, 146), (104, 120, 110), steps=6, x1=width)
    for x in (int(width * 0.04), int(width * 0.3), int(width * 0.5), int(width * 0.7), int(width * 0.9)):
        x += rnd.randint(-10, 10)
        w = rnd.randint(18, 24)
        for px in range(x + 1, x + w, 5):
            d.line([(px, 170), (px, 154)], fill=(96, 100, 92))
        d.rectangle([x - 1, 152, x + w + 1, 154], fill=(110, 108, 96))
        d.rectangle([x, 144, x + w, 152], fill=(122, 118, 104))
        d.polygon([(x - 3, 145), (x + w // 2, 139), (x + w + 3, 145)], fill=(148, 140, 112))
        d.line([(x - 2, 171), (x + w + 2, 171)], fill=(170, 180, 170))
    for _ in range(width // 8):
        x, y = rnd.randrange(width), rnd.randrange(156, BASE)
        d.line([(x, y), (x + rnd.randint(4, 14), y)], fill=rnd.choice(((172, 184, 174), (92, 108, 102))))
    mist(img, 140, 172, (214, 220, 212), 28, rnd, blobs=width // 30)


def upper_ground(img, d, width, rnd):
    # 길: 다져진 흙과 풀 가장자리
    earth = (140, 126, 98)
    gradient(d, BASE, 234, (124, 112, 88), earth, steps=4, x1=width)
    for _ in range(width * 2):
        d.point((rnd.randrange(width), rnd.randrange(BASE + 1, 234)), fill=shade(earth, rnd.choice((0.86, 0.92, 1.06, 1.1))))
    for x in range(0, width, 22):
        d.line([(x + rnd.randint(0, 10), rnd.randint(BASE + 8, 228)), (x + rnd.randint(12, 22), rnd.randint(BASE + 8, 228))], fill=shade(earth, 0.88))
    # 풀(초록) — 그 아래 누런 띠와 섞이는 자리가 없다
    d.rectangle([0, 234, width, 241], fill=(104, 124, 80))
    for x in range(0, width, 3):
        d.line([(x, 236), (x + rnd.randint(-1, 1), 236 - rnd.randint(2, 6))], fill=rnd.choice(((96, 118, 74), (118, 138, 88))))
    # 누런 풀 줄: 자를 대고 그은 듯 곧다(한 뼘)
    d.rectangle([0, 242, width, 247], fill=(196, 172, 92))
    for x in range(0, width, 2):
        d.line([(x, 242 + rnd.randint(0, 3)), (x + 3, 243 + rnd.randint(1, 4))], fill=rnd.choice(((172, 150, 76), (214, 194, 116))))
    d.line([(0, 241), (width, 241)], fill=(86, 104, 66))
    # 맑은 개울: 바닥 돌이 보인다 — 돌은 모두 같은 잿빛 막
    gradient(d, 248, H, (160, 168, 166), (138, 146, 144), steps=3, x1=width)
    d.line([(0, 248), (width, 248)], fill=(112, 114, 104))
    for _ in range(width // 6):
        x, y = rnd.randrange(width), rnd.randrange(250, H)
        r = rnd.uniform(1.5, 4)
        d.ellipse([x - r, y - r * 0.5, x + r, y + r * 0.5], fill=(144, 150, 146))
    for _ in range(width // 5):
        x, y = rnd.randrange(width), rnd.randrange(250, H)
        d.line([(x, y), (x + rnd.randint(4, 12), y)], fill=rnd.choice(((200, 208, 206), (182, 192, 190))))


def peeled_boat(d, x, y, length=46):
    """외는 이의 작고 낮은 배: 뱃전 칠이 다 벗어져 나뭇결이 드러났다(바랜 칠 조각 몇), 장대 손잡이는 손 자리가 검다."""
    wood, grain = (136, 110, 80), (108, 86, 62)
    d.polygon([(x, y - 5), (x + length, y - 7), (x + length - 6, y), (x + 5, y + 1)], fill=wood)
    d.line([(x, y - 5), (x + length, y - 7)], fill=(170, 142, 104))
    for k in (2, 4):
        d.line([(x + 3, y - 5 + k), (x + length - 4, y - 7 + k)], fill=grain)
    for px, w in ((x + 6, 5), (x + 20, 3), (x + 33, 4)):
        d.line([(px, y - 4), (px + w, y - 4)], fill=(110, 138, 150))
    d.point((x + 27, y - 3), fill=(150, 80, 66))
    d.line([(x + 8, y - 9), (x + length + 4, y - 15)], fill=(150, 120, 84), width=2)
    d.line([(x + length - 2, y - 14), (x + length + 4, y - 15)], fill=(60, 48, 40), width=2)
    d.line([(x + 2, y + 2), (x + length - 6, y + 1)], fill=(126, 140, 132))


def upper_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    # 가까운 장대 집 둘(대문과 가게 사이, 여관 오른쪽)
    for cx in (xs[0] - 104, xs[-1] + 128):
        if 60 < cx < width - 30:
            upper_house(img, d, cx, s, rnd, w=54, wall_h=38, roof_h=12)
    # 가게와 여관 사이: 등불 장대, 생선 말리는 시렁
    mid = (xs[0] + xs[-1]) // 2
    d.rectangle([mid - 1, 132, mid + 1, BASE + 2], fill=(84, 68, 50))
    lantern(img, d, mid, 142, (240, 200, 120), glow=10)
    d = ImageDraw.Draw(img)
    for px in (mid + 16, mid + 40):
        d.line([(px, BASE), (px, BASE - 34)], fill=s.wood, width=2)
    d.line([(mid + 14, BASE - 32), (mid + 42, BASE - 32)], fill=shade(s.wood, 1.1), width=2)
    for x in range(mid + 19, mid + 40, 4):
        d.line([(x, BASE - 31), (x, BASE - 22)], fill=(80, 70, 56))
        d.polygon([(x - 2, BASE - 22), (x + 2, BASE - 22), (x, BASE - 16)], fill=(156, 152, 136))
    # 오른쪽 끝: 늪물에 매어 둔 외는 이의 배(말뚝·밧줄), 갈대
    bx = width - 56
    d.rectangle([bx - 6, BASE - 18, bx - 4, BASE + 1], fill=(84, 66, 48))
    d.line([(bx - 4, BASE - 14), (bx + 4, BASE - 6)], fill=(70, 60, 50))
    peeled_boat(d, bx, BASE - 1)
    for _ in range(16):
        x = rnd.choice((rnd.randint(width - 8, width + 4), rnd.randint(0, 14)))
        base = rnd.randint(BASE - 6, BASE + 1)
        for _ in range(4):
            bx_ = x + rnd.randint(-4, 4)
            d.line([(bx_, base), (bx_ + rnd.randint(-1, 3), base - rnd.randint(10, 22))], fill=rnd.choice(((110, 128, 74), (130, 132, 80), (88, 106, 62))))
    mist(img, 250, 268, (200, 210, 206), 18, rnd, blobs=10)


def gate(img, d, x, style, s, rnd):
    """마을 대문(왼쪽 끝): 여기로 가면 지도로 나간다. 글씨는 게임이 쓴다."""
    if style == 'tarsil':
        for px in (x - 26, x + 16):
            d.rectangle([px, 96, px + 10, BASE], fill=s.stone, outline=shade(s.stone, 0.6))
            for y in range(100, BASE, 7):
                d.line([(px, y), (px + 10, y)], fill=shade(s.stone, 0.8))
        d.arc([x - 26, 78, x + 26, 118], 180, 360, fill=s.stone, width=8)
        d.rectangle([x - 28, 92, x + 28, 98], fill=shade(s.stone, 0.9))
        signboard(d, x, GATE_SIGN_Y, w=46, h=13, wood=(92, 62, 40), hang=6)
    elif style == 'roen':
        for px in (x - 22, x + 18):
            d.rectangle([px, 92, px + 4, BASE], fill=(120, 86, 56), outline=(80, 56, 36))
        d.rectangle([x - 26, 94, x + 26, 99], fill=(136, 100, 64), outline=(90, 66, 42))
        signboard(d, x, GATE_SIGN_Y, w=46, h=13, wood=(110, 76, 46), hang=6)
    else:
        for px in (x - 22, x + 18):
            d.rectangle([px, 90, px + 5, BASE], fill=(84, 66, 48), outline=(56, 44, 32))
            for k in range(3):
                d.line([(px + 5, 104 + k * 6), (px + 10, 108 + k * 6)], fill=(226, 226, 214))
        d.line([(x - 18, 96), (x + 18, 96)], fill=(150, 130, 90))
        lantern(img, d, x - 20, 124, (220, 236, 150), glow=10)
        signboard(d, x, GATE_SIGN_Y, w=46, h=13, wood=(84, 62, 42), hang=6)


STYLES = {
    'tarsil': Style(
        walls=[(204, 190, 166), (190, 174, 152), (210, 200, 182)], wall_kind='plaster', stone=(150, 140, 128),
        roof=(156, 86, 62), roof_style='tile', wood=(104, 72, 48), frame=(84, 66, 52), door=(96, 64, 42),
        shutters=(76, 96, 104), foundation=(130, 122, 112), raised=False,
        awning=((168, 64, 52), (226, 214, 190)), produce=((196, 80, 60), (220, 170, 70), (120, 150, 70), (200, 190, 160)),
        bg=tarsil_bg, ground=tarsil_ground, props=tarsil_props, board_building=True,
    ),
    'roen': Style(
        walls=[(230, 218, 192), (222, 208, 180)], wall_kind='timber', stone=(150, 142, 128),
        roof=(192, 154, 88), roof_style='thatch', wood=(106, 72, 46), frame=(90, 62, 40), door=(110, 76, 46),
        shutters=(70, 110, 80), foundation=(140, 132, 118), raised=False,
        awning=((70, 110, 80), (232, 220, 190)), produce=((220, 190, 110), (200, 170, 90), (180, 80, 60), (130, 160, 80)),
        bg=roen_bg, ground=roen_ground, props=roen_props, board_building=False,
    ),
    'sylvain': Style(
        walls=[(110, 86, 62), (98, 76, 56)], wall_kind='plank', stone=(110, 106, 96),
        roof=(86, 118, 66), roof_style='moss', wood=(92, 70, 50), frame=(62, 48, 36), door=(76, 58, 42),
        shutters=None, foundation=None, raised=True,
        awning=((96, 120, 70), (190, 180, 140)), produce=((150, 120, 170), (200, 150, 90), (120, 160, 90), (190, 70, 70)),
        bg=sylvain_bg, ground=sylvain_ground, props=sylvain_props, board_building=False,
    ),
    'soare': Style(
        walls=[(118, 100, 78), (104, 88, 68)], wall_kind='plank', stone=(110, 106, 96),
        roof=(156, 140, 98), roof_style='thatch', wood=(98, 76, 54), frame=(66, 52, 40), door=(82, 62, 44),
        shutters=None, foundation=None, raised=True,
        awning=((110, 140, 150), (214, 204, 170)), produce=((180, 190, 200), (150, 120, 170), (200, 150, 90), (120, 160, 90)),
        bg=soare_bg, ground=soare_ground, props=soare_props, board_building=False,
        draw={'board': hall, 'laundry': laundry, 'smith': boatwright, 'inn': ona_house},
    ),
    'upper': Style(
        walls=[(116, 100, 80), (102, 88, 70)], wall_kind='plank', stone=(110, 106, 96),
        roof=(146, 132, 96), roof_style='thatch', wood=(96, 76, 56), frame=(64, 52, 40), door=(80, 62, 46),
        shutters=None, foundation=None, raised=True,
        awning=((110, 140, 150), (214, 204, 170)), produce=((200, 180, 110), (150, 110, 80), (110, 140, 80)),
        bg=upper_bg, ground=upper_ground, props=upper_props, board_building=False,
        draw={'shop': basket_shop, 'inn': reciter_floor},
    ),
}


def street(town_id, town, seed=11):
    st = town['street']
    width = st['width']
    s = STYLES[town_id]
    rnd = random.Random(seed)
    img = Image.new('RGB', (width, H))
    d = ImageDraw.Draw(img)
    s.bg(img, d, width, rnd)
    s.ground(img, d, width, rnd)
    for f, x in st['doors'].items():
        if f in getattr(s, 'draw', {}):
            s.draw[f](img, d, x, s, rnd)
        elif f == 'board':
            board(img, d, x, s, rnd, building=s.board_building)
        elif f == 'smith' and town.get('smithName'):
            workshop(img, d, x, s, rnd)
        else:
            FACILITY_DRAW[f](img, d, x, s, rnd)
        signboard(d, x, SIGN_Y)
    s.props(img, d, s, width, st['doors'], rnd)
    gate(img, d, st['gate'], town_id, s, rnd)
    return finish(img, colors=72)


def build():
    for town_id, town in towns().items():
        if 'street' not in town:
            continue
        out = IMG / 'town' / f'street_{town_id}.png'
        save(street(town_id, town), out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build()
