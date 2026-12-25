"""마을 거리: 옆에서 보는 걷는 마을(타르실·로엔·실베인·소아레·윗늪·할름·들머리 마을·장터 마을·남쪽 큰 창고 마을·하렌 나루 마을·
곡물청 관문·타르실 세관 마을·둑 아래 바닷가 마을).

data/towns.json 의 street(폭·대문 자리·시설마다 문 자리)를 읽어 건물을 문 자리에 맞춰 그린다 — 게임(TownScene)도 같은 자리를
쓰므로 자리를 바꾸면 이 스크립트를 다시 돌린다. 간판은 판자만 그리고 글씨는 게임이 그 위에 쓴다(STREET.signY = SIGN_Y).
결과: img/town/street_<마을>.png (높이 270, 폭은 마을마다). 나중에 더 좋은 그림이 생기면 같은 파일을 덮어쓰면 된다.
"""
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_m4_bg import crate, finish, gradient, lantern, lerp, sack, shade  # noqa: E402
import hd_bg  # noqa: E402
import hd_draw  # noqa: E402
from pixel import IMG, ROOT, save  # noqa: E402
import gen_m9 as m9  # noqa: E402  (할름: 드란 돌담·계단밭·망루)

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
    seed = x0 * 7 + y0 * 131 + x1
    if kind in ('plaster', 'timber'):
        speck(d, box, color, rnd, (x1 - x0) * (y1 - y0) // 40)
        for k in range(8):
            d.line([(x0, y1 - 8 + k), (x1, y1 - 8 + k)], fill=shade(color, 0.86 + k * 0.012))
        # 2배: 회벽의 고운 결
        hd_bg.dots(hd_draw.image_of(d), (x0 + 1, y0 + 1, x1 - 1, y1 - 1), (shade(color, 0.9), shade(color, 1.06), shade(color, 0.95)), (x1 - x0) * (y1 - y0) // 6, seed)
    elif kind == 'stone':
        y, row = y0, 0
        stones = []
        while y < y1:
            x = x0 - (row % 2) * 7
            while x < x1:
                w = rnd.randint(10, 15)
                c = shade(color, rnd.choice((0.88, 0.95, 1.0, 1.07)))
                d.rectangle([max(x0, x), y, min(x1, x + w - 2), min(y1, y + 4)], fill=c)
                stones.append((max(x0, x), y, min(x1, x + w - 2), min(y1, y + 4), c))
                x += w
            y += 6
            row += 1
        hd_bg.bevel(hd_draw.image_of(d), stones)
    elif kind == 'plank':
        x = x0
        while x < x1:
            w = rnd.randint(5, 8)
            c = shade(color, rnd.choice((0.9, 0.97, 1.04)))
            d.rectangle([x, y0, min(x1, x + w), y1], fill=c)
            d.line([(x, y0), (x, y1)], fill=shade(color, 0.6))
            for _ in range(2):
                d.point((x + w // 2, rnd.randint(y0, y1)), fill=shade(color, 0.7))
            hd_bg.grain(hd_draw.image_of(d), (x + 1, y0, min(x1, x + w), y1), c, w * 2, seed + x, vertical=True, length=(5, 16))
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
    if hd_draw.current() > 1:
        # 2배: 기와 골 · 초가 짚 · 판석 이음을 반 칸으로
        r = random.Random(x0 * 13 + int(top) * 7 + x1)
        with hd_draw.fine():
            for y in range(int(top), bottom):
                a, b = left(y), right(y)
                if style == 'tile':
                    if (y - top) % 4 == 1:
                        off = ((y - int(top)) // 4) % 2 * 3
                        for x in range(int(a) + off + 1, int(b), 6):
                            d.line([(x, y - 0.5), (x, y + 1.5)], fill=shade(color, 0.86))
                    if (y - top) % 4 == 0:
                        d.line([(a, y + 0.5), (b, y + 0.5)], fill=shade(color, 1.2))
                elif style == 'thatch':
                    for _ in range(int(b - a) // 2):
                        x = r.uniform(a, b)
                        d.line([(x, y), (x + r.uniform(-0.3, 0.3), y + r.uniform(1, 2.5))], fill=shade(color, r.choice((0.82, 0.92, 1.12, 1.22))))
                elif style == 'moss':
                    for _ in range(int(b - a) // 3):
                        d.point((r.uniform(a, b), y + r.random()), fill=shade(color, r.choice((0.78, 0.9, 1.18, 1.3))))
                elif style == 'slate':
                    if (y - top) % 5 == 2:
                        for x in range(int(a) + ((y - int(top)) // 5) % 2 * 4, int(b), 8):
                            d.line([(x, y - 2), (x, y + 2)], fill=shade(color, 0.78))
                    if (y - top) % 5 == 0:
                        d.line([(a, y + 0.5), (b, y + 0.5)], fill=shade(color, 1.14))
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
    if hd_draw.current() > 1:
        with hd_draw.fine():
            # 유리 빛 · 덧문 살
            hi = (255, 244, 210) if lit else (110, 124, 150)
            d.line([(x + 0.5, y + 0.5), (x + w / 2 - 1.5, y + 0.5)], fill=hi)
            d.line([(x + 0.5, y + 0.5), (x + 0.5, y + h / 2 - 1.5)], fill=hi)
            if shutters:
                for sx in (x - 4, x + w + 2):
                    for k in range(1, h, 2):
                        d.line([(sx, y + k), (sx + 2, y + k)], fill=shade(shutters, 0.78))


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
    hd_bg.grain(hd_draw.image_of(d), (x0, y0, x0 + w - 1, base - 1), color, w * 2, cx * 11 + base, vertical=True, length=(5, 14))
    if hd_draw.current() > 1:
        with hd_draw.fine():
            for yy in (y0 + 4, base - 6):
                d.line([(x0, yy), (x0 + w * 0.4, yy)], fill=(52, 50, 54))
                d.point((x0 + 1, yy), fill=(120, 116, 112))
    d.line([(x0 - 3, base), (x0 + w + 2, base)], fill=shade(frame, 0.7))


def signboard(d, cx, cy, w=54, h=14, wood=(92, 62, 40), hang=7):
    """간판 판자(글씨는 게임이 쓴다): 쇠줄 두 가닥에 매달린 짙은 나무판."""
    x0, y0 = cx - w // 2, cy - h // 2
    for x in (x0 + 6, x0 + w - 6):
        d.line([(x, y0 - hang), (x, y0)], fill=(48, 42, 38))
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=shade(wood, 0.6))
    d.rectangle([x0 + 1, y0 + 1, x0 + w - 1, y0 + h - 1], fill=wood)
    d.line([(x0 + 2, y0 + 2), (x0 + w - 2, y0 + 2)], fill=shade(wood, 1.25))
    hd_bg.grain(hd_draw.image_of(d), (x0 + 2, y0 + 3, x0 + w - 2, y0 + h - 2), wood, w // 2, cx * 17 + cy, vertical=False, length=(4, 12), k=(0.86, 0.92))


def barrel(d, x, y, color=(118, 80, 50)):
    d.rounded_rectangle([x, y, x + 11, y + 15], radius=3, fill=color, outline=shade(color, 0.5))
    for yy in (y + 3, y + 11):
        d.line([(x, yy), (x + 11, yy)], fill=(70, 66, 64))
    d.line([(x + 3, y + 1), (x + 3, y + 14)], fill=shade(color, 1.18))
    if hd_draw.current() > 1:
        with hd_draw.fine():
            for k in (5.5, 8, 10):
                d.line([(x + k, y + 1), (x + k, y + 14)], fill=shade(color, 0.82))
            for yy in (y + 3, y + 11):
                d.line([(x + 1, yy - 0.5), (x + 10, yy - 0.5)], fill=(110, 106, 104))


def lamp_post(img, d, x, base, top=128, color=(250, 186, 92)):
    d.rectangle([x - 1, top, x + 1, base], fill=(46, 44, 46))
    d.rectangle([x - 3, base - 3, x + 3, base], fill=(46, 44, 46))
    d.line([(x, top), (x + 7, top)], fill=(46, 44, 46), width=2)
    lantern(img, d, x + 7, top + 10, color, glow=12)


def smoke(img, x, y, rnd, n=6, color=(170, 168, 166)):
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = hd_draw.draw(over)
    for k in range(n):
        r = 3 + k * 1.6
        cx, cy = x + k * 3 + rnd.randint(-1, 1), y - k * 8
        od.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (max(30, 130 - k * 18),))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))


def glow(img, x, y, r, color, alpha=60):
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = hd_draw.draw(over)
    for k, a in ((r, alpha // 2), (r * 0.6, alpha)):
        od.ellipse([x - k, y - k, x + k, y + k], fill=color + (a,))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))


def mist(img, y0, y1, color, alpha, rnd, blobs=30):
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = hd_draw.draw(over)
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
    hd_draw.draw(over).rectangle([x0 + 2, eave, x1 - 2, floor_y], fill=(46, 40, 34, 120))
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
    d = hd_draw.draw(img)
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
    hd_draw.draw(over).rectangle([x0 + 2, eave, x1 - 2, floor - 34], fill=(40, 36, 30, 90))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))
    d = hd_draw.draw(img)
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
    d = hd_draw.draw(img)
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
        if img.getpixel((x * hd_draw.current(), y * hd_draw.current())) != (118, 130, 118):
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
    d = hd_draw.draw(img)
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


# ───────── 할름(드란 산간, 보리로 사는 마을) ─────────
# 원작 ch52~55: 계단밭 비탈에 판석 지붕의 마른 돌집들, 마을 어귀의 돌 망루(「들어오려면 값을 내시오」), 잉가네(처마 밑에 거꾸로
# 매단 보리 다발과 장대 저울, 우물가 돌구유), 헛간 앞 마당(도리깨), 층층의 보리밭. 길은 계단밭 한 층의 가장자리를 따라 나 있어
# 길 아래로 아래층 보리 이삭이 보인다. 타르실 중개인은 여러 빛깔 차양 아래 좌판을 펴고 노새를 매어 두었다(12장부터).
# 시설: shop 할름 장 · smith 드란 무구간 · board 망루 아래 청 · inn 잉가네 · flail 잉가네 마당 · field 계단밭 일 · broker 타르실 중개인.


def harlm_stone_house(img, d, cx, s, rnd, w=100, wall_h=80, windows=2, lit=False, door_color=None, open_glow=None):
    return house(img, d, cx, s, rnd, w=w, wall_h=wall_h, kind='stone', windows=windows, lit=lit, door_color=door_color,
                 open_glow=open_glow, wall_color=rnd.choice(s.walls))


def sign_beam(d, cx, s, half=30, posts=True, top=None):
    """간판을 거는 나무 보(건물이 없는 시설): 기둥 둘과 가로보."""
    y = SIGN_Y - 14
    if posts:
        for x in (cx - half, cx + half - 3):
            d.rectangle([x, top if top is not None else y - 4, x + 3, BASE], fill=s.wood)
            d.line([(x + 3, y - 4), (x + 3, BASE)], fill=shade(s.wood, 0.65))
    d.line([(cx - half - 2, y), (cx + half + 2, y)], fill=shade(s.wood, 0.9), width=3)


def tower_hall(img, d, cx, s, rnd):
    """망루 아래 청(의뢰): 돌 뒷벽에 판석 지붕만 얹은 앞이 트인 청. 뒷벽의 알림 판(푸른 테 계약지), 긴 걸상, 창 거치대."""
    x0, x1 = cx - 50, cx + 50
    eave = 118
    back = shade(s.walls[1], 0.8)
    wall(d, (x0 + 4, eave + 4, x1 - 4, BASE), back, rnd, 'stone')
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    hd_draw.draw(over).rectangle([x0 + 4, eave + 4, x1 - 4, BASE], fill=(30, 26, 24, 90))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))
    d = hd_draw.draw(img)
    for x in (x0, x1 - 7):
        wall(d, (x, eave, x + 7, BASE), s.stone, rnd, 'stone')
        d.line([(x + 7, eave), (x + 7, BASE)], fill=shade(s.stone, 0.6))
    d.rectangle([x0 - 4, eave - 3, x1 + 4, eave + 1], fill=shade(s.wood, 0.9))
    roof(d, x0 - 4, x1 + 4, eave - 26, eave - 3, s.roof, s.roof_style, rnd, over=8)
    # 알림 판: 종이마다 푸른 테(계약지)·누런 종이
    px0, py0 = cx - 34, BASE - 50
    d.rectangle([px0, py0, px0 + 30, py0 + 26], fill=(96, 70, 46), outline=(60, 44, 30))
    for _ in range(6):
        w, h = rnd.randint(6, 8), rnd.randint(7, 9)
        x, y = rnd.randint(px0 + 2, px0 + 28 - w), rnd.randint(py0 + 2, py0 + 24 - h)
        d.rectangle([x, y, x + w, y + h], fill=rnd.choice(((226, 218, 196), (210, 200, 176))), outline=rnd.choice(((96, 142, 194), (150, 130, 100))))
        d.line([(x + 1, y + 3), (x + w - 2, y + 3)], fill=(120, 110, 100))
    # 걸상과 창 거치대(창 셋)
    d.rectangle([cx + 2, BASE - 12, cx + 40, BASE - 9], fill=s.wood)
    for x in (cx + 5, cx + 36):
        d.line([(x, BASE - 9), (x, BASE)], fill=shade(s.wood, 0.7), width=2)
    d.rectangle([cx + 6, BASE - 48, cx + 36, BASE - 46], fill=shade(s.wood, 0.9))
    for k, x in enumerate((cx + 10, cx + 20, cx + 30)):
        d.line([(x, BASE - 2), (x, BASE - 66 + k * 3)], fill=(110, 84, 58), width=1)
        d.polygon([(x - 1, BASE - 66 + k * 3), (x, BASE - 71 + k * 3), (x + 1, BASE - 66 + k * 3)], fill=(150, 156, 166))


def harlm_market(img, d, cx, s, rnd):
    """할름 장: 돌집 앞 녹색·회갈색 줄무늬 차양 아래 좌판 — 보리 자루, 둥근 산양 치즈, 바구니, 처마 밑 마른 풀."""
    shop(img, d, cx, s, rnd)
    x0, x1 = cx - 50, cx + 50
    for x in (x0 + 2, x0 + 13):
        sack(d, x, BASE - 15, 11, 14, (204, 184, 132))
    for x in range(cx + 14, x1 - 6, 8):
        d.ellipse([x, BASE - 22, x + 7, BASE - 17], fill=(232, 226, 200), outline=(168, 156, 122))
    for x in range(x0 + 6, x1 - 4, 11):
        d.line([(x, BASE - 82), (x, BASE - 78)], fill=(70, 60, 50))
        d.polygon([(x - 2, BASE - 78), (x + 2, BASE - 78), (x + 1, BASE - 70), (x - 1, BASE - 70)], fill=rnd.choice(((150, 130, 70), (120, 132, 76))))


def mule(d, x, base, color=(118, 104, 92)):
    """노새(오른쪽을 본다): 긴 귀, 짧은 갈기, 등에 짐 안장과 양쪽 짐 자루."""
    dark, light = shade(color, 0.7), shade(color, 1.2)
    d.ellipse([x, base - 26, x + 30, base - 12], fill=color, outline=dark)
    for lx in (x + 3, x + 8, x + 21, x + 26):
        d.rectangle([lx, base - 14, lx + 2, base - 1], fill=dark if lx in (x + 8, x + 26) else color)
        d.rectangle([lx, base - 2, lx + 2, base], fill=(50, 44, 40))
    d.polygon([(x + 26, base - 22), (x + 34, base - 34), (x + 40, base - 32), (x + 34, base - 18)], fill=color, outline=dark)
    d.polygon([(x + 36, base - 33), (x + 44, base - 30), (x + 44, base - 25), (x + 38, base - 24)], fill=color, outline=dark)
    d.point((x + 43, base - 26), fill=(40, 34, 32))
    d.point((x + 39, base - 31), fill=(30, 26, 26))
    for ex in (x + 34, x + 37):
        d.line([(ex, base - 34), (ex - 1, base - 41)], fill=color, width=2)
    d.line([(x + 27, base - 26), (x + 35, base - 35)], fill=(60, 50, 44))
    d.line([(x, base - 22), (x - 4, base - 12)], fill=dark)
    d.rectangle([x + 7, base - 29, x + 22, base - 24], fill=(126, 84, 50), outline=(80, 54, 34))
    for bx, c in ((x + 4, (178, 150, 96)), (x + 16, (160, 130, 84))):
        d.rounded_rectangle([bx, base - 26, bx + 9, base - 14], radius=2, fill=c, outline=shade(c, 0.6))
    d.line([(x + 1, base - 25), (x + 1, base - 29)], fill=light)


def broker_stall(img, d, cx, s, rnd):
    """타르실 중개인 좌판: 여러 빛깔 줄무늬 차양(타르실은 통일된 색이 없다) 아래 탁자 — 장부, 놋쇠 저울, 잠긴 돈궤, 바다 쪽 줄무늬 천.
    오른쪽에 짐 진 노새."""
    x0, x1 = cx - 44, cx + 30
    sign_beam(d, cx - 8, s, half=36, top=SIGN_Y - 24)
    colors = ((196, 58, 44), (238, 196, 64), (52, 104, 176), (240, 234, 214), (70, 140, 84))
    ay = SIGN_Y - 36
    for i, x in enumerate(range(x0 - 8, x1 + 8, 8)):
        c = colors[i % len(colors)]
        d.polygon([(x + 2, ay), (x + 9, ay), (x + 10, ay + 14), (x, ay + 14)], fill=c)
        d.line([(x + 2, ay), (x, ay + 14)], fill=shade(c, 0.78))
        d.polygon([(x, ay + 15), (x + 10, ay + 15), (x + 5, ay + 19)], fill=c)
    d.line([(x0 - 8, ay), (x1 + 8, ay)], fill=(90, 70, 50), width=2)
    d.line([(x0 - 8, ay + 14), (x1 + 8, ay + 14)], fill=(90, 70, 50))
    # 탁자: 바다 쪽 줄무늬 천을 덮었다
    d.rectangle([x0 + 2, BASE - 22, x1 - 2, BASE - 19], fill=s.wood)
    for x in range(x0 + 2, x1 - 1, 4):
        d.line([(x, BASE - 19), (x, BASE - 11)], fill=(236, 232, 220) if (x // 4) % 2 else (72, 108, 152))
    for x in (x0 + 4, x1 - 6):
        d.rectangle([x, BASE - 11, x + 2, BASE], fill=shade(s.wood, 0.7))
    # 장부(펼침)·놋쇠 저울·돈궤
    d.rectangle([x0 + 6, BASE - 26, x0 + 20, BASE - 22], fill=(232, 222, 196), outline=(120, 100, 76))
    d.line([(x0 + 13, BASE - 26), (x0 + 13, BASE - 22)], fill=(120, 100, 76))
    sx = cx - 6
    d.line([(sx, BASE - 34), (sx, BASE - 22)], fill=(176, 140, 60))
    d.line([(sx - 7, BASE - 33), (sx + 7, BASE - 33)], fill=(176, 140, 60))
    for ox in (-7, 7):
        d.line([(sx + ox, BASE - 33), (sx + ox, BASE - 28)], fill=(140, 112, 50))
        d.pieslice([sx + ox - 3, BASE - 30, sx + ox + 3, BASE - 25], 0, 180, fill=(196, 160, 72))
    d.rectangle([x1 - 18, BASE - 29, x1 - 6, BASE - 22], fill=(96, 64, 40), outline=(60, 40, 26))
    d.rectangle([x1 - 13, BASE - 27, x1 - 11, BASE - 25], fill=(214, 180, 90))
    # 노새와 말뚝
    d.line([(x1 + 4, BASE), (x1 + 4, BASE - 20)], fill=shade(s.wood, 0.8), width=2)
    mule(d, x1 + 10, BASE)
    d.line([(x1 + 5, BASE - 18), (x1 + 47, BASE - 31)], fill=(80, 66, 50))


def dran_armoury(img, d, cx, s, rnd):
    """드란 무구간: 돌 대장간(달아오른 화덕 입구, 굴뚝 연기, 모루) 옆에 창 거치대와 둥근 방패, 벽에 건 회갈색 털 어깨걸이."""
    smith(img, d, cx, s, rnd)
    x0, x1 = cx - 50, cx + 50
    d.rectangle([x1 + 2, BASE - 50, x1 + 16, BASE - 47], fill=shade(s.wood, 0.9))
    for k, x in enumerate((x1 + 4, x1 + 9, x1 + 14)):
        d.line([(x, BASE), (x, BASE - 74 + k * 4)], fill=(104, 80, 56))
        d.polygon([(x - 1, BASE - 74 + k * 4), (x, BASE - 80 + k * 4), (x + 1, BASE - 74 + k * 4)], fill=(156, 162, 172))
    d.ellipse([x0 - 8, BASE - 30, x0 + 8, BASE - 14], fill=(110, 82, 56), outline=(70, 50, 34))
    d.ellipse([x0 - 2, BASE - 24, x0 + 2, BASE - 20], fill=(150, 156, 166))
    fx, fy = cx + 22, BASE - 70
    d.polygon([(fx, fy), (fx + 18, fy), (fx + 20, fy + 14), (fx + 9, fy + 18), (fx - 2, fy + 14)], fill=(130, 114, 94), outline=(90, 76, 62))
    for k in range(6):
        d.line([(fx + 1 + k * 3, fy + 12 + (k % 2)), (fx + 1 + k * 3, fy + 16)], fill=(170, 156, 132))


def barley_bundle(d, x, y, n=1):
    """처마 밑에 거꾸로 매단 보리 다발: 끈 아래로 이삭이 늘어진다."""
    for k in range(n):
        bx = x + k * 3
        d.line([(bx, y), (bx, y + 3)], fill=(80, 64, 46))
        d.polygon([(bx - 1, y + 3), (bx + 1, y + 3), (bx + 2, y + 13), (bx - 2, y + 13)], fill=(206, 172, 90))
        d.line([(bx - 1, y + 5), (bx + 1, y + 5)], fill=(150, 120, 60))
        d.line([(bx, y + 6), (bx, y + 13)], fill=(228, 196, 112))
        d.point((bx - 2, y + 14), fill=(176, 140, 66))
        d.point((bx + 2, y + 14), fill=(176, 140, 66))


def pole_scale(d, cx, y, half=30, pouches=True):
    """장대 저울: 도리깨 장대를 새끼줄 하나로 처마 갈고리에 매달았다 — 양 끝에 같은 보리 주머니. 장대는 반듯하다."""
    d.line([(cx, y - 8), (cx, y)], fill=(120, 100, 70))
    d.line([(cx - half, y), (cx + half, y)], fill=(128, 98, 64), width=2)
    d.rectangle([cx - 2, y - 2, cx + 2, y + 1], fill=(170, 150, 100))
    if pouches:
        for ex in (cx - half + 2, cx + half - 2):
            d.line([(ex, y + 1), (ex, y + 5)], fill=(120, 100, 70))
            d.ellipse([ex - 5, y + 5, ex + 5, y + 15], fill=(186, 164, 112), outline=(120, 100, 70))
            d.line([(ex - 2, y + 6), (ex + 2, y + 6)], fill=(110, 90, 60))


def inga_house(img, d, cx, s, rnd):
    """잉가네(여관): 두 층 돌집, 불 켜진 창. 처마 밑에 거꾸로 매단 보리 다발과 장대 저울(두 주머니가 같은 높이)."""
    x0, x1, top = harlm_stone_house(img, d, cx, s, rnd, w=108, wall_h=100, windows=3, lit=True)
    for i in range(2):
        wx = x0 + 10 + i * (x1 - x0 - 30)
        window(d, wx, BASE - 50, lit=True, frame=s.frame, shutters=s.shutters)
    for x in range(x0 + 3, x1 - 2, 9):
        barley_bundle(d, x, top + 4, 1 + (x // 9) % 2)
    pole_scale(d, cx, top + 36, half=26)
    lantern(img, d, cx - 18, BASE - 34, glow=14)
    d.rectangle([x1 - 22, BASE - 9, x1 - 4, BASE], fill=shade(s.stone, 0.95), outline=shade(s.stone, 0.6))


def flail(d, x, base, length=34, swing=12, color=(150, 118, 76)):
    """도리깨: 긴 장대 끝에 짧은 막대를 끈으로 이었다(기대 세운 모습)."""
    d.line([(x, base), (x + 6, base - length)], fill=color, width=2)
    d.line([(x + 6, base - length), (x + 7, base - length - 2)], fill=(90, 70, 50))
    d.line([(x + 7, base - length - 2), (x + 7 + swing * 0.3, base - length - 2 + swing)], fill=shade(color, 0.85), width=2)


def inga_yard(img, d, cx, s, rnd):
    """잉가네 마당(도리깨 탈곡): 무릎 높이 마른 돌담, 뒤에 기둥과 판석 지붕만 있는 헛간, 앞에 다진 타작마당과 보리 단, 기대 세운
    도리깨, 키(바구니)."""
    x0, x1 = cx - 52, cx + 52
    eave = 128
    inside = shade(s.walls[0], 0.42)
    d.rectangle([x0 + 6, eave + 2, x1 - 6, BASE - 16], fill=inside)
    for x in (x0 + 4, x1 - 8):
        d.rectangle([x, eave, x + 4, BASE - 16], fill=s.wood)
        d.line([(x + 4, eave), (x + 4, BASE - 16)], fill=shade(s.wood, 0.6))
    d.rectangle([x0, eave - 3, x1, eave + 1], fill=shade(s.wood, 0.9))
    roof(d, x0, x1, eave - 20, eave - 3, s.roof, s.roof_style, rnd, over=6)
    sign_beam(d, cx, s, half=28, posts=False)
    for x in range(x0 + 12, x1 - 12, 10):
        barley_bundle(d, x, eave + 2, 1)
    # 헛간 안: 세워 둔 보리 단 한 줄과 짚더미
    for x in range(x0 + 12, cx + 6, 8):
        y = BASE - 16
        d.polygon([(x - 4, y), (x - 1, y - 16), (x + 2, y - 16), (x + 5, y)], fill=(212, 178, 92))
        d.line([(x - 1, y - 16), (x - 4, y)], fill=(232, 200, 116))
        d.line([(x - 3, y - 8), (x + 4, y - 8)], fill=(140, 110, 56))
    d.chord([cx + 2, BASE - 34, cx + 40, BASE - 4], 180, 360, fill=(200, 170, 98))
    for _ in range(40):
        x = rnd.randint(cx + 6, cx + 36)
        y = rnd.randint(BASE - 30, BASE - 18)
        d.line([(x, y), (x + rnd.randint(-3, 3), y + 3)], fill=rnd.choice(((228, 196, 112), (170, 138, 72))))
    # 무릎 높이 돌담(마당 둘레)
    wall(d, (x0 - 4, BASE - 16, x0 + 30, BASE), s.stone, rnd, 'stone')
    wall(d, (x1 - 30, BASE - 16, x1 + 4, BASE), s.stone, rnd, 'stone')
    d.line([(x0 - 4, BASE - 16), (x0 + 30, BASE - 16)], fill=shade(s.stone, 1.2))
    d.line([(x1 - 30, BASE - 16), (x1 + 4, BASE - 16)], fill=shade(s.stone, 1.2))
    # 타작마당(밝게 다진 흙)과 흩어진 낟알, 도리깨, 키
    d.ellipse([cx - 32, BASE - 6, cx + 32, BASE + 4], fill=(196, 176, 130), outline=(160, 140, 100))
    for _ in range(26):
        d.point((rnd.randint(cx - 28, cx + 28), rnd.randint(BASE - 4, BASE + 2)), fill=rnd.choice(((226, 196, 112), (176, 146, 80))))
    flail(d, x1 - 26, BASE - 1)
    flail(d, x1 - 18, BASE - 1, length=30, swing=10)
    d.chord([cx - 10, BASE - 10, cx + 8, BASE], 0, 180, fill=(176, 146, 92), outline=(120, 96, 58))


def terrace_field(img, d, cx, s, rnd):
    """계단밭 일: 길 위로 솟은 마른 돌 축대와 그 위 익은 보리밭(세워 둔 단), 축대에 박은 디딤돌, 낫과 바구니."""
    x0 = cx - 44
    x1 = cx + 320  # 오른쪽으로는 거리 끝까지 축대가 이어진다(뒤 시설이 그 앞에 선다)
    top = 128
    d.rectangle([x0, top - 18, x1, top], fill=(206, 172, 90))
    for _ in range((x1 - x0) * 4):
        x, y = rnd.randint(x0, x1), rnd.randint(top - 18, top)
        d.line([(x, y), (x, y - rnd.randint(1, 4))], fill=rnd.choice(((228, 196, 112), (176, 140, 66), (214, 182, 98))))
    for x in range(x0 + 8, x1 - 4, 19):
        y = top - 2 - rnd.randint(0, 6)
        d.polygon([(x - 5, y), (x - 2, y - 12), (x + 2, y - 12), (x + 5, y)], fill=(212, 178, 92))
        d.line([(x - 3, y - 6), (x + 3, y - 6)], fill=(140, 110, 56))
    wall(d, (x0, top, x1, BASE), s.stone, rnd, 'stone')
    d.line([(x0, top), (x1, top)], fill=shade(s.stone, 1.25), width=2)
    d.line([(x0, top), (x0, BASE)], fill=shade(s.stone, 0.6), width=2)
    for k in range(5):
        y = BASE - 10 - k * 14
        sx = cx - 22 + k * 7
        d.rectangle([sx, y, sx + 12, y + 3], fill=shade(s.stone, 1.18), outline=shade(s.stone, 0.6))
    sign_beam(d, cx, s, half=24, top=SIGN_Y - 22)
    d.ellipse([cx + 14, BASE - 12, cx + 30, BASE], fill=(176, 150, 96), outline=(120, 96, 58))
    for x in range(cx + 16, cx + 29, 3):
        d.line([(x, BASE - 11), (x, BASE - 1)], fill=(150, 124, 76))
    d.arc([cx + 30, BASE - 14, cx + 40, BASE - 4], 180, 330, fill=(170, 176, 184), width=2)
    d.line([(cx + 31, BASE - 9), (cx + 28, BASE)], fill=(110, 84, 56), width=2)


def harlm_bg(img, d, width, rnd):
    gradient(d, 0, BASE, (132, 172, 206), (232, 224, 196), steps=10, x1=width)
    peaks = []
    x = -40
    while x < width + 80:
        peaks.append((x + rnd.randint(-20, 20), rnd.randint(16, 40), rnd.uniform(0.6, 0.9)))
        x += rnd.randint(120, 200)
    m9.mountains(d, -10, width + 10, 110, peaks, (148, 158, 176), rnd, snow=(238, 240, 244), snow_line=46)
    near = [(x + rnd.randint(-30, 30), rnd.randint(70, 86), rnd.uniform(0.4, 0.55)) for x in range(0, width + 200, 230)]
    m9.mountains(d, -10, width + 10, 120, near, (112, 122, 112), rnd, jag=1)
    for k, (top, fh, wh) in enumerate(((104, 5, 6), (115, 6, 8), (129, 7, 10), (146, 8, 12), (166, 9, 14), (189, 10, 14))):
        colors = m9.BARLEY if k % 3 != 1 else m9.STUBBLE
        y_of = m9.terrace(img, rnd, top, fh, wh, colors, (150, 144, 130), x0=0, x1=width, amp=2 + k * 0.4, period=90 + k * 7,
                          phase=k * 1.1, tall=colors is m9.BARLEY, stooks=width // 60 if colors is m9.STUBBLE else 0)
        d = hd_draw.draw(img)
        if 1 <= k <= 3:
            for _ in range(width // 160):
                hx = rnd.randint(60, width - 40)
                hw = 12 + k * 4
                m9.dran_house(d, hx, round(y_of(hx)) + fh - 1, hw, 6 + k * 3, rnd, lit=rnd.random() < 0.3)
    mist(img, 100, 130, (236, 232, 216), 26, rnd, blobs=width // 40)


def harlm_ground(img, d, width, rnd):
    # 길: 계단밭 한 층의 가장자리를 따라 깐 판석, 틈에 풀
    slab = (150, 140, 120)
    d.rectangle([0, BASE, width, 244], fill=shade(slab, 0.7))
    y, row = BASE + 1, 0
    while y < 243:
        h = 6 + (y - BASE) // 12
        x = -rnd.randint(0, 14)
        while x < width:
            w = rnd.randint(14, 30)
            c = shade(slab, rnd.choice((0.88, 0.95, 1.0, 1.06, 1.12)))
            d.rectangle([x + 1, y + 1, x + w - 1, max(y + 1, min(243, y + h - 1))], fill=c)
            d.line([(x + 1, y + 1), (x + w - 1, y + 1)], fill=shade(c, 1.12))
            if rnd.random() < 0.3:
                d.line([(x, y + h), (x + 2, y + h - 2)], fill=(96, 118, 70))
            x += w
        y += h
        row += 1
    d.line([(0, BASE), (width, BASE)], fill=shade(slab, 0.6))
    # 길가 갓돌과 그 아래층 보리 이삭(길 아래로 계단밭이 이어진다)
    d.rectangle([0, 244, width, 248], fill=(170, 164, 150))
    for x in range(0, width, 9):
        d.line([(x, 244), (x, 248)], fill=(120, 114, 104))
    d.line([(0, 249), (width, 249)], fill=(90, 86, 80))
    d.rectangle([0, 250, width, H], fill=(196, 160, 80))
    for _ in range(width * 3):
        x, y = rnd.randrange(width), rnd.randrange(252, H + 3)
        d.line([(x, y), (x, y - rnd.randint(2, 5))], fill=rnd.choice(((228, 196, 112), (172, 136, 64), (210, 178, 96))))


def harlm_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    # 이웃 건물 사이: 무릎 높이 마른 돌담 토막, 세워 둔 보리 단
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        if b - a < 118:
            continue
        mid = (a + b) // 2
        if i % 2 == 0:
            wall(d, (mid - 9, BASE - 12, mid + 9, BASE), s.stone, rnd, 'stone')
            d.line([(mid - 9, BASE - 12), (mid + 9, BASE - 12)], fill=shade(s.stone, 1.2))
        else:
            for k, dx in enumerate((-6, 3)):
                x, y = mid + dx, BASE
                d.polygon([(x - 4, y), (x - 1, y - 14), (x + 2, y - 14), (x + 5, y)], fill=(212, 178, 92))
                d.line([(x - 2, y - 7), (x + 3, y - 7)], fill=(140, 110, 56))
    # 잉가네 우물가: 돌 우물과 돌구유(여관과 마당 사이)
    if 'inn' in doors and 'flail' in doors:
        wx = (doors['inn'] + doors['flail']) // 2
        d.ellipse([wx - 10, BASE - 14, wx + 10, BASE - 8], fill=(60, 66, 74), outline=(110, 104, 94))
        wall(d, (wx - 10, BASE - 11, wx + 10, BASE), s.stone, rnd, 'stone')
        for px in (wx - 9, wx + 7):
            d.rectangle([px, BASE - 30, px + 2, BASE - 11], fill=s.wood)
        d.line([(wx - 10, BASE - 30), (wx + 10, BASE - 30)], fill=s.wood, width=2)
        d.line([(wx, BASE - 30), (wx, BASE - 20)], fill=(90, 80, 70))
        d.rectangle([wx - 3, BASE - 20, wx + 3, BASE - 15], fill=(120, 90, 60), outline=(70, 50, 34))
    # 대문 옆 돌탑
    m9.cairn(d, xs[0] - 56, BASE, 16, (150, 146, 136))
    mist(img, 250, 268, (240, 232, 210), 14, rnd, blobs=8)


# ───────── M10: 로엔 북부(13~14장) — 들머리 마을 · 장터 마을 · 남쪽 큰 창고 마을 ─────────
# 로엔 거리와 같은 집(회벽에 나무 뼈대)을 쓰되 마을마다 결을 달리한다. 늦여름이라 밀밭이 마르고 누렇다.
#  - 들머리 마을: 드란 산기슭 아래 첫 마을(작다). 북쪽 지평선에 흐린 산줄기, 낡은 초가, 곡물청 창고 앞에 수레들(하나는 바퀴가 빠졌다),
#    마른 밀밭 가운데 눌린 원 하나. 시설: shop 들머리 잡화 · inn 수레꾼 쉼터 · granary 곡물청 창고.
#  - 장터 마을: 장날. 기와 지붕의 황토 회벽 집, 집 사이 깃발 줄, 장날 좌판(여러 빛깔 차양). 시설: shop · stall 장날 좌판 · inn.
#  - 남쪽 큰 창고 마을: 뒤로 긴 창고 지붕들이 늘어서고 곡물청 깃발이 선다. 짙은 기와, 돌 밑단, 쌓인 곡식 자루와 수레.
#    시설: shop · smith 창고 대장간(화덕) · inn 창고 여관(두 층) · board 곡물청 청 · granary 곡물청 창고(큰 헛간 문·자루).

SHEAF = (222, 186, 98)
BUREAU_GREEN = (70, 96, 72)


def sheaf_emblem(d, cx, cy, r=7):
    """곡물청 표: 짙은 녹색 둥근 판에 묶은 밀단."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BUREAU_GREEN, outline=shade(BUREAU_GREEN, 0.6))
    for dx in (-3, -1, 1, 3):
        d.line([(cx, cy + r - 2), (cx + dx, cy - r + 2)], fill=SHEAF)
        d.point((cx + dx, cy - r + 2), fill=shade(SHEAF, 1.12))
    d.line([(cx - 2, cy + 1), (cx + 2, cy + 1)], fill=shade(SHEAF, 0.6))


def sack_pile(d, x, base, n=3, color=(204, 186, 140)):
    """곡식 자루 더미: 아래 줄 n 개, 위로 하나씩 줄여 쌓는다."""
    for row in range(n):
        for k in range(n - row):
            sack(d, x + row * 6 + k * 12, base - 13 - row * 11, 11, 12, shade(color, (0.94, 1.0, 1.05)[(row + k) % 3]))


def cart_side(d, x, base, s, wheel=True, load=True):
    """곡물청 수레(옆모습): 큰 바퀴, 깊은 짐칸, 끌채. wheel=False 면 바퀴가 빠져 나무토막으로 괴었다."""
    wood, dark = shade(s.wood, 1.2), shade(s.wood, 0.75)
    x0, x1 = x, x + 52
    top = base - 34
    if load:
        for k in range(4):
            sack(d, x0 + 3 + k * 12, top - 9, 11, 10, (206, 190, 146))
    d.rectangle([x0, top, x1, top + 14], fill=wood, outline=dark)
    for k in (1, 2):
        d.line([(x0, top + k * 5), (x1, top + k * 5)], fill=dark)
    d.line([(x1, top + 11), (x1 + 22, base - 4)], fill=dark, width=2)
    wx, wy, r = x0 + 22, base - 12, 12
    if wheel:
        d.ellipse([wx - r, wy - r, wx + r, wy + r], outline=dark, width=2)
        for a in range(0, 360, 45):
            d.line([(wx, wy), (wx + (r - 1) * math.cos(math.radians(a)), wy + (r - 1) * math.sin(math.radians(a)))], fill=wood)
        d.ellipse([wx - 2, wy - 2, wx + 2, wy + 2], fill=(170, 140, 70))
    else:
        d.rectangle([wx - 6, base - 12, wx + 6, base], fill=shade(s.wood, 0.9), outline=dark)
        d.line([(wx - 3, top + 14), (wx - 3, base - 12)], fill=dark, width=2)
        # 빠진 바퀴는 옆에 눕혀 두었다
        d.ellipse([x1 + 4, base - 5, x1 + 30, base + 1], outline=dark, width=2)


def granary(img, d, cx, s, rnd, w=112, wall_h=88):
    """곡물청 창고: 판자벽의 큰 헛간 — 돌 밑단, 높은 지붕, 다락 문과 도르래, 가운데 큰 두 짝 헛간 문(한 짝을 조금 열었다),
    곡물청 표(밀단), 문 양옆에 쌓은 곡식 자루."""
    x0, x1 = cx - w // 2, cx + w // 2
    top = BASE - wall_h
    barn = s.barn
    wall(d, (x0, top, x1, BASE), barn, rnd, 'plank')
    d.rectangle([x0, BASE - 7, x1, BASE], fill=s.stone)
    for x in range(x0, x1, 10):
        d.line([(x, BASE - 7), (x, BASE)], fill=shade(s.stone, 0.7))
    d.rectangle([x0, top, x1, top + 3], fill=shade(barn, 0.6))
    roof(d, x0, x1, top - 34, top, s.roof, s.roof_style, rnd, over=8)
    # 다락 문과 도르래 보(밧줄 끝에 자루 하나)
    d.rectangle([cx - 9, top + 6, cx + 9, top + 22], fill=(46, 38, 32), outline=shade(barn, 0.55))
    for k in range(3):
        d.ellipse([cx - 8 + k * 6, top + 14, cx - 2 + k * 6, top + 21], fill=(196, 180, 136), outline=(130, 116, 84))
    hx = x1 - 14
    d.line([(hx, top - 2), (hx, top - 10)], fill=s.wood, width=2)
    d.line([(hx - 4, top - 10), (hx + 14, top - 10)], fill=s.wood, width=3)
    d.ellipse([hx + 9, top - 9, hx + 13, top - 5], fill=(70, 66, 62))
    d.line([(hx + 11, top - 5), (hx + 11, top + 26)], fill=(150, 126, 84))
    sack(d, hx + 6, top + 26, 10, 11, (204, 186, 138))
    sheaf_emblem(d, x0 + 18, top + 14)
    # 큰 두 짝 헛간 문(Z 자 버팀대, 쇠 경첩), 오른쪽 짝을 조금 열어 안의 자루가 보인다
    dw, dh = 40, 34
    dx0, dy0 = cx - dw // 2, BASE - dh
    d.rectangle([dx0 - 3, dy0 - 3, dx0 + dw + 2, BASE], fill=shade(s.wood, 0.7))
    d.rectangle([dx0, dy0, dx0 + dw - 1, BASE - 1], fill=(40, 34, 30))
    for k in range(4):
        sack(d, dx0 + 22 + (k % 2) * 8, BASE - 11 - (k // 2) * 9, 9, 9, (176, 160, 120))
    leaf = shade(s.wood, 1.25)
    for lx0, lx1 in ((dx0, dx0 + dw // 2 - 1), (dx0 + dw // 2 + 6, dx0 + dw - 1)):
        d.rectangle([lx0, dy0, lx1, BASE - 1], fill=leaf, outline=shade(leaf, 0.6))
        for x in range(lx0 + 4, lx1, 4):
            d.line([(x, dy0), (x, BASE - 1)], fill=shade(leaf, 0.82))
        d.line([(lx0, dy0 + 4), (lx1, dy0 + 4)], fill=shade(leaf, 0.7), width=2)
        d.line([(lx0, BASE - 5), (lx1, BASE - 5)], fill=shade(leaf, 0.7), width=2)
        d.line([(lx0, BASE - 5), (lx1, dy0 + 4)], fill=shade(leaf, 0.7), width=2)
        for y in (dy0 + 3, BASE - 6):
            d.rectangle([lx0, y, lx0 + 5, y + 1], fill=(60, 60, 64))
    # 문 양옆 자루 더미
    sack_pile(d, x0 + 2, BASE, 2)
    sack_pile(d, x1 - 24, BASE, 2, (196, 178, 132))


def depot_granary(img, d, cx, s, rnd):
    """남쪽 큰 창고의 곡물청 창고: 들머리 마을 것보다 넓고 높다."""
    granary(img, d, cx, s, rnd, w=124, wall_h=96)


def carters_inn(img, d, cx, s, rnd):
    """수레꾼 쉼터(여관): 두 층 여관 옆에 기대 세운 수레바퀴와 소 물통."""
    inn(img, d, cx, s, rnd)
    x1 = cx + 54
    wx, wy, r = x1 + 13, BASE - 13, 13
    d.ellipse([wx - r, wy - r, wx + r, wy + r], outline=shade(s.wood, 0.75), width=2)
    for a in range(0, 360, 45):
        d.line([(wx, wy), (wx + (r - 1) * math.cos(math.radians(a)), wy + (r - 1) * math.sin(math.radians(a)))], fill=shade(s.wood, 1.1))
    d.ellipse([wx - 2, wy - 2, wx + 2, wy + 2], fill=(170, 140, 70))
    d.rectangle([cx - 54 - 26, BASE - 9, cx - 54 - 4, BASE], fill=shade(s.wood, 0.9), outline=shade(s.wood, 0.6))
    d.line([(cx - 54 - 24, BASE - 7), (cx - 54 - 6, BASE - 7)], fill=(110, 140, 150))


def market_shop(img, d, cx, s, rnd):
    """장터 좌판 거리(상점): 차양 아래 좌판에 바구니와 자루를 더 늘어놓았다."""
    shop(img, d, cx, s, rnd)
    for k, x in enumerate((cx - 64, cx + 52)):
        d.ellipse([x, BASE - 10, x + 13, BASE], fill=(176, 146, 92), outline=(120, 96, 58))
        for gx in range(x + 2, x + 11, 3):
            d.ellipse([gx, BASE - 13, gx + 3, BASE - 9], fill=rnd.choice(s.produce))


def market_stalls(img, d, cx, s, rnd):
    """장날 좌판: 건물 없이 기둥 위에 친 차양 셋(빛깔이 다 다르다) — 탁자마다 채소·달걀 바구니·단지, 매단 마늘 줄.
    간판은 가운데 차양 아래 가로보에 건다."""
    stalls = ((cx - 58, cx - 22, ((188, 64, 52), (236, 226, 200))), (cx - 20, cx + 20, ((70, 120, 84), (236, 226, 200))),
              (cx + 22, cx + 58, ((60, 96, 160), (236, 226, 200))))
    ay = SIGN_Y - 36
    for i, (x0, x1, colors) in enumerate(stalls):
        top = ay + (4 if i != 1 else 0)
        for px in (x0 + 1, x1 - 3):
            d.rectangle([px, top, px + 2, BASE], fill=s.wood)
            d.line([(px + 2, top), (px + 2, BASE)], fill=shade(s.wood, 0.65))
        for j, x in enumerate(range(x0 - 3, x1 + 3, 6)):
            c = colors[j % 2]
            d.polygon([(x + 1, top), (x + 7, top), (x + 8, top + 13), (x, top + 13)], fill=c)
            d.polygon([(x, top + 14), (x + 8, top + 14), (x + 4, top + 17)], fill=c)
        d.line([(x0 - 3, top), (x1 + 3, top)], fill=shade(s.wood, 0.8), width=2)
        d.rectangle([x0 + 2, BASE - 21, x1 - 2, BASE - 18], fill=shade(s.wood, 1.1))
        d.rectangle([x0 + 3, BASE - 18, x1 - 3, BASE], fill=shade(s.wood, 0.7))
    sign_beam(d, cx, s, half=24, posts=False)
    # 탁자 위 물건
    lx0 = stalls[0][0]
    for gx in range(lx0 + 4, lx0 + 32, 5):
        d.ellipse([gx, BASE - 26, gx + 5, BASE - 21], fill=rnd.choice(((110, 160, 80), (130, 176, 90))), outline=(70, 110, 54))
    mx0 = stalls[1][0]
    d.ellipse([mx0 + 4, BASE - 29, mx0 + 18, BASE - 20], fill=(176, 146, 92), outline=(120, 96, 58))
    for gx in range(mx0 + 6, mx0 + 17, 3):
        d.ellipse([gx, BASE - 30, gx + 3, BASE - 26], fill=(236, 228, 206))
    for gx in (mx0 + 22, mx0 + 30):
        d.rounded_rectangle([gx, BASE - 30, gx + 6, BASE - 21], radius=2, fill=(160, 92, 60), outline=(100, 58, 40))
    rx0 = stalls[2][0]
    for gx in range(rx0 + 4, rx0 + 32, 6):
        d.ellipse([gx, BASE - 26, gx + 6, BASE - 20], fill=rnd.choice(((222, 190, 90), (210, 120, 60), (200, 184, 150))))
    for k in range(4):
        d.ellipse([rx0 + 6 + k * 3, ay + 18 + k * 3, rx0 + 10 + k * 3, ay + 22 + k * 3], fill=(236, 230, 214), outline=(170, 160, 140))
    d.line([(rx0 + 5, ay + 17), (rx0 + 18, ay + 31)], fill=(140, 120, 90))


def bureau_office(img, d, cx, s, rnd):
    """곡물청 청(의뢰): 돌 밑층 위 회벽 집, 문 위 곡물청 표, 문 옆 벽에 건 알림 판(값표·의뢰지), 지붕 위 밀단 깃발."""
    x0, x1, top = house(img, d, cx, s, rnd, w=100, wall_h=88, windows=2, arch=True, door_color=shade(BUREAU_GREEN, 1.1))
    wall(d, (x0, BASE - 30, x1, BASE), s.stone, rnd, 'stone')
    door(d, cx, BASE, color=shade(BUREAU_GREEN, 1.1), frame=s.frame, arch=True)
    sheaf_emblem(d, cx, top + 16, r=8)
    px0, py0 = x0 + 6, BASE - 58
    d.rectangle([px0, py0, px0 + 24, py0 + 26], fill=(96, 70, 46), outline=(60, 44, 30))
    for _ in range(7):
        w, h = rnd.randint(6, 8), rnd.randint(7, 9)
        x, y = rnd.randint(px0 + 2, px0 + 22 - w), rnd.randint(py0 + 2, py0 + 24 - h)
        d.rectangle([x, y, x + w, y + h], fill=rnd.choice(((226, 218, 196), (230, 214, 160), (210, 200, 176))))
        d.line([(x + 1, y + 3), (x + w - 2, y + 3)], fill=(130, 120, 100))
    fx = x1 - 14
    d.line([(fx, top - 30), (fx, top - 62)], fill=(80, 64, 48), width=2)
    d.polygon([(fx + 1, top - 62), (fx + 22, top - 58), (fx + 1, top - 50)], fill=BUREAU_GREEN)
    d.line([(fx + 6, top - 59), (fx + 6, top - 53)], fill=SHEAF)
    d.line([(fx + 9, top - 58), (fx + 8, top - 53)], fill=SHEAF)


def depot_inn(img, d, cx, s, rnd):
    """창고 여관: 두 층 여관 — 2층 창이 골목으로 났다, 옆에 낮은 헛간과 꼴더미."""
    inn(img, d, cx, s, rnd)
    x0 = cx - 54
    d.polygon([(x0 - 30, BASE - 30), (x0, BASE - 44), (x0, BASE - 30)], fill=shade(s.roof, 0.9))
    d.rectangle([x0 - 28, BASE - 30, x0 - 1, BASE], fill=shade(s.barn, 0.85))
    for x in range(x0 - 28, x0, 5):
        d.line([(x, BASE - 30), (x, BASE)], fill=shade(s.barn, 0.6))
    d.chord([x0 - 26, BASE - 16, x0 - 4, BASE + 6], 180, 360, fill=(196, 170, 100))


def edge_bg(img, d, width, rnd):
    """들머리 마을 뒤: 옅은 늦여름 하늘, 북쪽 지평선의 흐린 드란 산줄기, 마른 누런 구릉, 밀밭(눌린 원 하나)."""
    gradient(d, 0, BASE, (146, 178, 206), (240, 224, 186), steps=10, x1=width)
    peaks = [(x + rnd.randint(-20, 20), rnd.randint(110, 124), rnd.uniform(0.35, 0.5)) for x in range(-40, width + 120, 150)]
    m9.mountains(d, -10, width + 10, 150, peaks, (170, 180, 196), rnd, jag=1)
    for k, (base_y, amp, color) in enumerate(((152, 7, (198, 174, 110)), (166, 5, (184, 158, 94)))):
        phase = rnd.random() * 6
        for x in range(width):
            y = base_y + amp * math.sin(x / (80 + k * 30) + phase)
            d.line([(x, round(y)), (x, BASE)], fill=color)
    d.rectangle([0, 176, width, BASE], fill=(214, 182, 104))
    for _ in range(width * 3):
        x, y = rnd.randrange(width), rnd.randrange(176, BASE)
        d.line([(x, y), (x, y - 3)], fill=rnd.choice(((232, 204, 124), (186, 154, 82), (222, 190, 106))))
    for x in (int(width * 0.36), int(width * 0.9)):
        d.rectangle([x, 150, x + 2, 168], fill=(110, 96, 70))
        d.ellipse([x - 9, 136, x + 11, 156], fill=(142, 150, 96))


def pressed_circle(d, cx, cy):
    """마른 밀밭 가운데 눌린 원: 밀대가 모두 바깥으로 눕고, 한가운데 흙이 구운 그릇 겉처럼 반들거린다(재는 없다)."""
    d.ellipse([cx - 24, cy - 6, cx + 24, cy + 6], fill=(230, 204, 134))
    for a in range(0, 360, 18):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        d.line([(cx + 9 * ca, cy + 2.2 * sa), (cx + 23 * ca, cy + 5.6 * sa)], fill=(194, 162, 88))
    d.ellipse([cx - 9, cy - 2, cx + 9, cy + 2], fill=(150, 110, 70))
    d.line([(cx - 5, cy - 1), (cx + 3, cy - 1)], fill=(196, 158, 110))


def edge_ground(img, d, width, rnd):
    d.rectangle([0, BASE, width, H], fill=(164, 136, 96))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(BASE, H)
        d.point((x, y), fill=rnd.choice(((146, 118, 82), (184, 156, 112), (156, 128, 90))))
    for ry in (220, 244):
        x = 0
        while x < width:
            w = rnd.randint(20, 70)
            dy = rnd.choice((-1, 0, 0, 1))
            d.rectangle([x, ry + dy, x + w, ry + dy + rnd.randint(1, 2)], fill=(138, 110, 76))
            d.line([(x, ry + dy - 1), (x + w, ry + dy - 1)], fill=(184, 156, 112))
            x += w + rnd.randint(4, 26)
    for x in range(0, width, 3):
        if rnd.random() < 0.6:
            d.line([(x, BASE), (x + rnd.randint(-1, 1), BASE - rnd.randint(2, 6))], fill=rnd.choice(((176, 160, 96), (150, 140, 84))))
        if rnd.random() < 0.4:
            d.line([(x, H), (x, H - rnd.randint(2, 7))], fill=rnd.choice(((176, 160, 96), (150, 140, 84))))


def edge_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    for a, b in zip(xs, xs[1:]):
        x0, x1 = a + 58, b - 60
        for x in range(x0, x1, 9):
            d.rectangle([x, BASE - 13, x + 2, BASE], fill=(116, 86, 58))
        for y in (BASE - 10, BASE - 5):
            d.line([(x0, y), (x1, y)], fill=(134, 100, 66), width=2)
    # 곡물청 창고 앞 수레 줄(마지막 하나는 바퀴가 빠졌다)
    gx = doors.get('granary', xs[-1])
    cart_side(d, gx + 64, BASE, s)
    cart_side(d, gx + 64 + 64, BASE, s, wheel=False, load=False)
    # 대문과 첫 집 사이로 보이는 밀밭의 눌린 원
    pressed_circle(d, xs[0] - 88, 186)


def market_bg(img, d, width, rnd):
    """장터 마을 뒤: 한낮의 맑은 하늘, 뒤로 겹쳐 선 기와·초가 지붕들과 큰 곡물 창고, 그 너머 마른 밀밭."""
    gradient(d, 0, BASE, (116, 164, 214), (232, 226, 206), steps=10, x1=width)
    d.rectangle([0, 170, width, BASE], fill=(210, 180, 104))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(170, BASE)
        d.line([(x, y), (x, y - 2)], fill=rnd.choice(((230, 202, 122), (186, 154, 82))))
    x = -20
    while x < width:
        w = rnd.randint(30, 54)
        top = rnd.randint(118, 146)
        wall_c = rnd.choice(((214, 196, 160), (204, 184, 146), (222, 204, 168)))
        d.rectangle([x, top, x + w, BASE], fill=shade(wall_c, 0.9))
        roof_c = rnd.choice(((150, 98, 70), (170, 136, 82)))
        d.polygon([(x - 3, top), (x + w + 3, top), (x + w // 2, top - rnd.randint(10, 16))], fill=shade(roof_c, 0.92))
        for _ in range(2):
            wx = rnd.randint(x + 4, x + w - 6)
            d.rectangle([wx, top + 8, wx + 3, top + 12], fill=(70, 66, 70))
        x += w + rnd.randint(-4, 8)
    gx = int(width * 0.62)
    d.rectangle([gx, 96, gx + 120, BASE], fill=(196, 170, 112))
    d.polygon([(gx - 8, 98), (gx + 128, 98), (gx + 110, 70), (gx + 10, 70)], fill=(166, 134, 80))
    d.line([(gx - 8, 98), (gx + 128, 98)], fill=(120, 92, 56), width=2)
    for x in range(gx, gx + 121, 30):
        d.rectangle([x, 98, x + 3, BASE], fill=(118, 88, 58))
    sheaf_emblem(d, gx + 60, 84, r=6)


def market_ground(img, d, width, rnd):
    d.rectangle([0, BASE, width, H], fill=(176, 150, 110))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(BASE, H)
        d.point((x, y), fill=rnd.choice(((160, 134, 96), (196, 172, 128), (168, 142, 104))))
    for _ in range(width // 6):
        x, y = rnd.randrange(width), rnd.randrange(BASE + 4, H)
        d.line([(x, y), (x + 3, y - 1)], fill=rnd.choice(((222, 194, 112), (186, 154, 82))))
    for _ in range(width // 40):
        x, y = rnd.randrange(width), rnd.randrange(BASE + 6, H - 4)
        d.ellipse([x, y, x + 5, y + 3], fill=rnd.choice(((112, 160, 80), (200, 110, 70))))
    d.line([(0, BASE), (width, BASE)], fill=(140, 116, 82))


def bunting(d, a, b, sag=8, colors=((196, 64, 52), (238, 200, 80), (70, 120, 170), (236, 232, 220))):
    (ax, ay), (bx, by) = a, b
    n = max(2, int(abs(bx - ax) // 6))
    pts = [(ax + (bx - ax) * t / n, ay + (by - ay) * t / n + sag * math.sin(math.pi * t / n)) for t in range(n + 1)]
    d.line(pts, fill=(80, 66, 50))
    for i, (px, py) in enumerate(pts[1:-1]):
        d.polygon([(px - 2, py), (px + 2, py), (px, py + 5)], fill=colors[i % len(colors)])


def market_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    for a, b in zip(xs, xs[1:]):
        bunting(d, (a + 40, 112), (b - 40, 114))
        mid = (a + b) // 2
        barrel(d, mid - 6, BASE - 15)
    bunting(d, (xs[0] - 110, 104), (xs[0] - 44, 110))
    # 손수레와 바구니
    hx = xs[-1] + 70
    d.rectangle([hx, BASE - 16, hx + 30, BASE - 8], fill=shade(s.wood, 1.15), outline=shade(s.wood, 0.7))
    d.ellipse([hx + 8, BASE - 12, hx + 20, BASE], outline=shade(s.wood, 0.7), width=2)
    d.line([(hx + 30, BASE - 12), (hx + 44, BASE - 18)], fill=shade(s.wood, 0.7), width=2)
    for k in range(3):
        d.ellipse([hx + 2 + k * 9, BASE - 22, hx + 10 + k * 9, BASE - 15], fill=rnd.choice(s.produce))
    crate(d, xs[0] - 72, BASE - 12, 11, s.wood)
    sack(d, xs[0] - 58, BASE - 14, 11, 13, (196, 176, 130))


def depot_bg(img, d, width, rnd):
    """남쪽 큰 창고 마을 뒤: 맑은 하늘 아래 긴 창고 지붕들이 줄지어 서고, 곡물청 깃발과 그 너머 마른 밀밭."""
    gradient(d, 0, BASE, (124, 166, 206), (236, 222, 190), steps=10, x1=width)
    d.rectangle([0, 168, width, BASE], fill=(208, 178, 100))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(168, BASE)
        d.line([(x, y), (x, y - 2)], fill=rnd.choice(((228, 200, 120), (184, 152, 80))))
    for layer, (y_top, h_roof, wall_c, roof_c) in enumerate(((92, 22, (176, 150, 112), (128, 104, 84)), (112, 18, (160, 132, 96), (112, 88, 70)))):
        x = -30 + layer * 60
        while x < width:
            w = rnd.randint(110, 170)
            d.rectangle([x, y_top, x + w, BASE], fill=wall_c)
            for px in range(x, x + w, 7):
                d.line([(px, y_top), (px, BASE)], fill=shade(wall_c, 0.86))
            d.polygon([(x - 6, y_top + 1), (x + w + 6, y_top + 1), (x + w - 14, y_top - h_roof), (x + 14, y_top - h_roof)], fill=roof_c)
            for k in range(1, h_roof, 3):
                d.line([(x - 6 + k * 0.9, y_top - k), (x + w + 6 - k * 0.9, y_top - k)], fill=shade(roof_c, 0.86))
            d.rectangle([x + w // 2 - 8, y_top + 12, x + w // 2 + 8, y_top + 26], fill=shade(wall_c, 0.55))
            x += w + rnd.randint(30, 70)
    fx = int(width * 0.48)
    d.line([(fx, 40), (fx, 112)], fill=(84, 66, 48), width=2)
    d.polygon([(fx + 1, 40), (fx + 30, 46), (fx + 1, 54)], fill=BUREAU_GREEN)
    for k in range(3):
        d.line([(fx + 7 + k * 3, 43 + k), (fx + 6 + k * 3, 51 - k)], fill=SHEAF)


def depot_ground(img, d, width, rnd):
    d.rectangle([0, BASE, width, H], fill=(158, 132, 96))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(BASE, H)
        d.point((x, y), fill=rnd.choice(((140, 114, 80), (178, 152, 112), (150, 124, 88))))
    for ry in (214, 230, 248):
        x = 0
        while x < width:
            w = rnd.randint(40, 110)
            dy = rnd.choice((-1, 0, 0, 1))
            d.rectangle([x, ry + dy, x + w, ry + dy + 1], fill=(128, 102, 70))
            d.line([(x, ry + dy - 1), (x + w, ry + dy - 1)], fill=(178, 152, 110))
            x += w + rnd.randint(4, 20)
    for _ in range(width // 4):
        d.point((rnd.randrange(width), rnd.randrange(BASE + 2, H)), fill=rnd.choice(((226, 196, 112), (204, 170, 92))))
    d.line([(0, BASE), (width, BASE)], fill=(120, 98, 70))


def depot_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        mid = (a + b) // 2
        if i % 2 == 0:
            sack_pile(d, mid - 12, BASE, 2)
        else:
            barrel(d, mid - 12, BASE - 15)
            barrel(d, mid + 1, BASE - 15)
    gx = doors.get('granary', xs[-1])
    cart_side(d, gx + 76, BASE, s)
    sack_pile(d, width - 44, BASE, 3)
    sack_pile(d, xs[0] - 96, BASE, 2, (196, 178, 132))
    crate(d, xs[0] - 70, BASE - 12, 11, s.wood)


# ───────── 하렌 나루 마을(15장, 하렌 하류) ─────────
# 원작 ch69: 배가 한 척도 없는 나루 — 물가 말뚝마다 끝이 반듯하게 잘린 밧줄 세 가닥(배를 끌고 간 군복들이 칼로 잘랐다). 말뚝 허리에
# 종이 둘(타르실 값표 사본과 벨류엔 마법청 영수증). 가난한 강가 마을: 낮은 초가, 판잣벽, 말리는 그물, 넓고 누런 하렌 강.
#  시설: shop 나루 잡화(초가 판잣집·말린 생선 줄·밧줄 사리) · inn 나루 주막(초가 한 채·술 항아리·평상·주막 깃발)
#       · board 나루 말뚝(굵은 계선 말뚝 — 잘린 밧줄과 종이 둘) · guide 물길잡이 좌판(타르실 물길잡이 둘의 좌판 — 파랑 줄무늬 차양,
#       세워 둔 값표 판, 놋쇠 저울, 측심 장대, 기름 먹인 천 외투).

HAREN_RIVER = ((152, 130, 96), (118, 98, 72))
TARSIL_BLUE = (72, 108, 152)
CUT_ROPE = (176, 152, 104)


def mooring_post(d, x, top, base, wood=(94, 74, 54), w=5, ropes=3):
    """계선 말뚝: 비스듬히 깎인 머리, 나이테 그늘. 허리에 감은 밧줄 끝 ropes 가닥이 반듯하게 잘려 짧게 늘어졌다(배는 없다)."""
    d.rectangle([x, top + 3, x + w, base], fill=wood)
    d.polygon([(x, top + 3), (x + w, top), (x + w, top + 3)], fill=shade(wood, 1.25))
    d.line([(x + w, top + 3), (x + w, base)], fill=shade(wood, 0.66))
    d.line([(x + 1, top + 6), (x + 1, base - 2)], fill=shade(wood, 1.15))
    ry = top + (base - top) // 3
    for k in range(2):
        d.line([(x - 1, ry + k * 2), (x + w + 1, ry + k * 2 + 1)], fill=CUT_ROPE)
    for k in range(ropes):
        sx, sy = x + w + 1, ry + 1 + k
        ex, ey = sx + 4 + k * 2, sy + 3 + k * 2
        d.line([(sx, sy), (ex, ey)], fill=CUT_ROPE)
        d.point((ex, ey), fill=(226, 206, 160))  # 반듯한 자른 자리


def dried_fish(d, x0, x1, y, rnd):
    """말린 생선 줄: 처마 밑 줄에 꿰어 늘어진 은회색 생선."""
    d.line([(x0, y), (x1, y)], fill=(80, 66, 52))
    for x in range(x0 + 3, x1 - 2, 6):
        c = rnd.choice(((168, 170, 166), (146, 148, 146), (182, 170, 140)))
        d.polygon([(x - 1, y + 1), (x + 1, y + 1), (x + 2, y + 8), (x, y + 10), (x - 2, y + 8)], fill=c)
        d.line([(x - 2, y + 11), (x + 2, y + 11)], fill=shade(c, 0.7))


def ferry_shop(img, d, cx, s, rnd):
    """나루 잡화: 판잣벽 초가 가게 — 바랜 차양 아래 좌판(바구니·자루), 처마 밑 말린 생선 줄, 문 옆 밧줄 사리."""
    shop(img, d, cx, s, rnd)
    x0, x1 = cx - 50, cx + 50
    dried_fish(d, x0 + 6, cx - 14, BASE - 70, rnd)
    for k in range(3):
        d.ellipse([x1 + 2 - k, BASE - 10 + k * 2, x1 + 18 + k, BASE - 2 + k], outline=CUT_ROPE)
    d.ellipse([x1 + 6, BASE - 8, x1 + 14, BASE - 4], outline=shade(CUT_ROPE, 0.7))


def ferry_inn(img, d, cx, s, rnd):
    """나루 주막: 낮은 초가 한 채(불 켜진 창), 문 옆 술 항아리 셋, 처마 끝 등불, 장대에 건 흰 주막 깃발."""
    x0, x1, top = house(img, d, cx, s, rnd, w=108, wall_h=82, windows=3, lit=True, roof_h=28)
    window(d, x0 + 10, BASE - 48, lit=True, frame=s.frame)
    window(d, x1 - 20, BASE - 48, lit=True, frame=s.frame)
    lantern(img, d, cx - 18, BASE - 34, glow=12)
    d = hd_draw.draw(img)
    for k, jx in enumerate((x1 + 2, x1 + 13, x1 + 6)):
        jy = BASE - (14 if k < 2 else 25)
        d.ellipse([jx, jy, jx + 11, jy + 14], fill=(110, 74, 52), outline=(70, 46, 34))
        d.rectangle([jx + 3, jy - 2, jx + 8, jy + 1], fill=(92, 62, 44))
        d.line([(jx + 3, jy + 4), (jx + 4, jy + 10)], fill=(150, 108, 80))
    fx = x0 - 13
    d.line([(fx, BASE), (fx, top - 22)], fill=shade(s.wood, 0.85), width=2)
    d.line([(fx, top - 22), (fx + 14, top - 22)], fill=shade(s.wood, 0.85))
    d.polygon([(fx + 1, top - 21), (fx + 14, top - 21), (fx + 13, top - 2), (fx + 2, top - 4)], fill=(228, 222, 206))
    d.rectangle([fx + 5, top - 16, fx + 10, top - 9], outline=(150, 48, 44))


def mooring_board(img, d, cx, s, rnd):
    """나루 말뚝(의뢰): 물가에서 옮겨 박은 굵은 계선 말뚝에 가로보를 대고 간판을 걸었다. 허리에는 끝이 반듯하게 잘린 밧줄 세 가닥,
    그 아래 못으로 박은 종이 둘 — 파란 테 타르실 값표 사본과 남색 둥근 도장의 벨류엔 마법청 영수증."""
    wood = (96, 76, 56)
    sign_beam(d, cx, s, posts=False)
    d.rectangle([cx - 6, SIGN_Y - 24, cx + 6, BASE], fill=wood)
    d.polygon([(cx - 6, SIGN_Y - 24), (cx + 6, SIGN_Y - 30), (cx + 6, SIGN_Y - 24)], fill=shade(wood, 1.25))
    d.line([(cx + 6, SIGN_Y - 24), (cx + 6, BASE)], fill=shade(wood, 0.62))
    d.line([(cx - 4, SIGN_Y - 20), (cx - 4, BASE - 2)], fill=shade(wood, 1.15))
    for y in range(SIGN_Y - 16, BASE, 9):
        d.arc([cx - 6, y, cx + 6, y + 4], 0, 180, fill=shade(wood, 0.8))
    ry = SIGN_Y + 12
    for k in range(3):
        d.line([(cx - 7, ry + k * 2), (cx + 7, ry + k * 2 + 1)], fill=CUT_ROPE)
    for k in range(3):
        sx, sy = cx + 8, ry + 1 + k * 2
        ex, ey = sx + 5 + k * 2, sy + 4 + k * 2
        d.line([(sx, sy), (ex, ey)], fill=CUT_ROPE, width=2)
        d.line([(ex - 1, ey + 1), (ex + 1, ey - 1)], fill=(232, 214, 170))
    # 종이 둘: 값표 사본(파란 테·글줄) · 마법청 영수증(흰 종이·남색 둥근 도장)
    px, py = cx - 17, BASE - 30
    d.rectangle([px, py, px + 12, py + 16], fill=(230, 222, 198), outline=TARSIL_BLUE)
    for k in range(5):
        d.line([(px + 2, py + 3 + k * 3), (px + 10 - (k % 2) * 3, py + 3 + k * 3)], fill=(110, 104, 96))
    d.point((px + 6, py + 1), fill=(60, 56, 54))
    qx, qy = cx + 4, BASE - 27
    d.rectangle([qx, qy, qx + 12, qy + 15], fill=(240, 238, 230), outline=(170, 166, 156))
    for k in range(3):
        d.line([(qx + 2, qy + 3 + k * 3), (qx + 10, qy + 3 + k * 3)], fill=(120, 120, 128))
    d.ellipse([qx + 6, qy + 9, qx + 11, qy + 14], outline=(40, 52, 96))
    d.point((qx + 8, qy + 11), fill=(40, 52, 96))
    d.point((qx + 6, qy + 1), fill=(60, 56, 54))
    # 발치의 물웅덩이와 작은 말뚝 하나
    d.ellipse([cx - 26, BASE - 2, cx + 18, BASE + 3], fill=(120, 112, 98))
    mooring_post(d, cx - 30, BASE - 26, BASE, w=4, ropes=1)


def guide_stall(img, d, cx, s, rnd):
    """물길잡이 좌판: 타르실 물길잡이 둘이 차린 좌판 — 파랑·크림 줄무늬 차양, 탁자 위 말아 둔 물길 그림과 놋쇠 저울·펼친 장부,
    옆에 세워 둔 값표 판(파란 테, 빽빽한 글줄), 기둥에 기대 세운 측심 장대(눈금 칠), 걸어 둔 기름 먹인 천 외투."""
    x0, x1 = cx - 40, cx + 34
    sign_beam(d, cx - 3, s, half=37, top=SIGN_Y - 24)
    ay = SIGN_Y - 36
    for i, x in enumerate(range(x0 - 6, x1 + 8, 8)):
        c = (TARSIL_BLUE, (232, 226, 206))[i % 2]
        d.polygon([(x + 2, ay), (x + 9, ay), (x + 10, ay + 13), (x, ay + 13)], fill=c)
        d.polygon([(x, ay + 14), (x + 10, ay + 14), (x + 5, ay + 18)], fill=c)
    d.line([(x0 - 6, ay), (x1 + 8, ay)], fill=(80, 64, 50), width=2)
    # 탁자: 말아 둔 물길 그림, 놋쇠 저울, 펼친 장부
    d.rectangle([x0 + 2, BASE - 22, x1 - 4, BASE - 19], fill=s.wood)
    d.rectangle([x0 + 3, BASE - 19, x1 - 5, BASE - 12], fill=shade(s.wood, 0.7))
    for x in (x0 + 4, x1 - 8):
        d.rectangle([x, BASE - 12, x + 2, BASE], fill=shade(s.wood, 0.6))
    for k in range(3):
        rx = x0 + 6 + k * 7
        d.rectangle([rx, BASE - 26 + (k % 2), rx + 5, BASE - 22], fill=(226, 214, 180), outline=(150, 132, 100))
        d.line([(rx + 1, BASE - 25 + (k % 2)), (rx + 4, BASE - 25 + (k % 2))], fill=TARSIL_BLUE)
    sx = cx + 4
    d.line([(sx, BASE - 34), (sx, BASE - 22)], fill=(176, 140, 60))
    d.line([(sx - 7, BASE - 33), (sx + 7, BASE - 33)], fill=(176, 140, 60))
    for ox in (-7, 7):
        d.line([(sx + ox, BASE - 33), (sx + ox, BASE - 28)], fill=(140, 112, 50))
        d.pieslice([sx + ox - 3, BASE - 30, sx + ox + 3, BASE - 25], 0, 180, fill=(196, 160, 72))
    d.rectangle([x1 - 20, BASE - 25, x1 - 8, BASE - 22], fill=(236, 228, 206), outline=(120, 100, 76))
    d.line([(x1 - 14, BASE - 25), (x1 - 14, BASE - 22)], fill=(120, 100, 76))
    # 세워 둔 값표 판
    bx0, by0 = x1 + 6, BASE - 46
    for x in (bx0 + 2, bx0 + 18):
        d.line([(x, by0 + 30), (x - 2 + (x - bx0) // 9, BASE)], fill=shade(s.wood, 0.75), width=2)
    d.rectangle([bx0, by0, bx0 + 20, by0 + 32], fill=(96, 72, 50), outline=(60, 44, 30))
    d.rectangle([bx0 + 2, by0 + 2, bx0 + 18, by0 + 30], fill=(232, 224, 200), outline=TARSIL_BLUE)
    for k in range(8):
        y = by0 + 5 + k * 3
        d.line([(bx0 + 4, y), (bx0 + 11, y)], fill=(100, 96, 90))
        d.line([(bx0 + 13, y), (bx0 + 16, y)], fill=(150, 48, 44) if k % 3 == 0 else (100, 96, 90))
    # 기대 세운 측심 장대(흰·붉은 눈금)와 걸어 둔 기름 먹인 천 외투
    for k in range(12):
        y0 = BASE - 4 - k * 6
        d.line([(x0 - 10 + k * 0.5, y0), (x0 - 10 + (k + 1) * 0.5, y0 - 6)], fill=(232, 228, 214) if k % 2 else (176, 60, 50), width=2)
    d.polygon([(x0 + 1, SIGN_Y - 6), (x0 + 9, SIGN_Y - 6), (x0 + 11, SIGN_Y + 22), (x0 - 1, SIGN_Y + 22)], fill=(150, 124, 64))
    d.line([(x0 + 3, SIGN_Y - 4), (x0 + 2, SIGN_Y + 20)], fill=(196, 170, 100))
    d.line([(x0 + 1, SIGN_Y - 6), (x0 + 9, SIGN_Y - 6)], fill=(100, 80, 44))


def ferry_bg(img, d, width, rnd):
    """하렌 나루 마을 뒤: 흐린 늦은 오후 하늘, 건너편 낮은 숲, 넓고 누런 하렌 강, 물가에 줄지어 선 빈 말뚝(배는 한 척도 없다)."""
    gradient(d, 0, BASE, (150, 166, 184), (228, 220, 198), steps=10, x1=width)
    for _ in range(width // 50):
        x, y = rnd.randrange(-40, width), rnd.randrange(14, 90)
        d.line([(x, y), (x + rnd.randint(40, 120), y)], fill=(214, 216, 212))
    x = -10
    while x < width + 20:
        r = rnd.randint(5, 12)
        top = 136 - rnd.randint(0, 10)
        d.ellipse([x - r, top, x + r, 148], fill=(124, 134, 106))
        x += r + rnd.randint(1, r)
    d.rectangle([0, 144, width, 148], fill=(156, 148, 112))
    gradient(d, 148, 184, HAREN_RIVER[0], HAREN_RIVER[1], steps=5, x1=width)
    for _ in range(width // 3):
        x, y = rnd.randrange(width), rnd.randrange(149, 183)
        d.line([(x, y), (x + rnd.randint(3, 14), y)], fill=rnd.choice(((178, 156, 118), (124, 102, 76), (198, 186, 158))))
    # 물가 진흙 턱과 빈 말뚝 줄
    d.rectangle([0, 184, width, BASE], fill=(116, 98, 74))
    d.line([(0, 184), (width, 184)], fill=(168, 148, 110))
    x = 12
    while x < width:
        mooring_post(d, x, 166 + rnd.randint(-3, 3), 190, w=3, ropes=rnd.choice((2, 3)))
        x += rnd.randint(30, 46)
    for _ in range(width // 5):
        x = rnd.randrange(width)
        d.line([(x, BASE), (x + rnd.randint(-1, 2), BASE - rnd.randint(4, 14))], fill=rnd.choice(((150, 142, 92), (122, 120, 76), (176, 164, 110))))


def ferry_ground(img, d, width, rnd):
    d.rectangle([0, BASE, width, H], fill=(146, 124, 94))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(BASE, H)
        d.point((x, y), fill=rnd.choice(((128, 106, 78), (164, 142, 108), (136, 114, 86))))
    # 질척한 바퀴 자국과 물웅덩이
    for ry in (220, 244):
        x = 0
        while x < width:
            w = rnd.randint(24, 80)
            dy = rnd.choice((-1, 0, 0, 1))
            d.rectangle([x, ry + dy, x + w, ry + dy + rnd.randint(1, 2)], fill=(116, 96, 70))
            d.line([(x, ry + dy - 1), (x + w, ry + dy - 1)], fill=(170, 148, 112))
            x += w + rnd.randint(6, 30)
    for _ in range(width // 90):
        x, y = rnd.randrange(20, width - 40), rnd.randrange(BASE + 10, H - 8)
        w = rnd.randint(16, 34)
        d.ellipse([x, y, x + w, y + 4], fill=(138, 150, 158))
        d.line([(x + 4, y + 1), (x + w // 2, y + 1)], fill=(196, 204, 206))
    # 흩어진 밧줄 토막·갈대
    for _ in range(width // 40):
        x, y = rnd.randrange(width), rnd.randrange(BASE + 6, H - 4)
        d.line([(x, y), (x + rnd.randint(4, 9), y + rnd.randint(-2, 2))], fill=CUT_ROPE)
    for x in range(0, width, 3):
        if rnd.random() < 0.6:
            d.line([(x, BASE), (x + rnd.randint(-1, 1), BASE - rnd.randint(2, 6))], fill=rnd.choice(((132, 136, 80), (110, 118, 68))))
        if rnd.random() < 0.4:
            d.line([(x, H), (x, H - rnd.randint(3, 9))], fill=rnd.choice(((132, 136, 80), (110, 118, 68))))


def ferry_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    # 의뢰 말뚝과 물길잡이 좌판 사이: 그물 말리는 장대
    mid = (doors.get('board', xs[-2]) + doors.get('guide', xs[-1])) // 2
    for px in (mid - 12, mid + 10):
        d.rectangle([px, BASE - 44, px + 2, BASE], fill=shade(s.wood, 0.8))
    d.line([(mid - 12, BASE - 42), (mid + 12, BASE - 42)], fill=shade(s.wood, 0.8), width=2)
    for k in range(6):
        d.line([(mid - 11 + k * 4, BASE - 41), (mid - 10 + k * 4, BASE - 18 + (k % 2) * 3)], fill=(150, 142, 116))
    for k in range(5):
        d.line([(mid - 11, BASE - 37 + k * 4), (mid + 11, BASE - 37 + k * 4)], fill=(150, 142, 116))
    d.chord([mid - 26, BASE - 10, mid - 14, BASE + 2], 180, 360, fill=(176, 146, 92), outline=(120, 96, 58))
    # 오른쪽 끝: 빈 나룻터 — 물로 뻗은 판자 잔교와 배 없는 큰 말뚝 둘(잘린 밧줄 세 가닥)
    jx = width - 34
    d.rectangle([jx, BASE - 4, width, BASE], fill=(120, 94, 66))
    for x in range(jx, width, 7):
        d.line([(x, BASE - 4), (x, BASE)], fill=(84, 64, 46))
    d.line([(jx, BASE - 4), (width, BASE - 4)], fill=(160, 128, 90))
    for k, px in enumerate((jx + 6, jx + 22)):
        mooring_post(d, px, BASE - 40 + k * 6, BASE + 6, w=6, ropes=3)
    # 왼쪽(대문과 첫 집 사이): 세워 둔 갈대 다발
    gx = xs[0] - 82
    for k in range(3):
        d.line([(gx + k * 4, BASE), (gx + 2 + k * 3, BASE - 30)], fill=(170, 156, 104), width=3)
    d.line([(gx - 1, BASE - 14), (gx + 12, BASE - 14)], fill=CUT_ROPE)


# ───────── M12: 곡물청 관문 · 타르실 세관 마을 · 둑 아래 바닷가 마을 ─────────
#  곡물청 관문(작다): 로엔 서쪽 협곡 어귀 — 양옆으로 좁아지는 바위 벽, 밀짚 빛, 수레 저울판, 수배문 붙은 기둥.
#       shop 곡물청 저울(잡화 + 저울대 · 곡물청 표) · inn 곡물청 헛간(판자벽 헛간).
#  타르실 세관 마을(크다): 여울 돌다리 머리 — 뒤로 아치 돌다리와 강, 이층 돌집, 푸른 테 저울 깃발, 말리는 그물.
#       inn 그물 창고(판자 창고 벽에 그물을 걸었다) · 나머지는 타르실 건물.
#  둑 아래 바닷가 마을(작다): 둑 너머 바다, 가난한 초가, 빈 곡식 자루, 말리는 생선. inn 바닷가 움막.

TARSIL_RIM = (64, 110, 176)


def scale_flag(d, x, top, h=40):
    """푸른 테 저울 깃발: 장대 끝의 흰 천에 푸른 테, 가운데 놋쇠 저울."""
    d.line([(x, top), (x, top + h)], fill=(80, 60, 44), width=2)
    d.rectangle([x + 1, top + 2, x + 22, top + 18], fill=(234, 230, 216), outline=TARSIL_RIM)
    d.rectangle([x + 3, top + 4, x + 20, top + 16], outline=shade(TARSIL_RIM, 1.2))
    d.line([(x + 7, top + 8), (x + 17, top + 8)], fill=(150, 116, 50))
    d.line([(x + 12, top + 6), (x + 12, top + 14)], fill=(150, 116, 50))
    d.arc([x + 5, top + 8, x + 10, top + 13], 0, 180, fill=(150, 116, 50))
    d.arc([x + 14, top + 8, x + 19, top + 13], 0, 180, fill=(150, 116, 50))


def wanted_post(d, x, s):
    """수배문 붙은 기둥: 굵은 나무 기둥에 겹겹이 붙인 종이(빨간 도장), 맨 위 한 장은 새것."""
    d.rectangle([x, 120, x + 7, BASE], fill=s.wood, outline=shade(s.wood, 0.6))
    d.polygon([(x - 2, 120), (x + 9, 120), (x + 4, 114)], fill=shade(s.wood, 0.8))
    for k, (dx, y) in enumerate(((-4, 132), (2, 146), (-3, 160), (1, 174))):
        c = (240, 234, 216) if k == 0 else (214, 204, 176)
        d.rectangle([x + dx, y, x + dx + 12, y + 14], fill=c, outline=shade(c, 0.7))
        for j in range(3):
            d.line([(x + dx + 2, y + 3 + j * 3), (x + dx + 9, y + 3 + j * 3)], fill=(110, 100, 90))
        d.ellipse([x + dx + 7, y + 9, x + dx + 11, y + 13], outline=(170, 50, 44))


def cart_scale(d, x, base):
    """수레 저울판: 땅에 박은 판 위로 놋쇠 바늘 달린 둥근 저울 머리."""
    d.rectangle([x, base - 4, x + 54, base], fill=(98, 90, 82), outline=(60, 54, 50))
    for k in range(1, 6):
        d.line([(x + k * 9, base - 4), (x + k * 9, base)], fill=(70, 64, 58))
    d.rectangle([x + 46, base - 30, x + 52, base - 4], fill=(110, 84, 60), outline=(60, 46, 36))
    d.ellipse([x + 40, base - 44, x + 58, base - 26], fill=(232, 222, 196), outline=(150, 120, 60))
    d.line([(x + 49, base - 35), (x + 54, base - 41)], fill=(196, 150, 60))
    d.point((x + 49, base - 35), fill=(80, 60, 40))


def grain_shop(img, d, cx, s, rnd):
    """곡물청 저울(잡화): 잡화 가게 처마에 곡물청 표, 문 옆에 매단 큰 저울대(놋쇠 접시 둘)."""
    shop(img, d, cx, s, rnd)
    sheaf_emblem(d, cx - 36, BASE - 70)
    pole_scale(d, cx + 30, BASE - 66, half=16)


def grain_barn_inn(img, d, cx, s, rnd):
    """곡물청 헛간(여관): 판자벽 큰 헛간 — 「헛간은 곡물을 세는 데요. 사람은 세지 않소」."""
    granary(img, d, cx, s, rnd, w=108, wall_h=86)


def gorge_bg(img, d, width, rnd):
    """곡물청 관문 뒤: 늦은 오후 밀짚 빛 하늘, 양옆으로 좁아지는 협곡 바위 벽, 가운데 멀리 관문 목책과 초소."""
    gradient(d, 0, BASE, (150, 170, 200), (240, 214, 160), steps=10, x1=width)
    for side in (0, 1):
        pts = [(0 if side == 0 else width, 20)]
        for k in range(0, 9):
            t = k / 8
            x = (width * 0.34 * t) if side == 0 else (width - width * 0.34 * t)
            pts.append((x, 20 + t * 140 + rnd.randint(-6, 6)))
        pts += [(width * 0.34 if side == 0 else width * 0.66, BASE), (0 if side == 0 else width, BASE)]
        d.polygon(pts, fill=(150, 118, 88))
        for _ in range(width // 4):
            x = rnd.randrange(width)
            if (side == 0 and x > width * 0.34) or (side == 1 and x < width * 0.66):
                continue
            y = rnd.randint(30, BASE - 4)
            d.line([(x, y), (x + rnd.randint(3, 12), y + rnd.randint(-1, 2))], fill=rnd.choice(((126, 98, 72), (176, 142, 104))))
    gx = width // 2
    d.rectangle([gx - 70, 150, gx + 70, BASE], fill=(96, 74, 56))
    for x in range(gx - 70, gx + 72, 6):
        d.polygon([(x, 150), (x + 5, 150), (x + 2, 143)], fill=(110, 84, 62))
        d.line([(x, 150), (x, BASE)], fill=(74, 56, 44))
    d.rectangle([gx - 16, 124, gx + 16, 152], fill=(110, 86, 64), outline=(70, 54, 42))
    d.polygon([(gx - 22, 126), (gx + 22, 126), (gx, 114)], fill=(150, 120, 74))


def gorge_ground(img, d, width, rnd):
    d.rectangle([0, BASE, width, H], fill=(170, 140, 102))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(BASE, H)
        d.point((x, y), fill=rnd.choice(((150, 122, 88), (190, 160, 118), (160, 130, 96))))
    for ry in (222, 246):
        x = 0
        while x < width:
            w = rnd.randint(30, 90)
            d.rectangle([x, ry, x + w, ry + 1], fill=(140, 112, 80))
            x += w + rnd.randint(6, 30)
    for _ in range(width // 4):
        x, y = rnd.randrange(width), rnd.randrange(BASE + 4, H - 2)
        d.line([(x, y), (x + rnd.randint(3, 7), y + rnd.choice((-1, 0, 1)))], fill=rnd.choice((SHEAF, shade(SHEAF, 0.8))))


def gorge_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    wanted_post(d, (xs[0] + xs[1]) // 2 - 4, s)
    cart_scale(d, xs[0] - 120, BASE)
    cart_side(d, xs[-1] + 76, BASE, s)
    sack_pile(d, xs[-1] + 150, BASE, 3)


def net_store(img, d, cx, s, rnd):
    """그물 창고(여관): 높은 판자 창고 — 앞벽에 길게 걸어 말리는 그물, 문 옆 부표 더미, 위층 창 하나에 불."""
    x0, x1, top = house(img, d, cx, s, rnd, w=108, wall_h=96, kind='plank', wall_color=(128, 108, 84), windows=2, lit=True, roof_h=26)
    for k in range(7):
        x = x0 + 6 + k * 14
        d.line([(x, top + 6), (x + 2, top + 40)], fill=(82, 78, 66))
    for y in range(top + 8, top + 42, 5):
        d.line([(x0 + 6, y), (x1 - 8, y + 1)], fill=(82, 78, 66))
    d.line([(x0 + 2, top + 6), (x1 - 2, top + 6)], fill=(150, 126, 90), width=2)
    for k in range(3):
        d.ellipse([x1 - 2 + k * 5, BASE - 10 - (k % 2) * 6, x1 + 8 + k * 5, BASE - (k % 2) * 6], fill=(206, 84, 62), outline=(130, 52, 40))
    lantern(img, d, cx - 18, BASE - 34, glow=12)


def customs_bg(img, d, width, rnd):
    """세관 마을 뒤: 맑은 하늘, 여울을 건너는 아치 돌다리(다리 머리가 마을), 강 건너 낮은 언덕과 이층 돌집 지붕선."""
    gradient(d, 0, BASE, (110, 156, 210), (220, 226, 226), steps=10, x1=width)
    for _ in range(width // 80):
        cx, cy = rnd.randrange(-20, width), rnd.randint(10, 60)
        for k in range(4):
            r = rnd.randint(6, 11)
            d.ellipse([cx + k * 9 - r, cy - r * 0.6, cx + k * 9 + r, cy + r * 0.5], fill=(244, 246, 246))
    x = -10
    while x < width + 20:
        r = rnd.randint(14, 30)
        d.ellipse([x - r, 128 - r // 2, x + r, 150], fill=(140, 156, 120))
        x += r + rnd.randint(4, r)
    gradient(d, 148, 176, (120, 150, 170), (96, 122, 140), steps=4, x1=width)
    for _ in range(width // 3):
        x, y = rnd.randrange(width), rnd.randrange(149, 175)
        d.line([(x, y), (x + rnd.randint(3, 12), y)], fill=rnd.choice(((176, 196, 210), (90, 114, 132))))
    stone = (168, 160, 146)
    d.rectangle([0, 132, width, 140], fill=stone)
    d.line([(0, 132), (width, 132)], fill=shade(stone, 1.2))
    for ax in range(20, width, 90):
        d.rectangle([ax, 140, ax + 14, 172], fill=shade(stone, 0.92))
        d.chord([ax + 14, 138, ax + 90, 178], 180, 360, fill=stone)
    d.rectangle([0, 176, width, BASE], fill=(140, 132, 120))
    for x in range(0, width, 13):
        d.line([(x, 176), (x, BASE)], fill=(120, 112, 102))


def customs_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    for a, b in zip(xs, xs[1:]):
        mid = (a + b) // 2
        if rnd.random() < 0.55:
            scale_flag(d, mid - 2, 112)
        else:
            barrel(d, mid - 6, BASE - 15)
    nx = xs[-1] + 80
    for px in (nx - 14, nx + 14):
        d.rectangle([px, BASE - 50, px + 2, BASE], fill=shade(s.wood, 0.8))
    d.line([(nx - 14, BASE - 48), (nx + 16, BASE - 48)], fill=shade(s.wood, 0.8), width=2)
    for k in range(7):
        d.line([(nx - 13 + k * 4, BASE - 47), (nx - 12 + k * 4, BASE - 16)], fill=(90, 86, 72))
    for k in range(6):
        d.line([(nx - 13, BASE - 43 + k * 5), (nx + 15, BASE - 43 + k * 5)], fill=(90, 86, 72))


def shore_hut(img, d, cx, s, rnd):
    """바닷가 움막(여관): 둑에 기댄 낮은 초가 움막 — 불 켜진 작은 창, 문 앞 모닥불 자리, 처마에 건 그물 조각."""
    x0, x1, top = house(img, d, cx, s, rnd, w=96, wall_h=64, windows=1, lit=True, roof_h=30)
    for k in range(5):
        d.line([(x0 + 8 + k * 6, top + 2), (x0 + 9 + k * 6, top + 18)], fill=(96, 90, 76))
    for y in range(top + 4, top + 18, 4):
        d.line([(x0 + 8, y), (x0 + 32, y)], fill=(96, 90, 76))
    glow(img, x1 + 10, BASE - 4, 14, (250, 150, 60), 60)
    d.ellipse([x1 + 2, BASE - 4, x1 + 18, BASE + 1], fill=(70, 62, 58))
    d.polygon([(x1 + 6, BASE - 3), (x1 + 14, BASE - 3), (x1 + 10, BASE - 12)], fill=(250, 150, 60))


def shore_bg(img, d, width, rnd):
    """바닷가 마을 뒤: 흐린 바닷바람 하늘, 수평선의 회청색 바다, 그 앞을 가로지르는 풀 덮인 둑(마을은 둑 아래)."""
    gradient(d, 0, BASE, (150, 170, 190), (224, 226, 220), steps=10, x1=width)
    for _ in range(width // 60):
        x, y = rnd.randrange(-40, width), rnd.randrange(14, 80)
        d.line([(x, y), (x + rnd.randint(40, 110), y)], fill=(236, 238, 236))
    d.rectangle([0, 112, width, 150], fill=(96, 130, 150))
    for _ in range(width // 2):
        x, y = rnd.randrange(width), rnd.randrange(113, 149)
        d.line([(x, y), (x + rnd.randint(3, 14), y)], fill=rnd.choice(((150, 180, 196), (78, 108, 128), (210, 224, 228))))
    for x in range(0, width):
        y = 146 + 3 * math.sin(x / 40)
        d.line([(x, y), (x, BASE)], fill=(120, 132, 86))
    for _ in range(width // 2):
        x = rnd.randrange(width)
        y = 150 + rnd.randint(0, 48)
        d.line([(x, y), (x + 1, y - rnd.randint(2, 6))], fill=rnd.choice(((104, 118, 72), (150, 156, 104))))
    for k in range(3):
        bx = rnd.randrange(40, width - 40)
        d.polygon([(bx, 120), (bx + 4, 108), (bx + 5, 120)], fill=(236, 232, 220))


def shore_ground(img, d, width, rnd):
    d.rectangle([0, BASE, width, H], fill=(184, 168, 132))
    for _ in range(width * 2):
        x, y = rnd.randrange(width), rnd.randrange(BASE, H)
        d.point((x, y), fill=rnd.choice(((166, 150, 116), (204, 190, 156), (176, 160, 124))))
    for _ in range(width // 20):
        x, y = rnd.randrange(width), rnd.randrange(BASE + 6, H - 4)
        d.ellipse([x, y, x + 3, y + 2], fill=(236, 226, 210))
    for _ in range(width // 30):
        x, y = rnd.randrange(width), rnd.randrange(BASE + 6, H - 4)
        d.line([(x, y), (x + rnd.randint(6, 14), y + rnd.randint(-2, 2))], fill=(96, 110, 70))


def flat_sack(d, x, y):
    """빈 곡식 자루: 납작하게 접혀 쌓였다(징발로 비었다)."""
    d.polygon([(x, y), (x + 18, y - 1), (x + 20, y + 4), (x + 1, y + 5)], fill=(196, 178, 134), outline=(140, 122, 86))
    d.line([(x + 4, y + 2), (x + 14, y + 1)], fill=(160, 140, 100))


def shore_props(img, d, s, width, doors, rnd):
    xs = sorted(doors.values())
    for a, b in zip(xs, xs[1:]):
        mid = (a + b) // 2
        for px in (mid - 16, mid + 14):
            d.rectangle([px, BASE - 40, px + 2, BASE], fill=shade(s.wood, 0.8))
        d.line([(mid - 16, BASE - 38), (mid + 16, BASE - 38)], fill=shade(s.wood, 0.8), width=2)
        dried_fish(d, mid - 15, mid + 15, BASE - 37, rnd)
    for k in range(3):
        flat_sack(d, xs[-1] + 60 + k * 3, BASE - 4 - k * 5)
    for k in range(2):
        flat_sack(d, xs[0] - 90 + k * 4, BASE - 4 - k * 5)
    bx = xs[-1] + 100
    d.chord([bx, BASE - 16, bx + 52, BASE + 6], 180, 360, fill=(110, 84, 60), outline=(70, 52, 38))
    for k in range(1, 5):
        d.line([(bx + k * 10, BASE - 14 + abs(k - 2.5) * 2), (bx + k * 10, BASE - 5)], fill=(84, 64, 46))



def harlm_gate(img, d, x, s, rnd):
    """할름 어귀: 대문 뒤에 솟은 돌 망루(꼭대기 망대·판석 지붕·산과 창 깃발), 앞에 마른 돌 기둥 둘과 가로보."""
    m9.watchtower(d, x + 6, BASE, 36, 150, rnd, stone_c=s.stone, roof_c=s.roof, wood=s.wood)
    for px in (x - 26, x + 16):
        wall(d, (px, 92, px + 10, BASE), shade(s.stone, 1.05), rnd, 'stone')
        d.line([(px + 10, 92), (px + 10, BASE)], fill=shade(s.stone, 0.6))
        d.rectangle([px - 1, 88, px + 11, 92], fill=shade(s.stone, 1.2))
    d.rectangle([x - 28, 96, x + 28, 101], fill=shade(s.wood, 0.9), outline=shade(s.wood, 0.6))
    signboard(d, x, GATE_SIGN_Y, w=46, h=13, wood=s.wood, hang=6)


def gate(img, d, x, style, s, rnd):
    """마을 대문(왼쪽 끝): 여기로 가면 지도로 나간다. 글씨는 게임이 쓴다."""
    if style == 'harlm':
        harlm_gate(img, d, x, s, rnd)
        return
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
    'harlm': Style(
        walls=[(150, 144, 132), (138, 132, 120), (158, 150, 136)], wall_kind='stone', stone=(146, 140, 128),
        roof=(80, 86, 98), roof_style='slate', wood=(98, 76, 54), frame=(72, 58, 46), door=(100, 74, 50),
        shutters=(62, 80, 58), foundation=(120, 116, 106), raised=False,
        awning=((62, 80, 58), (178, 164, 138)), produce=((214, 180, 96), (232, 226, 200), (150, 110, 70), (120, 140, 80)),
        bg=harlm_bg, ground=harlm_ground, props=harlm_props, board_building=False,
        draw={'board': tower_hall, 'shop': harlm_market, 'broker': broker_stall, 'smith': dran_armoury, 'inn': inga_house,
              'flail': inga_yard, 'field': terrace_field},
        first=('field',), colors=96,  # 타르실 중개인의 여러 빛깔 차양이 남도록 색을 조금 더 둔다
    ),
    'roen_edge': Style(
        walls=[(226, 212, 182), (216, 200, 168)], wall_kind='timber', stone=(150, 142, 128),
        roof=(172, 144, 96), roof_style='thatch', wood=(102, 72, 48), frame=(88, 62, 42), door=(108, 76, 48),
        shutters=(96, 110, 80), foundation=(140, 132, 118), raised=False, barn=(150, 116, 80),
        awning=((126, 96, 62), (230, 216, 184)), produce=((220, 190, 110), (200, 170, 90), (176, 96, 66), (150, 160, 90)),
        bg=edge_bg, ground=edge_ground, props=edge_props, board_building=False, gate='roen',
        draw={'inn': carters_inn, 'granary': granary},
    ),
    'market': Style(
        walls=[(232, 206, 158), (224, 196, 150), (236, 214, 172)], wall_kind='timber', stone=(150, 140, 126),
        roof=(164, 102, 72), roof_style='tile', wood=(108, 74, 48), frame=(90, 62, 40), door=(112, 74, 46),
        shutters=(150, 72, 56), foundation=(140, 130, 116), raised=False, barn=(150, 116, 80),
        awning=((188, 64, 52), (236, 226, 200)), produce=((220, 190, 110), (110, 160, 80), (210, 120, 60), (200, 184, 150)),
        bg=market_bg, ground=market_ground, props=market_props, board_building=False, gate='roen',
        draw={'shop': market_shop, 'stall': market_stalls}, colors=96,  # 좌판 차양·깃발 줄의 여러 빛깔
    ),
    'depot': Style(
        walls=[(218, 204, 174), (208, 194, 164)], wall_kind='timber', stone=(146, 138, 124),
        roof=(118, 88, 66), roof_style='tile', wood=(98, 70, 48), frame=(82, 60, 42), door=(104, 72, 46),
        shutters=(70, 96, 72), foundation=(136, 128, 114), raised=False, barn=(148, 112, 76),
        awning=((70, 96, 72), (228, 214, 182)), produce=((220, 190, 110), (200, 170, 90), (176, 96, 66), (150, 160, 90)),
        bg=depot_bg, ground=depot_ground, props=depot_props, board_building=False, gate='roen',
        draw={'smith': smith, 'inn': depot_inn, 'board': bureau_office, 'granary': depot_granary},
    ),
    'haren_ferry': Style(
        walls=[(150, 128, 98), (138, 116, 88), (158, 138, 106)], wall_kind='plank', stone=(140, 132, 118),
        roof=(170, 146, 100), roof_style='thatch', wood=(98, 76, 54), frame=(74, 58, 42), door=(88, 66, 46),
        shutters=None, foundation=(118, 104, 86), raised=False,
        awning=((150, 122, 86), (214, 202, 170)), produce=((200, 190, 160), (150, 160, 170), (176, 146, 92), (120, 140, 80)),
        bg=ferry_bg, ground=ferry_ground, props=ferry_props, board_building=False, gate='roen',
        draw={'shop': ferry_shop, 'inn': ferry_inn, 'board': mooring_board, 'guide': guide_stall},
    ),
    'grain_gate': Style(
        walls=[(222, 206, 172), (212, 196, 162)], wall_kind='timber', stone=(150, 140, 124),
        roof=(184, 152, 96), roof_style='thatch', wood=(104, 72, 48), frame=(88, 62, 42), door=(108, 76, 48),
        shutters=(70, 96, 72), foundation=(140, 130, 116), raised=False, barn=(150, 116, 80),
        awning=((70, 96, 72), (232, 216, 180)), produce=((220, 190, 110), (200, 170, 90), (176, 96, 66), (150, 160, 90)),
        bg=gorge_bg, ground=gorge_ground, props=gorge_props, board_building=False, gate='roen',
        draw={'shop': grain_shop, 'inn': grain_barn_inn},
    ),
    'customs': Style(
        walls=[(206, 194, 172), (192, 178, 156), (212, 204, 186)], wall_kind='plaster', stone=(156, 148, 134),
        roof=(150, 86, 64), roof_style='tile', wood=(104, 72, 48), frame=(84, 66, 52), door=(96, 64, 42),
        shutters=TARSIL_RIM, foundation=(130, 122, 112), raised=False,
        awning=(TARSIL_RIM, (232, 226, 206)), produce=((196, 80, 60), (220, 170, 70), (120, 150, 70), (200, 190, 160)),
        bg=customs_bg, ground=tarsil_ground, props=customs_props, board_building=True, gate='tarsil',
        draw={'inn': net_store}, colors=88,
    ),
    'shore_village': Style(
        walls=[(146, 126, 98), (134, 116, 90)], wall_kind='plank', stone=(140, 132, 118),
        roof=(164, 146, 104), roof_style='thatch', wood=(96, 76, 56), frame=(72, 58, 44), door=(86, 66, 46),
        shutters=None, foundation=(118, 104, 86), raised=False,
        awning=((120, 110, 90), (206, 196, 168)), produce=((168, 170, 166), (200, 190, 160), (150, 160, 170)),
        bg=shore_bg, ground=shore_ground, props=shore_props, board_building=False, gate='roen',
        draw={'shop': ferry_shop, 'inn': shore_hut},
    ),
}


def street(town_id, town, seed=11):
    st = town['street']
    width = st['width']
    s = STYLES[town_id]
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(width, H))
    d = hd_draw.draw(img)
    s.bg(img, d, width, rnd)
    s.ground(img, d, width, rnd)
    ground_grain(img, width, sum(map(ord, town_id)) * 131)
    # 먼저 그릴 시설(뒤로 길게 이어지는 축대 따위)은 Style.first 에 — 나머지는 데이터 순서대로 그 위에 선다
    for f, x in sorted(st['doors'].items(), key=lambda kv: kv[0] not in getattr(s, 'first', ())):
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
    gate(img, d, st['gate'], getattr(s, 'gate', town_id), s, rnd)
    colors = getattr(s, 'colors', 72)
    # 2배: 가는 디테일의 사이 색이 뭉개지지 않게(좌판의 작은 채소 색까지 남는다)
    return finish(img, colors=colors if hd_draw.current() == 1 else round(colors * 1.4))


def ground_grain(img, width, seed):
    """2배: 길바닥(BASE 아래)에 그려진 땅의 색을 뽑아 반 칸 잔돌 · 흙 알갱이를 얹는다(1배면 없음)."""
    s = hd_draw.current()
    if s == 1:
        return
    r = random.Random(seed)
    picks = [img.getpixel((r.randrange(width * s), r.randrange((BASE + 2) * s, H * s))) for _ in range(24)]
    colors = [shade(c, k) for c in picks[:8] for k in (0.84, 1.12)]
    hd_bg.dots(img, (0, BASE + 1, width, H), colors, width * 9, seed)


def build():
    # 2배(설계서 24.5): 거리 그림은 설계 폭 × 2 — manifest 의 street.* 에 density 2. 게임은 fitScale 로 같은 크기에 깐다.
    with hd_draw.scale(2):
        for town_id, town in towns().items():
            if 'street' not in town:
                continue
            out = IMG / 'town' / f'street_{town_id}.png'
            save(street(town_id, town), out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build()
