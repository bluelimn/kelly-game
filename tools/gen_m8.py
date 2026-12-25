"""M8 그림(9~10장): 윗늪·잿빛 개울·옛 돌산 구덩이·뿌리 밑·계곡의 새 적과 전투 배경.

적은 오른쪽을 본다(gen_battle.py·gen_m2.py·gen_m4.py·gen_m7.py 와 같은 약속). 모두 2프레임 대기 동작 — 6칸 동작 시트는 gen_anims.py 가 덧붙인다.
격자 문자는 pixel.PALETTE · gen_m4.M4_COLORS · gen_m7.M7_COLORS 에 아래 M8_COLORS 를 더한 것.
  - 앓는 늑대·앓는 멧돼지: 있는 늑대·멧돼지 그림을 잿빛으로 칠하고 털이 빠진 자리, 앞다리의 젖은 헌데(맑고, 흐르지 않고,
    마르지 않는다 — 원작 ch44 사슴)를 찍는다. 눈은 흐리다.
  - 사냥개: 자플랜 추적대의 마른 사냥개. 깊은 가슴, 들린 배, 늘어진 귀, 채찍 같은 꼬리, 가죽 목줄과 황동 고리.
  - 조사대 쇠뇌병: 자플랜 쇠뇌병 그림에서 진홍 깃을 떼고(깃발 없음) 코와 입을 회색 천으로 감았다. 군복은 무늬 없는 짙은 회색.
  - 회색 외투: 대공학원 기술자. 발목까지 오는 회색 외투, 코와 입을 감은 천, 등 뒤에 세운 눈금 막대, 앞손에 잿빛 물을 담은 유리병.
  - 계급장 없는 지휘자: 징발대 소대장 틀에 무늬 없는 짙은 군복 — 모자 띠·견장·깃·소맷단에 아무것도 없다. 가슴에 빈 천 조각
    (이야기가 뒤에 잉크로 「지휘자 1. 계급장 없음.」을 적는다 — 그림에는 적지 않는다). 목까지 내린 회색 천. 작전도 대신 빈손.
  - 조사대 외골격: 자플랜 외골격 그림을 칠하지 않은 회색 쇠로 바꾸고(진홍 표시 없음), 왼팔에 회색 천을 동여매고
    탑승자의 코와 입을 천으로 감쌌다. 통풍구와 무릎에서 김이 샌다.
배경(잿빛 개울·옛 돌산 구덩이·뿌리 밑 밤·계곡)은 아래쪽에서 코드로 그린다 — 대화·명령 창이 덮는 y 198 아래는 단순하게 둔다.
"""
import math
import random
import sys

from PIL import Image, ImageDraw

from gen_m2 import EXO_KNEE, EXO_PIPE, EXOSKELETON, GLOW_SWAP, STEAM_PUFF, WOLF
from gen_m4 import BOAR, BOAR_COLORS, M4_COLORS, ZAFLAN_CROSSBOW, breathing
from gen_m4_bg import finish, gradient, lerp, shade, speckle
from gen_m7 import LEVY_CAPTAIN, M7_COLORS, far_trees, mist_band, outlined, overlay, reeds, ripples
import hd_bg
import hd_draw
from pixel import IMG, PALETTE, breathe, grid_to_image, pad_to, recolor, save, strip

M8_COLORS = {
    '{': (178, 176, 168),   # 회색 천(코·입 가리개, 띠)
    '}': (136, 134, 128),   # 회색 천 그늘
    ']': (150, 52, 48),     # 젖은 헌데
    '`': (192, 164, 140),   # 헌데의 맑은 진물
    "'": (158, 156, 148),   # 잿빛 털
}
PAL = dict(PALETTE, **M4_COLORS, **M7_COLORS, **M8_COLORS)
C = PAL


def sprite(rows, name, colors=None):
    img = grid_to_image(rows, name, PAL)
    return recolor(img, colors) if colors else img


def put(base, rows, name, xy):
    base.alpha_composite(sprite(rows, name), xy)
    return base


def dot(img, x, y, ch):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), C[ch] + (255,))


def pixels_of(img, colors, box):
    """box 안에서 colors 가운데 하나로 칠해진 칸들."""
    x0, y0, x1, y1 = box
    px = img.load()
    return [(x, y) for y in range(y0, y1) for x in range(x0, x1)
            if px[x, y][3] and px[x, y][:3] in colors]


def blotches(img, colors, box, n, ch, rnd, size=(2, 3)):
    """털 빠진 자리·잿빛 얼룩: box 안의 털 칸 n 곳에서 시작해 이웃 칸 몇을 함께 칠한다(같은 털 색 칸만)."""
    spots = pixels_of(img, colors, box)
    rnd.shuffle(spots)
    px = img.load()
    for x, y in spots[:n]:
        run = [(x, y)]
        for _ in range(rnd.randint(*size) - 1):
            cx, cy = run[-1]
            nx, ny = rnd.choice(((cx + 1, cy), (cx - 1, cy), (cx, cy + 1)))
            if 0 <= nx < img.width and 0 <= ny < img.height and px[nx, ny][3] and px[nx, ny][:3] in colors:
                run.append((nx, ny))
        for qx, qy in run:
            dot(img, qx, qy, ch)


def sores(img, spots):
    """젖은 헌데: 붉은 칸 하나와 그 아래 맑은 진물 한 칸(흐르지 않는다 — 한 칸에서 멈춘다)."""
    for x, y in spots:
        dot(img, x, y, ']')
        if img.getpixel((x, y + 1))[3] and img.getpixel((x, y + 1))[:3] != C['O']:
            dot(img, x, y + 1, '`')


# ───────── 앓는 짐승 (오른쪽을 본다) ─────────

# 앓는 늑대: 늑대 그림 그대로, 털을 잿빛으로 바래고 눈을 흐리게. 갈비(P 줄)가 더 드러나 보이게 몸 털을 밝게 둔다.
SICK_WOLF_COLORS = {C['K']: (128, 126, 118), C['l']: (150, 146, 136), C['P']: (84, 82, 78), C['C']: (132, 128, 108)}
SICK_FUR = ((128, 126, 118), (150, 146, 136))


def sick_wolf():
    img = sprite(WOLF, 'wolf', SICK_WOLF_COLORS)
    rnd = random.Random(44)
    # 목덜미·어깨·옆구리에 털이 듬성듬성 빠진 자리(맨살 빛)와 더 바랜 잿빛 얼룩
    blotches(img, SICK_FUR, (16, 6, 30, 11), 4, 's', rnd)
    blotches(img, SICK_FUR, (4, 9, 20, 14), 3, 's', rnd, size=(1, 2))
    blotches(img, SICK_FUR, (2, 8, 30, 15), 7, "'", rnd)
    # 앞다리 무릎 아래의 젖은 헌데(진물은 한 칸에서 멈춘다)
    sores(img, [(22, 16)])
    dot(img, 26, 17, ']')
    return img


# 앓는 멧돼지: 멧돼지 그림을 조금 바래게(갈색이 잿빛 쪽으로) 칠하고, 등과 옆구리에 잿빛 얼룩, 옆구리·앞다리에 헌데.
SICK_BOAR_COLORS = {C['k']: (104, 94, 84), C['d']: (72, 66, 60), C['Q']: (52, 48, 46), C['K']: (150, 126, 116)}
SICK_BOAR_FUR = ((104, 94, 84),)


def sick_boar():
    base = recolor(sprite(BOAR, 'boar', BOAR_COLORS), {BOAR_COLORS[k]: v for k, v in SICK_BOAR_COLORS.items()})
    img = base
    rnd = random.Random(45)
    blotches(img, SICK_BOAR_FUR, (6, 4, 30, 13), 9, "'", rnd, size=(2, 4))
    blotches(img, SICK_BOAR_FUR, (8, 6, 28, 12), 3, 's', rnd)
    sores(img, [(20, 10), (24, 13), (26, 16), (19, 16)])
    # 흐린 눈(검은 눈 칸을 잿빛으로)
    dot(img, 27, 8, "'")
    return img


# ───────── 사냥개 (오른쪽을 본다) ─────────

# 칠만 한 격자(외곽선은 outlined 가 두른다). 마른 몸: 깊은 가슴, 들린 배, 긴 다리, 늘어진 귀(d), 가죽 목줄(A·a)과 황동 고리(C).
HOUND = [
    "................................",
    "......................kkk.......",
    ".....................dkkkk......",
    "..k..................ddOkkkk....",
    "..k.................kddkkkkkkkO.",
    "...k...............kkddkkllllO..",
    "...k..............kkAAdklll.....",
    "....k............kkkkAadll......",
    ".....kkkkkkkkkkkkkkkkkkCl.......",
    "....kkkdkdkdkkkkkkkkkkll........",
    "....kkkkdkdkdkkkkkkkklll........",
    "....kkkkkk......kkkkklll........",
    ".....kkkkd.......kkkkl..........",
    "......kk.d.......d..k...........",
    "......kk.d.......d..k...........",
    ".....kk..d.......d..k...........",
    ".....k...d.......d..k...........",
    ".....kk..dd......dd.kk..........",
]
HOUND_COLORS = {C['k']: (108, 94, 82), C['d']: (68, 60, 54), C['l']: (156, 140, 118)}


def hound():
    return outlined(sprite(HOUND, 'hound', HOUND_COLORS))


# ───────── 조사대 (오른쪽을 본다) ─────────

# 조사대 쇠뇌병: 자플랜 쇠뇌병 격자에서 얼굴 아래쪽을 회색 천으로 감고({ · }), 진홍 깃(0)을 천 그늘(})로 바꾼다.
SURVEY_CROSSBOW = list(ZAFLAN_CROSSBOW)
SURVEY_CROSSBOW[6] = "....OI}{{{{{{{{O"
SURVEY_CROSSBOW[7] = ".O.O.O}{{{{}{{O"
SURVEY_CROSSBOW[8] = "OzOzO.OO}}}}}O"
SURVEY_CROSSBOW[9] = "OzOzO.O}{{{{}O"
# 군복은 무늬 없는 짙은 회색(자플랜 강철 회색보다 어둡다), 철모는 칠이 바랜 쇠
SURVEY_COLORS = {C['G']: (88, 88, 84), C['f']: (62, 62, 60), C['j']: (132, 134, 136), C['i']: (96, 98, 100), C['I']: (66, 68, 70)}

# 회색 외투: 짧은 머리, 코·입을 감은 천, 흰 깃, 발목까지 오는 회색 외투(가운데 여밈선 z), 가죽 띠와 주머니.
# 뒷손은 땅에 세운 눈금 막대(z·w 띠)를, 앞손은 유리병(GLASS_JAR)을 든다.
GREY_COAT = [
    ".OOO......OOOOO",
    ".OzO.....O%%%%%OO",
    ".OzO....O%%%%%%%%O",
    ".OwO....O%%%%%%%%O",
    ".OwO....O%SSSSSSSO",
    ".OzO....O%SSSSSESO",
    ".OzO....O}{{{{{{{{O",
    ".OwO.....O{{{{}{{O",
    ".OwO......O}}}}}O",
    ".OzO.....OOzzzzzO",
    ".OzO...OOGGGGzGGGGOO",
    ".OwO..OfGGGGGzGGGGGGO",
    ".OwO.OffGGGGGzGGGGGGGO",
    ".OzOOffGGGGGGzGGGGGfGGO",
    ".OzOffOGGGGGGzGGGGOfGGO",
    "OSSSOOOGGGGGGzGGGGOfGO",
    "OSSSOfGGGGGGGzGGGGOOO",
    ".OwOOfBBBBBBBiBBBBO",
    ".OzO.OfGGGGAAzGGGGO",
    ".OzO.OfGGGGaAzGGGGGO",
    ".OwO.OfGGGGGGzGGGGGO",
    ".OwO.OfGGGGGGfGGGGGO",
    ".OzO.OfGGGGGGfGGGGGGO",
    ".OzO.OffGGGGGfGGGGGGO",
    ".OwO.OffGGGGOfOGGGGGO",
    ".OwO.OOOOOOOPOOOOOOOO",
    ".OzO....OPPO.OPPO",
    ".OzO....OPPO.OPPO",
    ".OwO...OBBBO.OBBBO",
    ".OOO...OOOOO.OOOOO",
]
# 유리병: 코르크 마개, 유리 반짝임(W), 잿빛 물(f·'). 쥔 손가락(S)이 병 아래를 감싼다.
GLASS_JAR = [
    ".OOO.",
    ".OwO.",
    "OOOOO",
    "OW,,O",
    "O,'fO",
    "Off'O",
    "SSffO",
    "OSSOO",
]
GREY_COAT_COLORS = {C['G']: (124, 124, 120), C['f']: (88, 88, 88)}


def grey_coat():
    img = sprite(GREY_COAT, 'grey_coat', GREY_COAT_COLORS)
    canvas = Image.new('RGBA', (28, img.height), (0, 0, 0, 0))
    canvas.alpha_composite(img, (0, 0))
    canvas.alpha_composite(sprite(GLASS_JAR, 'glass_jar'), (21, 9))
    return canvas


# 계급장 없는 지휘자: 징발대 소대장 격자를 고쳐 쓴다 — 모자 띠·황동 표·은 깃·견장·소맷단을 모두 같은 짙은 천으로,
# 콧수염 대신 다문 입(<), 짧게 친 희끗한 옆머리(R), 낮게 내린 눈썹(H). 목에 내린 회색 천, 가슴에 빈 천 조각(#).
SURVEY_CHIEF = list(LEVY_CAPTAIN)
SURVEY_CHIEF[3] = "......OnnnnnnnnO"
SURVEY_CHIEF[5] = "......ORSSSSHHHOOOOO"
SURVEY_CHIEF[6] = "......ORSSSSSSESO"
SURVEY_CHIEF[7] = "......ORSSSSSSSSSO"
SURVEY_CHIEF[8] = "......ORSSSSS<<SO"
SURVEY_CHIEF[10] = "........O}{{{}O"
SURVEY_CHIEF[11] = "......OOO{{{{}OOO"
SURVEY_CHIEF[12] = "....OONNNNNNNNNNNOO"
SURVEY_CHIEF[13] = "...ONNNNNNNLNNNNNNNO"
SURVEY_CHIEF[14] = "...ONNNNNNNLN####NNO"
SURVEY_CHIEF[15] = "..ONNNONNNNLN####ONNO"
SURVEY_CHIEF[16] = "..ONNNONNNNLN####OONNO"
SURVEY_CHIEF[19] = "..OnnnONNNNLNNNNNO..OSSjjO"
SURVEY_CHIEF[20] = "..OSSSOBBBBiBBBBBO...OOOjjO"
# 남색을 무늬 없는 짙은 먹빛으로, 빈 천 조각은 바랜 무명빛
CHIEF_COLORS = {C['N']: (56, 58, 64), C['n']: (38, 40, 46), C['L']: (78, 80, 88), C['#']: (196, 192, 178), C['B']: (52, 44, 40)}


def survey_chief():
    return sprite(SURVEY_CHIEF, 'survey_chief', CHIEF_COLORS)


# 조사대 외골격: 칠하지 않은 회색 쇠. 녹 이음매는 거무스름한 쇠 이음매로, 탑승자의 녹색 군복은 짙은 회색으로, 진홍 표시는 천으로.
EXO_COLORS = {
    C['i']: (98, 98, 96), C['I']: (68, 68, 66), C['j']: (138, 138, 134), C['7']: (44, 44, 44),
    C['6']: (88, 80, 74), C['J']: (78, 78, 76), C['2']: (54, 54, 52), C['Z']: C['{'],
}
EXO_W = 64


# 아래 좌표는 EXOSKELETON 격자 기준 — survey_exo 가 프레임 안 몸 자리만큼 옮겨 찍는다.
# 탑승자의 코·입을 감은 천(눈 칸은 남긴다)
EXO_MASK = [(44, 15, '{'), (42, 16, '{'), (43, 16, '{'), (44, 16, '}')]
# 앞으로 내민 쇠팔뚝에 동여맨 회색 천 띠(가장자리·아래쪽은 그늘 — 쇠팔 위에만 칠한다)와 늘어진 끝
EXO_RAG = [(x, y, '}' if x in (35, 38) or y >= 30 else '{') for y in range(24, 33) for x in range(35, 39)]
EXO_RAG_TAIL = [(36, 33, '{'), (37, 33, '}'), (37, 34, '}')]
# 통풍구에서 새는 김: 연료통 뒤쪽 아래와 왼 무릎 옆. 둘째 프레임에서 조금 위로 떠오른다.
EXO_VENTS = ([(0, 27), (13, 49)], [(-1, 25), (12, 47)])


def survey_exo():
    body = sprite(EXOSKELETON, 'exoskeleton', EXO_COLORS)
    for x, y, ch in EXO_MASK + EXO_RAG:
        if body.getpixel((x, y))[:3] != C['O'] and body.getpixel((x, y))[3]:
            dot(body, x, y, ch)
    for x, y, ch in EXO_RAG_TAIL:
        dot(body, x, y, ch)
    ox, oy = (EXO_W - body.width) // 2, EXO_W - body.height
    base = pad_to(body, EXO_W, EXO_W)
    moved = recolor(breathe(base, EXO_KNEE), GLOW_SWAP)
    frames = []
    for img, (vents, pipe_dx, pipe_y) in zip((base, moved), ((EXO_VENTS[0], 1, 1), (EXO_VENTS[1], 0, 0))):
        img = img.copy()
        for x, y in [(EXO_PIPE + pipe_dx, pipe_y - oy)] + list(vents):
            img.alpha_composite(sprite(STEAM_PUFF, 'steam_puff'), (max(0, ox + x), max(0, oy + y)))
        frames.append(img)
    return strip(frames)


SPRITES = [
    # (키, 파일, 프레임 폭, 높이)
    ('enemy.sick_wolf', 'enemy/sick_wolf.png', 36, 22),
    ('enemy.sick_boar', 'enemy/sick_boar.png', 36, 24),
    ('enemy.hound', 'enemy/hound.png', 32, 20),
    ('enemy.survey_crossbow', 'enemy/survey_crossbow.png', 32, 32),
    ('enemy.grey_coat', 'enemy/grey_coat.png', 32, 32),
    ('enemy.survey_chief', 'enemy/survey_chief.png', 40, 40),
    ('enemy.survey_exo', 'enemy/survey_exo.png', 64, 64),
]


def make_sheets():
    return {
        'enemy.sick_wolf': breathing(sick_wolf(), 36, 22, 15),
        'enemy.sick_boar': breathing(sick_boar(), 36, 24, 16),
        'enemy.hound': breathing(hound(), 32, 20, 13),
        'enemy.survey_crossbow': breathing(sprite(SURVEY_CROSSBOW, 'survey_crossbow', SURVEY_COLORS), 32, 32, 22),
        'enemy.grey_coat': breathing(grey_coat(), 32, 32, 25),
        'enemy.survey_chief': breathing(survey_chief(), 40, 40, 31),
        'enemy.survey_exo': survey_exo(),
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
    save(preview(sheets), IMG / 'concept' / 'm8_sprites_x4.png')
    return sheets


# ───────── 전투 배경 ─────────

W, H = 480, 270


def conifer(d, x, base, h, color, rnd, trunk=(58, 46, 40)):
    """곧게 선 침엽수: 세로 줄기와 층층이 좁아지는 가지(기울지 않는다 — 원작 ch44 「어귀의 나무들처럼 기울어 있지 않았다」)."""
    w = max(3, h / 3)
    d.line([(x, base), (x, base - h)], fill=trunk, width=max(1, round(h / 30)))
    tiers = max(3, round(h / 9))
    for k in range(tiers):
        t = k / tiers
        y1 = base - h * (0.18 + 0.82 * t)
        half = w * (1 - t) * rnd.uniform(0.85, 1.05)
        d.polygon([(x - half, y1 + h * 0.16), (x, y1 - h * 0.06), (x + half, y1 + h * 0.16)], fill=shade(color, 1 + 0.06 * (k % 2)))
        if hd_draw.current() > 1 and half > 2:
            with hd_draw.fine():
                c = shade(color, 1 + 0.06 * (k % 2))
                d.line([(x - half + 0.5, y1 + h * 0.16 - 0.5), (x, y1 - h * 0.06 + 0.5)], fill=shade(c, 1.22))
                d.line([(x - half + 1, y1 + h * 0.16), (x + half - 1, y1 + h * 0.16)], fill=shade(c, 0.72))
                for j in range(int(half)):
                    u = (j + 0.5) / max(1, half)
                    d.point((x - half * (1 - u) + u * 0.5 + (j % 3), y1 + h * 0.16 - 1 - (j % 2)), fill=shade(c, 0.84 if j % 2 else 1.12))
    d.line([(x, base - h - 2), (x, base - h + 3)], fill=color)


def lerp_pt(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def stone(d, x, y, r, color, film=None):
    """바닥 돌 하나: 납작한 둥근 돌, 위 가장자리 밝게. film 이면 그 위에 잿빛 막(가장자리만 남기고 덮는다)."""
    d.ellipse([x - r - 1, y - r * 0.6, x + r + 1, y + r * 0.6], fill=color, outline=shade(color, 0.84))
    d.arc([x - r, y - r * 0.6, x + r, y + r * 0.6], 200, 340, fill=shade(color, 1.16))
    if film and r >= 2:
        d.ellipse([x - r + 1, y - r * 0.6 + 1, x + r - 1, y + r * 0.6 - 1], fill=film)
    if hd_draw.current() > 1 and r >= 1.5:
        with hd_draw.fine():
            d.line([(x - r * 0.5, y - r * 0.45), (x - r * 0.1, y - r * 0.45)], fill=shade(film or color, 1.22))


def scar(d, cx, cy, w, h, color, rnd):
    """산허리에 허옇게 드러난 흙: 윗가장자리가 깎여 떨어지고 비탈 아래로 흘러내린 자국(아랫면은 그늘)."""
    top = [(cx - w + k * w / 3 + rnd.uniform(-1, 1), cy - rnd.uniform(0, h * 0.6)) for k in range(7)]
    bottom = [(cx + w * 0.8, cy + h), (cx + w * 0.3, cy + h * 1.5), (cx - w * 0.4, cy + h * 1.3), (cx - w * 0.9, cy + h * 0.8)]
    d.polygon(top + bottom, fill=color)
    d.line(bottom, fill=shade(color, 0.86))
    for _ in range(max(2, w // 4)):
        x = cx + rnd.uniform(-w * 0.6, w * 0.5)
        d.line([(x, cy + h * 0.6), (x + rnd.uniform(-1, 1), cy + h * rnd.uniform(1.2, 2.2))], fill=shade(color, 0.9))


class Creek:
    """원근으로 넓어지며 조금 굽이치는 물길. 줄마다 가운데 x 와 반폭을 준다(누런 띠도 이것을 따라 굽는다)."""

    def __init__(self, hz, x_far, x_near, hw_far, hw_near, wiggle, phase=0.0):
        self.hz, self.x_far, self.x_near = hz, x_far, x_near
        self.hw_far, self.hw_near, self.wiggle, self.phase = hw_far, hw_near, wiggle, phase

    def at(self, y):
        t = max(0.0, (y - self.hz) / (H - self.hz))
        cx = self.x_far + (self.x_near - self.x_far) * t + self.wiggle * t * math.sin(t * 5.2 + self.phase)
        hw = self.hw_far + (self.hw_near - self.hw_far) * t ** 1.15
        return cx - hw, cx + hw, t


def ash_creek(seed=44):
    """잿빛 개울(윗늪 위): 흐리게 밝은 한낮. 개울을 거슬러 올려다보면 왼쪽에 곧게 선 숲, 오른쪽에 허연 흙이 드러난 산 —
    둘이 먼 데서 거의 맞닿는 틈에서 물이 나온다. 아주 맑은 물 아래 바닥 돌이 모두 같은 잿빛 막을 썼고,
    물가 양쪽으로 자를 대고 그은 듯한 누런 풀 띠(물길이 굽으면 같이 굽는다), 그 바깥은 초록. 물 한가운데 먼 검은 바위 하나."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 80
    gradient(d, 0, hz, (150, 158, 162), (208, 208, 200), steps=8)
    for _ in range(7):
        y, x = rnd.randint(8, 44), rnd.randint(-60, W)
        d.line([(x, y), (x + rnd.randint(50, 130), y)], fill=(216, 216, 210))
    hd_bg.wisps(img, (-40, 6, W, 50), ((222, 222, 216), (190, 196, 196)), 50, 401, length=(14, 44))
    # 오른쪽 산: 둔덕 여러 겹이 물가까지 내려오고, 산허리 군데군데 허연 흙
    for k, (top, left, color, scars) in enumerate(((8, 236, (126, 132, 126), 4), (30, 250, (110, 120, 104), 5), (48, 258, (96, 110, 86), 6))):
        pts = [(left, hz + 2)]
        for i in range(25):
            x = left + (W + 30 - left) * i / 24
            u = min(1.0, (x - left) / (180 - k * 30))
            y = hz - (hz - top) * math.sin(u * math.pi / 2) + 4 * math.sin(x / 23 + k) + rnd.randint(-1, 1)
            pts.append((x, y))
        pts.append((W + 30, hz + 2))
        d.polygon(pts, fill=color)
        d.line(pts[1:-1], fill=shade(color, 1.1))
        for _ in range(scars):
            x = rnd.randint(left + 40, W - 6)
            u = min(1.0, (x - left) / (180 - k * 30))
            ridge = hz - (hz - top) * math.sin(u * math.pi / 2)
            y = rnd.uniform(ridge + 6, hz - 6)
            scar(d, x, y, rnd.randint(8, 18), rnd.randint(2, 3), lerp(color, (204, 200, 186), 0.62), rnd)
    # 왼쪽 숲: 곧게 선 나무들 — 산 쪽(오른쪽)으로 갈수록 작아져 틈에서 거의 맞닿는다
    for x in range(-6, 246, 7):
        t = max(0.0, (x - 110) / 136)
        conifer(d, x + rnd.randint(-2, 2), hz + 2, rnd.randint(34, 46) * (1 - 0.75 * t), (70, 88, 74), rnd, trunk=(62, 64, 58))
    for x in range(-4, 232, 10):
        t = max(0.0, (x - 90) / 142)
        conifer(d, x + rnd.randint(-3, 3), hz + 5, rnd.randint(48, 66) * (1 - 0.7 * t), (50, 66, 56), rnd, trunk=(44, 46, 42))
    d.rectangle([0, hz + 1, 236, hz + 5], fill=(54, 66, 52))
    # 풀밭: 초록이 흐리다. 먼 데는 어둡고 앞으로 밝아진다. 풀 무더기 얼룩
    gradient(d, hz + 3, H, (92, 112, 76), (120, 138, 92), steps=7)
    for _ in range(60):
        x, y = rnd.randint(-20, W), rnd.randint(hz + 6, H)
        w = 6 + (y - hz) / 5 * rnd.uniform(0.6, 1.4)
        base = lerp((92, 112, 76), (120, 138, 92), (y - hz) / (H - hz))
        d.ellipse([x - w, y - w * 0.1, x + w, y + w * 0.1], fill=shade(base, rnd.choice((0.94, 1.05))))
    speckle(img, (0, hz + 4, W, H), (108, 126, 84), (-16, -8, 8, 12), 1700, rnd)
    hd_bg.tufts(img, (0, hz + 8, W, H), ((96, 118, 72), (122, 142, 88), (84, 104, 64)), 110, 402, h=(2, 6), avoid=(30, 80, 462, 200))
    hd_bg.dots(img, (0, hz + 6, W, H), ((210, 200, 120), (190, 196, 210), (226, 214, 150)), 120, 403)
    # 개울과 누런 띠
    creek = Creek(hz + 2, 247, 258, 3, 62, 22, phase=0.4)
    band = 0.24  # 누런 띠 너비(반폭에 대한 비) — 한 뼘
    for y in range(hz + 2, H):
        a, b, t = creek.at(y)
        bw = max(1.0, (b - a) / 2 * band)
        d.line([(a - bw, y), (a, y)], fill=(196, 172, 92))
        d.line([(b, y), (b + bw, y)], fill=(196, 172, 92))
        d.point((a - bw - 1, y), fill=(80, 98, 64))
        d.point((b + bw + 1, y), fill=(80, 98, 64))
    for _ in range(700):
        y = rnd.randint(hz + 6, H - 1)
        a, b, t = creek.at(y)
        bw = max(1.0, (b - a) / 2 * band)
        side = rnd.choice((-1, 1))
        x = (a - rnd.uniform(0.5, bw)) if side < 0 else (b + rnd.uniform(0.5, bw))
        ln = 1 + bw / 4
        d.line([(x, y), (x - side * ln, y + ln * 0.35)], fill=rnd.choice(((168, 146, 72), (216, 196, 118), (182, 158, 80))))
    # 물: 아주 맑아 바닥이 비친다 — 바닥 돌은 모두 같은 잿빛 막을 썼다(빛나지 않는다)
    for y in range(hz + 2, H):
        a, b, t = creek.at(y)
        d.line([(a, y), (b, y)], fill=lerp((168, 176, 176), (136, 144, 142), t))
        d.point((a, y), fill=(112, 114, 104))
        d.point((b, y), fill=(112, 114, 104))
    for _ in range(80):
        y = rnd.randint(hz + 6, H - 2)
        a, b, t = creek.at(y)
        r = 0.8 + 5.5 * t
        if b - a < 2 * r + 4:
            continue
        x = rnd.uniform(a + r + 1, b - r - 1)
        rr = r * rnd.uniform(0.6, 1.3)
        d.ellipse([x - rr, y - rr * 0.5, x + rr, y + rr * 0.5], fill=lerp((150, 156, 154), (130, 136, 134), t))
        d.line([(x - rr * 0.6, y + rr * 0.5), (x + rr * 0.6, y + rr * 0.5)], fill=lerp((136, 142, 140), (116, 122, 120), t))
    for _ in range(140):
        y = rnd.randint(hz + 4, H - 1)
        a, b, t = creek.at(y)
        x = rnd.uniform(a + 1, max(a + 2, b - 3))
        ln = 2 + 14 * t * rnd.random()
        d.line([(x, y), (min(b - 1, x + ln), y)], fill=rnd.choice(((204, 212, 210), (186, 196, 194))))
    creek_glints(img, creek, hz + 4, ((214, 220, 218), (176, 186, 184), (150, 158, 156)), 500, 404)
    # 먼 검은 바위(물 한가운데) — 「떠날 때는 저 바위까지였소」
    a, b, _ = creek.at(hz + 13)
    cx = (a + b) / 2
    d.ellipse([cx - 5, hz + 9, cx + 4, hz + 15], fill=(38, 38, 40))
    d.line([(cx - 3, hz + 10), (cx + 2, hz + 10)], fill=(72, 72, 74))
    d.line([(cx - 7, hz + 15), (cx + 6, hz + 15)], fill=(196, 204, 202))
    # 띠 바깥 물가의 돌, 가장자리 풀 포기(서는 자리는 비운다)
    for _ in range(14):
        y = rnd.randint(hz + 24, 196)
        a, b, t = creek.at(y)
        bw = (b - a) / 2 * band
        x = rnd.choice((a - bw - rnd.uniform(6, 26), b + bw + rnd.uniform(6, 26)))
        stone(d, x, y, 1 + 4 * t, (132, 130, 122), film=(150, 150, 144))
    for _ in range(90):
        x, y = rnd.randint(0, W), rnd.randint(hz + 8, H)
        a, b, t = creek.at(y)
        bw = (b - a) / 2 * band
        if a - bw - 8 < x < b + bw + 8 or (y < 200 and (30 < x < 190 or 350 < x < 462)):
            continue
        reeds(d, x, y, 4 + (y - hz) / 10, rnd, lean=0, n=4, heads=False, colors=((80, 100, 62), (110, 126, 76), (94, 114, 68)))
    mist_band(img, hz - 10, hz + 6, (214, 216, 210), 26, rnd, blobs=14)
    return finish(img)


def tent(d, x, base, w, h, color):
    """깃발 없는 회색 천막: 옆에서 본 세모 천막과 그늘진 옆면, 어두운 입구, 버팀 줄. 꼭대기 기둥에는 아무것도 달지 않았다."""
    dark, light = shade(color, 0.74), shade(color, 1.12)
    apex = (x + w * 0.42, base - h)
    d.polygon([(x, base), apex, (x + w * 0.84, base)], fill=color)
    d.polygon([apex, (x + w * 0.84, base), (x + w, base - 1), (apex[0] + w * 0.16, base - h + 1)], fill=dark)
    d.line([(x, base), apex], fill=light)
    d.polygon([(x + w * 0.3, base), (apex[0], base - h * 0.6), (x + w * 0.54, base)], fill=shade(color, 0.4))
    d.line([apex, (apex[0], apex[1] - 5)], fill=(76, 68, 60))
    d.line([(apex[0], apex[1] + 1), (x - 4, base)], fill=(100, 96, 90))
    d.line([(apex[0] + w * 0.16, base - h + 1), (x + w + 4, base)], fill=(100, 96, 90))
    if hd_draw.current() > 1:
        with hd_draw.fine():
            for u in (0.25, 0.55, 0.8):
                d.line([(apex[0] - 1, apex[1] + 2), (x + w * 0.84 * u * 0.5 + 1, base - 0.5)], fill=shade(color, 0.88))
            for u in (0.4, 0.75):
                d.line([(apex[0] + w * 0.16 * u + 1, base - h + 2), (x + w * 0.84 + w * 0.16 * u, base - 0.5)], fill=shade(color, 0.66))
            d.line([(x + 1, base - 0.5), (x + w * 0.84 - 1, base - 0.5)], fill=shade(color, 0.6))


def pit(seed=45):
    """옛 돌산 구덩이: 먼지 낀 아침. 층층이 깎인 허연 돌산(옛 갱도 입구 둘), 깃발 없는 회색 천막 일곱,
    가운데 생나무 들보로 짠 구덩이 아귀와 도르래 틀, 파낸 허연 흙더미, 구덩이에서 오른쪽 앞 개울까지 내려가는 나무 홈통."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 96
    gradient(d, 0, hz, (176, 184, 190), (220, 214, 198), steps=8)
    # 옛 돌산: 층층이 깎인 비탈. 층마다 윗면은 밝고 깎인 앞면은 어둡다
    face, top_c, cut = (174, 170, 158), (204, 200, 188), (140, 136, 126)
    ridge = [(x, 30 + 22 * math.sin(x / 120 + 0.4) + 8 * math.sin(x / 37) + rnd.randint(-2, 2)) for x in range(-10, W + 20, 12)]
    d.polygon([(-10, hz)] + ridge + [(W + 10, hz)], fill=face)
    d.line(ridge, fill=(196, 192, 180))
    for k, y in enumerate(range(44, hz - 4, 10)):
        x = rnd.randint(-40, 0)
        while x < W:
            ln = rnd.randint(50, 140)
            mid = min(W - 1, max(0, x + ln // 2))
            s = hd_draw.current()
            if img.getpixel((mid * s, (y - 4) * s)) == face:
                d.rectangle([x, y - 4, x + ln, y - 2], fill=top_c)
                d.rectangle([x, y - 1, x + ln, y + 3], fill=cut)
                d.line([(x, y + 4), (x + ln, y + 4)], fill=shade(cut, 0.85))
                for _ in range(ln // 14):
                    sx = rnd.randint(x, x + ln)
                    d.line([(sx, y - 1), (sx, y + 3)], fill=shade(cut, 0.8))
            x += ln + rnd.randint(14, 60)
    hd_bg.cracks(img, (0, 40, W, hz - 4), (150, 146, 134), 50, 411, steps=(2, 5))
    hd_bg.dots(img, (0, 36, W, hz - 2), ((160, 156, 144), (190, 186, 174), (146, 142, 132)), 1400, 412)
    for ax, ay in ((92, 62), (386, 70)):
        d.rectangle([ax - 6, ay - 8, ax + 6, ay + 2], fill=(52, 48, 46))
        d.line([(ax - 7, ay - 9), (ax + 7, ay - 9)], fill=(128, 104, 72), width=2)
        for px in (ax - 7, ax + 6):
            d.line([(px, ay - 8), (px, ay + 2)], fill=(128, 104, 72), width=2)
    # 땅: 잿빛으로 밟힌 흙, 바퀴 자국
    gradient(d, hz, H, (158, 154, 144), (184, 180, 166), steps=6)
    speckle(img, (0, hz + 1, W, H), (170, 166, 154), (-18, -10, 8, 14), 1800, rnd)
    hd_bg.dots(img, (0, hz + 2, W, H), ((150, 146, 136), (196, 192, 180), (176, 172, 160)), 2400, 416)
    for x0, x1, y0, y1 in ((-10, 200, 150, 112), (-10, 190, 156, 118), (300, 490, 118, 160), (300, 490, 124, 166)):
        d.line([(x0, y0), (x1, y1)], fill=(144, 140, 130))
        hd_bg.rim(img, [(x0, y0 - 1), (x1, y1 - 1)], (190, 186, 174), dy=0)
    # 천막 일곱(양쪽 뒤) — 깃발 없음
    for x, base, w, h in ((6, hz + 22, 50, 26), (60, hz + 12, 40, 21), (106, hz + 7, 30, 16), (150, hz + 3, 22, 11),
                          (330, hz + 6, 30, 16), (370, hz + 12, 40, 21), (418, hz + 21, 50, 26)):
        tent(d, x, base, w, h, rnd.choice(((134, 134, 130), (126, 126, 122), (142, 140, 134))))
    # 파낸 허연 흙더미(구덩이 양옆)와 외바퀴 수레
    for x, y, w, h in ((178, hz + 26, 30, 13), (300, hz + 24, 34, 15), (154, hz + 34, 18, 8), (330, hz + 34, 20, 8)):
        d.chord([x - w, y - h, x + w, y + h], 180, 360, fill=(216, 212, 200))
        d.arc([x - w, y - h, x + w, y + h], 200, 290, fill=(234, 232, 222))
        d.line([(x - w + 3, y - 1), (x + w - 3, y - 1)], fill=(180, 176, 164))
        for _ in range(6):
            sx = rnd.randint(x - w + 4, x + w - 4)
            d.point((sx, y - rnd.randint(1, h - 2)), fill=(190, 186, 174))
    d.line([(350, hz + 40), (366, hz + 34)], fill=(110, 86, 60), width=2)
    d.polygon([(360, hz + 30), (378, hz + 30), (376, hz + 37), (362, hz + 37)], fill=(120, 94, 64), outline=(80, 62, 44))
    d.ellipse([366, hz + 35, 372, hz + 41], fill=(70, 60, 50))
    # 구덩이 아귀: 어두운 구멍, 생나무 들보로 짠 둘레(껍질이 군데군데), 모서리 기둥, 위의 도르래 틀과 사다리
    cx, top, bot = 240, hz + 20, hz + 42
    fresh, edge, bark = (216, 194, 134), (150, 128, 86), (126, 100, 68)
    d.polygon([(cx - 40, top), (cx + 40, top), (cx + 50, bot), (cx - 50, bot)], fill=(40, 36, 34))
    d.polygon([(cx - 32, top + 4), (cx + 32, top + 4), (cx + 40, bot - 3), (cx - 40, bot - 3)], fill=(20, 18, 18))
    for y in (top + 9, top + 14):
        d.line([(cx - 30, y), (cx + 30, y)], fill=(54, 46, 40))
    for (x0, y0), (x1, y1), wdt in (((cx - 52, bot), (cx + 52, bot), 4), ((cx - 42, top), (cx + 42, top), 3)):
        d.rectangle([x0, y0 - wdt // 2, x1, y0 + wdt - wdt // 2], fill=fresh, outline=edge)
        hd_bg.grain(img, (x0 + 1, y0 - wdt // 2 + 1, x1 - 1, y0 + wdt - wdt // 2 - 1), fresh, 24, 413 + y0, vertical=False, length=(4, 14), k=(0.86, 0.92))
        for _ in range(5):
            bx = rnd.randint(x0 + 3, x1 - 8)
            d.line([(bx, y0), (bx + rnd.randint(3, 6), y0)], fill=bark)
    for (x0, y0), (x1, y1) in ((((cx - 50, bot)), (cx - 41, top)), (((cx + 50, bot)), (cx + 41, top))):
        d.line([(x0, y0), (x1, y1)], fill=fresh, width=4)
        d.line([(x0 + 2, y0), (x1 + 2, y1)], fill=edge)
    for x in (cx - 50, cx + 48):
        d.rectangle([x, bot - 4, x + 3, bot + 4], fill=fresh, outline=edge)
    for x in (cx - 20, cx + 17):
        d.rectangle([x, top - 26, x + 3, top + 2], fill=fresh, outline=edge)
    d.rectangle([cx - 24, top - 29, cx + 24, top - 26], fill=fresh, outline=edge)
    d.ellipse([cx - 4, top - 31, cx + 4, top - 23], outline=(90, 78, 64), width=2)
    d.line([(cx, top - 23), (cx, top + 12)], fill=(96, 86, 72))
    d.rectangle([cx - 3, top + 12, cx + 3, top + 16], fill=(112, 94, 70), outline=(70, 58, 44))
    for x in (cx - 30, cx - 24):
        d.line([(x, bot - 2), (x + 3, top - 10)], fill=(150, 120, 80), width=2)
    for k in range(5):
        y = bot - 4 - k * 6
        d.line([(cx - 30 + k * 0.5, y), (cx - 24 + k * 0.5, y)], fill=(150, 120, 80))
    # 나무 홈통: 구덩이 오른쪽 아래에서 시렁을 타고 오른쪽 앞 개울로(안에 잿빛 물)
    p0, p1 = (cx + 52, bot + 2), (W - 34, 200)
    for k in range(6):
        t = (k + 0.6) / 6
        x, y = lerp_pt(p0, p1, t)
        leg = 5 + 18 * t
        for s in (-1, 1):
            d.line([(x, y + 1), (x + s * (3 + 4 * t), y + leg)], fill=(96, 76, 54), width=1 + round(t))
        d.line([(x - 3 - 4 * t, y + leg * 0.6), (x + 3 + 4 * t, y + leg * 0.6)], fill=(96, 76, 54))
    def trough_edge(k):
        # k: 0 윗전, 1 물 위, 2 물 아래, 3 바닥 — 앞으로 올수록 굵다
        out = []
        for i in range(31):
            t = i / 30
            x, y = lerp_pt(p0, p1, t)
            hw = 2 + 6 * t
            out.append((x, y + (-hw, -hw * 0.6, -hw * 0.15, hw * 0.55)[k]))
        return out
    top, wet0, wet1, base = (trough_edge(k) for k in range(4))
    d.polygon(top + base[::-1], fill=(150, 116, 76))
    d.polygon(wet0 + wet1[::-1], fill=(122, 128, 126))
    d.line(top, fill=(188, 154, 104))
    d.line(wet0, fill=(104, 80, 54))
    d.line(wet1, fill=(156, 162, 160))
    d.line(base, fill=(92, 70, 48))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(414)
            for _ in range(40):
                t = r.uniform(0.05, 0.95)
                x, y = lerp_pt(p0, p1, t)
                hw = 2 + 6 * t
                fd.line([(x - hw * 0.3, y - hw * 0.4), (x + hw * 0.4, y - hw * 0.35)], fill=(170, 182, 180))
    for i in range(3, 30, 5):
        d.line([top[i], base[i]], fill=(120, 92, 62))
    # 오른쪽 앞 개울(홈통 물이 떨어지는 곳) — 물가에 누런 풀 줄
    river = [(W - 120, H), (W - 40, 194), (W, 186), (W, H)]
    d.polygon(river, fill=(120, 126, 124))
    ripples(d, 196, H, ((152, 158, 154), (104, 110, 108)), 26, rnd, length=(3, 10))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(415)
            for _ in range(120):
                y = r.uniform(192, H)
                x0 = W - 40 - (y - 194) * 80 / (H - 194) if y > 194 else W - 40 + (194 - y) * 5
                x = r.uniform(x0 + 2, W)
                fd.line([(x, y), (x + r.uniform(1.5, 5), y)], fill=r.choice(((170, 176, 172), (140, 146, 142), (200, 204, 200))))
    d.line([(W - 120, H), (W - 40, 194), (W, 186)], fill=(186, 168, 98), width=3)
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    hd_draw.draw(over).ellipse([W - 46, 194, W - 18, 206], fill=(190, 196, 194, 120))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))
    d = hd_draw.draw(img)
    # 가장자리 말뚝·삽, 흙돌(서는 자리는 비운다)
    for x, y in ((18, 156), (34, 192), (464, 146), (448, 172)):
        d.line([(x, y), (x + 1, y - 14)], fill=(110, 88, 62), width=2)
    d.line([(26, 186), (40, 166)], fill=(120, 96, 66), width=2)
    d.polygon([(38, 164), (44, 160), (46, 166), (41, 170)], fill=(110, 112, 116))
    for _ in range(30):
        x, y = rnd.choice((rnd.randint(0, 40), rnd.randint(196, 290))), rnd.randint(hz + 50, 196)
        stone(d, x, y, 1 + (y - hz) / 50, (190, 186, 174))
    mist_band(img, hz - 24, hz + 4, (222, 216, 202), 30, rnd, blobs=16)
    return finish(img)


def glow_dot(img, x, y, r, color, alpha=70):
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = hd_draw.draw(over)
    for k, a in ((r, alpha // 3), (r * 0.5, alpha // 2)):
        od.ellipse([x - k, y - k, x + k, y + k], fill=color + (a,))
    img.paste(Image.alpha_composite(img.convert('RGBA'), over).convert('RGB'))


def root_stroke(d, pts, width, colors, n=60, taper=0.55):
    """굵은 뿌리 한 가닥: 세 점 베지어 곡선, 끝으로 갈수록 가늘다. colors = (아래 그늘, 몸, 위 가장자리 빛)."""
    dark, body, light = colors
    p0, p1, p2 = pts
    path = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        path.append((x, y, max(1.0, width * (1 - taper * t))))
    for x, y, w in path:
        d.ellipse([x - w, y - w + 1, x + w, y + w + 1], fill=dark)
    for x, y, w in path:
        d.ellipse([x - w + 0.5, y - w, x + w - 0.5, y + w - 1], fill=body)
    for (x0, y0, w0), (x1, y1, w1) in zip(path, path[1:]):
        d.line([(x0, y0 - w0 + 1), (x1, y1 - w1 + 1)], fill=light)
    return path


def root(seed=47):
    """뿌리 밑(밤): 숲 가장자리. 둑이 깎여 큰 나무의 뿌리가 활처럼 드러나 그 밑이 굴처럼 비었다. 앞에는 잿빛 개울,
    개울 건너 오른쪽 산기슭과 숲 사이로 멀리 등불 몇(조사대가 찾고 있다)."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 100
    gradient(d, 0, hz, (12, 16, 28), (36, 42, 58), steps=7)
    for _ in range(30):
        d.point((rnd.randint(0, W), rnd.randint(2, 54)), fill=rnd.choice(((110, 118, 144), (80, 88, 112))))
    hd_bg.stars(img, (0, 0, W, 60), ((120, 128, 156), (84, 92, 118), (160, 166, 190)), 110, 421)
    overlay(img, lambda od: [od.ellipse([x - 70, y - 8, x + 70, y + 8], fill=(60, 66, 86, 60)) for x, y in ((120, 30), (300, 20), (420, 44))])
    d = hd_draw.draw(img)
    # 먼 산기슭(오른쪽)과 숲 띠
    pts = [(120, hz)] + [(x, 56 + 16 * math.sin(x / 80 + 1) + rnd.randint(-2, 2)) for x in range(120, W + 20, 16)] + [(W + 10, hz)]
    d.polygon(pts, fill=(28, 32, 44))
    far_trees(d, hz - 4, (20, 24, 32), rnd, step=(4, 9), height=(4, 14), x0=140)
    for x in range(-10, 260, 7):
        conifer(d, x + rnd.randint(-2, 2), hz + 2, rnd.randint(46, 80) * (1 - 0.5 * max(0.0, (x - 160) / 100)), (16, 22, 24), rnd, trunk=(14, 16, 18))
    # 땅(둑 위): 어두운 흙
    gradient(d, hz, 190, (28, 28, 32), (40, 38, 40), steps=5)
    speckle(img, (0, hz + 1, W, 190), (38, 36, 38), (-8, -4, 6, 10), 1200, rnd)
    # 멀리 등불: 작은 점과 흐린 빛(개울 건너 오른쪽)
    for x, y, r in ((292, hz - 6, 6), (330, hz - 11, 5), (366, hz - 3, 7), (408, hz - 14, 5), (440, hz - 7, 6), (386, hz + 3, 5)):
        glow_dot(img, x, y, r, (250, 168, 80), 90)
        d = hd_draw.draw(img)
        d.point((x, y), fill=(255, 220, 150))
        d.point((x, y + 1), fill=(240, 170, 90))
    # 큰 나무: 왼쪽 줄기. 물이 둑 밑을 깎아 밑동 아래가 굴처럼 비었고, 굵은 뿌리들이 그 앞으로 활처럼·발처럼 내려와 땅을 짚는다
    bark = ((24, 20, 20), (54, 44, 40), (98, 84, 72))
    d.polygon([(4, -4), (78, -4), (84, 60), (100, 96), (140, 116), (-10, 120), (-10, -4)], fill=bark[1])
    for x in range(2, 80, 7):
        d.line([(x, -4), (x + 2 + rnd.randint(0, 5), 110)], fill=(40, 34, 32))
        d.line([(x + 2, -4), (x + 4 + rnd.randint(0, 4), 96)], fill=(64, 54, 48))
    hd_bg.grain(img, (0, -4, 80, 104), bark[1], 260, 422, vertical=True, length=(4, 16), k=(0.7, 0.82, 1.2))
    d.line([(78, -4), (84, 60), (100, 96), (140, 116)], fill=bark[2])
    # 둑: 밑동 둘레의 흙 둔덕(위에 마른 풀), 그 밑을 파낸 굴
    d.polygon([(-10, 112), (140, 112), (230, 126), (262, 140), (262, 146), (-10, 146)], fill=(40, 34, 32))
    d.line([(-10, 112), (140, 112), (230, 126), (262, 140)], fill=(70, 66, 54), width=2)
    for _ in range(40):
        x = rnd.randint(0, 250)
        y = 112 if x < 140 else 112 + (x - 140) * 0.13
        d.line([(x, y), (x + rnd.randint(-2, 2), y - rnd.randint(2, 6))], fill=rnd.choice(((74, 70, 56), (58, 56, 46))))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(423)
            for _ in range(160):
                x = r.uniform(0, 250)
                y = 112 if x < 140 else 112 + (x - 140) * 0.13
                fd.line([(x, y), (x + r.uniform(-1.5, 1.5), y - r.uniform(1.5, 5))], fill=r.choice(((84, 80, 62), (60, 58, 48), (96, 92, 70))))
    hollow = [(0, 176), (6, 130), (40, 122), (120, 120), (190, 128), (236, 144), (246, 176)]
    d.polygon(hollow, fill=(10, 10, 14))
    d.line(hollow[1:-1], fill=(30, 26, 26), width=2)
    for k in range(20):
        x = rnd.randint(10, 230)
        d.line([(x, 124 + rnd.randint(0, 4)), (x + rnd.randint(-2, 2), 130 + rnd.randint(4, 14))], fill=(36, 30, 28))
    # 굴 앞으로 내려온 뿌리(굵은 것은 활처럼 휘어 땅을 짚는다)
    for p0, p1, p2, w in (((14, 118), (0, 150), (8, 180), 7), ((50, 120), (40, 150), (52, 178), 6), ((96, 118), (110, 140), (92, 178), 7),
                          ((130, 118), (160, 136), (150, 178), 5), ((176, 124), (190, 150), (206, 176), 5), ((214, 134), (232, 152), (240, 176), 4),
                          ((70, 116), (140, 70), (226, 176), 9), ((110, 116), (196, 88), (262, 178), 6)):
        path = root_stroke(d, [p0, p1, p2], w, bark, taper=0.45)
        with hd_bg.fine_draw(img) as fd:
            if fd is not None:
                fd.line([(x, y - w_ * 0.4) for x, y, w_ in path[::3]], fill=shade(bark[2], 1.15))
                fd.line([(x, y + w_ * 0.3) for x, y, w_ in path[::3]], fill=shade(bark[0], 1.4))
    for _ in range(30):
        t_ = rnd.random()
        x = (1 - t_) ** 2 * 70 + 2 * (1 - t_) * t_ * 140 + t_ * t_ * 226
        y = (1 - t_) ** 2 * 116 + 2 * (1 - t_) * t_ * 70 + t_ * t_ * 176 + 8
        if y < 160:
            d.line([(x, y), (x + rnd.randint(-2, 2), y + rnd.randint(5, 14))], fill=rnd.choice(((62, 52, 46), (46, 38, 34))))
    # 굴 앞 땅
    d.polygon([(0, 176), (262, 178), (300, 188), (0, 190)], fill=(34, 32, 34))
    # 둑 끝(깎인 흙 면)과 앞의 잿빛 개울
    d.polygon([(0, 186), (W, 178), (W, 186), (0, 194)], fill=(48, 44, 44))
    d.polygon([(0, 194), (W, 186), (W, H), (0, H)], fill=(60, 64, 68))
    gradient(d, 200, H, (58, 62, 66), (42, 46, 50), steps=4)
    d.line([(0, 194), (W, 186)], fill=(96, 98, 100), width=1)
    ripples(d, 196, H, ((86, 90, 94), (72, 76, 80)), 80, rnd, length=(4, 18))
    hd_bg.glints(img, (0, 196, W, H), ((96, 100, 106), (78, 82, 88), (120, 110, 96)), 360, 424, length=(1.5, 7))
    for x in (292, 330, 366, 408, 440):
        d.line([(x, 192 + rnd.randint(0, 6)), (x, 200 + rnd.randint(0, 6))], fill=(120, 92, 60))
    mist_band(img, hz - 12, hz + 10, (66, 72, 90), 36, rnd, blobs=18)
    return finish(img)


def boulder(d, x, y, r, rock, moss, rnd):
    """이끼 앉은 둥근 바위: 아래 그늘, 위 빛, 윗면에 얼룩진 이끼."""
    d.ellipse([x - r, y - r * 0.75, x + r, y + r * 0.5], fill=rock, outline=shade(rock, 0.62))
    d.ellipse([x - r * 0.8, y + r * 0.05, x + r * 0.9, y + r * 0.45], fill=shade(rock, 0.82))
    d.arc([x - r + 2, y - r * 0.75 + 1, x + r - 2, y + r * 0.3], 200, 300, fill=shade(rock, 1.2))
    for _ in range(int(r * 1.4)):
        a = rnd.uniform(math.pi * 1.1, math.pi * 1.9)
        mx_, my_ = x + r * 0.7 * math.cos(a) * rnd.random(), y - r * 0.5 * rnd.random() - 1
        s = rnd.uniform(1, r * 0.3)
        d.ellipse([mx_ - s, my_ - s * 0.5, mx_ + s, my_ + s * 0.5], fill=rnd.choice((moss, shade(moss, 1.2), shade(moss, 0.85))))


def ravine(seed=49):
    """계곡(10장 「지금은 안 써」): 맑고 찬 한낮. 양쪽 바위 벼랑이 좁아드는 골짜기, 벼랑 끝 소나무들은 뿌리를 드러내 바위를 움켜쥐었고,
    찬 물이 바위 사이로 흘러 앞으로 넓어진다. 물가에 자갈과 이끼 낀 바위."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 94
    gradient(d, 0, hz, (136, 170, 196), (214, 224, 222), steps=8)
    # 골짜기 틈 너머 먼 산
    d.polygon([(140, hz), (206, 40), (246, 56), (298, 30), (360, hz)], fill=(150, 170, 182))
    d.polygon([(160, hz), (230, 60), (276, 68), (340, hz)], fill=(128, 148, 154))
    # 골짜기 바닥: 자갈 둑
    gradient(d, hz, H, (138, 136, 128), (164, 160, 148), steps=6)
    speckle(img, (0, hz, W, H), (150, 148, 138), (-22, -12, 10, 18), 2200, rnd)
    hd_bg.dots(img, (0, hz, W, H), ((128, 126, 118), (176, 172, 160), (110, 110, 104)), 2600, 431)
    rock, rock_dk, rock_hi = (108, 114, 116), (76, 82, 86), (146, 152, 152)

    def cliff(side):
        """벼랑: 들쭉날쭉한 안쪽 가장자리, 모난 바위 면(밝고 어두운 판), 세로 금과 가로 턱. 면은 벼랑 안에서만 칠한다."""
        x_top, x_bot = (206, 118) if side < 0 else (276, 364)
        outer = -20 if side < 0 else W + 20
        edge, x_shift = [], 0
        for y in range(-4, 192, 6):
            if rnd.random() < 0.18:
                x_shift = rnd.randint(-10, 10)
            t_ = (y + 4) / 196
            edge.append((x_top + (x_bot - x_top) * t_ + x_shift + rnd.randint(-2, 2), y))
        poly = [(outer, -4)] + edge + [(outer, 192)]
        d.polygon(poly, fill=rock)
        layer = img.copy()
        ld = hd_draw.draw(layer)
        for _ in range(44):
            cy = rnd.randint(-6, 186)
            cx = rnd.uniform(min(outer, x_top), max(outer, x_top)) if side < 0 else rnd.uniform(x_top - 20, W)
            w, h = rnd.randint(14, 40), rnd.randint(10, 26)
            quad = [(cx - w / 2 + rnd.randint(-4, 4), cy - h / 2), (cx + w / 2, cy - h / 2 + rnd.randint(-4, 4)),
                    (cx + w / 2 + rnd.randint(-4, 4), cy + h / 2), (cx - w / 2, cy + h / 2 + rnd.randint(-4, 4))]
            tone = shade(rock, rnd.choice((0.84, 0.9, 0.96, 1.04, 1.1)))
            ld.polygon(quad, fill=tone)
            ld.line(quad[:2], fill=shade(tone, 1.16))
            ld.line(quad[2:], fill=shade(tone, 0.78))
        for _ in range(12):
            x, y = rnd.uniform(min(outer, x_bot), max(outer, x_bot)), rnd.randint(-4, 180)
            ln = rnd.randint(8, 24)
            ld.line([(x, y), (x + rnd.randint(-3, 3), y + ln)], fill=rock_dk)
        for y in (46, 98, 150):
            ex = edge[min(len(edge) - 1, (y + 4) // 6)][0]
            for _ in range(2):
                ln = rnd.randint(30, 70)
                x0 = ex - side * rnd.randint(4, 20) - (ln if side > 0 else 0) * 0
                x1 = x0 - side * ln
                yy = y + rnd.randint(-6, 6)
                ld.line([(x0, yy), (x1, yy + rnd.randint(-2, 2))], fill=rock_hi, width=2)
                ld.line([(x0, yy + 2), (x1, yy + 2)], fill=rock_dk)
        hd_bg.cracks(layer, (min(outer, x_top), -4, max(outer, x_bot + 40 * side), 186), shade(rock, 0.74), 60, 432 + side, steps=(2, 5))
        hd_bg.dots(layer, (min(outer, x_top), -4, max(outer, x_bot + 40 * side), 186), ((96, 122, 76), (122, 140, 92), (150, 156, 150)), 700, 433 + side)
        mask = Image.new('L', img.size, 0)
        hd_draw.draw(mask).polygon(poly, fill=255)
        img.paste(layer, mask=mask)
        dd = hd_draw.draw(img)
        dd.line(edge, fill=rock_hi if side > 0 else rock_dk, width=2)
        foot = [(outer, 198), (edge[-1][0], 190)]
        dd.polygon([(outer, 186), edge[-1], foot[1], foot[0]], fill=shade(rock, 0.8))
    cliff(-1)
    cliff(1)
    d = hd_draw.draw(img)
    # 벼랑 끝·턱의 소나무: 드러난 뿌리가 바위 모서리를 움켜쥐고 아래로 늘어진다
    for x, base, h in ((18, 22, 44), (64, 50, 34), (112, 24, 30), (150, 76, 24), (338, 72, 26), (386, 24, 34), (430, 50, 42), (468, 20, 36)):
        conifer(d, x, base, h, (44, 68, 52), rnd, trunk=(74, 54, 40))
        for k in range(5):
            dx = (k - 2) * rnd.randint(2, 4)
            y1 = base + rnd.randint(6, 12)
            d.line([(x, base - 1), (x + dx, y1)], fill=(104, 78, 56), width=2)
            d.line([(x + dx, y1), (x + dx * 1.3 + rnd.randint(-1, 1), y1 + rnd.randint(6, 14))], fill=(92, 70, 52))
    # 물길: 틈에서 나와 앞으로 넓어지는 찬 물(바닥 돌이 비친다), 하얀 물살
    creek = Creek(hz, 241, 236, 8, 120, 18, phase=1.6)
    for y in range(hz, H):
        a, b, t = creek.at(y)
        d.line([(a, y), (b, y)], fill=lerp((132, 170, 172), (74, 120, 126), t))
        d.point((a - 1, y), fill=(118, 114, 104))
        d.point((b + 1, y), fill=(118, 114, 104))
    for _ in range(120):
        y = rnd.randint(hz + 4, H - 2)
        a, b, t = creek.at(y)
        r = 0.8 + 5 * t
        if b - a < 2 * r + 4:
            continue
        x = rnd.uniform(a + r + 1, b - r - 1)
        rr = r * rnd.uniform(0.6, 1.3)
        d.ellipse([x - rr, y - rr * 0.5, x + rr, y + rr * 0.5], fill=lerp((116, 150, 148), (70, 108, 112), t))
        d.line([(x - rr * 0.6, y - rr * 0.5), (x + rr * 0.4, y - rr * 0.5)], fill=lerp((150, 184, 182), (110, 150, 150), t))
    for _ in range(300):
        y = rnd.randint(hz + 2, H - 1)
        a, b, t = creek.at(y)
        x = rnd.uniform(a, max(a + 1, b - 2))
        ln = 2 + 16 * t * rnd.random()
        d.line([(x, y), (min(b, x + ln), y)], fill=rnd.choice(((226, 238, 238), (186, 216, 216), (152, 192, 192))))
    creek_glints(img, creek, hz + 2, ((236, 244, 244), (196, 222, 222), (120, 160, 162)), 700, 434)
    # 물가 자갈과 이끼 낀 바위(물살이 하얗게 감긴다)
    for _ in range(80):
        y = rnd.randint(hz + 8, H - 1)
        a, b, t = creek.at(y)
        x = rnd.choice((a - rnd.uniform(2, 40), b + rnd.uniform(2, 40)))
        stone(d, x, y, 0.8 + 4 * t, rnd.choice(((150, 150, 144), (128, 130, 126), (170, 168, 158))))
    for x, y, r in ((214, 116, 6), (272, 112, 7), (186, 150, 10), (300, 160, 9), (24, 224, 24), (458, 218, 28)):
        boulder(d, x, y, r, rock, (88, 116, 68), rnd)
        d.arc([x - r - 2, y - r * 0.2, x + r + 2, y + r * 0.7], 10, 170, fill=(226, 238, 238))
        hd_bg.dots(img, (x - r * 0.7, y - r * 0.7, x + r * 0.7, y - r * 0.1), ((104, 136, 80), (132, 160, 96), (72, 96, 58)), int(r * 6), 435 + x)
        hd_bg.cracks(img, (x - r * 0.6, y - r * 0.2, x + r * 0.6, y + r * 0.3), shade(rock, 0.7), max(1, r // 6), 436 + x, steps=(2, 3))
    mist_band(img, hz - 8, hz + 8, (228, 236, 236), 30, rnd, blobs=12)
    return finish(img)


def creek_glints(img, creek, y0, colors, n, seed):
    """2배: 물길 안에만 반 칸 물빛(앞일수록 길다)."""
    with hd_bg.fine_draw(img) as fd:
        if fd is None:
            return
        r = random.Random(seed)
        for _ in range(n):
            y = r.uniform(y0, H - 1)
            a, b, t = creek.at(y)
            if b - a < 3:
                continue
            x = r.uniform(a + 1, b - 2)
            fd.line([(x, y), (min(b - 1, x + 1 + 6 * t * r.random()), y)], fill=r.choice(colors))


BACKGROUNDS = [
    # (함수, 파일) — 에셋 키는 img/manifest.json 의 bg.*
    (ash_creek, 'bg/ash_creek.png'),
    (pit, 'bg/pit.png'),
    (root, 'bg/root.png'),
    (ravine, 'bg/ravine.png'),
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
