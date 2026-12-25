"""2배 배경의 가는 디테일(설계서 24.5): 배경 그리기 함수 끝에 덧붙이는 반 칸 굵기의 풀잎 · 나뭇결 · 줄눈 · 물빛 · 금 · 잎.

모두 1배(hd_draw.scale 1)에서는 아무것도 그리지 않고, 제 난수(seed)를 따로 써서 장면의 난수 흐름을 건드리지 않는다 —
그래서 2배 그림의 큰 배치(돌 · 나무 · 구름 자리)는 1배와 똑같고, 그 위에 가는 결만 더해진다.
좌표는 모두 설계 좌표(480×270).
"""
import math
import random
from contextlib import contextmanager

import hd_draw


def shade(c, k):
    return tuple(max(0, min(255, round(v * k))) for v in c)


@contextmanager
def fine_draw(img):
    """2배일 때만 반 칸 굵기 그리기 객체를 넘긴다(1배면 None) — 배경마다 따로 그리는 디테일에 쓴다."""
    if hd_draw.current() == 1:
        yield None
        return
    with hd_draw.fine():
        yield hd_draw.draw(img)


def active():
    return hd_draw.current() > 1


def grass(img, box, colors, n, seed, h=(2, 5), lean=1.5, avoid=None):
    """풀잎: 아래에서 위로 가늘게(멀수록 짧게). avoid=(x0, y0, x1, y1) 안은 비운다(서는 자리)."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            if avoid and avoid[0] < x < avoid[2] and avoid[1] < y < avoid[3] and rnd.random() < 0.8:
                continue
            t = (y - y0) / max(1, y1 - y0)
            ln = rnd.uniform(*h) * (0.6 + 0.8 * t)
            d.line([(x, y), (x + rnd.uniform(-lean, lean), y - ln)], fill=rnd.choice(colors))


def tufts(img, box, colors, n, seed, h=(2, 5), blades=(3, 6), avoid=None):
    """풀포기: 한 점에서 부채꼴로 벌어지는 풀잎 몇 가닥(바깥 잎은 짧고 눕는다). 멀수록(위) 작다."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            if avoid and avoid[0] < x < avoid[2] and avoid[1] < y < avoid[3] and rnd.random() < 0.85:
                continue
            t = (y - y0) / max(1, y1 - y0)
            size = rnd.uniform(*h) * (0.55 + 0.9 * t)
            k = rnd.randint(*blades)
            base = rnd.choice(colors)
            for b in range(k):
                u = (b / max(1, k - 1)) * 2 - 1
                ln = size * (1 - 0.45 * abs(u)) * rnd.uniform(0.8, 1.1)
                c = shade(base, 1.12) if b == k // 2 else (shade(base, 0.85) if abs(u) > 0.6 else base)
                d.line([(x + u * 0.6, y), (x + u * size * 0.7, y - ln)], fill=c)


def stubble(img, box, colors, n, seed, h=(1.5, 3.5)):
    """벤 밭의 그루터기: 짧은 세로 줄과 밑동 그늘 점(멀수록 짧고 촘촘하다)."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            t = (y - y0) / max(1, y1 - y0)
            ln = rnd.uniform(*h) * (0.5 + t)
            c = rnd.choice(colors)
            d.line([(x, y), (x + rnd.uniform(-0.4, 0.4), y - ln)], fill=shade(c, 1.1))
            d.point((x + 0.5, y + 0.5), fill=shade(c, 0.72))


def grain(img, box, base, n, seed, vertical=True, length=(4, 14), k=(0.78, 1.14)):
    """나뭇결: 판자 · 들보 위에 결 방향으로 짧은 줄(어두운 결 · 밝은 결)."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            ln = rnd.uniform(*length)
            c = shade(base, rnd.choice(k))
            if vertical:
                d.line([(x, y), (x + rnd.uniform(-0.5, 0.5), min(y1, y + ln))], fill=c)
            else:
                d.line([(x, y), (min(x1, x + ln), y + rnd.uniform(-0.5, 0.5))], fill=c)


def bricks(img, rects, stone, seed, tones=(0.9, 0.95, 1.0, 1.05), crack=0.1, top_light=1.1, bottom_dark=0.86, vjoint=None):
    """이미 그은 줄눈 안쪽 벽돌 면 rects=[(x0, y0, x1, y1)]마다: 면 색 차이(2배에서만 덧칠), 윗면 빛 · 아랫면 그늘(반 칸), 드물게 금.
    vjoint 색이 있으면 벽돌 오른쪽 끝에 반 칸 세로 줄눈(가로 줄눈만 있는 돌벽)."""
    if not active():
        return
    rnd = random.Random(seed)
    d = hd_draw.draw(img)
    tone = [shade(stone, rnd.choice(tones)) for _ in rects]
    for (x0, y0, x1, y1), c in zip(rects, tone):
        if x1 >= x0 and y1 >= y0:
            d.rectangle([x0, y0, x1, y1], fill=c)
    with hd_draw.fine():
        for (x0, y0, x1, y1), c in zip(rects, tone):
            if x1 < x0 or y1 < y0:
                continue
            d.line([(x0, y0), (x1 + 0.5, y0)], fill=shade(c, top_light))
            d.line([(x0, y1 + 0.5), (x1 + 0.5, y1 + 0.5)], fill=shade(c, bottom_dark))
            if vjoint:
                d.line([(x1 + 0.5, y0), (x1 + 0.5, y1 + 0.5)], fill=vjoint)
            if rnd.random() < crack:
                cx = rnd.uniform(x0, max(x0, x1 - 2))
                d.line([(cx, y0 + 1), (cx + 1.5, min(y1, y0 + 3))], fill=shade(c, 0.76))


def course(img, x0, x1, rows, stone, seed, w=(8, 14), crack=0.08):
    """가로 줄눈만 그은 돌벽: 단 rows=[(y0, y1)] 마다 엇갈린 돌을 나눠 bricks 로(세로 줄눈 포함)."""
    if not active():
        return
    rnd = random.Random(seed)
    rects = []
    for k, (ya, yb) in enumerate(rows):
        x = x0 - (rnd.randint(0, w[0]) if k % 2 else 0)
        while x < x1:
            bw = rnd.randint(*w)
            rects.append((max(x0, x), ya, min(x1, x + bw - 1), yb))
            x += bw
    bricks(img, rects, stone, seed + 1, crack=crack, vjoint=shade(stone, 0.7))


def bevel(img, rects, light=1.14, dark=0.74):
    """이미 칠한 돌 · 판 rects=[(x0, y0, x1, y1, 색)]마다 윗면 빛과 아래 · 오른쪽 그늘(반 칸) — 색은 그대로 둔다."""
    with fine_draw(img) as d:
        if d is None:
            return
        for x0, y0, x1, y1, c in rects:
            if x1 - x0 < 1 or y1 - y0 < 1:
                continue
            d.line([(x0, y0), (x1, y0)], fill=shade(c, light))
            d.line([(x0, y1 + 0.5), (x1 + 0.5, y1 + 0.5)], fill=shade(c, dark))
            d.line([(x1 + 0.5, y0), (x1 + 0.5, y1 + 0.5)], fill=shade(c, (dark + 1) / 2))


def joints(img, blocks, stone, seed, crack=0.06):
    """돌 · 벽돌 줄눈: 아래 · 오른쪽 그늘과 윗면 빛, 드물게 짧은 금. blocks = [(x0, y0, x1, y1)]."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        for x0, y0, x1, y1 in blocks:
            d.line([(x0, y1 + 0.5), (x1 + 0.5, y1 + 0.5)], fill=shade(stone, 0.7))
            d.line([(x1 + 0.5, y0), (x1 + 0.5, y1 + 0.5)], fill=shade(stone, 0.7))
            d.line([(x0, y0), (x1 - 1, y0)], fill=shade(stone, 1.12))
            if rnd.random() < crack:
                cx = rnd.uniform(x0 + 1, max(x0 + 1.5, x1 - 2))
                d.line([(cx, y0 + 1), (cx + 1.5, min(y1, y0 + 3))], fill=shade(stone, 0.8))


def glints(img, box, colors, n, seed, length=(1.5, 5)):
    """물빛 · 젖은 면의 반짝임: 짧은 가로 줄."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            d.line([(x, y), (x + rnd.uniform(*length), y)], fill=rnd.choice(colors))


def dots(img, box, colors, n, seed):
    """반 칸 점(잎 · 잔돌 · 꽃 · 먼지)."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            d.point((rnd.uniform(x0, x1), rnd.uniform(y0, y1)), fill=rnd.choice(colors))


def cracks(img, box, color, n, seed, steps=(2, 5)):
    """갈라진 금: 꺾이며 이어지는 가는 줄."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            pts = [(x, y)]
            for _ in range(rnd.randint(*steps)):
                x += rnd.uniform(-3, 3)
                y += rnd.uniform(0.5, 2.5)
                pts.append((x, y))
            d.line(pts, fill=color)


def leaves(img, box, colors, n, seed, size=(0.5, 1.5)):
    """잎 덩어리 위 잎: 반 칸 짧은 비스듬한 줄과 점."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            s = rnd.uniform(*size)
            d.line([(x, y), (x + s, y - s * 0.6)], fill=rnd.choice(colors))


def rim(img, pts, color, dy=0.5):
    """윤곽 위 가는 빛줄(지붕 · 산등성이 · 난간 윗면)."""
    with fine_draw(img) as d:
        if d is None:
            return
        d.line([(x, y + dy) for x, y in pts], fill=color)


def lines(img, segs, color):
    """반 칸 굵기 선 묶음 [((x0, y0), (x1, y1)), …] — 밧줄 · 창살 · 철사 · 쇠 테."""
    with fine_draw(img) as d:
        if d is None:
            return
        for a, b in segs:
            d.line([a, b], fill=color)


def rain_rings(img, box, color, n, seed):
    """물 위 빗방울 고리(납작한 동그라미)."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            r = 1.2 + (y - y0) / max(1, y1 - y0) * 2
            d.arc([x - r, y - r * 0.35, x + r, y + r * 0.35], 0, 360, fill=color)


def stars(img, box, colors, n, seed):
    """밤하늘의 반 칸 별(드물게 십자 반짝임)."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            c = rnd.choice(colors)
            d.point((x, y), fill=c)
            if rnd.random() < 0.03:
                d.line([(x - 1, y), (x + 1, y)], fill=c)
                d.line([(x, y - 1), (x, y + 1)], fill=c)


def wisps(img, box, colors, n, seed, length=(10, 40)):
    """구름 · 안개 결: 가로로 긴 가는 줄."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            ln = rnd.uniform(*length)
            d.line([(x, y), (x + ln, y + rnd.uniform(-0.5, 0.5))], fill=rnd.choice(colors))


def twigs(img, x, y, n, color, seed, reach=(4, 10), up=True):
    """마른 가지 · 뿌리: 한 점에서 갈라져 나가는 가는 줄."""
    with fine_draw(img) as d:
        if d is None:
            return
        rnd = random.Random(seed)
        for _ in range(n):
            a = math.radians(rnd.uniform(200, 340) if up else rnd.uniform(20, 160))
            r = rnd.uniform(*reach)
            mx, my = x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5
            ex, ey = x + math.cos(a) * r, y + math.sin(a) * r
            d.line([(x, y), (mx, my), (ex + rnd.uniform(-1, 1), ey)], fill=color)
