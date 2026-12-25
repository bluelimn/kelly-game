"""코드로 그리는 전투 배경 — 원작 삽화에 맞는 풍경이 없는 곳(완충 폐허 등)."""
import math
import random

from PIL import Image

import hd_bg
import hd_draw
from pixel import IMG, save

W, H = 480, 270
HORIZON = 150


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ruins(seed=7, sky_top=(34, 38, 64), sky_low=(146, 112, 104), ground=(74, 66, 56)):
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)

    # 하늘: 띠 모양으로 끊어지는 노을 그라데이션(도트 느낌을 위해 8단계)
    steps = 8
    for y in range(HORIZON):
        t = math.floor(y / HORIZON * steps) / (steps - 1)
        d.line([(0, y), (W, y)], fill=lerp(sky_top, sky_low, t))
    for _ in range(7):
        cy = rnd.randint(20, 100)
        cx = rnd.randint(-40, W)
        length = rnd.randint(60, 160)
        shade = lerp(sky_top, sky_low, cy / HORIZON + 0.18)
        d.rectangle([cx, cy, cx + length, cy + 2], fill=shade)
        d.rectangle([cx + 10, cy - 2, cx + length - 20, cy], fill=shade)

    # 먼 언덕 두 겹
    for layer, (base_y, amp, color) in enumerate(((128, 10, (70, 66, 88)), (140, 7, (56, 54, 70)))):
        phase = rnd.random() * 6
        for x in range(W):
            y = base_y + amp * math.sin(x / (60 + layer * 25) + phase) + 3 * math.sin(x / 13 + phase)
            d.line([(x, round(y)), (x, HORIZON + 10)], fill=color)

    # 무너진 담: 위가 들쭉날쭉한 벽돌 덩어리
    wall, mortar, hole = (84, 78, 82), (60, 56, 60), (40, 38, 46)
    walls = []
    x = -10
    while x < W:
        w = rnd.randint(30, 70)
        top = rnd.randint(96, 132)
        if rnd.random() < 0.75:
            for col in range(x, x + w):
                jag = top + rnd.choice((0, 0, 2, 4, 6)) if (col - x) % 4 == 0 else None
                if jag is not None:
                    jag_top = jag
                d.line([(col, jag_top), (col, HORIZON + 14)], fill=wall)
            rects = []
            for yy in range(top + 6, HORIZON + 14, 6):
                d.line([(x, yy), (x + w, yy)], fill=mortar)
                off = 0 if (yy // 6) % 2 else 6
                xs = list(range(x + off, x + w, 12))
                for xx in xs:
                    d.line([(xx, yy), (xx, yy + 5)], fill=mortar)
                edges = [x - 1] + xs + [x + w + 1]
                rects += [(a + 1, yy + 1, b - 1, min(yy + 5, HORIZON + 13)) for a, b in zip(edges, edges[1:]) if b - a > 1]
            hd_bg.bricks(img, rects, wall, seed * 100 + len(walls), crack=0.12)
            walls.append((x, top, w))
            if w > 40:
                hx = x + rnd.randint(8, w - 16)
                d.rectangle([hx, top + 12, hx + 7, top + 22], fill=hole)
        x += w + rnd.randint(10, 50)

    # 땅: 잔해가 섞인 흙, 아래로 갈수록 밝게(앞쪽)
    for y in range(HORIZON + 10, H):
        t = (y - HORIZON - 10) / (H - HORIZON - 10)
        d.line([(0, y), (W, y)], fill=lerp(tuple(c - 18 for c in ground), ground, min(1, t * 1.4)))
    for _ in range(900):
        gx, gy = rnd.randrange(W), rnd.randint(HORIZON + 12, H - 1)
        tone = rnd.choice((-14, -8, 8, 12))
        d.point((gx, gy), fill=tuple(max(0, min(255, c + tone)) for c in ground))
    for _ in range(40):
        rx, ry = rnd.randrange(W), rnd.randint(HORIZON + 16, H - 4)
        size = rnd.randint(2, 5) + (ry - HORIZON) // 40
        d.rectangle([rx, ry, rx + size, ry + size // 2 + 1], fill=(96, 90, 86))
        d.line([(rx, ry + size // 2 + 2), (rx + size, ry + size // 2 + 2)], fill=(48, 44, 40))
    if hd_bg.active():
        ruin_details(img, walls, sky_top, sky_low, ground, wall, seed)
    return img


def ruin_details(img, walls, sky_top, sky_low, ground, wall, seed):
    """2배: 구름 결, 벽돌 윗면 빛 · 금 · 이끼, 담 밑 풀, 흙의 잔돌과 마른 풀."""
    hd_bg.wisps(img, (-40, 18, W, 104), (lerp(sky_top, sky_low, 0.55), lerp(sky_top, sky_low, 0.8)), 60, seed)
    moss = ((64, 80, 58), (82, 96, 62), (54, 66, 50))
    for k, (x, top, w) in enumerate(walls):
        hd_bg.dots(img, (x, top + 3, x + w, top + 10), moss, w, seed + 40 + k)
        hd_bg.tufts(img, (x - 2, HORIZON + 11, x + w + 2, HORIZON + 14), moss, w // 5, seed + 70 + k, h=(2, 4), blades=(3, 5))
    hd_bg.dots(img, (0, HORIZON + 12, W, H), (tuple(max(0, c - 22) for c in ground), tuple(min(255, c + 16) for c in ground), (104, 98, 92)), 2200, seed + 100)
    hd_bg.tufts(img, (0, HORIZON + 16, W, H), ((84, 88, 60), (104, 100, 66), (70, 72, 52)), 60, seed + 101, h=(2, 6),
                avoid=(60, 168, 430, 236))


def ruins_dusk():
    return ruins(seed=21, sky_top=(20, 22, 40), sky_low=(84, 70, 88), ground=(60, 56, 50))


BACKGROUNDS = [
    (ruins, 'bg/ruins.png'),
    (ruins_dusk, 'bg/ruins_dusk.png'),
]


def build():
    with hd_draw.scale(2):
        for draw, path in BACKGROUNDS:
            save(draw(), IMG / path)


if __name__ == '__main__':
    build()
