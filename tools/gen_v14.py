"""v0.14: 백로가 된 고슈(설계서 20.13) — 전투 시트 대기 2칸을 그린 뒤 gen_anims 로 동작 4칸을 덧붙인다.

원작 7장(옛길 늪): 고슈는 목이 짧은 회색 백로가 된다. 목의 뼈 · 깃털 끈(이끼 녹색 끈에 흰 뼈)이 고슈라는 표시.
격자 대신 도형으로 그리고(오른쪽을 보게) 바깥 한 칸에 외곽선을 두른 뒤, 동료처럼 왼쪽을 보게 뒤집는다.

    python tools/gen_v14.py            # img/party/gosh_egret_battle.png
    python tools/gen_v14.py preview x.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel import IMG, PALETTE as C, breathe, pad_to, save, strip  # noqa: E402
from gen_anims import darken, extend  # noqa: E402
import hd_draw  # noqa: E402

GREY = (150, 152, 156)
GREY_DARK = (104, 106, 114)
GREY_LIGHT = (196, 200, 206)
BEAK = (214, 176, 72)
LEG = (70, 66, 62)
OUT = C['O']
PATH = IMG / 'party' / 'gosh_egret_battle.png'


def outline(img):
    """그림 둘레 바깥 한 칸에 외곽선."""
    out = img.copy()
    src = img.load()
    dst = out.load()
    for y in range(img.height):
        for x in range(img.width):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < img.width and 0 <= ny < img.height and src[nx, ny][3]:
                    dst[x, y] = OUT + (255,)
                    break
    return out


def egret(s=1):
    """s=2 면 2배 캔버스에 같은 도형을 그린다(설계서 24 — 곡선이 매끈해지고 다리는 반 칸 굵기)."""
    img = Image.new('RGBA', (32 * s, 32 * s), (0, 0, 0, 0))
    d = hd_draw.Scaled(ImageDraw.Draw(img), s) if s > 1 else ImageDraw.Draw(img)
    # 꽁지 깃 · 몸통 · 날개
    d.polygon([(3, 15), (8, 11), (9, 17)], fill=GREY_DARK + (255,))
    d.ellipse([6, 9, 22, 20], fill=GREY + (255,))
    d.ellipse([9, 14, 21, 20], fill=GREY_LIGHT + (255,))
    d.ellipse([7, 10, 18, 16], fill=GREY_DARK + (255,))
    d.line([(9, 13), (16, 12)], fill=GREY + (255,))
    # 짧은 목 · 머리 · 뒷머리 깃 · 부리 · 눈
    d.rectangle([17, 6, 21, 12], fill=GREY_LIGHT + (255,))
    d.ellipse([17, 1, 24, 8], fill=GREY_LIGHT + (255,))
    d.line([(18, 3), (13, 1)], fill=GREY_DARK + (255,))
    d.line([(18, 4), (14, 4)], fill=GREY_DARK + (255,))
    d.polygon([(23, 4), (30, 5), (23, 6)], fill=BEAK + (255,))
    d.point((21, 4), fill=OUT + (255,))
    # 고슈의 표시: 목의 이끼 끈과 흰 뼈 둘
    d.line([(17, 10), (21, 9)], fill=C['F'] + (255,))
    d.point((18, 11), fill=C['W'] + (255,))
    d.point((20, 11), fill=C['W'] + (255,))
    img = outline(img)
    # 긴 다리는 외곽선 없이 가늘게(한 칸 — 2배에서는 반 칸) — 무릎이 뒤로 굽는다
    d = hd_draw.Scaled(ImageDraw.Draw(img), s) if s > 1 else ImageDraw.Draw(img)
    with hd_draw.fine(s > 1):
        d.line([(13, 21), (12, 25), (13, 30)], fill=LEG + (255,))
        d.line([(17, 21), (18, 25), (17, 30)], fill=LEG + (255,))
        d.line([(11, 31), (15, 31)], fill=LEG + (255,))
        d.line([(16, 31), (20, 31)], fill=LEG + (255,))
    return img


def build():
    # 2배 그림(설계서 24): 같은 도형을 2배 캔버스에 그린다
    s = 2
    body = ImageOps.mirror(egret(s))
    box = body.getbbox()
    body = body.crop(box)
    legs_from = 21 * s - box[1]
    save(strip([pad_to(f, 32 * s, 32 * s) for f in (body, breathe(body, legs_from))]), PATH)
    extend(PATH, 32 * s, 32 * s, -1, s)
    # 쓰러짐: 새는 눕히지 않고 다리를 접어 바닥에 주저앉힌다(몸만, 어둡게)
    sheet = Image.open(PATH).convert('RGBA')
    torso = body.crop((0, 0, body.width, legs_from))
    ko = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    ko.alpha_composite(darken(torso, 0.8), ((64 - torso.width) // 2, 64 - torso.height))
    sheet.paste((0, 0, 0, 0), (5 * 64, 0, 6 * 64, 64))
    sheet.alpha_composite(ko, (5 * 64, 0))
    save(sheet, PATH)


def preview(out, scale=6):
    sheet = Image.open(PATH).convert('RGBA')
    board = Image.new('RGBA', (sheet.width * scale, sheet.height * scale), (60, 66, 84, 255))
    board.alpha_composite(sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST))
    board.save(out)
    print(out, board.size)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 2 and sys.argv[1] == 'preview':
        preview(sys.argv[2])
    else:
        build()
