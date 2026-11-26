"""M4 그림: 프롤로그~4장·최종장의 새 적·동료·호위 수레·요괴, 그리고 원작 삽화로 못 만드는 배경.

동료와 호위 수레는 왼쪽을, 적과 요괴는 오른쪽을 본다(gen_battle.py·gen_m2.py 와 같은 약속). 모두 2프레임 대기 동작.
격자 문자는 pixel.PALETTE 에 아래 M4_COLORS 를 더한 것. 모습은 원작 10_외형설정·09_무기설정·03_국가와정세를 따른다.
  - 자플랜: 강철 회색 + 진홍, 각진 철모.   - 타르실: 저울 문장, 파란 테 종이(청구서).
  - 가브릴 도른: 40대 집검관. 몸에 맞춘 남색 코트, 소매의 은색 선 두 줄, 가죽 어깨받이, 흰 장갑, 홈 일곱 줄의 칼집.
배경(북부전선·회랑·뒷골목·창고·지하 서고·곡물 창고·방앗간·진흙 길·로엔·실베인)은 gen_m4_bg.py 에서 코드로 그린다.
"""
import math
import random

from PIL import Image, ImageDraw

from pixel import IMG, PALETTE, breathe, grid_to_image, pad_to, recolor, save, strip

M4_COLORS = {
    '0': (150, 36, 44),     # 자플랜 진홍
    '8': (60, 54, 62),      # 추심대 숯빛 코트
    '9': (96, 88, 96),      # 숯빛 코트 밝은 면
    '#': (206, 196, 170),   # 묵은 종이·무명 셔츠
    '%': (66, 58, 52),      # 짙은 잿빛 갈색 머리 (가브릴·추심대)
    '+': (222, 188, 102),   # 밀 이삭
    '-': (168, 128, 62),    # 이삭 그늘
    '=': (214, 204, 176),   # 밀가루 포대
    '~': (164, 150, 122),   # 포대 그늘
    '@': (88, 62, 40),      # 수레 나무 그늘
    '!': (255, 226, 120),   # 금줄 반짝임
}
PAL = dict(PALETTE, **M4_COLORS)
C = PAL

# ───────── 적 (오른쪽을 본다) ─────────

# 자플랜 보병: 각진 강철 철모, 회색 군복, 진홍 깃, 세운 창.
ZAFLAN_INFANTRY = [
    "..................O",
    ".................OjO",
    "................OjjjO",
    "................OjjjO",
    ".................OjO",
    "......OOOOOO.....OCO",
    ".....OjjjjjjO....OwO",
    "....OjiiiiiijO...OwO",
    "....OiiiiiiiiO...OwO",
    "..OOIIIIIIIIIIOO.OwO",
    "....OIfSSSSSESO..OwO",
    "....OIfSSSSSSSSO.OwO",
    ".....OfSSSSsSSO..OwO",
    "......OOsssssO...OwO",
    "......O000000O...OwO",
    "....OOGGGGGGGGOO.OwO",
    "...OfGGGGGGGfGGGOOwO",
    "...OfGGGGGGGfGGGG0SSO",
    "...OfGGGGGGGfGGG0OSSO",
    "...OfGGGGGGGGfffOOwO",
    "...OBBBBBBBBCBBBOOwO",
    "...OfGGGGGGGGGGGOOwO",
    "...OfGGfGGGGfGGGOOwO",
    "...OfGGfGGGGfGGGOOwO",
    "....OOOfOOOOfOOO.OwO",
    ".....OffO..OffO..OwO",
    ".....OffO..OffO..OwO",
    ".....OBBO..OBBO..OwO",
    "....OBBBO.OBBBO..OwO",
    "....OOOOO.OOOOO..OOO",
]

# 자플랜 쇠뇌병: 같은 철모·군복, 등에 화살통, 두 손으로 쇠뇌를 앞으로 겨눈다.
ZAFLAN_CROSSBOW = [
    "......OOOOOO",
    ".....OjjjjjjO",
    "....OjiiiiiijO",
    "....OiiiiiiiiO",
    "..OOIIIIIIIIIIOO",
    "....OIfSSSSSESO",
    "....OIfSSSSSSSSO",
    ".O.O.OfSSSSsSSO",
    "OzOzO.OOsssssO",
    "OzOzO.O000000O",
    "OBBBOOGGGGGGGGOO.........O",
    "OBBBOfGGGGGGGGGGO.......OiO",
    "OBBBOfGGGGGGGGGGGO......OiO",
    "OBBBOfGGGGGGGGGSSOOOOOOOOiOOO",
    "OBBBOfGGGGGGGGGSSwwwwwwwwizzjO",
    "OBBBOfGGGGGGGGGGOOOSSOOOOiOOO",
    ".OOOOfGGGGGGGGGO..OSSO..OiO",
    "....OBBBBBBBBCBBBO......OiO",
    "...OfGGGGGGGGGGGO........O",
    "...OfGGfGGGGfGGGO",
    "...OfGGfGGGGfGGGO",
    "....OOOfOOOOfOOO",
    ".....OffO..OffO",
    ".....OffO..OffO",
    ".....OBBO..OBBO",
    "....OBBBO.OBBBO",
    "....OOOOO.OOOOO",
]

# 도박장 경비: 떡 벌어진 어깨, 민머리에 거뭇한 수염, 무명 셔츠 위 붉은 조끼, 가슴에 작은 황동 저울 표, 나무 몽둥이.
CASINO_GUARD = [
    ".......OOOOOO",
    "......OSSSSSSOO",
    ".....OSSSSSSSSSO",
    ".....OSSSSSSSSSO",
    ".....OsSSSSSSESO",
    ".....OsSSSSSSSSSO",
    ".....OsrSSSSSsSO",
    "......OrrrrrssO",
    "...OOOOOrrrrOOOO..........O",
    "..O###OOsssO####O........OwO",
    ".O####YYYYYYYY###O......OwwO",
    ".O#####YYYCYYYY##O.....OwwO",
    "O####OYYYCCCYYYO##O...OwwO",
    "O###OYYYYCYCYYYOSSSOOOwwO",
    "OSSSOYYYYYYYYYYOSSSSSwwO",
    "OSSSOYYYYYYYYYYOOSSSSwO",
    "OSSSOcYYYYYYYYYYOOOOOO",
    ".OOOOcYYYYYYYYYO",
    "....OBBBBBBBBBBO",
    "....OPPPPPPPPPPPO",
    "....OPPPPPPPPPPPO",
    "....OPPPPOOPPPPPO",
    "....OPPPPO.OPPPPO",
    "....OPPPO..OPPPO",
    "...OBBBBO..OBBBBO",
    "...OOOOOO..OOOOOO",
]

# 추심대원: 숯빛 납작모와 코트, 앞손에 파란 테 청구서, 뒷손에 짧은 몽둥이.
COLLECTOR = [
    "......OOOOOO",
    ".....O888888OO",
    "....O8888888889O",
    "...OOOOOOOOOOOOOO",
    "....O%SSSSSSESO",
    "....O%SSSSSSSSSO",
    "....O%%SSSSSsSO",
    ".....OOsssssOO",
    "......O##W##O",
    "....OO8889888OO.....OOOOOO",
    "...O888889888888O...OUUUUO",
    "...O8888898888888O..OUWWUO",
    "...O888889888888889OOUOOUO",
    "...O888889888888O99SSWWWUO",
    "..OO888889888888OOSSSSOUUO",
    ".OSO888889888888O.OSSOOOOO",
    ".OwO888889888888O..OO",
    "OwwO8BBBBCBBBBB8O",
    "OwwOO88888888888O",
    "OwO.O88889888888O",
    "OwO.O88889888888O",
    "OO..O888OO888888O",
    "....O88O..O888O",
    ".....OPPO..OPPO",
    ".....OPPO..OPPO",
    "....OBBBO.OBBBO",
    "....OOOOO.OOOOO",
]

# 추심대장 (보스): 챙 넓은 모자에 황동 띠, 발목까지 오는 긴 코트, 진홍 조끼에 금줄. 앞손에 두꺼운 장부(CHIEF_LEDGER).
COLLECTOR_CHIEF = [
    "........OOOOOOOO",
    ".......O88888888O",
    ".......O88888898O",
    ".......O88888898O",
    ".......OCCCCCCCCO",
    "...OOOOO88888888OOOOO",
    "..O88888888888888888899O",
    "...OOOOOOOOOOOOOOOOOOOOO",
    "......O%%SSSSSSESO",
    "......O%SSSSSSSSSSO",
    "......O%SSSSSSSSSO",
    "......O%SrrrrrrrSO",
    ".......OSSSssrSSO",
    "........OOssssOO",
    "......OOO##W##OOO",
    "....OO888#0000#888OO",
    "...O8888#000000#8888O",
    "..O88888#000000#88889O",
    "..O8888O#000000#O8889O",
    "..O8888O#000000#O8889O",
    "..O8888O#C0000CO88889O",
    "..O8888O#0C00C0O8889O",
    "..O8888O#00!C00O8889O",
    "..O8888O8#0000#O888OO",
    "..O8889OO8BBCBB8OOOO",
    "..O8889SSO888888889O",
    "..O8889SSO888888889O",
    "..O88889OO888888889O",
    "..O888889O888888889O",
    "..O888889O888888889O",
    "..O888889O888888889O",
    "..O888889O888888889O",
    "..O88889OO88O888889O",
    "..O8888O.OO.O88889O",
    "...OOOO.OPPO.OPPO",
    "........OPPO.OPPO",
    ".......OBBBO.OBBBO",
    ".......OOOOO.OOOOO",
]

# 추심대장의 장부: 위로 종이 결이 보이는 두꺼운 가죽 장부, 표지에 붙인 이름표, 황동 모서리. 쥔 손까지.
CHIEF_LEDGER = [
    ".OOOOOOOOOO",
    "O#W#W#W#W#WO",
    "OAAAAAAAAAAO",
    "OAaWWWWWWaAO",
    "OAaWOOOOWaAO",
    "OAaWWWWWWaAO",
    "OAAAAAAAAAAO",
    "OSSAAAAAACAO",
    "OSSAAAAAACCO",
    ".OOOOOOOOOO",
]

# 멧돼지: 어깨가 솟고 엉덩이로 내려가는 몸, 등의 뻣뻣한 갈기, 위로 휜 엄니. (색은 BOAR_COLORS 로 어둡게)
BOAR = [
    "....................O.O.O",
    "...............O.O.OdOdOdO..OO",
    "............OOOdOdOddddddOOOdO",
    ".........OOOddddddddddddddOOdO",
    ".......OOddkkkkkkkkkkkkkddddddO",
    "......OdkkkkkkkkkkkkkkkkkkdddO",
    ".....OdkkkkkkkkkkkkkkkkkkkkkdOO",
    "....OdkkkkkkkkkkkkkkkkkkkkkkkdOO",
    "...OdkkkkkkkkkkkkkkkkkkkkkkOkkkdOO",
    "..OdOdkkkkkkkkkkkkkkkkkkkkkkkkkkkdO",
    ".OdOOdkkkkkkkkkkkkkkkkkkkkkkkkkkKsO",
    ".OO..OdkkkkkkkkkkkkkkkkkkkdkkkKKssO",
    ".....OddkkkkkkkkkkkkkkkkkddOWkKKKOO",
    ".....OQddddkkkkkkkkkkkkddQOWWOOOO",
    "......OQQddddddddddddddQQOOO",
    "......OQQQOOOQQQQQQQOOQQQO",
    "......OQQO..OQQO..OQQO.OQQO",
    "......OQQO..OQQO..OQQO.OQQO",
    "......OQO...OQO....OQO..OQO",
    "......OOO...OOO....OOO..OOO",
]
BOAR_COLORS = {C['k']: (100, 82, 68), C['d']: (68, 56, 48), C['Q']: (50, 44, 42), C['K']: (150, 118, 104)}

# 까마귀: 날개를 반쯤 들고 서 있다. 굵은 부리.
CROW = [
    "...O.O..............",
    "..OXOXO.............",
    "..OXDXDO...OOO......",
    "...ODXDDO.ODDDO.....",
    "...ODDXDDODDDDDO....",
    "....ODDXDDDDDWDOOO..",
    "....ODDDDDDDDDDIIIO.",
    "...ODDDDDDDDDDOIIO..",
    "..ODDDDDDXDDDDOOO...",
    ".ODDDDDDDDXDDO......",
    "ODDDOODDDDDDO.......",
    "ODDO..OOOOOO........",
    "OOO....OIOIO........",
    ".......OIOIO........",
    "......OIIOIIO.......",
]

# 들쥐: 동그랗게 웅크린 몸, 분홍 귀·꼬리.
RAT = [
    "............OO",
    "...........OsKO",
    "......OOOOOOKKKOO",
    "....OOKKKKKKKKKOKO",
    "...OKKKKKKKKKKKKKKsO",
    "..OKKKKKKKKKKKKKKOO",
    ".OdKKKKKKKKKKKKKO",
    "sOddKKlllllKKddO",
    "s.OOddddddddddO",
    "s...OsO.OsO.OsO",
    ".s...O...O...O",
]

# 종이좀: 은빛 좀벌레. 등에 갉아 먹은 종잇조각을 붙이고, 입에 파란 테 청구서 귀퉁이를 물었다.
PAPERWORM = [
    "..............O.O...",
    ".....OOOO.....O.O...",
    "....O#WWWO....O.O...",
    "....OWffWO...OO.O...",
    "...OOW#WWOOOOMMOO...",
    ".OOMMOOOOOMWWMMMMO..",
    "OMWWWWMWWWWMMMMMEOOO",
    ".OMMfMMfMMfMMfMMOUWO",
    "O.OMMfMMfMMfMMfMOWWO",
    ".O.OOOOOOOOOOOOO.OO.",
    "....O.O.O.O.O.O.....",
]

# 이삭 할미: 엄지만 한 할머니. 머리와 몸이 밀 이삭처럼 알알이 맺혀 있고 까끄라기가 머리카락처럼 뻗는다. 지팡이.
ISAK_HALMI = [
    "..-..-.-....",
    "...-.-.-....",
    "...O+O+O....",
    "..O+-+-+O...",
    "..O-+-+-O...",
    ".O+-+RRSO...",
    ".O-+SsEsO...",
    ".O+-SSSSSO..",
    "..O-+ssOO...",
    "..O+-+-O..O.",
    ".O+-+-+-OSwO",
    ".O-+-+-+-OwO",
    "O+-+-+-+-OwO",
    "O-+-+-+-+OwO",
    ".OOOOOOOO.OO",
]

# ───────── 동료 (왼쪽을 본다) ─────────

# 가브릴 도른: 40대 집검관. 남색 코트·소매 은선 두 줄·가죽 어깨받이·흰 장갑. 칼은 GAVRIL_SWORD 로 덧그린다.
GAVRIL = [
    "",
    ".......OOOOOO",
    "......O%%%%%%OO",
    ".....O%%%%%%%R%O",
    ".....O%%%%%%%%R%O",
    "....OS%%%%%%%%%%O",
    "....OSSSSSS%%%%%O",
    "....OSESSES%%%%O",
    "...OSSSSSSSS%%%O",
    "....OSSrSSsSs%O",
    "....OrrrrrsssO",
    ".....OOrrssOO",
    "....OOONWWNOOOO",
    "..ObbbBONNNNObbbO",
    ".ObbbBNNNMNNNNBbbO",
    ".OBBONNNNNNNNNOBBO",
    ".ONNONNNNNNNNNONNO",
    ".OMMONNNNNNNNNONNO",
    ".ONNONNNNNNNNNOMMO",
    ".OMMOBBBBCBBBBOMMO",
    ".ONNOnNNNNNNNNOWWO",
    "..OOOnNNNNNNNNOWWO",
    "....OnNNNNNNNNnOO",
    "....OnNNNNNNNNnO",
    "....OnNNNNONNNnO",
    "....OnNNNOONNNnO",
    ".....OOOO..OOOO",
    "......OnnnO.OnnnO",
    "......OnnnO.OnnnO",
    ".....OBbBBO.OBBbBO",
    ".....OOOOOO.OOOOOO",
]

# 왼허리의 칼: 앞(왼쪽 위)으로 손잡이, 뒤(오른쪽 아래)로 칼집. 칼집의 옅은 점이 회수 홈. 흰 장갑이 손잡이를 쥔다.
GAVRIL_SWORD = [
    "OO..............",
    "OjO.............",
    "OWWO............",
    "OWWjO...........",
    ".OOjBOO.........",
    "...OObbBOO......",
    ".....OOMbBBOO...",
    ".......OOMbMBBO.",
    ".........OOOOOO.",
]

# ───────── 오벨의 요괴 (오른쪽을 본다) ─────────

# 계약한 종이좀: 적보다 조금 크고, 등에 실로 묶은 계약서 꼬리표(붉은 인주)를 달고 다닌다.
SUMMON_PAPERWORM = [
    "......OOOOOO......O.O...",
    ".....OWWWWWWO....O..O...",
    ".....OWffffWO....O.O....",
    ".....OWWWWWWO...O..O....",
    ".....OWfffWWO...O.O.....",
    ".....OWWWZZWO..O..O.....",
    ".....OWWWZZWO..O.O......",
    "......OOOOOO...OOO......",
    ".........C.....OO.......",
    "......OOOCOOOOOMMOO.....",
    "....OOMWWWWMWWWWMMMMO...",
    "..OOMWWWWMWWWWMWWWMMMOO.",
    "OOMMfMMfMMfMMfMMfMMMEMMO",
    ".OMMMfMMfMMfMMfMMfMMMMO.",
    "O.OMMMMMMMMMMMMMMMMMMO..",
    ".O.OOOOOOOOOOOOOOOOOO...",
    "....O.O.O.O.O.O.O.O.....",
]

# ───────── 호위 수레 (왼쪽을 본다: 끌채가 왼쪽) ─────────

CART_BED = [
    "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
    "OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO",
    "O@@@@@@@w@@@@@@@w@@@@@@@w@@@@@@O",
    "O@@@@@@@w@@@@@@@w@@@@@@@w@@@@@@O",
    "OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO",
    "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
]

# 땅에 내려놓은 끌채.
CART_SHAFT = [
    ".......OOO",
    "......OwwO",
    ".....OwwO.",
    ".....OwO..",
    "....OwwO..",
    "...OwwO...",
    "...OwO....",
    "..OwwO....",
    ".OwwO.....",
    ".OwO......",
    "OwwO......",
    "OwO.......",
    "OOO.......",
]

# 난민 수레의 짐: 둘둘 만 이불, 매듭 지은 보따리, 파란 보따리와 냄비, 앞으로 늘어진 누비 담요.
REFUGEE_LOAD = [
    "...........O..O...............",
    "..........OKOOKO..............",
    "...........OKKO.......OOO.....",
    ".........OOKKKKOO....OiiiO....",
    "........OKKKlKKKKO..OIiiiIO...",
    ".......OKKKKKKKKKKOOOOIIIOOO..",
    "..OOOOOOKKKKKKKKKKOTTTOOOOTTO.",
    ".OqqqqqOKKKKKKKKKdOTTTTTUTTTTO",
    "OqqQQqqqOKKKKKKKdOTTUTTTTTTTUO",
    "OqQqqQqqOdKKKKKddOTTTTTTUTTTTO",
    "OOYYYYYYYYYYYYYYYYYYYYYYYYYYYO",
    "OY#YYcYY#YYcYY#YYcYY#YYcYY#YYO",
    "OYYcYY#YYcYY#YYcYY#YYcYY#YYcYO",
    "OOYOOYOOYOOYOOYOOYOOYOOYOOYOOO",
]

# 밀가루 포대 하나: 묶은 주둥이, 로엔의 이삭 찍힘.
FLOUR_SACK = [
    ".OOOOOOOO.",
    "O==-+-===O",
    "O=-+-+-==O",
    "O========O",
    "O~~~~~~~~O",
    ".OOOOOOOO.",
]
SACK_SPOTS = ((5, 3), (15, 2), (0, 8), (10, 8), (20, 8))  # 위 줄 둘, 아래 줄 셋 (뒤부터)

# ───────── 조립 ─────────


def sprite(rows, name, colors=None):
    img = grid_to_image(rows, name, PAL)
    return recolor(img, colors) if colors else img


def put(base, rows, name, xy):
    base.alpha_composite(sprite(rows, name), xy)
    return base


def breathing(img, w, h, legs_from):
    return strip([pad_to(f, w, h) for f in (img, breathe(img, legs_from))])


def wheel(r):
    """바퀴: 바깥 테(나무 두 겹), 여덟 살, 황동 바퀴통. 원 안쪽 빈칸은 투명이라 뒤가 비친다."""
    size = 2 * r + 1
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    for y in range(size):
        for x in range(size):
            dx, dy = x - r, y - r
            d = math.hypot(dx, dy)
            color = None
            if d > r + 0.5:
                continue
            if d > r - 0.5:
                color = C['O']
            elif d > r - 1.5:
                color = C['w']
            elif d > r - 2.3:
                color = C['O']
            elif d <= 1.2:
                color = C['C']
            elif d <= 2.0:
                color = C['O']
            else:
                a = math.degrees(math.atan2(dy, dx)) % 45
                if min(a, 45 - a) < 7:
                    color = C['@']
            if color:
                img.putpixel((x, y), color + (255,))
    return img


def cart(load, sink=0):
    """수레 한 칸(40×28): 짐을 sink 픽셀 내려 얹는다(둘째 프레임에서 짐이 출렁인다)."""
    img = Image.new('RGBA', (40, 28), (0, 0, 0, 0))
    put(img, CART_SHAFT, 'cart_shaft', (0, 14))
    put(img, CART_BED, 'cart_bed', (8, 13))
    img.alpha_composite(load, (9, sink))
    img.alpha_composite(wheel(6), (18, 15))
    return img


def refugee_load():
    return sprite(REFUGEE_LOAD, 'refugee_load')


def mill_load():
    load = Image.new('RGBA', (30, 14), (0, 0, 0, 0))
    for x, y in SACK_SPOTS:
        put(load, FLOUR_SACK, 'flour_sack', (x, y))
    return load


def cart_sheet(load):
    return strip([cart(load), cart(load, 1)])


def chief():
    img = sprite(COLLECTOR_CHIEF, 'collector_chief')
    canvas = Image.new('RGBA', (img.width + 8, img.height), (0, 0, 0, 0))
    canvas.alpha_composite(img, (0, 0))
    return put(canvas, CHIEF_LEDGER, 'chief_ledger', (16, 18))


def gavril():
    return put(sprite(GAVRIL, 'gavril'), GAVRIL_SWORD, 'gavril_sword', (0, 18))


SPRITES = [
    # (키, 파일, 프레임 폭, 높이)
    ('enemy.zaflan_infantry', 'enemy/zaflan_infantry.png', 32, 32),
    ('enemy.zaflan_crossbow', 'enemy/zaflan_crossbow.png', 32, 32),
    ('enemy.casino_guard', 'enemy/casino_guard.png', 32, 32),
    ('enemy.collector', 'enemy/collector.png', 32, 32),
    ('enemy.collector_chief', 'enemy/collector_chief.png', 40, 40),
    ('enemy.boar', 'enemy/boar.png', 36, 24),
    ('enemy.crow', 'enemy/crow.png', 20, 16),
    ('enemy.rat', 'enemy/rat.png', 20, 12),
    ('enemy.paperworm', 'enemy/paperworm.png', 20, 16),
    ('enemy.isak_halmi', 'enemy/isak_halmi.png', 12, 16),
    ('party.gavril.battle', 'party/gavril_battle.png', 32, 32),
    ('escort.refugee_cart', 'escort/refugee_cart.png', 40, 28),
    ('escort.mill_cart', 'escort/mill_cart.png', 40, 28),
    ('summon.paperworm', 'summon/paperworm.png', 24, 20),
]


def make_sheets():
    return {
        'enemy.zaflan_infantry': breathing(sprite(ZAFLAN_INFANTRY, 'zaflan_infantry'), 32, 32, 25),
        'enemy.zaflan_crossbow': breathing(sprite(ZAFLAN_CROSSBOW, 'zaflan_crossbow'), 32, 32, 22),
        'enemy.casino_guard': breathing(sprite(CASINO_GUARD, 'casino_guard'), 32, 32, 21),
        'enemy.collector': breathing(sprite(COLLECTOR, 'collector'), 32, 32, 23),
        'enemy.collector_chief': breathing(chief(), 40, 40, 34),
        'enemy.boar': breathing(sprite(BOAR, 'boar', BOAR_COLORS), 36, 24, 16),
        'enemy.crow': breathing(sprite(CROW, 'crow'), 20, 16, 12),
        'enemy.rat': breathing(sprite(RAT, 'rat'), 20, 12, 9),
        'enemy.paperworm': breathing(sprite(PAPERWORM, 'paperworm'), 20, 16, 10),
        'enemy.isak_halmi': breathing(sprite(ISAK_HALMI, 'isak_halmi'), 12, 16, 13),
        'party.gavril.battle': breathing(gavril(), 32, 32, 27),
        'escort.refugee_cart': cart_sheet(refugee_load()),
        'escort.mill_cart': cart_sheet(mill_load()),
        'summon.paperworm': breathing(sprite(SUMMON_PAPERWORM, 'summon_paperworm'), 24, 20, 16),
    }


def preview(sheets, scale=4, frame=0):
    """새 스프라이트의 한 프레임씩을 어두운 바탕에 늘어놓은 확인용 그림."""
    row_w = 230
    x, y, line_h = 4, 4, 0
    placed = []
    for key, _, w, h in SPRITES:
        cell = sheets[key].crop((frame * w, 0, frame * w + w, h))
        if x + w > row_w:
            x, y = 4, y + line_h + 4
            line_h = 0
        placed.append((cell, x, y))
        x += w + 4
        line_h = max(line_h, h)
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
    save(preview(sheets), IMG / 'concept' / 'm4_sprites_x4.png')
    return sheets


def build():
    build_sprites()


if __name__ == '__main__':
    build()



