"""코드로 만드는 효과·UI 그림: 모닥불 애니메이션, 벨류엔 아홉 가닥 문장."""
import math
import random

from PIL import Image

from pixel import IMG, SILVER, SILVER_HI, save, strip

FIRE_COLORS = [(255, 240, 160), (255, 190, 70), (230, 110, 40), (160, 50, 30)]


def fire_frame(seed):
    rnd = random.Random(seed)
    f = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for x in (3, 4, 5, 10, 11, 12):
        f.putpixel((x, 14), (90, 60, 40, 255))
        f.putpixel((x, 13), (70, 46, 30, 255))
    top = 3 + rnd.randint(0, 2)
    for y in range(top, 13):
        half = max(0, int((y - top + 1) * 0.55))
        sway = rnd.choice((-1, 0, 0, 1)) if y < 8 else 0
        for x in range(8 - half, 8 + half + 1):
            if rnd.random() < 0.85:
                dist = abs(x - 8) / max(1, half) + (12 - y) / 9
                idx = min(3, int(dist * 1.6))
                f.putpixel((x + sway, y), FIRE_COLORS[idx] + (255,))
    return f


def emblem(size=32):
    """원 안에서 뻗어 나온 아홉 가닥의 실 (원작 10_외형설정 「문장 도안」).

    바퀴살처럼 보이지 않도록 실은 원 밖에서 한쪽으로 휘며 뻗고, 길이가 번갈아 다르다.
    """
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    c = (size - 1) / 2
    ring = size * 0.2
    silver = SILVER + (255,)

    def plot(x, y, color=silver):
        xi, yi = round(x), round(y)
        if 0 <= xi < size and 0 <= yi < size:
            img.putpixel((xi, yi), color)

    for i in range(360):
        a = math.radians(i)
        plot(c + ring * math.cos(a), c + ring * math.sin(a))
    for k in range(9):
        base = math.radians(-90 + k * 40)
        outer = size * (0.48 if k % 2 == 0 else 0.4)
        steps = 40
        for s in range(steps + 1):
            r = ring + (outer - ring) * s / steps
            a = base + 0.45 * (s / steps) ** 1.5
            plot(c + r * math.cos(a), c + r * math.sin(a))
        plot(c + ring * 0.5 * math.cos(base), c + ring * 0.5 * math.sin(base))
    plot(c, c, SILVER_HI + (255,))
    return img


def build():
    save(strip([fire_frame(s) for s in (3, 11, 23, 37)]), IMG / 'fx' / 'campfire.png')
    save(emblem(32), IMG / 'ui' / 'emblem.png')


if __name__ == '__main__':
    build()
