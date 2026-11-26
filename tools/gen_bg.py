"""코드로 그리는 전투 배경 — 원작 삽화에 맞는 풍경이 없는 곳(완충 폐허 등)."""
import math
import random

from PIL import Image, ImageDraw

from pixel import IMG, save

W, H = 480, 270
HORIZON = 150


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ruins(seed=7, sky_top=(34, 38, 64), sky_low=(146, 112, 104), ground=(74, 66, 56)):
    rnd = random.Random(seed)
    img = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(img)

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
            for yy in range(top + 6, HORIZON + 14, 6):
                d.line([(x, yy), (x + w, yy)], fill=mortar)
                off = 0 if (yy // 6) % 2 else 6
                for xx in range(x + off, x + w, 12):
                    d.line([(xx, yy), (xx, yy + 5)], fill=mortar)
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
        img.putpixel((gx, gy), tuple(max(0, min(255, c + tone)) for c in ground))
    for _ in range(40):
        rx, ry = rnd.randrange(W), rnd.randint(HORIZON + 16, H - 4)
        size = rnd.randint(2, 5) + (ry - HORIZON) // 40
        d.rectangle([rx, ry, rx + size, ry + size // 2 + 1], fill=(96, 90, 86))
        d.line([(rx, ry + size // 2 + 2), (rx + size, ry + size // 2 + 2)], fill=(48, 44, 40))
    return img


def build():
    save(ruins(seed=7), IMG / 'bg' / 'ruins.png')
    save(ruins(seed=21, sky_top=(20, 22, 40), sky_low=(84, 70, 88), ground=(60, 56, 50)), IMG / 'bg' / 'ruins_dusk.png')


if __name__ == '__main__':
    build()
