"""M7 그림(7~8장): 나루터·옛길 늪·모라 둑의 새 적과 전투 배경.

적은 오른쪽을 본다(gen_battle.py·gen_m2.py·gen_m4.py 와 같은 약속). 모두 2프레임 대기 동작 — 6칸 동작 시트는 gen_anims.py 가 덧붙인다.
격자 문자는 pixel.PALETTE · gen_m4.M4_COLORS 에 아래 M7_COLORS 를 더한 것.
  - 나루터 건달·갈고리 사공: 볕에 탄 팔, 흙빛 옷. 사공은 넓은 밀짚 삿갓에 쇠갈고리 삿대.
  - 거머리 떼·물뱀·늪 자라: 흙탕물·늪물 위의 짐승.
  - 징발병·쇠뇌병·소대장: 벨류엔의 남색 군복(켈리 로브·가브릴 코트와 같은 남색). 소대장은 군도와 말아 쥔 작전도.
  - 저울 수레: 쇠테 바퀴의 손수레에 큰 쇠 저울(대와 접시 둘). 움직이지 않는다.
배경(나루터·옛길 늪·모라 둑)은 아래쪽에서 코드로 그린다 — 대화·명령 창이 덮는 y 198 아래는 단순하게 둔다.
"""
import math
import random
import sys

from PIL import Image, ImageDraw

from gen_m4 import M4_COLORS, breathing
from gen_m4_bg import finish, gradient, shade, speckle
import hd_bg
import hd_draw
from pixel import IMG, PALETTE, grid_to_image, recolor, save, strip

M7_COLORS = {
    '*': (150, 112, 70),    # 흙빛 웃옷
    '/': (100, 74, 50),     # 짙은 갈색 조끼
    ';': (204, 152, 112),   # 볕에 탄 피부
    '<': (160, 114, 84),    # 탄 피부 그늘
    '>': (46, 38, 40),      # 거머리
    '?': (104, 80, 72),     # 거머리 윤기
    '&': (112, 116, 64),    # 올리브(물뱀·자라)
    '$': (74, 80, 46),      # 올리브 그늘
    '(': (184, 176, 124),   # 배 비늘·등딱지 가장자리
    ')': (140, 136, 98),    # 자라 살갗
    '[': (100, 98, 72),     # 자라 살갗 그늘
    '^': (66, 60, 46),      # 흙탕물
    '_': (108, 100, 76),    # 흙탕물 물결
    '|': (62, 84, 86),      # 늪물
    ',': (130, 156, 146),   # 물결 반짝임
    ':': (120, 30, 30),     # 거머리 입·작전도 끈
}
PAL = dict(PALETTE, **M4_COLORS, **M7_COLORS)
C = PAL

# ───────── 나루터 (오른쪽을 본다) ─────────

# 나루터 건달: 붉은 머리띠(뒤로 늘어진 매듭), 걷어붙인 소매에 탄 팔, 짙은 갈색 조끼, 걷어 올린 바짓단, 몽둥이.
FERRY_THUG = [
    "",
    "........OOOOO",
    ".......OHHHHHO",
    "......OHHhHHHHO",
    "...OO.O6666666O",
    "..O66OO6666666O",
    "...O6.OH;;;;;;O",
    "....O.OH;;;;E;O",
    "......OH;;;;;;;O",
    ".......OQ;;<;;O",
    "........OQQQQO..........OO",
    "......OOO;<<OOO........OwwO",
    ".....O**//////*O......OwwO",
    "....O***//////**O....OwwO",
    "...O;**///////**;O..OwwO",
    "...O;;*///////*O;;OOwwO",
    "...O;;*///////*O;;;;wO",
    "...O<;O///////O.O;;;O",
    "...O;;O///////O..OOO",
    "....OOOBBBCBBBO",
    ".....OPPPPPPPPO",
    ".....OPPPPPPPPO",
    ".....OPPPOOPPPO",
    ".....OPPPO.OPPPO",
    ".....O;;;O.O;;;O",
    ".....O;;O..O;;O",
    "....OBBBO..OBBBO",
    "....OOOOO..OOOOO",
]

# 갈고리 사공(우두머리): 넓은 밀짚 삿갓, 거뭇한 수염, 굵은 팔, 새끼줄 허리띠, 앞손에 쇠갈고리 삿대.
HOOK_BOATMAN = [
    "..........OOOOO",
    ".........O+++++O",
    "........O+++++-+O",
    "......OO+++++++--OO",
    "...OOO+++++++++++--OOO",
    ".OO+++++++++++++++++--OO",
    "O------------------------O",
    ".OOOOOOOOOOOOOOOOOOOOOOOO",
    "........OH<<<<<<O",
    "........OH;;;;E;O",
    "........OH;;;;;;;O",
    "........OQ;;<;;;QO",
    "........OQQQQQQQO",
    ".........OQQQQQO",
    "......OOOOO;<<OOOOO",
    "....OO///////////OO",
    "...O;;////////////;O",
    "..O;;;////////////;;O",
    "..O;;O////////////O;;O",
    "..O;;O////////////OO;;OOO",
    "..O;;O////////////O.O;;;;O",
    "..O<;O////////////O..O;;;;O",
    "..O;;OllllllllllllO...OOOO",
    "..O;;O/////l//////O",
    "...OOO////l//////O",
    "....OPPPPPPPPPPPPO",
    "....OPPPPPPPPPPPPO",
    "....OPPPPPOOPPPPPO",
    "....OPPPPO..OPPPPO",
    "....OPPPPO..OPPPPO",
    "....O;;;;O..O;;;;O",
    "....O;;;O...O;;;;O",
    "...OBBBBO..OBBBBBO",
    "...OOOOOO..OOOOOOO",
]

# 사공의 삿대: 위로 뾰족한 쇠끝, 옆으로 꺾여 아래로 휜 갈고리, 황동 고리, 긴 나무대.
BOAT_HOOK = [
    "..O......",
    ".OjO.....",
    ".OjO.OOO.",
    ".OjOOjjjO",
    ".OjjjOOjO",
    ".OiOO.OjO",
    ".OiO..OO.",
    ".OCO.....",
] + [".OwO"] * 30 + [".OOO"]

# 거머리 떼의 몸과 늪 자라의 등딱지·목은 아래 함수로 그린다(휘어진 몸은 격자보다 곡선이 낫다).

# 늪 자라의 머리: 작은 눈, 대롱처럼 뾰족한 코.
TURTLE_HEAD = [
    "....OOOO.....",
    "..OO))))OO...",
    ".O)))O)))(OOO",
    "O[))))))))(()O",
    "O[[[[)))((OOO.",
    ".O[[[[OOOO...",
    "..OOOO.......",
]

# 물뱀: 늪물 위에 똬리를 틀고 목을 S 자로 세웠다. 노란 눈, 붉은 혀.
WATER_SNAKE = [
    "............OOOO",
    "...........O&&&&OO",
    "..........O&&&&!&&O",
    "..........O&$&&&&&&O..:",
    "...........O$$(((((O::",
    "............OO((((O...:",
    "............O&&OOO",
    "...........O&&$O",
    "..........O&&$O",
    "..........O&&$O",
    "...........O&&$O",
    "............O&&$O",
    ".............O&&$O",
    ".............O&&$O",
    "............O&&$$O",
    "..........OO&&$$O",
    "....OOOOOO&&&$$O",
    "..OO&&&&&&&&&$OO",
    ".O&&$$$$$$$$&&&OOO",
    "O&$OOOOOOOOOO$$&&&O",
    "O&$O((((((((O&$$&&O",
    ".O$$&&&&&&&&&&&$$O.",
    "..OO$$$$$$$$$$$OO..",
    "....OOOOOOOOOOO....",
]

# ───────── 벨류엔 징발대 (남색 군복, 오른쪽을 본다) ─────────

# 징발병: 남색 챙모자에 황동 단추, 남색 군복, 은색 깃, 뒷손에 작은 둥근 방패, 앞손에 세운 창.
LEVY_SOLDIER = [
    "..................O",
    ".................OjO",
    "................OjjjO",
    "................OjjjO",
    ".................OjO",
    "......OOOOO......OCO",
    ".....ONNNNNO.....OwO",
    "....ONNNNCNNO....OwO",
    "....OnnnnnnnnOO..OwO",
    "....OHSSSSSSOOOO.OwO",
    "....OHSSSSSESO...OwO",
    "....OHSSSSSSSSO..OwO",
    ".....OHSSSsSSO...OwO",
    "......OOsssssO...OwO",
    "......OMMMMMMO...OwO",
    "...OOOONNNNNNNOO.OwO",
    "..OwwwwONNNNNNNNOOwO",
    ".OwiCiwONNNNNNNNNSSO",
    ".OwCCCwONNNNNNNNNSSO",
    ".OwiCiwONNNNNNnnnOwO",
    "..OwwwwONNNNNNNNNOwO",
    "...OOOOBBBBBCBBBBOwO",
    "....OnNNNNNNNNNNNOwO",
    "....OnNNNNNNNNNNNOwO",
    "....OnNNNOOOnNNNNOwO",
    ".....OnnO..OnnnO.OwO",
    ".....OnnO..OnnnO.OwO",
    ".....OBBO..OBBBO.OwO",
    "....OBBBO.OBBBBO.OwO",
    "....OOOOO.OOOOOO.OOO",
]

# 징발 쇠뇌병: 같은 모자·군복, 등에 화살통, 두 손으로 쇠뇌를 앞으로 겨눈다.
LEVY_CROSSBOW = [
    "......OOOOO",
    ".....ONNNNNO",
    "....ONNNNCNNO",
    "....OnnnnnnnnOO",
    "....OHSSSSSSOOOO",
    "....OHSSSSSESO",
    ".O.OOHSSSSSSSSO",
    "OzOzO.OHSSSsSSO",
    "OzOzO..OOsssssO",
    "OBBBO..OMMMMMMO",
    "OBBBOOONNNNNNNOO.........O",
    "OBBBONNNNNNNNNNNO.......OiO",
    "OBBBONNNNNNNNNNNNO......OiO",
    "OBBBONNNNNNNNNNSSOOOOOOOOiOOO",
    "OBBBONNNNNNNNNNSSwwwwwwwwizzjO",
    "OBBBONNNNNNNNNNNOOOSSOOOOiOOO",
    ".OOOONNNNNNNNNNO..OSSO..OiO",
    "....OBBBBBBBBCBBBO......OiO",
    "....OnNNNNNNNNNNNO.......O",
    "....OnNNNNNNNNNNNO",
    "....OnNNNOOOnNNNNO",
    ".....OnnO..OnnnO",
    ".....OnnO..OnnnO",
    ".....OBBO..OBBBO",
    "....OBBBO.OBBBBO",
    "....OOOOO.OOOOOO",
]

# 징발대 소대장: 은줄 두른 챙 높은 모자, 콧수염, 은 견장, 무릎까지 오는 남색 외투, 앞손에 휜 군도, 뒷손에 말아 쥔 작전도.
LEVY_CAPTAIN = [
    "........OOOOOO",
    ".......ONNNNNNO",
    "......ONNNNNNNNO",
    "......OMMMMMCMMO",
    "......OnnnnnnnnnOOO",
    "......OHSSSSSSSOOOOO",
    "......OHSSSSSSESO",
    "......OHSSSSSSSSSO",
    "......OHSSSS%%%SO",
    ".......OSSSsssSO",
    "........OOsssOO",
    "......OOOMMNMMOOO",
    "....OOMMNNNNNNNMMOO",
    "...OMMMNNNNLNNNNNMMO",
    "...ONNNNNNNLNNNNNNNO",
    "..ONNNONNNNLNNNNNONNO",
    "..ONNNONNNNLNNNNNOONNO",
    "..ONNNONNNNLNNNNNO.ONNO",
    "..ONNNONNNNLNNNNNO..OSSOO",
    "..OMMMONNNNLNNNNNO..OSSjjO",
    "..OSSSOBBBBCBBBBBO...OOOjjO",
    "..OSSSONNNNLNNNNNO......OjjO",
    "..OOOOONNNNLNNNNNO.......OjjO",
    "...ONNNNNNNLNNNNNO........OjjO",
    "...ONNNNNNNLNNNNNNO........OjO",
    "...ONNNNNNNLNNNNNNO.........OO",
    "...OnNNNNNNLNNNNNNO",
    "...OnNNNNNNLNNNNNNO",
    "...OnNNNNNNLNNNNNNO",
    "...OnNNNNNOONNNNNNO",
    "...OOOOOOO..OOOOOO",
    ".....OnnO...OnnO",
    ".....OnnO...OnnO",
    ".....OBBO...OBBO",
    "....OBBBO..OBBBO",
    "....OOOOO..OOOOO",
]

# 말아 쥔 작전도: 누런 종이 두루마리, 붉은 끈. 뒷손(왼쪽)에 쥐고 있다.
CAPTAIN_MAP = [
    ".OOOO",
    "O##=#O",
    "O#~##O",
    "O::::O",
    "O##~#O",
    "O#=##O",
    "O#~##O",
    "O##=#O",
    ".OOOO",
]

# ───────── 저울 수레 (움직이지 않는다) ─────────

# 쇠 저울: 가운데 기둥, 황동 굴대, 가로 대, 사슬에 매단 접시 둘.
SCALE_TOP = [
    "...................OOO...................",
    "..................OCCCO..................",
    ".OOOOOOOOOOOOOOOOOOCjCOOOOOOOOOOOOOOOOOO.",
    "OjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjO",
    "OiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiO",
    ".OOOOOOOOOOOOOOOOOOiiiOOOOOOOOOOOOOOOOOO.",
    "..OIO..............OiIO.............OIO..",
]
SCALE_PAN = [
    "...O...",
    "..OIO..",
    ".O.I.O.",
    ".O.I.O.",
    "O..I..O",
    "OOOOOOOOO",
    "OjjjjjjjO",
    ".OiiiiiO.",
    "..OOOOO..",
]
SCALE_POST = ["OiIO"] * 12

CART_BOX = [
    "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
    "OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO",
    "O@@@@@@@i@@@@@@@@@@@@@@@@@@i@@@@@@@O",
    "OwwwwwwwiwwwwwwwwwwwwwwwwwwiwwwwwwwO",
    "O@@@@@@@i@@@@@@@@@@@@@@@@@@i@@@@@@@O",
    "OwwwwwwwiwwwwwwwwwwwwwwwwwwiwwwwwwwO",
    "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
]
CART_HANDLE = [
    "OOO.......",
    "OwwOO.....",
    ".OwwwOO...",
    "..OOwwwOO.",
    "....OOwwwO",
    "......OOOO",
]


# ───────── 조립 ─────────


def sprite(rows, name, colors=None):
    img = grid_to_image(rows, name, PAL)
    return recolor(img, colors) if colors else img


def put(base, rows, name, xy):
    base.alpha_composite(sprite(rows, name), xy)
    return base


def outlined(img, color=C['O']):
    """불투명한 칸 둘레 바깥 한 칸에 외곽선."""
    out = Image.new('RGBA', img.size, (0, 0, 0, 0))
    src, dst = img.load(), out.load()
    for y in range(img.height):
        for x in range(img.width):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < img.width and 0 <= ny < img.height and src[nx, ny][3]:
                    dst[x, y] = color + (255,)
                    break
    out.alpha_composite(img)
    return out


def dot(img, x, y, ch):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), C[ch] + (255,))


def puddle(w, h, water='^', ripple='_', rnd=None):
    """흙탕물 웅덩이(납작한 타원)와 물결."""
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    cx, cy, rx, ry = (w - 1) / 2, (h - 1) / 2, (w - 2) / 2, (h - 2) / 2
    for y in range(h):
        for x in range(w):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                dot(img, x, y, water)
    rnd = rnd or random.Random(1)
    for _ in range(w // 5):
        x, y = rnd.randrange(3, w - 6), rnd.randrange(1, h - 1)
        for k in range(rnd.randint(2, 4)):
            if img.getpixel((x + k, y))[3]:
                dot(img, x + k, y, ripple)
    return outlined(img)


def worm(img, pts, head=True, fat=1.6):
    """거머리 한 마리: 점들을 잇는 몸, 가운데가 굵고 두 끝이 가늘다. 위 가장자리에 윤기, 머리 끝(마지막 점)에 붉은 빨판."""
    segs = list(zip(pts, pts[1:]))
    lens = [math.dist(a, b) for a, b in segs]
    total = sum(lens)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    mask = set()
    for y in range(img.height):
        for x in range(img.width):
            best, best_t, run = 9.0, 0.0, 0.0
            for (a, b), ln in zip(segs, lens):
                vx, vy = b[0] - a[0], b[1] - a[1]
                k = max(0.0, min(1.0, ((x - a[0]) * vx + (y - a[1]) * vy) / max(1e-6, ln * ln)))
                dd = math.hypot(x - a[0] - vx * k, y - a[1] - vy * k)
                if dd < best:
                    best, best_t = dd, (run + ln * k) / total
                run += ln
            if best <= 0.55 + (fat - 0.55) * math.sin(math.pi * best_t):
                mask.add((x, y))
    for x, y in mask:
        dot(layer, x, y, '?' if (x, y - 1) not in mask else '>')
    if head:
        dot(layer, round(pts[-1][0]), round(pts[-1][1]), ':')
    img.alpha_composite(outlined(layer))


def leech_swarm():
    """거머리 떼: 흙탕물 웅덩이에서 몸을 고리처럼 휘거나 머리를 쳐든 검은 거머리들."""
    img = Image.new('RGBA', (32, 16), (0, 0, 0, 0))
    img.alpha_composite(puddle(32, 7, rnd=random.Random(4)), (0, 9))
    worm(img, [(2, 12.5), (2, 8), (4, 5.5), (7, 5.5), (9, 8), (9.5, 12.5)], fat=1.4)
    worm(img, [(13, 12.5), (13.5, 8), (15, 4.5), (17.5, 2.5), (19.5, 3)], fat=1.5)
    worm(img, [(21, 12.5), (21.5, 9), (24, 7), (27, 7.5), (29, 10), (29.5, 12.5)], fat=1.4)
    worm(img, [(5, 14), (8, 13.5), (11, 14.5)], fat=1.0)
    return img


def water_snake():
    """물뱀: 늪물 웅덩이 위에 똬리를 틀었다."""
    img = Image.new('RGBA', (28, 30), (0, 0, 0, 0))
    img.alpha_composite(puddle(28, 7, water='|', ripple=',', rnd=random.Random(6)), (0, 23))
    img.alpha_composite(sprite(WATER_SNAKE, 'water_snake'), (4, 2))
    return img


def ellipse_fill(img, cx, cy, rx, ry, ch, top_only=False):
    for y in range(img.height):
        for x in range(img.width):
            if top_only and y > cy:
                continue
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                dot(img, x, y, ch)


def swamp_turtle():
    """늪 자라(우두머리): 이끼가 조금 앉은 납작한 가죽 등딱지, 앞으로 길게 뺀 목과 대롱 같은 코, 물갈퀴 발."""
    w, h = 50, 24
    rnd = random.Random(9)
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    img.alpha_composite(puddle(48, 7, rnd=random.Random(3)), (0, 17))
    # 다리(뒤 다리·앞 다리): 물갈퀴
    legs = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for x0 in (6, 25):
        for y in range(14, 19):
            for x in range(x0 + (y - 14) // 2, x0 + 5 + (y - 14) // 2):
                dot(legs, x, y, ')' if x < x0 + 3 + (y - 14) // 2 else '[')
        for k in range(3):
            dot(legs, x0 + 3 + k * 2, 19, ')')
    img.alpha_composite(outlined(legs))
    # 목: 등딱지 앞에서 오른쪽 위로 굽어 뻗는다
    neck = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for k in range(12):
        x = 30 + k
        y = 13 - round(6 * math.sin(k / 11 * math.pi / 2))
        for dy in range(-1, 2):
            dot(neck, x, y + dy, '[' if dy == 1 else ')')
    img.alpha_composite(outlined(neck))
    img.alpha_composite(sprite(TURTLE_HEAD, 'turtle_head'), (36, 2))
    # 등딱지: 납작한 반타원. 가장자리는 옅은 가죽 테, 잔 얼룩 몇, 이끼 몇 줌
    shell = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ellipse_fill(shell, 18, 14.5, 16.5, 9, '&', top_only=True)
    for x in range(2, 35):
        dot(shell, x, 14, '(')
        dot(shell, x, 15, '[')
    for x in range(2, 35):
        for y in range(4, 14):
            if not shell.getpixel((x, y))[3]:
                continue
            if not shell.getpixel((x, y - 1))[3] or not shell.getpixel((x - 1, y))[3] or not shell.getpixel((x + 1, y))[3]:
                dot(shell, x, y, '(')
            elif y >= 12:
                dot(shell, x, y, '$')
    for x, y in ((12, 7), (16, 6), (21, 6), (25, 8), (9, 10), (14, 10), (19, 9), (24, 11), (29, 10), (6, 12)):
        dot(shell, x, y, '$')
    for cx, cy, n in ((11, 8, 7), (20, 7, 9), (28, 11, 5)):
        for _ in range(n):
            x, y = cx + rnd.randint(-2, 2), cy + rnd.randint(-1, 1)
            if shell.getpixel((x, y))[3]:
                dot(shell, x, y, rnd.choice('FFJ'))
    img.alpha_composite(outlined(shell))
    return img


def boatman():
    img = sprite(HOOK_BOATMAN, 'hook_boatman')
    canvas = Image.new('RGBA', (34, img.height + 4), (0, 0, 0, 0))
    canvas.alpha_composite(sprite(BOAT_HOOK, 'boat_hook'), (23, 0))
    canvas.alpha_composite(img, (0, 4))
    # 앞손이 삿대를 쥔다(나무대 위로 손을 다시 얹는다)
    for x, y in ((23, 24), (24, 24), (25, 24), (23, 25), (24, 25)):
        dot(canvas, x, y, ';')
    return canvas


def captain():
    img = sprite(LEVY_CAPTAIN, 'levy_captain')
    return put(img, CAPTAIN_MAP, 'captain_map', (1, 17))


def iron_wheel(r):
    """쇠테 바퀴: 바깥 쇠테, 나무 살 여섯, 쇠 바퀴통."""
    size = 2 * r + 1
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    for y in range(size):
        for x in range(size):
            dx, dy = x - r, y - r
            d = math.hypot(dx, dy)
            ch = None
            if d > r + 0.5:
                continue
            if d > r - 0.5:
                ch = 'O'
            elif d > r - 1.5:
                ch = 'j' if dy < 0 else 'i'
            elif d > r - 2.5:
                ch = 'w'
            elif d > r - 3.2:
                ch = 'O'
            elif d <= 1.3:
                ch = 'j'
            elif d <= 2.2:
                ch = 'O'
            else:
                a = math.degrees(math.atan2(dy, dx)) % 60
                if min(a, 60 - a) < 9:
                    ch = '@'
            if ch:
                dot(img, x, y, ch)
    return img


def scale_cart(pan_drop=0):
    """저울 수레 한 칸(46×38): pan_drop 만큼 접시가 내려간다(둘째 프레임에서 사슬이 살짝 흔들린다)."""
    img = Image.new('RGBA', (46, 38), (0, 0, 0, 0))
    put(img, CART_HANDLE, 'cart_handle', (0, 22))
    put(img, SCALE_POST, 'scale_post', (21, 11))
    put(img, SCALE_TOP, 'scale_top', (2, 4))
    for px in (1, 34):
        put(img, SCALE_PAN, 'scale_pan', (px, 10 + pan_drop))
    put(img, CART_BOX, 'cart_box', (6, 22))
    img.alpha_composite(iron_wheel(7), (16, 23))
    return img


SPRITES = [
    # (키, 파일, 프레임 폭, 높이)
    ('enemy.ferry_thug', 'enemy/ferry_thug.png', 32, 32),
    ('enemy.hook_boatman', 'enemy/hook_boatman.png', 40, 40),
    ('enemy.leech_swarm', 'enemy/leech_swarm.png', 32, 16),
    ('enemy.water_snake', 'enemy/water_snake.png', 28, 30),
    ('enemy.swamp_turtle', 'enemy/swamp_turtle.png', 50, 24),
    ('enemy.levy_soldier', 'enemy/levy_soldier.png', 32, 32),
    ('enemy.levy_crossbow', 'enemy/levy_crossbow.png', 32, 32),
    ('enemy.levy_captain', 'enemy/levy_captain.png', 40, 40),
    ('enemy.scale_cart', 'enemy/scale_cart.png', 46, 38),
]


def make_sheets():
    return {
        'enemy.ferry_thug': breathing(sprite(FERRY_THUG, 'ferry_thug'), 32, 32, 20),
        'enemy.hook_boatman': breathing(boatman(), 40, 40, 30),
        'enemy.leech_swarm': breathing(leech_swarm(), 32, 16, 11),
        'enemy.water_snake': breathing(water_snake(), 28, 30, 24),
        'enemy.swamp_turtle': breathing(swamp_turtle(), 50, 24, 15),
        'enemy.levy_soldier': breathing(sprite(LEVY_SOLDIER, 'levy_soldier'), 32, 32, 24),
        'enemy.levy_crossbow': breathing(sprite(LEVY_CROSSBOW, 'levy_crossbow'), 32, 32, 21),
        'enemy.levy_captain': breathing(captain(), 40, 40, 31),
        'enemy.scale_cart': strip([scale_cart(), scale_cart(1)]),
    }


def preview(sheets, scale=4, frame=0):
    """새 스프라이트의 한 프레임씩을 어두운 바탕에 늘어놓은 확인용 그림(맨 앞은 견줄 탈영병)."""
    ref = Image.open(IMG / 'enemy' / 'marauder.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST)
    cells = [ref] + [sheets[key].crop((frame * w, 0, frame * w + w, h)) for key, _, w, h in SPRITES]
    row_w = 240
    x, y, line_h = 4, 4, 0
    placed = []
    for cell in cells:
        if x + cell.width > row_w:
            x, y = 4, y + line_h + 4
            line_h = 0
        placed.append((cell, x, y))
        x += cell.width + 4
        line_h = max(line_h, cell.height)
    sheet = Image.new('RGBA', (row_w, y + line_h + 4), (30, 34, 50, 255))
    for cell, cx, cy in placed:
        sheet.alpha_composite(cell, (cx, cy))
    return sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST)


def build_sprites():
    sheets = make_sheets()
    for key, path, w, h in SPRITES:
        sheet = sheets[key]
        assert sheet.size == (w * 2, h), (key, sheet.size)
        save(sheet, IMG / path)
    save(preview(sheets), IMG / 'concept' / 'm7_sprites_x4.png')
    return sheets


# ───────── 전투 배경 ─────────

W, H = 480, 270


def overlay(img, draw_fn):
    """반투명 칠(안개·빛)을 한 겹 얹는다."""
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    draw_fn(hd_draw.draw(over))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))


def mist_band(img, y0, y1, color, alpha, rnd, blobs=20):
    def draw(od):
        for _ in range(blobs):
            x, y = rnd.randrange(-40, W + 40), rnd.randrange(y0, y1)
            w, h = rnd.randint(50, 140), rnd.randint(4, 10)
            od.ellipse([x - w, y - h, x + w, y + h], fill=color + (alpha,))
    overlay(img, draw)


def reeds(d, x, base, h, rnd, lean=2, colors=((96, 112, 66), (122, 130, 76), (78, 92, 56)), n=7, heads=True):
    """갈대 한 무더기: 바람 쪽(오른쪽)으로 휜 잎, 몇 개는 부들 이삭."""
    for _ in range(n):
        bx = x + rnd.randint(-5, 5)
        hh = h * rnd.uniform(0.6, 1.0)
        tip = (bx + lean * hh / 10 + rnd.uniform(-1, 2), base - hh)
        mid = (bx + lean * hh / 30, base - hh / 2)
        c = rnd.choice(colors)
        d.line([(bx, base), mid, tip], fill=c)
        if hd_draw.current() > 1 and not hd_draw.is_fine():
            # 2배: 잎 한쪽에 반 칸 빛줄(잎이 둥글게 보인다)
            with hd_draw.fine():
                d.line([(bx - 0.5, base), (mid[0] - 0.5, mid[1]), (tip[0] - 0.5, tip[1] + 0.5)], fill=shade(c, 1.22))
        if heads and rnd.random() < 0.3:
            d.rectangle([tip[0] - 1, tip[1], tip[0], tip[1] + 3], fill=(110, 78, 50))


def far_trees(d, y_base, color, rnd, step=(6, 14), height=(6, 16), x0=0, x1=W):
    """먼 숲 띠: 둥근 나무 머리를 겹쳐 잇는다."""
    x = x0 - 10
    while x < x1 + 10:
        r = rnd.randint(*step)
        top = y_base - rnd.randint(*height)
        d.ellipse([x - r, top, x + r, y_base + r], fill=color)
        x += r + rnd.randint(0, r)


def ripples(d, y0, y1, colors, n, rnd, length=(4, 16)):
    for _ in range(n):
        y = rnd.randint(y0, y1)
        t = (y - y0) / max(1, y1 - y0)
        x = rnd.randint(-10, W)
        ln = round(length[0] + (length[1] - length[0]) * t * rnd.random())
        d.line([(x, y), (x + ln, y)], fill=rnd.choice(colors))


def egret(d, x, y, s=1, face=1):
    """목 짧은 해오라기(멀리 서 있다): 흰 몸, 움츠린 목, 노란 부리, 가는 다리."""
    white, shadow = (226, 228, 220), (176, 182, 180)
    d.ellipse([x - 3 * s, y - 2 * s, x + 3 * s, y + 1 * s], fill=white)
    d.line([(x - 3 * s, y), (x + 2 * s, y + 1 * s)], fill=shadow)
    hx = x + face * 3 * s
    d.rectangle([hx - s, y - 3 * s, hx + s - 1, y - s], fill=white)
    d.line([(hx + face * s, y - 2 * s), (hx + face * 3 * s, y - 2 * s)], fill=(210, 176, 70))
    for lx in (x - 1, x + 1):
        d.line([(lx, y + 1 * s), (lx, y + 4 * s)], fill=(60, 60, 56))


def pole(d, x, top, base, color, w=3):
    d.rectangle([x, top, x + w, base], fill=color)
    d.line([(x + w, top), (x + w, base)], fill=shade(color, 0.7))
    d.line([(x, top), (x + w, top)], fill=shade(color, 1.15))


def ferry(seed=37):
    """나루터: 바람 부는 아침 강. 안개 낀 건너편 둑, 강으로 뻗은 나무 잔교, 매어 둔 너벅선, 건너는 밧줄, 갈대."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    gradient(d, 0, 66, (118, 134, 148), (206, 206, 192), steps=8)
    for _ in range(9):
        y, x = rnd.randint(6, 48), rnd.randint(-60, W)
        d.line([(x, y), (x + rnd.randint(40, 120), y - rnd.randint(0, 3))], fill=(214, 216, 212))
    # 건너편 둑(안개에 잠긴 숲)
    far_trees(d, 60, (156, 166, 162), rnd, step=(8, 16), height=(2, 10))
    far_trees(d, 64, (138, 150, 144), rnd, step=(6, 12), height=(0, 6))
    d.rectangle([0, 64, W, 67], fill=(124, 134, 126))
    # 강
    gradient(d, 67, 116, (150, 166, 168), (90, 112, 118), steps=6)
    ripples(d, 68, 114, ((176, 192, 190), (124, 144, 148), (82, 102, 108)), 150, rnd, length=(3, 22))
    hd_bg.glints(img, (0, 68, W, 114), ((190, 204, 202), (134, 152, 156), (98, 118, 124), (220, 228, 224)), 600, 374, length=(1.5, 8))
    hd_bg.leaves(img, (0, 48, W, 66), ((170, 178, 172), (126, 140, 134), (146, 158, 152)), 1200, 375)
    hd_bg.wisps(img, (-40, 4, W, 52), ((222, 222, 216), (190, 196, 196)), 50, 376, length=(16, 50))
    # 강을 건너는 밧줄과 기둥
    d.line([(W, 52), (300, 99)], fill=(70, 60, 50))
    pole(d, 456, 40, 68, (96, 80, 62), w=2)
    # 매어 둔 너벅선(잔교 오른쪽)
    bx0, bx1, by = 282, 392, 92
    d.polygon([(bx0, by - 8), (bx1, by - 8), (bx1 - 8, by + 2), (bx0 + 6, by + 2)], fill=(84, 62, 44))
    d.line([(bx0, by - 8), (bx1, by - 8)], fill=(132, 100, 68), width=2)
    for x in range(bx0 + 10, bx1 - 4, 9):
        d.line([(x, by - 7), (x - 1, by + 1)], fill=(66, 48, 34))
    d.rectangle([bx0 + 14, by - 12, bx1 - 20, by - 9], fill=(118, 90, 62))
    d.line([(bx0 + 20, by - 15), (bx1 - 8, by - 19)], fill=(140, 110, 74), width=2)
    for x in (bx0 + 30, bx0 + 70):
        crate_top = by - 18
        d.rectangle([x, crate_top, x + 10, by - 12], fill=(140, 104, 66), outline=(70, 50, 34))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            for k in range(1, 4):
                fd.line([(bx0 + 3 + k, by - 7 + k * 2.2), (bx1 - 3 - k * 2, by - 7 + k * 2.2)], fill=(104, 78, 54))
            for x in (bx0 + 30, bx0 + 70):
                fd.line([(x + 1, by - 15), (x + 9, by - 15)], fill=(96, 70, 46))
                fd.line([(x + 1, by - 17), (x + 9, by - 17)], fill=(176, 136, 90))
            fd.line([(bx0 + 20, by - 15.5), (bx1 - 8, by - 19.5)], fill=(176, 140, 96))
    d.line([(bx0 + 4, by + 4), (bx1 - 10, by + 4)], fill=(76, 94, 100))
    d.line([(bx0, by - 6), (300, by + 6)], fill=(70, 60, 50))
    # 나무 잔교: 기슭에서 강 쪽(위)으로 좁아지며 뻗는다(앞 판자일수록 두껍다)
    near_y, far_y, n = 122, 80, 13

    def span(y):
        t = (near_y - y) / (near_y - far_y)
        return 250 + 6 * t - (24 - 10 * t), 250 + 6 * t + (24 - 10 * t)

    edges = [round(far_y + (near_y - far_y) * (k / n) ** 1.5) for k in range(n + 1)]
    boards = []
    for k, (y0, y1) in enumerate(zip(edges, edges[1:])):
        tone = rnd.choice(((132, 102, 70), (122, 94, 64), (140, 108, 74)))
        for y in range(y0, y1 + 1):
            a, b = span(y)
            d.line([(a, y), (b, y)], fill=tone)
        a, b = span(y0)
        d.line([(a, y0), (b, y0)], fill=(84, 62, 44))
        boards.append((y0, y1, tone))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(371)
            for y0, y1, tone in boards:
                a, b = span(y0 + 1)
                fd.line([(a + 1, y0 + 1), (b - 1, y0 + 1)], fill=shade(tone, 1.14))
                for _ in range(max(1, (y1 - y0))):
                    gy = r.uniform(y0 + 1.5, y1 + 0.5)
                    ga, gb = span(gy)
                    gx = r.uniform(ga + 2, gb - 8)
                    fd.line([(gx, gy), (gx + r.uniform(3, 9), gy)], fill=shade(tone, r.choice((0.84, 0.9))))
                for px in (a + 2, b - 2):
                    fd.point((px, (y0 + y1) / 2 + 0.5), fill=(70, 66, 64))
    for y in range(far_y, near_y + 1):
        a, b = span(y)
        d.point((round(a), y), fill=(72, 52, 36))
        d.point((round(b), y), fill=(72, 52, 36))
    a, b = span(far_y)
    d.line([(a, far_y), (a, far_y + 8)], fill=(60, 46, 34), width=2)
    d.line([(b, far_y), (b, far_y + 8)], fill=(60, 46, 34), width=2)
    for t in (0.0, 0.4, 1.0):
        y = round(near_y - (near_y - far_y) * t)
        a, b = span(y)
        for px in (round(a) - 2, round(b) + 1):
            pole(d, px, y - 9 + round(4 * t), y + 2, (86, 66, 46), w=2)
    # 기슭
    d.polygon([(0, 112), (180, 116), (330, 118), (W, 110), (W, H), (0, H)], fill=(118, 104, 80))
    gradient(d, 120, H, (118, 104, 80), (148, 130, 98), steps=6)
    d.line([(0, 112), (180, 116), (330, 118), (W, 110)], fill=(84, 76, 62), width=2)
    d.line([(0, 115), (180, 119), (330, 121), (W, 113)], fill=(146, 134, 106))
    gradient(d, 116, 128, (96, 88, 70), (112, 100, 78), steps=3)
    speckle(img, (0, 124, W, H), (140, 124, 94), (-22, -12, 10, 18), 1400, rnd)
    for _ in range(60):
        x, y = rnd.randint(0, W), rnd.randint(130, H)
        if 150 < x < 330 and y < 200:
            continue
        for k in range(rnd.randint(2, 4)):
            d.line([(x + k, y), (x + k + 2, y - rnd.randint(2, 5))], fill=rnd.choice(((104, 118, 66), (122, 130, 74))))
    for _ in range(26):
        x, y = rnd.randint(0, W), rnd.randint(126, H - 6)
        r = 1 + (y - 120) // 50
        d.ellipse([x - r - 1, y - r, x + r + 1, y + r], fill=(160, 150, 130), outline=(96, 86, 70))
        hd_bg.rim(img, [(x - r, y - r + 0.5), (x + r * 0.3, y - r + 0.5)], (196, 188, 168), dy=0)
    hd_bg.tufts(img, (0, 126, W, H), ((104, 118, 66), (122, 130, 74), (90, 104, 60)), 70, 372, h=(2, 6), avoid=(150, 124, 340, 200))
    hd_bg.dots(img, (0, 124, W, H), ((160, 146, 114), (112, 98, 74), (176, 164, 136)), 1600, 373)
    # 잔교 밑동의 매는 말뚝과 감은 밧줄
    pole(d, 216, 108, 128, (90, 70, 50), w=4)
    d.ellipse([206, 124, 224, 132], outline=(150, 128, 90), width=2)
    # 갈대(양 가장자리, 바람에 휜다)
    for _ in range(18):
        reeds(d, rnd.randint(0, 120), rnd.randint(104, 126), rnd.randint(14, 30), rnd, lean=4)
    for _ in range(14):
        reeds(d, rnd.randint(400, W), rnd.randint(100, 124), rnd.randint(14, 30), rnd, lean=4)
    for _ in range(10):
        reeds(d, rnd.choice((rnd.randint(0, 50), rnd.randint(440, W))), rnd.randint(150, 200), rnd.randint(18, 34), rnd, lean=5)
    mist_band(img, 54, 78, (226, 230, 226), 46, rnd, blobs=22)
    return finish(img)


def oldroad(seed=41):
    """옛길 늪: 흐린 하늘, 마른 나무가 선 먼 늪, 물에 반쯤 잠긴 옛 포석길, 사초 둔덕과 갈대, 멀리 목 짧은 해오라기 몇."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 82
    gradient(d, 0, hz, (66, 78, 78), (156, 162, 146), steps=8)
    far_trees(d, hz - 2, (92, 106, 96), rnd, step=(5, 11), height=(2, 12))
    hd_bg.wisps(img, (-40, 6, W, hz - 20), ((128, 136, 128), (96, 106, 100)), 60, 381, length=(14, 44))
    hd_bg.leaves(img, (0, hz - 14, W, hz), ((80, 94, 86), (104, 118, 106), (72, 84, 78)), 1200, 382)
    # 마른 나무
    for x in (52, 140, 338, 430):
        x += rnd.randint(-10, 10)
        top = rnd.randint(28, 48)
        d.line([(x, hz + 2), (x + 1, top)], fill=(64, 70, 64), width=3)
        hd_bg.twigs(img, x + 1, top, 4, (64, 70, 64), 383 + x, reach=(4, 9))
        for _ in range(4):
            by = rnd.randint(top, hz - 16)
            side = rnd.choice((-1, 1))
            tx, ty = x + side * rnd.randint(6, 14), by - rnd.randint(4, 10)
            d.line([(x, by), (tx, ty)], fill=(64, 70, 64))
            hd_bg.twigs(img, tx, ty, 3, (64, 70, 64), 384 + x + by, reach=(2, 5))
    # 늪물
    gradient(d, hz, H, (96, 110, 102), (40, 54, 50), steps=7)
    ripples(d, hz + 2, H, ((132, 146, 134), (70, 84, 78), (56, 70, 64)), 160, rnd, length=(4, 20))
    hd_bg.glints(img, (0, hz + 2, W, H), ((140, 154, 142), (76, 90, 84), (112, 126, 116)), 500, 385, length=(1.5, 8))
    # 사초 둔덕
    for _ in range(14):
        x, y = rnd.randint(0, W), rnd.randint(hz + 6, hz + 40)
        r = 6 + (y - hz) // 4
        d.ellipse([x - r, y - r // 3, x + r, y + r // 3], fill=(70, 82, 54))
        reeds(d, x, y, 6 + (y - hz) // 3, rnd, lean=1, n=5, heads=False, colors=((104, 116, 66), (86, 98, 58), (128, 128, 74)))
    # 해오라기(멀리)
    for x, y, f in ((318, hz + 8, -1), (346, hz + 11, 1), (420, hz + 6, -1), (98, hz + 9, 1)):
        d.line([(x - 4, y + 5), (x + 4, y + 5)], fill=(150, 160, 150))
        egret(d, x, y, 1, f)
    # 반쯤 잠긴 옛 포석길: 멀리서 앞으로 넓어진다
    road = [(200, hz + 4), (262, hz + 4), (430, H), (40, H)]
    d.polygon(road, fill=(78, 86, 74))
    stones = []
    y = hz + 5
    while y < H:
        t = (y - hz) / (H - hz)
        x0, x1 = 200 - 160 * t, 262 + 168 * t
        h = max(2, round(2 + 12 * t))
        sw = 6 + 26 * t
        x = x0 - rnd.uniform(0, sw)
        while x < x1:
            w = sw * rnd.uniform(0.6, 1.3)
            a, b = max(x0, x + 1), min(x1, x + w - 1)
            if b - a > 1 and rnd.random() < 0.9:
                wet = rnd.random() < 0.45 + 0.15 * math.sin(x / 37 + y / 13)
                base = (70, 84, 76) if wet else (116, 116, 98)
                c = shade(base, rnd.choice((0.9, 0.96, 1.02, 1.08)))
                top_y = y + rnd.choice((0, 0, 1))
                d.rectangle([a, top_y, b, y + h - 1], fill=c)
                stones.append((a, top_y, b, y + h - 1, c, wet))
                if not wet:
                    d.line([(a, top_y), (b, top_y)], fill=shade(c, 1.12))
                    if rnd.random() < 0.4:
                        d.point((rnd.uniform(a, b), y + h - 2), fill=(92, 112, 70))
            x += w
        y += h + 1
    # 길 위를 덮은 물: 가장자리와 몇 군데 웅덩이
    overlay(img, lambda od: [od.ellipse([x - w, y - w // 5, x + w, y + w // 5], fill=(50, 66, 62, 170))
                              for x, y, w in ((150, 150, 44), (330, 172, 56), (236, 122, 30), (196, 104, 18), (120, 214, 70),
                                              (380, 236, 80), (260, 196, 40))])
    d = hd_draw.draw(img)
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(386)
            for a, ty, b, by, c, wet in stones:
                if by - ty < 2:
                    continue
                fd.line([(a, by + 0.5), (b + 0.5, by + 0.5)], fill=shade(c, 0.7))
                fd.line([(b + 0.5, ty), (b + 0.5, by + 0.5)], fill=shade(c, 0.78))
                if wet:
                    fd.line([(a + 1, ty + 1), (a + (b - a) * 0.4, ty + 1)], fill=shade(c, 1.3))
                elif r.random() < 0.3:
                    fd.point((r.uniform(a, b), r.uniform(ty + 1, by)), fill=(96, 118, 74))
    for side in (-1, 1):
        for k in range(30):
            t = k / 29
            y = hz + 4 + (H - hz - 4) * t
            x = (200 - 160 * t) if side < 0 else (262 + 168 * t)
            d.line([(x - 4, y), (x + 4, y)], fill=(62, 76, 70))
    # 갈대(가장자리)
    for _ in range(26):
        x = rnd.choice((rnd.randint(0, 70), rnd.randint(410, W)))
        reeds(d, x, rnd.randint(hz + 30, 200), rnd.randint(16, 36), rnd, lean=1)
    mist_band(img, hz - 14, hz + 16, (200, 210, 200), 40, rnd, blobs=24)
    return finish(img)


def stilt_house(d, x, base, w, h, rnd, burnt=False):
    """먼 장대 집: 물 위 기둥, 마루, 초가 지붕. burnt 면 그을린 기둥만 남았다."""
    wood = (70, 62, 56) if not burnt else (36, 32, 32)
    for px in range(x + 2, x + w, 9):
        d.line([(px, base), (px, base - 14 - (rnd.randint(0, 10) if burnt else 0))], fill=wood, width=2)
    if burnt:
        return
    floor = base - 14
    d.rectangle([x - 2, floor - 2, x + w + 2, floor], fill=(80, 70, 60))
    d.rectangle([x, floor - h, x + w, floor - 2], fill=(98, 86, 72))
    d.polygon([(x - 6, floor - h + 2), (x + w // 2, floor - h - w // 2), (x + w + 6, floor - h + 2)], fill=(122, 112, 84))
    d.rectangle([x + w // 2 - 3, floor - h + 6, x + w // 2 + 2, floor - 3], fill=(58, 50, 46))


def sedge(d, x, base, h, rnd, n=6):
    """붉은 사초 한 포기."""
    reeds(d, x, base, h, rnd, lean=1, n=n, heads=False, colors=((150, 62, 48), (176, 84, 58), (118, 50, 42), (160, 100, 66)))


def mora(seed=43):
    """모라 늪 둑: 흐리고 연기 낀 하늘, 늪물 너머 장대 집들(몇 채는 그을린 기둥만), 가운데를 가로지르는 높은 둑길,
    둑 가장자리의 붉은 사초, 타다 남은 기둥 하나와 새로 세운 기둥 하나."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 74
    gradient(d, 0, hz, (82, 88, 98), (182, 168, 148), steps=8)
    overlay(img, lambda od: [od.ellipse([x - 60, y - 10, x + 60, y + 10], fill=(120, 116, 116, 60))
                              for x, y in ((90, 30), (170, 22), (260, 38), (380, 26))])
    d = hd_draw.draw(img)
    hd_bg.wisps(img, (-40, 8, W, hz - 14), ((140, 134, 130), (106, 104, 108), (170, 158, 142)), 70, 391, length=(14, 44))
    far_trees(d, hz, (106, 112, 102), rnd, step=(6, 12), height=(2, 10))
    hd_bg.leaves(img, (0, hz - 12, W, hz), ((120, 126, 116), (94, 100, 92)), 900, 392)
    # 늪물(둑 뒤)
    gradient(d, hz, 112, (140, 142, 128), (78, 92, 86), steps=5)
    ripples(d, hz + 2, 110, ((160, 160, 144), (96, 108, 100)), 70, rnd, length=(4, 16))
    hd_bg.glints(img, (0, hz + 2, W, 108), ((168, 168, 152), (104, 116, 108), (186, 184, 168)), 260, 393, length=(1.5, 7))
    # 장대 집들(멀리)
    for x, w, h, burnt in ((22, 34, 16, False), (74, 28, 14, False), (128, 30, 0, True), (316, 30, 15, False),
                           (362, 26, 0, True), (404, 36, 17, False), (452, 30, 14, False)):
        stilt_house(d, x, hz + 18, w, h, rnd, burnt)
        d.line([(x - 2, hz + 19), (x + w + 2, hz + 19)], fill=(110, 120, 112))
    # 둑: 윗면(사람이 서는 곳)과 앞 비탈
    top, front = 108, 194
    d.polygon([(0, top + 2), (W, top - 2), (W, front), (0, front)], fill=(112, 100, 76))
    gradient(d, top + 4, front, (104, 96, 72), (136, 122, 92), steps=6)
    d.line([(0, top + 2), (W, top - 2)], fill=(84, 78, 60), width=2)
    speckle(img, (0, top + 6, W, front), (124, 112, 86), (-18, -10, 10, 16), 1300, rnd)
    hd_bg.tufts(img, (0, top + 8, W, front), ((112, 110, 74), (128, 120, 82), (98, 96, 66)), 50, 394, h=(2, 5), avoid=(40, 90, 460, 196))
    for ry in (146, 170):
        x = 0
        while x < W:
            ln = rnd.randint(30, 90)
            d.line([(x, ry + rnd.choice((-1, 0, 1))), (x + ln, ry)], fill=(102, 92, 70))
            x += ln + rnd.randint(10, 40)
    gradient(d, front, front + 22, (96, 86, 64), (70, 64, 50), steps=3)
    gradient(d, front + 22, H, (60, 76, 70), (44, 58, 54), steps=3)
    # 타다 남은 기둥(검게 그을려 위가 부러졌다)과 새로 세운 기둥(옅은 생나무, 새끼줄 감김)
    bx = 206
    d.polygon([(bx, top + 4), (bx + 6, top + 4), (bx + 6, 52), (bx + 4, 46), (bx + 3, 50), (bx + 1, 44), (bx, 50)], fill=(34, 30, 30))
    for y in range(52, top, 5):
        d.point((bx + rnd.randint(1, 5), y), fill=(96, 50, 36))
    d.line([(bx + 6, 52), (bx + 6, top + 4)], fill=(22, 20, 22))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(395)
            for y in range(54, top + 2, 3):
                fd.line([(bx + 0.5, y), (bx + r.uniform(2, 5), y + r.uniform(-0.5, 0.5))], fill=r.choice(((54, 46, 44), (20, 18, 20))))
            for _ in range(10):
                fd.point((bx + r.uniform(1, 5), r.uniform(54, top)), fill=(150, 70, 40))
    nx = 262
    d.rectangle([nx, 40, nx + 6, top + 4], fill=(196, 172, 124))
    hd_bg.grain(img, (nx + 0.5, 41, nx + 5.5, top + 3), (196, 172, 124), 14, 396, vertical=True, length=(6, 18), k=(0.82, 0.9))
    d.line([(nx + 6, 40), (nx + 6, top + 4)], fill=(150, 128, 90))
    d.line([(nx, 40), (nx + 6, 40)], fill=(220, 200, 156))
    for y in (52, 56, 92):
        d.line([(nx - 1, y), (nx + 7, y + 1)], fill=(150, 124, 76), width=2)
    d.line([(nx - 10, 54), (nx + 16, 54)], fill=(180, 156, 110), width=2)
    for x in (bx - 4, nx - 4):
        d.ellipse([x, top, x + 15, top + 7], fill=(92, 82, 62))
    # 둑 가장자리의 붉은 사초
    for _ in range(20):
        sedge(d, rnd.randint(0, W), top + rnd.randint(0, 6), rnd.randint(8, 16), rnd)
    for _ in range(16):
        sedge(d, rnd.choice((rnd.randint(0, 60), rnd.randint(170, 320), rnd.randint(440, W))), front + rnd.randint(-2, 6), rnd.randint(12, 22), rnd)
    mist_band(img, hz - 6, hz + 20, (196, 192, 184), 40, rnd, blobs=18)
    return finish(img)


BACKGROUNDS = [
    # (함수, 파일) — 에셋 키는 img/manifest.json 의 bg.*
    (ferry, 'bg/ferry.png'),
    (oldroad, 'bg/oldroad.png'),
    (mora, 'bg/mora.png'),
]


def build_backgrounds():
    with hd_draw.scale(2):
        for draw, path in BACKGROUNDS:
            save(draw(), IMG / path)


def build():
    build_sprites()
    build_backgrounds()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build()
