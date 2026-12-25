"""M4 배경: 코드로 그리는 전투·마을 배경(원작 삽화에 사람 없이 쓸 수 있는 풍경이 없는 곳).

전투 배경은 캐릭터가 묻히지 않게 채도·밝기를 낮게 잡고, 적(왼쪽)·동료(오른쪽)가 서는 가운데 아래는 단순하게 둔다.
마지막에 색 수를 줄여(디더링 없음) 원작 변환 배경(gen_illust.py)과 결을 맞춘다. 나중에 더 좋은 그림이 생기면
img/ 의 같은 파일을 덮어쓰면 된다(에셋 키는 그대로).
"""
import math
import random

from PIL import Image, ImageDraw

import hd_bg
import hd_draw
from pixel import IMG, save

W, H = 480, 270


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, k):
    return tuple(max(0, min(255, round(v * k))) for v in c)


def gradient(d, y0, y1, top, bottom, steps=8, x0=0, x1=W):
    """띠 모양으로 끊어지는 세로 그라데이션(도트 느낌). 2배 배경에서도 줄 사이가 비지 않게 늘 굵은 줄로 칠한다."""
    with hd_draw.fine(False):
        for y in range(y0, y1):
            t = math.floor((y - y0) / max(1, y1 - y0) * steps) / max(1, steps - 1)
            d.line([(x0, y), (x1, y)], fill=lerp(top, bottom, t))


def speckle(img, box, base, tones, n, rnd):
    """흩뿌린 점. 2배 배경이면 반 칸 크기 점을 네 배 촘촘하게(결이 고와진다).
    장면 난수는 1배와 똑같이 n 번만 쓴다 — 2배에서 더하는 점은 제 난수로(그래서 뒤에 오는 배치가 1배와 같다)."""
    s = hd_draw.current()
    x0, y0, x1, y1 = box
    local = random.Random(hash((tuple(box), tuple(base), n))) if s > 1 else None
    for _ in range(n):
        x, y = rnd.randrange(x0, x1), rnd.randrange(y0, y1)
        c = tuple(max(0, min(255, ch + rnd.choice(tones))) for ch in base)
        if s == 1:
            img.putpixel((x, y), c)
        else:
            img.putpixel((x * s + local.randrange(s), y * s + local.randrange(s)), c)
    if s > 1:
        for _ in range(n * (s * s - 1)):
            x, y = local.randrange(x0 * s, x1 * s), local.randrange(y0 * s, y1 * s)
            img.putpixel((x, y), tuple(max(0, min(255, ch + local.choice(tones))) for ch in base))


def hills(d, horizon, layers, rnd):
    """먼 언덕 여러 겹: (기준 높이, 굽이, 색)."""
    for k, (base_y, amp, color) in enumerate(layers):
        phase = rnd.random() * 6
        for x in range(W):
            y = base_y + amp * math.sin(x / (55 + k * 23) + phase) + 2 * math.sin(x / 11 + phase)
            d.line([(x, round(y)), (x, horizon + 6)], fill=color)


def ground(img, d, horizon, far, near, rnd, specks=900):
    """땅: 멀리는 어둡고 앞으로 올수록 밝다. 잔돌·풀 점."""
    gradient(d, horizon, H, far, near, steps=7)
    speckle(img, (0, horizon + 2, W, H), lerp(far, near, 0.6), (-16, -8, 8, 12), specks, rnd)


def finish(img, colors=40):
    """색 수를 줄인다(디더링 없음). 2배 배경은 가는 디테일의 사이 색이 뭉개지지 않게 64색 이상."""
    if hd_draw.current() > 1:
        colors = max(colors, 64)
    return img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')


def wood_grain(d, rect, tone, vertical, seed):
    """2배: 판자 한 장에 가는 나뭇결과 이음 옆 빛 한 줄(1배면 그리지 않는다)."""
    if hd_draw.current() == 1:
        return
    r = random.Random(seed)
    x0, y0, x1, y1 = rect
    span = (x1 - x0) if vertical else (y1 - y0)
    with hd_draw.fine():
        if vertical:
            d.line([(x0 + 1, y0), (x0 + 1, y1)], fill=shade(tone, 1.1))
        else:
            d.line([(x0, y0 + 1), (x1, y0 + 1)], fill=shade(tone, 1.1))
        for _ in range(max(2, int(span / 2.5))):
            ln = r.uniform(6, 24)
            c = shade(tone, r.choice((0.84, 0.9, 0.94, 1.08)))
            if vertical:
                gx, gy = r.uniform(x0 + 1.5, x1 - 0.5), r.uniform(y0, y1)
                d.line([(gx, gy), (gx + r.uniform(-0.4, 0.4), min(y1, gy + ln))], fill=c)
            else:
                gx, gy = r.uniform(x0, x1), r.uniform(y0 + 1.5, y1 - 0.5)
                d.line([(gx, gy), (min(x1, gx + ln), gy + r.uniform(-0.4, 0.4))], fill=c)
        if r.random() < 0.25:
            kx = r.uniform(x0 + 2, x1 - 2) if vertical else r.uniform(x0, x1)
            ky = r.uniform(y0, y1) if vertical else r.uniform(y0 + 2, y1 - 2)
            d.ellipse([kx - 1, ky - 1.5, kx + 1, ky + 1.5], outline=shade(tone, 0.74))


def planks(d, box, base, seam, rnd, vertical=True, width=(10, 16)):
    """나무 판자 벽·바닥(2배면 판자마다 나뭇결)."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=base)
    pos = x0 if vertical else y0
    end = x1 if vertical else y1
    while pos < end:
        w = rnd.randint(*width)
        tone = shade(base, rnd.choice((0.9, 1.0, 1.06)))
        if vertical:
            d.rectangle([pos, y0, min(x1, pos + w), y1], fill=tone)
            wood_grain(d, (pos, y0, min(x1, pos + w), y1), tone, True, pos * 131 + y0)
            d.line([(pos, y0), (pos, y1)], fill=seam)
            for _ in range(2):
                ky = rnd.randint(y0, y1)
                d.point((pos + w // 2, ky), fill=seam)
        else:
            d.rectangle([x0, pos, x1, min(y1, pos + w)], fill=tone)
            wood_grain(d, (x0, pos, x1, min(y1, pos + w)), tone, False, pos * 137 + x0)
            d.line([(x0, pos), (x1, pos)], fill=seam)
        pos += w


def sack(d, x, y, w, h, color):
    """곡식 자루: 둥근 몸통, 묶은 주둥이, 그늘."""
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=color, outline=shade(color, 0.55))
    d.line([(x + 3, y + h - 3), (x + w - 3, y + h - 3)], fill=shade(color, 0.8))
    d.rectangle([x + w // 2 - 2, y - 3, x + w // 2 + 2, y + 1], fill=shade(color, 0.75), outline=shade(color, 0.5))
    if hd_draw.current() > 1:
        # 2배: 삼베 결(가는 점), 왼쪽 위 빛, 묶은 끈
        r = random.Random(int(x * 17 + y * 7))
        with hd_draw.fine():
            d.arc([x + 1, y + 1, x + w - 1, y + h - 1], 180, 260, fill=shade(color, 1.14))
            for _ in range(int(w * h / 9)):
                d.point((r.uniform(x + 2, x + w - 2), r.uniform(y + 2, y + h - 3)), fill=shade(color, r.choice((0.86, 0.92, 1.06))))
            d.line([(x + w / 2 - 2.5, y + 0.5), (x + w / 2 + 2.5, y + 0.5)], fill=shade(color, 0.45))
            d.line([(x + w / 2 + 2, y + 0.5), (x + w / 2 + 3.5, y + 2.5)], fill=shade(color, 0.5))


def crate(d, x, y, s, color):
    d.rectangle([x, y, x + s, y + s], fill=color, outline=shade(color, 0.5))
    d.line([(x, y), (x + s, y + s)], fill=shade(color, 0.7), width=2)
    d.line([(x + 2, y + 2), (x + s - 2, y + 2)], fill=shade(color, 1.15))
    if hd_draw.current() > 1:
        # 2배: 널판 이음 둘, 모서리 못, 결
        with hd_draw.fine():
            for k in (1, 2):
                yy = y + s * k / 3
                d.line([(x + 1, yy), (x + s - 1, yy)], fill=shade(color, 0.62))
                d.line([(x + 1, yy + 0.5), (x + s - 1, yy + 0.5)], fill=shade(color, 1.08))
            for cx, cy in ((x + 1.5, y + 1.5), (x + s - 1.5, y + 1.5), (x + 1.5, y + s - 1.5), (x + s - 1.5, y + s - 1.5)):
                d.point((cx, cy), fill=(150, 146, 140))
            r = random.Random(int(x * 13 + y * 11))
            for _ in range(int(s / 2)):
                gx, gy = r.uniform(x + 2, x + s - 2), r.uniform(y + 3, y + s - 2)
                d.line([(gx, gy), (min(x + s - 1, gx + r.uniform(2, 6)), gy)], fill=shade(color, r.choice((0.86, 1.08))))


def lantern(img, d, x, y, color=(250, 170, 70), glow=16):
    """매단 등불과 둘레의 따뜻한 빛(몇 겹의 반투명 원)."""
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = hd_draw.draw(over)
    for k, a in ((glow, 40), (glow * 0.66, 50), (glow * 0.4, 60)):
        od.ellipse([x - k, y - k, x + k, y + k], fill=color + (a,))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))
    d.rectangle([x - 2, y - 3, x + 2, y + 3], fill=(255, 226, 140), outline=(70, 46, 30))
    d.line([(x, y - 3), (x, y - 9)], fill=(40, 30, 26))
    if hd_draw.current() > 1:
        # 2배: 등 틀의 살과 불꽃 심
        with hd_draw.fine():
            d.line([(x, y - 2.5), (x, y + 2.5)], fill=(150, 104, 50))
            d.point((x - 0.5, y + 0.5), fill=(255, 250, 220))
            d.line([(x - 2.5, y - 3.5), (x + 2.5, y - 3.5)], fill=(110, 80, 54))


# ───────── 전투 배경 ─────────


def front(seed=3):
    """북부전선 참호: 포연이 오르는 저녁 하늘, 철조망 말뚝, 모래주머니 참호, 포탄 구덩이."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 126
    gradient(d, 0, hz, (30, 30, 42), (150, 96, 70), steps=9)
    for _ in range(7):
        x, top = rnd.randint(-20, W), rnd.randint(16, 70)
        for k in range(16):
            t = k / 15
            y, r = hz - (hz - top) * t, 5 + 12 * t
            cx = x + t * 24 + rnd.randint(-2, 2)
            d.ellipse([cx - r, y - r * 0.7, cx + r, y + r * 0.7], fill=lerp((92, 80, 78), (62, 58, 64), t))
    for _ in range(6):
        x = rnd.randint(0, W)
        d.rectangle([x, hz - 4, x + 2, hz - 2], fill=(250, 172, 84))
    hills(d, hz, [(hz - 10, 5, (50, 42, 44)), (hz - 3, 3, (42, 36, 38))], rnd)
    ground(img, d, hz, (46, 40, 34), (86, 70, 54), rnd)
    # 철조망 말뚝과 철사
    posts = []
    for x in range(6, W, 44):
        y = hz + 10 + rnd.randint(-2, 2)
        d.line([(x - 4, y - 13), (x + 4, y)], fill=(58, 44, 32), width=2)
        d.line([(x + 4, y - 13), (x - 4, y)], fill=(58, 44, 32), width=2)
        posts.append((x, y - 9))
    for (ax, ay), (bx, by) in zip(posts, posts[1:]):
        for k in range(8):
            t0, t1 = k / 8, (k + 1) / 8
            d.line([(ax + (bx - ax) * t0, ay + (2 if k % 2 else -1)), (ax + (bx - ax) * t1, by + (-1 if k % 2 else 2))], fill=(96, 90, 88))
    # 포탄 구덩이
    craters = []
    for _ in range(7):
        x, y = rnd.randint(0, W), rnd.randint(hz + 20, H - 10)
        r = 8 + (y - hz) // 7
        craters.append((x, y, r))
        d.ellipse([x - r - 2, y - r // 3 - 2, x + r + 2, y + r // 3 + 2], fill=(98, 82, 64))
        d.ellipse([x - r, y - r // 3, x + r, y + r // 3], fill=(36, 30, 28))
    # 모래주머니 참호 벽(뒤쪽 가로)
    bag, edge = (124, 110, 84), (70, 60, 46)
    bags = []
    for row, y in enumerate((hz + 22, hz + 14)):
        x = -12 + row * 9
        while x < W + 12:
            if rnd.random() < 0.9:
                d.rounded_rectangle([x, y, x + 17, y + 8], radius=3, fill=shade(bag, rnd.choice((0.9, 1.0, 1.08))), outline=edge)
                bags.append((x, y))
            x += 18
    front_details(img, hz, posts, bags, craters)
    return finish(img)


def front_details(img, hz, posts, bags, craters):
    """2배: 포연 결, 철조망 가시, 모래주머니 꿰맨 줄 · 윗면 빛, 구덩이 가장자리 흙, 흙 알갱이와 마른 풀."""
    with hd_bg.fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(301)
        for _ in range(90):
            x, y = rnd.uniform(-20, W), rnd.uniform(14, hz - 6)
            d.line([(x, y), (x + rnd.uniform(8, 26), y - rnd.uniform(0, 2))], fill=rnd.choice(((104, 90, 86), (78, 72, 78), (132, 100, 84))))
        for (ax, ay), (bx, by) in zip(posts, posts[1:]):
            for k in range(8):
                x, y = ax + (bx - ax) * k / 8, ay + (2 if k % 2 else -1)
                d.line([(x - 1, y - 1), (x + 1, y + 1)], fill=(140, 134, 130))
                d.line([(x - 1, y + 1), (x + 1, y - 1)], fill=(140, 134, 130))
        for x, y in bags:
            d.line([(x + 3, y + 1), (x + 14, y + 1)], fill=(160, 146, 112))
            d.line([(x + 2, y + 4.5), (x + 15, y + 4.5)], fill=(96, 84, 62))
            for sx in range(x + 4, x + 15, 3):
                d.point((sx, y + 4.5), fill=(150, 136, 104))
            d.line([(x + 16, y + 2), (x + 17.5, y + 1)], fill=(70, 60, 46))
        for x, y, r in craters:
            d.arc([x - r - 2, y - r / 3 - 2, x + r + 2, y + r / 3 + 2], 190, 350, fill=(130, 110, 86))
            for _ in range(int(r * 1.5)):
                a = rnd.uniform(0, 2 * math.pi)
                rr = r + rnd.uniform(3, 8)
                d.point((x + math.cos(a) * rr, y + math.sin(a) * rr / 3), fill=rnd.choice(((92, 76, 60), (112, 94, 72))))
    hd_bg.dots(img, (0, hz + 4, W, H), ((60, 52, 44), (100, 84, 66), (78, 66, 54)), 2400, 302)
    hd_bg.tufts(img, (0, hz + 8, W, H), ((78, 72, 52), (94, 86, 60)), 40, 303, h=(2, 5), avoid=(40, 80, 460, 196))


def corridor(seed=5):
    """대치 회랑 — 죽은 땅: 흐린 하늘, 갈라진 잿빛 땅, 말라 죽은 그루터기, 끊긴 철로, 녹슨 철모."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 120
    gradient(d, 0, hz, (92, 94, 98), (168, 158, 136), steps=8)
    for _ in range(9):
        cy, cx, ln = rnd.randint(10, 90), rnd.randint(-40, W), rnd.randint(60, 180)
        c = lerp((100, 102, 106), (176, 166, 144), cy / hz + 0.12)
        d.rectangle([cx, cy, cx + ln, cy + 2], fill=c)
    for x in (rnd.randint(300, 460),):
        for k in range(12):
            t = k / 11
            d.ellipse([x + t * 18 - 4 - 8 * t, hz - 50 * t - 4, x + t * 18 + 4 + 8 * t, hz - 50 * t + 4], fill=lerp((112, 108, 104), (138, 134, 128), t))
    hills(d, hz, [(hz - 6, 3, (110, 104, 92)), (hz - 1, 2, (98, 92, 82))], rnd)
    ground(img, d, hz, (96, 92, 80), (134, 126, 106), rnd, specks=1200)
    # 갈라진 땅
    for _ in range(26):
        x, y = rnd.randint(0, W), rnd.randint(hz + 8, H)
        pts = [(x, y)]
        for _ in range(rnd.randint(3, 6)):
            x += rnd.randint(-10, 10)
            y += rnd.randint(1, 5)
            pts.append((x, y))
        d.line(pts, fill=(78, 72, 62))
    # 끊긴 철로(멀리서 앞으로)
    for side in (-1, 1):
        d.line([(250 + side * 6, hz + 4), (330 + side * 70, H)], fill=(110, 70, 48), width=2)
    for k in range(10):
        t = (k / 9) ** 1.6
        y = hz + 6 + (H - hz - 6) * t
        cx = 250 + 80 * t
        half = 10 + 70 * t
        if k not in (4, 5):
            d.line([(cx - half, y), (cx + half, y)], fill=(72, 58, 44), width=1 + round(2 * t))
    # 그루터기
    stumps = []
    for _ in range(5):
        x, y = rnd.randint(0, W), rnd.randint(hz + 4, hz + 40)
        h = 6 + (y - hz) // 4
        stumps.append((x, y, h))
        d.rectangle([x, y - h, x + 3, y], fill=(58, 50, 44))
        d.line([(x + 1, y - h), (x - 4, y - h - 5)], fill=(58, 50, 44))
        d.line([(x + 2, y - h + 2), (x + 7, y - h - 3)], fill=(58, 50, 44))
    # 녹슨 철모 몇 개
    helmets = []
    for _ in range(4):
        x, y = rnd.randint(0, W), rnd.randint(hz + 30, H - 8)
        d.chord([x, y - 5, x + 12, y + 5], 180, 360, fill=(110, 72, 50), outline=(64, 44, 34))
        helmets.append((x, y))
    corridor_details(img, hz, stumps, helmets)
    return finish(img)


def corridor_details(img, hz, stumps, helmets):
    """2배: 흐린 구름 결, 가는 금이 더 갈라진 땅, 철로 윗면 빛 · 침목 결, 그루터기 잔가지, 철모 녹 · 테 빛."""
    hd_bg.wisps(img, (-40, 8, W, 96), ((116, 116, 118), (150, 144, 130), (104, 104, 108)), 70, 311, length=(14, 40))
    hd_bg.cracks(img, (0, hz + 6, W, H - 4), (94, 88, 76), 40, 312, steps=(3, 6))
    hd_bg.dots(img, (0, hz + 4, W, H), ((90, 86, 74), (146, 138, 118), (112, 106, 92)), 2200, 313)
    with hd_bg.fine_draw(img) as d:
        if d is None:
            return
        for side in (-1, 1):
            d.line([(250 + side * 6, hz + 3.5), (330 + side * 70, H - 0.5)], fill=(156, 104, 74))
        for k in range(10):
            if k in (4, 5):
                continue
            t = (k / 9) ** 1.6
            y = hz + 6 + (H - hz - 6) * t
            cx, half = 250 + 80 * t, 10 + 70 * t
            d.line([(cx - half, y - 0.5 * (1 + round(2 * t))), (cx + half, y - 0.5 * (1 + round(2 * t)))], fill=(96, 78, 60))
        rnd = random.Random(314)
        for x, y, h in stumps:
            for _ in range(3):
                a = math.radians(rnd.uniform(-160, -20))
                ln = rnd.uniform(3, 6)
                d.line([(x + 1.5, y - h), (x + 1.5 + math.cos(a) * ln, y - h + math.sin(a) * ln)], fill=(70, 62, 54))
            d.line([(x + 0.5, y - h + 1), (x + 0.5, y)], fill=(78, 68, 60))
        for x, y in helmets:
            d.arc([x + 1, y - 4, x + 11, y + 4], 200, 300, fill=(146, 100, 70))
            for _ in range(5):
                d.point((rnd.uniform(x + 2, x + 10), rnd.uniform(y - 3, y)), fill=(140, 84, 50))


def alley(seed=8):
    """타르실 도박장 뒷골목(밤): 회벽과 목조 틀 건물, 불 켜진 창, 매단 등불, 빨랫줄, 돌길, 상자·술통."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    gradient(d, 0, 60, (14, 16, 32), (34, 34, 58), steps=5)
    for _ in range(18):
        d.point((rnd.randrange(W), rnd.randrange(0, 40)), fill=(200, 200, 220))
    base = 168
    houses, windows, cloths = [], [], []
    x = -6
    while x < W:
        w = rnd.randint(70, 110)
        top = rnd.randint(18, 46)
        wall = rnd.choice(((86, 78, 74), (96, 86, 72), (78, 74, 80)))
        houses.append((x, top, w, wall))
        d.rectangle([x, top, x + w, base], fill=wall, outline=(34, 28, 30))
        hd_bg.dots(img, (x + 2, top + 2, x + w - 2, base - 1), (shade(wall, 0.88), shade(wall, 1.08)), w * 3, 322 + x)
        d.polygon([(x - 4, top), (x + w // 2, top - 14), (x + w + 4, top)], fill=(58, 40, 36), outline=(30, 22, 22))
        for fy in range(top + 10, base, 28):
            d.line([(x, fy), (x + w, fy)], fill=shade(wall, 0.6), width=2)
        d.line([(x + 3, top), (x + 3, base)], fill=shade(wall, 0.6), width=2)
        d.line([(x + w - 3, top), (x + w - 3, base)], fill=shade(wall, 0.6), width=2)
        for wy in range(top + 14, base - 30, 28):
            for wx in range(x + 12, x + w - 16, 26):
                lit = rnd.random() < 0.45
                d.rectangle([wx, wy, wx + 10, wy + 12], fill=(232, 178, 96) if lit else (36, 34, 46), outline=(40, 30, 26))
                windows.append((wx, wy, lit))
                d.line([(wx + 5, wy), (wx + 5, wy + 12)], fill=(40, 30, 26))
        x += w + rnd.randint(0, 6)
    # 도박장 뒷문과 주사위 간판
    d.rectangle([212, 112, 246, base], fill=(54, 36, 28), outline=(26, 18, 16))
    d.rectangle([206, 92, 252, 106], fill=(120, 40, 36), outline=(40, 20, 18))
    for k, px in enumerate((214, 226, 238)):
        d.rectangle([px, 95, px + 8, 103], fill=(228, 222, 206), outline=(40, 20, 18))
        d.point((px + 2 + k, 97 + k), fill=(30, 20, 20))
    # 빨랫줄
    d.line([(0, 58), (W, 70)], fill=(60, 56, 52))
    for _ in range(7):
        cx = rnd.randint(10, W - 20)
        cy = 58 + cx * 12 // W
        cw, ch, cc = rnd.randint(8, 14), rnd.randint(10, 16), rnd.choice(((150, 140, 120), (110, 120, 140), (140, 100, 90)))
        d.rectangle([cx, cy, cx + cw, cy + ch], fill=cc)
        cloths.append((cx, cy, cw, ch, cc))
    # 돌길
    gradient(d, base, H, (44, 42, 48), (84, 80, 82), steps=6)
    for y in range(base + 2, H, 7):
        off = rnd.randint(0, 10)
        for xx in range(-off, W, 16 + (y - base) // 10):
            d.line([(xx, y), (xx, y + 6)], fill=(36, 34, 40))
        d.line([(0, y), (W, y)], fill=(38, 36, 42))
    # 상자·술통(가장자리)
    for cx, cy, s in ((6, base - 18, 20), (24, base - 12, 14), (446, base - 20, 22)):
        crate(d, cx, cy, s, (112, 80, 52))
    for bx in (468, 430):
        d.ellipse([bx - 9, base - 22, bx + 9, base + 2], fill=(96, 64, 40), outline=(48, 32, 22))
        d.line([(bx - 9, base - 14), (bx + 9, base - 14)], fill=(60, 60, 66), width=2)
    alley_details(img, base, houses, windows, cloths)
    for lx in (92, 330):
        lantern(img, d, lx, 84, glow=18)
    return finish(img)


def alley_details(img, base, houses, windows, cloths):
    """2배: 반 칸 별, 회벽 얼룩 · 기와 줄, 창살 · 창턱 빛, 뒷문 널판 · 경첩, 빨래 주름, 돌길 윗면 빛과 틈."""
    hd_bg.stars(img, (0, 0, W, 40), ((200, 200, 220), (150, 150, 180), (230, 230, 240)), 70, 321)
    with hd_bg.fine_draw(img) as d:
        if d is None:
            return
        for x, top, w, wall in houses:
            roof = (58, 40, 36)
            for k in range(1, 7):
                yy = top - 14 + k * 2
                half = (w / 2 + 4) * (k * 2) / 14
                d.line([(x + w / 2 - half, yy), (x + w / 2 + half, yy)], fill=shade(roof, 0.75))
            d.line([(x - 3, top - 0.5), (x + w + 3, top - 0.5)], fill=shade(roof, 1.3))
        for wx, wy, lit in windows:
            d.line([(wx + 1, wy + 6), (wx + 9, wy + 6)], fill=(40, 30, 26))
            d.line([(wx - 1, wy + 13), (wx + 11, wy + 13)], fill=(124, 110, 100))
            if lit:
                d.line([(wx + 1.5, wy + 1.5), (wx + 3.5, wy + 1.5)], fill=(252, 220, 150))
        for px in (217, 222, 227, 232, 237, 242):
            d.line([(px, 113), (px, base)], fill=(42, 28, 22))
        for yy in (120, 156):
            d.line([(213, yy), (221, yy)], fill=(30, 30, 34))
        d.point((240, 140), fill=(200, 160, 70))
        for cx, cy, cw, ch, cc in cloths:
            for k in range(2, cw - 1, 3):
                d.line([(cx + k, cy + 1), (cx + k + 0.5, cy + ch - 1)], fill=shade(cc, 0.82))
            d.line([(cx, cy + ch + 0.5), (cx + cw, cy + ch + 0.5)], fill=shade(cc, 0.7))
        for y in range(base + 2, H, 7):
            d.line([(0, y + 1), (W, y + 1)], fill=(96, 92, 98))
    hd_bg.dots(img, (0, base + 2, W, H), ((56, 54, 60), (100, 96, 100), (70, 68, 74)), 1800, 329)


def warehouse(seed=11):
    """창고(부두·곡물 거리): 판자벽, 들보, 열린 큰 문 밖 밤 강물과 부두, 쌓인 상자·자루, 매단 등."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    floor = 170
    planks(d, (0, 0, W, floor), (78, 58, 42), (44, 32, 24), rnd)
    # 열린 큰 문: 밤 강물과 말뚝 부두
    dx0, dx1, dy = 196, 290, 66
    gradient(d, dy, 120, (18, 22, 40), (40, 52, 78), steps=4, x0=dx0, x1=dx1)
    gradient(d, 120, floor, (26, 40, 62), (44, 62, 88), steps=4, x0=dx0, x1=dx1)
    for _ in range(14):
        wx, wy = rnd.randint(dx0, dx1 - 10), rnd.randint(124, floor - 4)
        d.line([(wx, wy), (wx + rnd.randint(4, 10), wy)], fill=(96, 116, 146))
    hd_bg.stars(img, (dx0, dy, dx1, 104), ((180, 190, 210), (120, 130, 160)), 24, 331)
    hd_bg.glints(img, (dx0, 122, dx1, floor - 2), ((120, 140, 170), (150, 170, 196), (70, 90, 120)), 90, 332, length=(1.5, 6))
    d.rectangle([dx0, 132, dx1, 138], fill=(70, 50, 36))
    for px in range(dx0 + 6, dx1, 18):
        d.rectangle([px, 132, px + 3, 150], fill=(56, 40, 30))
    d.rectangle([dx0 - 6, dy - 6, dx1 + 6, floor], outline=(40, 28, 20), width=5)
    # 들보
    for by in (10, 40):
        d.rectangle([0, by, W, by + 8], fill=(52, 38, 28), outline=(30, 22, 18))
        wood_grain(d, (1, by + 1, W - 1, by + 7), (52, 38, 28), False, by)
    for bx in (60, 150, 330, 420):
        d.rectangle([bx, 0, bx + 8, floor], fill=(60, 44, 32), outline=(30, 22, 18))
        wood_grain(d, (bx + 1, 1, bx + 7, floor - 1), (60, 44, 32), True, bx)
    # 바닥 판자(앞으로 밝게)
    for k, y in enumerate(range(floor, H, 9)):
        d.rectangle([0, y, W, y + 8], fill=lerp((70, 52, 38), (118, 88, 62), k / 11))
        wood_grain(d, (0, y, W, y + 8), lerp((70, 52, 38), (118, 88, 62), k / 11), False, 900 + y)
        d.line([(0, y), (W, y)], fill=(44, 32, 24))
    # 쌓인 상자·자루(양옆, 가운데는 비운다)
    for cx, cy, s in ((0, 128, 22), (22, 136, 16), (4, 106, 20), (440, 124, 26), (418, 140, 18), (448, 98, 24)):
        crate(d, cx, cy, s, (124, 92, 58))
    for sx, sy in ((300, 150), (318, 152), (336, 150), (308, 138), (326, 138), (120, 152), (138, 150)):
        sack(d, sx, sy, 16, 14, (176, 158, 120))
    lantern(img, d, 104, 60, glow=20)
    lantern(img, d, 380, 60, glow=20)
    return finish(img)


def cellar(seed=13):
    """평의회 지하 서고: 돌벽과 아치, 장부가 빽빽한 서가, 촛불, 흩어진 종이, 돌바닥."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    floor = 168
    d.rectangle([0, 0, W, floor], fill=(56, 54, 64))
    for row, y in enumerate(range(0, floor, 12)):
        off = 0 if row % 2 else 14
        d.line([(0, y), (W, y)], fill=(36, 34, 42))
        for x in range(-off, W, 28):
            d.line([(x, y), (x, y + 12)], fill=(36, 34, 42))
    speckle(img, (0, 0, W, floor), (56, 54, 64), (-10, 8), 500, rnd)
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            for row, y in enumerate(range(0, floor, 12)):
                off = 0 if row % 2 else 14
                fd.line([(0, y + 1), (W, y + 1)], fill=(72, 70, 80))
                fd.line([(0, y + 11.5), (W, y + 11.5)], fill=(46, 44, 54))
                for x in range(-off, W, 28):
                    fd.line([(x + 1, y + 1), (x + 1, y + 11)], fill=(66, 64, 74))
    books = []
    # 서가(양쪽·가운데 뒤)
    for sx0, sx1 in ((8, 150), (176, 304), (330, 472)):
        d.rectangle([sx0, 24, sx1, floor], fill=(70, 48, 34), outline=(34, 24, 18))
        for shelf in range(30, floor - 4, 26):
            d.rectangle([sx0 + 3, shelf, sx1 - 3, shelf + 22], fill=(40, 28, 22))
            x = sx0 + 4
            while x < sx1 - 6:
                w = rnd.randint(3, 6)
                h = rnd.randint(14, 21)
                col = rnd.choice(((120, 52, 46), (60, 74, 110), (110, 86, 56), (190, 178, 146), (80, 96, 70), (140, 120, 90)))
                d.rectangle([x, shelf + 22 - h, x + w, shelf + 21], fill=col)
                d.line([(x, shelf + 22 - h), (x, shelf + 21)], fill=shade(col, 0.6))
                books.append((x, shelf + 22 - h, w, h, col))
                x += w + 1
            d.rectangle([sx0, shelf + 22, sx1, shelf + 25], fill=(92, 64, 44))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(341)
            for bx, by, bw, bh, col in books:
                fd.line([(bx + 1, by + 0.5), (bx + bw, by + 0.5)], fill=shade(col, 1.25))
                if r.random() < 0.5:
                    for yy in (by + 3, by + bh - 4):
                        fd.line([(bx + 1, yy), (bx + bw, yy)], fill=(196, 160, 80))
                if bw >= 4 and r.random() < 0.4:
                    fd.line([(bx + bw / 2 + 0.5, by + 5), (bx + bw / 2 + 0.5, by + bh - 6)], fill=shade(col, 1.35))
            for sx0, sx1 in ((8, 150), (176, 304), (330, 472)):
                for shelf in range(30, floor - 4, 26):
                    fd.line([(sx0, shelf + 22.5), (sx1, shelf + 22.5)], fill=(128, 92, 62))
    # 아치(가운데 서가 위)
    d.arc([168, -40, 312, 70], 0, 180, fill=(80, 78, 88), width=6)
    # 바닥 돌판
    gradient(d, floor, H, (44, 42, 50), (84, 80, 88), steps=6)
    for y in range(floor, H, 14):
        d.line([(0, y), (W, y)], fill=(34, 32, 40))
        for x in range(rnd.randint(0, 20), W, 34):
            d.line([(x, y), (x, y + 14)], fill=(34, 32, 40))
    papers = []
    for _ in range(22):
        px, py = rnd.randint(0, W - 8), rnd.randint(floor + 6, H - 6)
        d.polygon([(px, py), (px + 7, py - 1), (px + 8, py + 4), (px + 1, py + 5)], fill=(206, 196, 168))
        papers.append((px, py))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            for y in range(floor, H, 14):
                fd.line([(0, y + 1), (W, y + 1)], fill=(96, 92, 100))
            for px, py in papers:
                for k in range(3):
                    fd.line([(px + 1.5, py + 0.5 + k * 1.3), (px + 6, py + k * 1.3)], fill=(120, 110, 96))
    for cx in (160, 316):
        d.rectangle([cx - 2, 150, cx + 2, 162], fill=(226, 216, 190))
        lantern(img, d, cx, 146, color=(250, 200, 110), glow=14)
    return finish(img)


def granary(seed=17):
    """로엔 곡물 창고: 높은 헛간, 높은 창에서 드는 빛줄기, 금빛 곡식 더미, 자루, 사다리, 짚 깔린 바닥."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    floor = 172
    planks(d, (0, 0, W, floor), (112, 80, 50), (64, 44, 28), rnd)
    d.polygon([(0, 0), (W // 2, -30), (W, 0), (W, 24), (W // 2, -6), (0, 24)], fill=(70, 48, 30))
    for wx in (90, 230, 370):
        d.rectangle([wx, 30, wx + 22, 54], fill=(236, 214, 160), outline=(60, 40, 24))
        d.line([(wx + 11, 30), (wx + 11, 54)], fill=(60, 40, 24))
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = hd_draw.draw(over)
    for wx in (90, 230, 370):
        od.polygon([(wx, 54), (wx + 22, 54), (wx + 70, floor + 30), (wx + 30, floor + 30)], fill=(255, 236, 170, 46))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))
    d = hd_draw.draw(img)
    for wx in (90, 230, 370):
        # 빛줄기 속 떠도는 먼지
        hd_bg.dots(img, (wx + 6, 60, wx + 60, floor), ((255, 240, 190), (250, 226, 160)), 70, wx)
    for bx in (40, 200, 440):
        d.rectangle([bx, 20, bx + 9, floor], fill=(78, 54, 34), outline=(44, 30, 20))
        wood_grain(d, (bx + 1, 21, bx + 8, floor - 1), (78, 54, 34), True, bx)
    d.rectangle([0, 60, W, 67], fill=(78, 54, 34), outline=(44, 30, 20))
    wood_grain(d, (1, 61, W - 1, 66), (78, 54, 34), False, 60)
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            for wx in (90, 230, 370):
                fd.line([(wx + 1, 42), (wx + 21, 42)], fill=(60, 40, 24))
                fd.line([(wx - 1, 55), (wx + 23, 55)], fill=(150, 116, 76))
    # 사다리
    d.line([(160, 70), (170, floor)], fill=(96, 66, 40), width=2)
    d.line([(176, 70), (186, floor)], fill=(96, 66, 40), width=2)
    for k in range(9):
        y = 78 + k * 11
        d.line([(161 + k, y), (177 + k, y)], fill=(96, 66, 40), width=2)
    # 바닥: 짚
    gradient(d, floor, H, (120, 96, 56), (176, 146, 88), steps=6)
    speckle(img, (0, floor, W, H), (160, 132, 78), (-30, -16, 20, 34), 1400, rnd)
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(351)
            for _ in range(900):
                x, y = r.uniform(0, W), r.uniform(floor + 1, H)
                a = r.uniform(-0.5, 0.5)
                ln = r.uniform(2, 5) * (0.6 + (y - floor) / (H - floor))
                fd.line([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)], fill=r.choice(((212, 182, 110), (150, 120, 66), (190, 160, 96))))
    # 곡식 더미와 자루(양옆)
    for cx, cy, rw, rh in ((40, floor + 8, 60, 34), (446, floor + 6, 58, 32)):
        d.pieslice([cx - rw, cy - rh, cx + rw, cy + rh], 180, 360, fill=(212, 176, 92), outline=(150, 116, 56))
        speckle(img, (max(0, cx - rw + 10), cy - rh + 8, min(W, cx + rw - 10), cy), (212, 176, 92), (-24, 18), 140, rnd)
        hd_bg.dots(img, (max(0, cx - rw + 6), cy - rh + 4, min(W, cx + rw - 6), cy), ((236, 204, 120), (176, 140, 64), (226, 192, 106)), 500, cx)
    for sx, sy in ((300, 150), (318, 152), (310, 138), (110, 152), (126, 150), (118, 138)):
        sack(d, sx, sy, 16, 15, (200, 186, 146))
    return finish(img)


def mill(seed=19):
    """로엔 물레방앗간: 맑은 하늘, 먼 밀밭, 돌·나무 방앗간과 멈춘 물레바퀴, 물길, 그루터기 밭."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 132
    gradient(d, 0, hz, (96, 132, 176), (204, 206, 186), steps=8)
    for _ in range(6):
        cx, cy = rnd.randint(-30, W), rnd.randint(14, 70)
        for k in range(4):
            r = rnd.randint(8, 14)
            d.ellipse([cx + k * 12 - r, cy - r // 2, cx + k * 12 + r, cy + r // 2], fill=(226, 228, 220))
    hills(d, hz, [(hz - 12, 4, (120, 140, 96)), (hz - 4, 3, (196, 166, 92))], rnd)
    hd_bg.wisps(img, (-30, 12, W, 80), ((238, 240, 234), (214, 218, 214)), 40, 361, length=(10, 30))
    hd_bg.dots(img, (0, hz - 5, W, hz + 4), ((140, 158, 106), (214, 184, 110), (176, 150, 84)), 500, 362)
    ground(img, d, hz, (150, 126, 76), (188, 160, 100), rnd, specks=1600)
    hd_bg.stubble(img, (200, hz + 4, W, H), ((170, 142, 86), (198, 172, 110), (140, 116, 70)), 700, 363)
    # 방앗간(왼쪽 뒤)
    mx0, mx1, my = 24, 150, 58
    d.rectangle([mx0, my + 40, mx1, hz + 18], fill=(120, 112, 100), outline=(60, 54, 48))
    for y in range(my + 46, hz + 18, 8):
        d.line([(mx0, y), (mx1, y)], fill=(90, 84, 76))
    hd_bg.course(img, mx0 + 1, mx1 - 1, [(my + 41, my + 45)] + [(y + 1, min(y + 7, hz + 17)) for y in range(my + 46, hz + 18, 8)],
                 (120, 112, 100), 364)
    d.rectangle([mx0 + 6, my, mx1 - 6, my + 40], fill=(132, 96, 62), outline=(60, 42, 28))
    for px in range(mx0 + 7, mx1 - 6, 7):
        wood_grain(d, (px, my + 1, min(mx1 - 7, px + 6), my + 39), (132, 96, 62), True, px)
    d.polygon([(mx0 - 8, my + 2), ((mx0 + mx1) // 2, my - 34), (mx1 + 8, my + 2)], fill=(92, 60, 44), outline=(48, 32, 24))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            for k in range(1, 12):
                yy = my - 34 + k * 3
                half = (mx1 - mx0 + 16) / 2 * (k * 3) / 36
                fd.line([((mx0 + mx1) / 2 - half, yy), ((mx0 + mx1) / 2 + half, yy)], fill=(72, 46, 34))
    d.rectangle([70, hz - 6, 92, hz + 18], fill=(58, 40, 28))
    d.rectangle([112, my + 12, 128, my + 26], fill=(40, 34, 40), outline=(60, 42, 28))
    # 물길과 물레바퀴
    d.polygon([(0, hz + 30), (190, hz + 22), (260, H), (0, H)], fill=(70, 104, 140))
    for _ in range(30):
        wx, wy = rnd.randint(0, 220), rnd.randint(hz + 30, H - 3)
        d.line([(wx, wy), (wx + rnd.randint(4, 12), wy)], fill=(140, 176, 204))
    hd_bg.glints(img, (0, hz + 30, 210, H - 2), ((150, 186, 214), (196, 220, 236), (92, 126, 162)), 160, 365, length=(1.5, 6))
    wcx, wcy, r = 170, hz + 6, 34
    d.ellipse([wcx - r, wcy - r, wcx + r, wcy + r], outline=(84, 58, 36), width=4)
    d.ellipse([wcx - r + 8, wcy - r + 8, wcx + r - 8, wcy + r - 8], outline=(84, 58, 36), width=2)
    for k in range(12):
        a = k * math.pi / 6
        d.line([(wcx, wcy), (wcx + r * math.cos(a), wcy + r * math.sin(a))], fill=(96, 66, 40), width=2)
        px, py = wcx + (r + 3) * math.cos(a), wcy + (r + 3) * math.sin(a)
        d.rectangle([px - 3, py - 3, px + 3, py + 3], fill=(110, 76, 46))
    d.ellipse([wcx - 4, wcy - 4, wcx + 4, wcy + 4], fill=(60, 60, 66))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            fd.arc([wcx - r + 1, wcy - r + 1, wcx + r - 1, wcy + r - 1], 150, 300, fill=(132, 96, 62))
            for k in range(12):
                a = k * math.pi / 6
                px, py = wcx + (r + 3) * math.cos(a), wcy + (r + 3) * math.sin(a)
                fd.line([(px - 2.5, py - 2.5), (px + 2.5, py - 2.5)], fill=(146, 106, 66))
    # 왕겨 더미(오른쪽)
    for cx in (390, 440):
        d.pieslice([cx - 22, H - 64, cx + 22, H - 30], 180, 360, fill=(206, 184, 130), outline=(150, 128, 82))
        hd_bg.dots(img, (cx - 18, H - 60, cx + 18, H - 32), ((226, 206, 150), (170, 146, 96)), 160, cx)
    return finish(img)


def mud_road(seed=23):
    """하렐 가도 진흙 길(비): 낮은 비구름, 빗줄기, 먼 나무 줄, 바퀴 자국과 웅덩이, 갈대, 부러진 수레바퀴."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 118
    gradient(d, 0, hz, (52, 56, 66), (112, 114, 114), steps=8)
    for _ in range(10):
        cy, cx, ln = rnd.randint(6, 80), rnd.randint(-40, W), rnd.randint(80, 200)
        d.rectangle([cx, cy, cx + ln, cy + 4], fill=lerp((60, 64, 74), (100, 102, 104), cy / hz))
    for x in range(0, W, 3):
        h = 10 + rnd.randint(0, 12) + round(5 * math.sin(x / 17))
        d.line([(x, hz - h), (x, hz + 4)], fill=(48, 58, 50))
    hd_bg.leaves(img, (0, hz - 22, W, hz + 2), ((40, 50, 44), (60, 72, 60), (54, 64, 52)), 1400, 371, size=(0.5, 1.5))
    ground(img, d, hz, (64, 72, 58), (92, 100, 76), rnd, specks=900)
    # 진흙 길(멀리서 앞으로 넓어진다)
    d.polygon([(214, hz + 2), (266, hz + 2), (420, H), (60, H)], fill=(98, 76, 56))
    for side in (-1, 1):
        d.line([(240 + side * 10, hz + 4), (240 + side * 110, H)], fill=(70, 52, 38), width=3)
    puddles = []
    for _ in range(9):
        t = rnd.random() ** 0.7
        y = hz + 8 + (H - hz - 12) * t
        cx = 240 + rnd.randint(-1, 1) * (40 + 120 * t) * rnd.random()
        rw, rh = 8 + 26 * t, 2 + 5 * t
        d.ellipse([cx - rw, y - rh, cx + rw, y + rh], fill=(128, 136, 144), outline=(70, 56, 44))
        puddles.append((cx, y, rw, rh))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(372)
            for side in (-1, 1):
                fd.line([(240 + side * 10 - side * 1.5, hz + 4), (240 + side * 110 - side * 1.5, H)], fill=(120, 96, 72))
            for cx, y, rw, rh in puddles:
                fd.line([(cx - rw * 0.6, y - rh * 0.4), (cx - rw * 0.1, y - rh * 0.4)], fill=(176, 184, 192))
                for _ in range(max(1, int(rw / 6))):
                    px, py = r.uniform(cx - rw * 0.7, cx + rw * 0.7), r.uniform(y - rh * 0.5, y + rh * 0.5)
                    rr = 1 + rh * 0.3
                    fd.arc([px - rr, py - rr * 0.35, px + rr, py + rr * 0.35], 0, 360, fill=(166, 174, 182))
    hd_bg.dots(img, (0, hz + 4, W, H), ((84, 66, 50), (118, 96, 72), (72, 80, 60)), 1800, 373)
    # 갈대(가장자리)
    for _ in range(140):
        x = rnd.choice((rnd.randint(0, 120), rnd.randint(360, W)))
        y = rnd.randint(hz + 10, H)
        h = 4 + (y - hz) // 10
        d.line([(x, y), (x + rnd.randint(-2, 2), y - h)], fill=rnd.choice(((86, 104, 62), (110, 120, 70), (70, 84, 52))))
    # 부러진 수레바퀴(왼쪽 길가)
    d.arc([18, 150, 66, 198], 200, 520, fill=(70, 48, 32), width=4)
    for k in range(5):
        a = math.radians(210 + k * 60)
        d.line([(42, 174), (42 + 22 * math.cos(a), 174 + 22 * math.sin(a))], fill=(80, 56, 36), width=2)
    hd_bg.grass(img, (0, hz + 8, 124, H), ((100, 118, 72), (126, 136, 82), (80, 96, 60)), 260, 374, h=(3, 8), lean=1)
    hd_bg.grass(img, (356, hz + 8, W, H), ((100, 118, 72), (126, 136, 82), (80, 96, 60)), 260, 375, h=(3, 8), lean=1)
    # 빗줄기
    for _ in range(260):
        x, y = rnd.randint(-20, W), rnd.randint(0, H)
        d.line([(x, y), (x + 3, y + 9)], fill=(150, 156, 168))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(376)
            for _ in range(420):
                x, y = r.uniform(-20, W), r.uniform(0, H)
                fd.line([(x, y), (x + 2, y + 6)], fill=r.choice(((136, 142, 154), (170, 176, 188))))
    return finish(img)


# ───────── 마을 배경(시설 화면 뒤에 흐리게 깔린다) ─────────


def cottage(d, x, base, w, h, wall, roof, rnd, lit=0.4):
    d.rectangle([x, base - h, x + w, base], fill=wall, outline=shade(wall, 0.5))
    d.polygon([(x - 6, base - h + 2), (x + w // 2, base - h - w // 2), (x + w + 6, base - h + 2)], fill=roof, outline=shade(roof, 0.55))
    d.rectangle([x + w // 2 - 5, base - 16, x + w // 2 + 5, base], fill=shade(wall, 0.45))
    for wx in (x + 6, x + w - 16):
        if wx + 10 < x + w:
            d.rectangle([wx, base - h + 10, wx + 9, base - h + 19], fill=(232, 190, 110) if rnd.random() < lit else (52, 48, 56), outline=shade(wall, 0.5))


def roen(seed=29):
    """로엔 마을: 맑은 하늘, 밀밭 언덕, 주황 지붕 집들, 곡물 창고, 물레방앗간, 울타리와 흙길."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 150
    gradient(d, 0, hz, (100, 140, 184), (214, 212, 188), steps=8)
    hills(d, hz, [(hz - 30, 6, (150, 150, 92)), (hz - 16, 5, (204, 170, 92)), (hz - 6, 3, (216, 182, 100))], rnd)
    for _ in range(200):
        x, y = rnd.randrange(W), rnd.randint(hz - 30, hz)
        d.point((x, y), fill=(236, 206, 120))
    ground(img, d, hz, (150, 128, 78), (182, 154, 96), rnd)
    d.polygon([(220, hz), (260, hz), (330, H), (150, H)], fill=(160, 132, 92))
    d.rectangle([330, 70, 420, hz + 4], fill=(132, 92, 58), outline=(66, 44, 28))
    d.polygon([(322, 72), (375, 30), (428, 72)], fill=(110, 64, 44), outline=(60, 36, 26))
    d.rectangle([362, 110, 388, hz + 4], fill=(70, 48, 32))
    for x, w, h in ((20, 60, 44), (96, 52, 40), (170, 48, 36), (440, 44, 38)):
        cottage(d, x, hz + 2, w, h, (196, 178, 146), (176, 92, 56), rnd)
    wcx, wcy, r = 150, hz - 4, 16
    d.ellipse([wcx - r, wcy - r, wcx + r, wcy + r], outline=(96, 66, 40), width=3)
    for k in range(8):
        a = k * math.pi / 4
        d.line([(wcx, wcy), (wcx + r * math.cos(a), wcy + r * math.sin(a))], fill=(96, 66, 40))
    for x in range(0, W, 12):
        if not 150 < x < 330:
            d.line([(x, hz + 20), (x, hz + 30)], fill=(110, 80, 52), width=2)
    d.line([(0, hz + 23), (150, hz + 23)], fill=(110, 80, 52))
    d.line([(330, hz + 23), (W, hz + 23)], fill=(110, 80, 52))
    return finish(img)


def sylvain(seed=31):
    """실베인 마을: 키 큰 어두운 숲, 이끼 지붕의 나무집, 늪물에 비친 등불, 낮게 깔린 안개."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 160
    gradient(d, 0, hz, (40, 56, 58), (110, 134, 122), steps=8)
    for layer, (color, top) in enumerate((((54, 74, 64), 30), ((40, 58, 50), 60), ((30, 44, 38), 90))):
        x = -10 + layer * 7
        while x < W:
            tw = rnd.randint(18, 34)
            ty = top + rnd.randint(-14, 14)
            d.polygon([(x, hz), (x + tw // 2, ty), (x + tw, hz)], fill=color)
            x += tw - rnd.randint(4, 10)
    # 늪물
    gradient(d, hz, H, (46, 64, 66), (78, 98, 94), steps=6)
    for _ in range(40):
        wx, wy = rnd.randint(0, W), rnd.randint(hz + 4, H - 2)
        d.line([(wx, wy), (wx + rnd.randint(6, 16), wy)], fill=(110, 136, 128))
    for x, w, h in ((30, 64, 46), (128, 56, 40), (300, 60, 44), (390, 70, 50)):
        base = hz + 6
        d.rectangle([x + 6, base, x + 9, base + 14], fill=(50, 38, 30))
        d.rectangle([x + w - 9, base, x + w - 6, base + 14], fill=(50, 38, 30))
        cottage(d, x, base, w, h, (92, 70, 52), (84, 116, 64), rnd, lit=0.6)
        d.rectangle([x + 8, base - 4, x + w - 8, base + 2], fill=(70, 52, 38))
    for lx in (110, 250, 372):
        lantern(img, d, lx, hz - 30, color=(240, 200, 120), glow=12)
        d.rectangle([lx - 1, hz + 18, lx + 1, hz + 30], fill=(200, 170, 110))
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = hd_draw.draw(over)
    for _ in range(12):
        mx, my = rnd.randint(-60, W), rnd.randint(hz - 30, hz + 20)
        od.ellipse([mx, my, mx + rnd.randint(80, 160), my + rnd.randint(8, 16)], fill=(200, 214, 206, 50))
    img = Image.alpha_composite(img.convert('RGBA'), over).convert('RGB')
    return finish(img)


BACKGROUNDS = [
    # (함수, 파일) — 에셋 키는 img/manifest.json 의 bg.* · town.*
    (front, 'bg/front.png'),
    (corridor, 'bg/corridor.png'),
    (alley, 'bg/alley.png'),
    (warehouse, 'bg/warehouse.png'),
    (cellar, 'bg/cellar.png'),
    (granary, 'bg/granary.png'),
    (mill, 'bg/mill.png'),
    (mud_road, 'bg/mud_road.png'),
    (roen, 'town/roen.png'),
    (sylvain, 'town/sylvain.png'),
]


def build():
    # 전투 배경은 2배(설계서 24.5). 마을 그림(town/*)은 걷는 마을이 생긴 뒤 화면에 쓰지 않아 1배 그대로 둔다.
    for draw, path in BACKGROUNDS:
        with hd_draw.scale(2 if path.startswith('bg/') else 1):
            save(draw(), IMG / path)


def preview(path=IMG / 'concept' / 'm4_backgrounds.png'):
    """10장을 반 크기로 한 장에 늘어놓은 확인용 그림."""
    thumbs = [draw().resize((W // 2, H // 2), Image.NEAREST) for draw, _ in BACKGROUNDS]
    sheet = Image.new('RGB', (W, (H // 2) * ((len(thumbs) + 1) // 2)), (13, 15, 26))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % 2) * (W // 2), (i // 2) * (H // 2)))
    save(sheet, path)


if __name__ == '__main__':
    build()
    preview()
