"""M9 그림(11~12장): 드란 산간 — 유안·호른 가르, 새 적 8종, 전투 배경 5장, 할름 마을 그림.

동료(유안)와 손님(호른 가르)은 왼쪽을, 적은 오른쪽을 본다(gen_battle.py·gen_m2.py·gen_m4.py 와 같은 약속).
모두 2프레임 대기 동작 — 6칸 동작 시트(공격·술법·피격·쓰러짐)와 걷기 4칸(party/yuan_walk.png)은 gen_anims.py 가 덧붙인다.
격자 문자는 pixel.PALETTE · gen_m4.M4_COLORS · gen_m7.M7_COLORS · gen_m8.M8_COLORS 에 아래 M9_COLORS(그리스 글자)를 더한 것.
  - 유안(10_외형설정 「6. 유안」): 정수리에 높이 묶은 검은 머리, 드러난 이마와 날카로운 눈, 발목까지 오는 흰 장포에 먹색 띠,
    넓은 소매(끝에 먹 얼룩), 허리의 붓통과 먹통, 등의 종이 두루마리 다발, 앞손에 든 주홍 부적 — 일행에서 하나뿐인 원색.
  - 호른 가르: 드란 용병 대장. 마흔 남짓, 희끗한 짧은 머리와 수염, 비뚤게 붙은 코, 회갈색 털 어깨걸이, 가죽 갑옷,
    짙은 녹색 속옷(드란의 색), 키보다 긴 창.
  - 양치기 개(털 긴 회백 개) · 숫염소(코믹 — 주홍 종이를 씹는다) · 산양 수컷(크게 휜 뿔) · 스라소니 · 까마귀 떼(셋이 한 덩이).
  - 굶은 탈영병·탈영 쇠뇌병: 자플랜 강철 회색과 벨류엔 남색이 섞인 누더기, 패인 볼. 탈영병은 낫, 쇠뇌병은 찌그러진 철모와 쇠뇌.
  - 남색 코트(우두머리): 징발대 탈영 마법사. 몸보다 큰 남색 코트를 목까지 채웠다(단추 하나는 실에 매달렸다), 패인 볼,
    떨어지려는 장화 밑창, 손바닥 위의 남색 불.
배경(안개 비탈·북쪽 망루·드란 산길·굽이의 밤·틈 한낮)과 할름 마을 그림(town.harlm)은 아래쪽에서 코드로 그린다 —
대화·명령 창이 덮는 y 198 아래는 단순하게 둔다.
"""
import math
import random
import sys

from PIL import Image, ImageDraw

from gen_m4 import CROW, M4_COLORS, breathing
from gen_m4_bg import finish, gradient, lerp, shade, speckle
from gen_m7 import M7_COLORS, mist_band, outlined, overlay
from gen_m8 import M8_COLORS
import hd_bg
import hd_draw
from pixel import IMG, PALETTE, breathe, grid_to_image, recolor, save, strip

M9_COLORS = {
    'κ': (30, 28, 36),      # 유안 검은 머리
    'λ': (70, 68, 82),      # 검은 머리 윤기
    'ψ': (188, 186, 176),   # 흰 장포 그늘
    'ι': (46, 44, 56),      # 먹색 띠·먹 얼룩·천 신
    'ρ': (232, 86, 44),     # 주홍 부적
    'σ': (166, 50, 34),     # 주홍 그늘
    'μ': (130, 114, 94),    # 드란 회갈색 털
    'ν': (94, 80, 66),      # 털 그늘
    'ξ': (170, 156, 132),   # 털 밝은 끝
    'γ': (62, 80, 58),      # 드란 짙은 녹색
    'δ': (42, 54, 40),      # 짙은 녹색 그늘
    'τ': (60, 50, 66),      # 남색 코트의 남색 불 바깥
    'φ': (88, 110, 196),    # 남색 불
    'χ': (186, 204, 255),   # 남색 불 심지
    'θ': (170, 140, 70),    # 산양 눈·염소 눈(노랑)
}
PAL = dict(PALETTE, **M4_COLORS, **M7_COLORS, **M8_COLORS, **M9_COLORS)
C = PAL


def sprite(rows, name, colors=None):
    img = grid_to_image(rows, name, PAL)
    return recolor(img, colors) if colors else img


def put(base, rows, name, xy, colors=None):
    base.alpha_composite(sprite(rows, name, colors), xy)
    return base


def dot(img, x, y, ch):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), C[ch] + (255,))


def behind(back, back_xy, front, size):
    """back 을 먼저, front 를 그 위에 — 등에 멘 것(두루마리 다발)을 몸 뒤에 둔다."""
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    out.alpha_composite(back, back_xy)
    out.alpha_composite(front, (0, 0))
    return out


# ───────── 유안 (왼쪽을 본다) ─────────

YUAN_SIDE = [
    "..........OOO",
    ".........OκκκO",
    ".........OκλκO",
    "..........OWO",
    "........OOκκκOO",
    "......OOκκκκλκκOO",
    ".....OκSSSSSSκκκκO",
    ".....OSκκSκκSκκκκO",
    ".....OSESSESSSκκκO",
    ".....OSSSSSSSsκκκO",
    "......OSSSSSSsκκO",
    ".......OSSssSOOO",
    "........OsssO",
    ".....OOWιWWWWOO",
    "....OWWWWιWWWWWO",
    "..OOWWWWWWιWWWWO",
    ".OSSWWWWWWWιWWWO",
    ".OSSWψWWWWWWιWψO",
    "..OOWψWWWWWWWιψO",
    "...OWψWιιιιιιιιO",
    "...OWψWOιιιιwιIO",
    "...OιρψOWWWWwWIO",
    "....OOOWWWWWWWψO",
    "....OWWWWWWWWWψO",
    "....OWWWWWψWWWWψO",
    "....OWWWWWψWWWWψO",
    "...OWWWWWWψWWWWWψO",
    "...OWWWWWWψWWWWWψO",
    "...OψψKψψψψψψKψψψO",
    ".....OιιO...OιιO",
    "....OιιιO..OιιιO",
    "....OOOOO..OOOOO",
]
# 앞손에 든 주홍 부적(먹 글씨 둘) — 손가락에 먹 얼룩
YUAN_TALISMAN = [
    "OOO",
    "OρO",
    "OρO",
    "OιO",
    "OρO",
    "OσO",
    "OOO",
]
# 등의 종이 두루마리 다발: 노끈으로 묶은 두루마리 셋, 어깨 너머로 끝이 솟는다
YUAN_SCROLLS = [
    ".OO.OO",
    "O#~O#~O",
    "O#~O#~O",
    ".O#~#~O",
    ".O#~#~O",
    ".OιιιιO",
    ".O#~#~O",
    "..O#~O",
    "..OOO",
]


def yuan():
    body = sprite(YUAN_SIDE, 'yuan')
    size = (body.width + 4, body.height)
    img = behind(sprite(YUAN_SCROLLS, 'yuan_scrolls'), (13, 9), body, size)
    put(img, YUAN_TALISMAN, 'yuan_talisman', (1, 9))
    dot(img, 3, 17, 'ι')  # 먹 묻은 손가락
    return img


# ───────── 호른 가르 (왼쪽을 본다, 손님) ─────────

HORN_SIDE = [
    "..O",
    ".OjO",
    ".OjO",
    "OjjjO",
    ".OjO.....OOOOO",
    ".OCO....ORRRRRO",
    ".OwO...ORRRrRRRO",
    ".OwO..ORSSSSRRrRO",
    ".OwO..OSSESSESRRO",
    ".OwO.OSSSSSSSSRRO",
    ".OwO..OSrSSrSSRO",
    ".OwO..OrrrrrrsRO",
    ".OwO...OOrrrsOO",
    ".OwO.OOμμμμμμμOO",
    ".OwOOξμμξμμμμξμμO",
    ".OwOμμμμμμμμμμννO",
    ".OwOνμνOAAAAAOνμνO",
    "OSSSOOOAAAaAAAAOμνO",
    "OSSSγγAAAAaAAAAAOνO",
    ".OwOγδAAAAaAAAAAOγO",
    ".OwOOOAAAAaAAAAOγγO",
    ".OwO.OBBBBCBBBBOSSO",
    ".OwO.OAAAAAAAAAOOO",
    ".OwO.OγγγγγγγγγO",
    ".OwO.OγγγδOγγγδO",
    ".OwO.OγγδO.OγγδO",
    ".OwO.OγγδO.OγγδO",
    ".OwO.OBBBO.OBBBO",
    ".OwO.OBBBO.OBBBO",
    ".OwOOBBBBO.OBBBBO",
    ".OOOOOOOOO.OOOOOO",
]


def horn():
    return sprite(HORN_SIDE, 'horn')


# ───────── 짐승 (오른쪽을 본다) ─────────

# 양치기 개: 털 긴 회백 개 — 목둘레 갈기, 등의 짙은 털, 북실한 꼬리, 흰 가슴·다리. 칠만 한 격자(외곽선은 outlined).
HERD_DOG = [
    "..............................",
    ".....................dd.dd....",
    "....................ddddddd...",
    "...................dkkkkkkd...",
    "..................dkkkkOkkkk..",
    "..d...............dkkkkkkkkkdO",
    ".ddd.............ddkkkkllllll.",
    ".dkdd...........dddkkklllll...",
    "..dkdd...ddddddddddddkllll....",
    "...dkkddddddddddddddddllll....",
    "....dkkkkkkkkkkkkkkkkklll.....",
    "....kkkkkkkkkkkkkkkkkklll.....",
    "....kkkkkkkkkkkkkkkkkklll.....",
    "....lkkkk.kkkl...kkkkll.......",
    ".....kkl..kkl.....kkl.l.......",
    ".....kl...kl......kl..l.......",
    ".....ll...ll......ll..ll......",
    "....lll..lll.....lll.lll......",
]
HERD_DOG_COLORS = {C['k']: (170, 164, 150), C['d']: (92, 88, 82), C['l']: (222, 218, 204)}


def herd_dog():
    return outlined(sprite(HERD_DOG, 'herd_dog', HERD_DOG_COLORS))


# 숫염소: 흰 털, 뒤로 짧게 휜 뿔(K), 긴 턱수염, 노란 가로 눈(θ). 입에 주홍 종이 한 귀퉁이를 물고 씹는다.
BILLY_GOAT = [
    "......................KK....",
    ".....................KKK....",
    "....................KK.K....",
    "...................KKll.....",
    "..................lllllll...",
    "..................llllθOll..",
    "..l...............lllllllll.",
    ".lll.............lllllllllOρ",
    "..lll...........lllll..llρσ.",
    "...llkkkkkkkkkkkklll...ll...",
    "...lkkkkkkkkkkkkkkll...ll...",
    "...kkkkkkkkkkkkkkkll...l....",
    "...kkkkkkkkkkkkkkkkl...l....",
    "...kkkkkkkkkkkkkkkk.........",
    "....kkk.kk.....kk.kk........",
    "....kk..kk.....kk.kk........",
    "....kk..kk.....kk.kk........",
    "....KK..KK.....KK.KK........",
]
GOAT_COLORS = {C['k']: (214, 208, 190), C['l']: (232, 228, 214), C['K']: (150, 136, 112)}


def billy_goat():
    img = outlined(sprite(BILLY_GOAT, 'billy_goat', GOAT_COLORS))
    return img


# 산양 수컷: 회갈색 몸, 짙은 다리 줄무늬, 등 뒤로 크게 휘어 넘어가는 마디진 뿔(K·l).
IBEX = [
    "...................KKKKK........",
    ".................KKlKKlKKK......",
    "...............KKlK.....KlK.....",
    "..............KlK........KKK....",
    ".............KK...........dK....",
    "..........................ddd...",
    ".........................dkkkd..",
    "........................dkkkOkd.",
    "..........ddddddd......dkkkkkkkk",
    "......ddddkkkkkkkdddddddkkkkkdd.",
    "....ddkkkkkkkkkkkkkkkkkkkkkd.d..",
    "...dkkkkkkkkkkkkkkkkkkkkkkd.....",
    "..dkkkkkkkkkkkkkkkkkkkkkkkd.....",
    "..dkkkkkkkkkkkkkkkkkkkkkkld.....",
    "..dkkkkllllllllllllllkkklld.....",
    "...dkkllllllllllllllllkkld......",
    "....dkkd.dkd.....dkkd.dkd.......",
    "....dkd..dkd......dkd.dkd.......",
    "....dkd..dkd......dkd.dkd.......",
    "....ddd..ddd......ddd.ddd.......",
    "....QQ...QQ.......QQ..QQ........",
]
IBEX_COLORS = {C['k']: (146, 124, 96), C['d']: (88, 72, 58), C['l']: (196, 182, 156), C['K']: (120, 104, 82), C['Q']: (40, 36, 34)}
IBEX_HORN = (196, 180, 140)


def ibex():
    img = outlined(sprite(IBEX, 'ibex', IBEX_COLORS))
    # 뿔 마디: 바깥 줄의 밝은 칸
    px = img.load()
    for y in range(0, 6):
        for x in range(img.width):
            if px[x, y][3] and px[x, y][:3] == IBEX_COLORS[C['l']]:
                px[x, y] = IBEX_HORN + (255,)
    return img


# 스라소니: 웅크려 노리는 자세. 황갈색에 점무늬(d), 귀 끝의 검은 깃(O), 볼의 갈기(l), 짧은 꼬리 끝이 검다.
LYNX = [
    "........................O...O.",
    "........................d...d.",
    ".......................dkd.dkd",
    "......................dkkkkkkd",
    "..............kkkkkkkkkkkkkkkk",
    "..O.......kkkkkkdkkkkkkkθOkkkk",
    "..dkkkkkkkkdkkkkkkkdkkkkkkklldO",
    "...kkkdkkkkkkkkdkkkkkkkdllllll.",
    "...kkkkkkkdkkkkkkkkdkkklldldll.",
    "...kkdkkkkkkkkdkkkkkkkkkllllll.",
    "...kkkkkkdkkkkkkkkkdkkkkklll...",
    "....kkkkkkkkkkkkkkkkkkkkkkl....",
    "....lkkkllllllllllllkkkkkk.....",
    "....lkkl.........lkkl..kkl.....",
    "...lkkl..........lkkl...kkl....",
    "...llll.........llll....llll...",
]
LYNX_COLORS = {C['k']: (190, 154, 106), C['d']: (118, 88, 58), C['l']: (226, 210, 180)}


def lynx():
    return outlined(sprite(LYNX, 'lynx', LYNX_COLORS))


# 까마귀 떼: 땅에 선 까마귀 하나(CROW)와 날개 친 까마귀 둘. 둘째 프레임에서 날개가 내려간다.
CROW_FLY_UP = [
    "...O......O...",
    "..OXO....OXO..",
    "..ODXO..OXDO..",
    "...ODXOOXDO...",
    ".OOOODDDDDOOO.",
    "ODDDDDDDDDDWIO",
    ".OODDOOOOODDO.",
    "...OO.....OO..",
]
CROW_FLY_DOWN = [
    "..............",
    "...OOOOOO.OO..",
    ".OODDDDDDODDO.",
    "ODDDDDDDDDDWIO",
    ".OODDXDDDDOOO.",
    "...ODXXDDO....",
    "...OXDDXO.....",
    "....OOOO......",
]


def crow_flock(frame):
    img = Image.new('RGBA', (40, 28), (0, 0, 0, 0))
    ground = sprite(CROW, 'crow')
    if frame:
        ground = breathe(ground, 12)
    up, down = sprite(CROW_FLY_UP, 'crow_up'), sprite(CROW_FLY_DOWN, 'crow_down')
    a, b = (up, down) if frame == 0 else (down, up)
    img.alpha_composite(a, (6, 0 if frame == 0 else 1))
    img.alpha_composite(b, (25, 9 if frame == 0 else 8))
    img.alpha_composite(ground, (8, 13))
    return img


# ───────── 탈영병 (오른쪽을 본다) ─────────

# 굶은 탈영병: 머리에 감은 누더기 천, 패인 볼(s), 남색 웃옷(N)에 회색 자플랜 천(G·f)을 덧댄 누더기, 회색 바지, 헝겊 감은 발.
# 앞손에 낫(나무 자루 w, 휜 날 j·i).
DESERTER = [
    "...................OOOO",
    "...................OjjjO",
    "........OOOOO.....OiOOjO",
    ".......O{{}{{O....OO..OjO",
    "......O{{{{{{{O.......OjO",
    "......O}HSSSSSO......OjO",
    "......O}SSSSESO......OOwO",
    "......O}SsSSSSSO......OwO",
    ".......OSsSSsSO......OwO",
    "........OOsssO.......OwO",
    "......OONNGGNNOO....OwO",
    ".....ONNNNGGNNNNO..OSSO",
    "....OnNNNNGfNNNNNOOSSO",
    "....OnNNNNNGNNNNNNSSO",
    "....OnGGNNNNNNNNNOOO",
    "....OnGfNNNNNNNNNO",
    "....OBBBBBBBBBBBBO",
    "....OfGGGGGGGGGGGO",
    "....OfGGfGGGGfGGGO",
    ".....OfGO.OGGfGO",
    ".....OfGO..OfGGO",
    ".....OGGO..OfGO",
    ".....O{{O..O{{O",
    "....O{{}O.O{{}O",
    "....OOOOO.OOOOO",
]

# 탈영 쇠뇌병: 찌그러진 강철 철모(진홍 없음), 목에 감은 회색 천, 남색 웃옷에 회색 덧댄 소매, 회색 바지. 두 손으로 쇠뇌를 겨눈다.
DESERTER_XBOW = [
    "......OOOOOO",
    ".....OjjjOjjO",
    "....OjiiiOiijO",
    "....OiiiiiiiiO",
    "..OOIIIIIIIIIIOO",
    "....OHSSSSSSOO",
    "....OHSSSSSESO",
    ".O.OOHSsSSSSSSO",
    "OzOzO.OSsSSsSSO",
    "OzOzO..O{{}{{O",
    "OBBBO.ONNNGGNNOO.........O",
    "OBBBONNNNNGGNNNNO.......OiO",
    "OBBBONNNNNNGfNNNNO......OiO",
    "OBBBOGGNNNNNNNNSSOOOOOOOOiOOO",
    "OBBBOGfNNNNNNNNSSwwwwwwwwizzjO",
    "OBBBONNNNNNNNNNNOOOSSOOOOiOOO",
    ".OOOONNNNNNNNNNO..OSSO..OiO",
    "....OBBBBBBBBCBBBO......OiO",
    "....OfGGGGGGGGGGGO.......O",
    "....OfGGfGGGGfGGGO",
    "....OfGGOOOOfGGGO",
    ".....OfGO..OGfGO",
    ".....OGGO..OfGO",
    ".....O{{O..O{{O",
    "....O{{}O.O{{}O",
    "....OOOOO.OOOOO",
]
# 남색은 바래고 회색은 더러워졌다(누더기)
RAG_COLORS = {C['N']: (44, 56, 92), C['n']: (30, 38, 64), C['G']: (118, 116, 110), C['f']: (84, 82, 80)}


def deserter():
    return sprite(DESERTER, 'deserter', RAG_COLORS)


def deserter_xbow():
    return sprite(DESERTER_XBOW, 'deserter_xbow', RAG_COLORS)


# ───────── 남색 코트 (우두머리, 오른쪽을 본다) ─────────

# 징발대 탈영 마법사. 헝클어진 검은 머리, 패인 볼, 몸보다 큰 남색 코트를 목까지 채웠다(황동 단추 줄 C, 하나는 실에 매달려
# 아래로 처졌다), 손등까지 덮는 긴 소매, 발목까지 오는 자락, 밑창이 떨어지려는 장화. 앞손 위에 남색 불(τ·φ·χ).
NAVY_COAT = [
    ".........OOOOOO",
    "........OXDDXDDO",
    ".......ODDXDDDDDO",
    ".......ODDDDDDDDO",
    "......ODDDDSSSSSO",
    "......ODDDSSSSSESO",
    "......ODDSsSSSSSSSO",
    ".......ODSsSSSssSO",
    "........OSsSSSsSO",
    "........OOssssOO",
    "......OOONNCNNOOO",
    "....OONNNNNCNNNNNOO",
    "...ONNNNNNNLNNNNNNNO",
    "..ONNNNNNNNCNNNNNNNNO",
    "..ONNNONNNNLNNNNNONNNO",
    "..ONNNONNNNCNNNNNONNNNO",
    "..ONNNONNNNLNNNNNOONNNNO",
    "..ONNNONNNNLNNNNNO.ONNNNO",
    "..ONNNONNNNLzNNNNO..ONNNO",
    "..OnNNONNNNLCNNNNO..ONNSO",
    "..OnNNONNNNLNNNNNO...OOO",
    "..OnNSONNNNCNNNNNO",
    "..OOOOONNNNLNNNNNO",
    "...ONNNNNNNLNNNNNNO",
    "...ONNNNNNNLNNNNNNO",
    "...ONNNNNNNLNNNNNNNO",
    "...OnNNNNNNLNNNNNNNO",
    "..OnNNNNNNNLNNNNNNNO",
    "..OnNNNNNNNLNNNNNNNNO",
    "..OnNNNNNNNLNNNNNNNNO",
    "..OnNNNNNNNLNNNNNNNNO",
    "..OnnNNNNNOONNNNNNNnO",
    "..OOOOOOOO..OOOOOOOOO",
    ".....OnnO....OnnO",
    ".....OBBO....OBBO",
    "....OBBBO...OBBBO",
    "....OOOOO..OBOOOO",
    "...........OO",
]
NAVY_FLAME = [
    "....τ....",
    "...τφ..τ.",
    "..τφφτ.φ.",
    ".τφχφφτφ.",
    ".τφχχφφτ.",
    "τφχχχχφτ.",
    ".τφχχφφτ.",
    "..ττφφττ.",
]


def navy_coat(frame=0):
    img = Image.new('RGBA', (40, 40), (0, 0, 0, 0))
    body = sprite(NAVY_COAT, 'navy_coat', {C['N']: (40, 52, 94), C['n']: (26, 34, 64), C['L']: (60, 76, 124)})
    if frame:
        body = breathe(body, 31)
    ox = 6
    img.alpha_composite(body, (ox, 40 - body.height))
    # 단추 하나는 실에 매달려 아래로 처졌다(그래도 채워져 있다)
    flame = sprite(NAVY_FLAME, 'navy_flame')
    if frame:
        flame = flame.transpose(Image.FLIP_LEFT_RIGHT)
    img.alpha_composite(flame, (ox + 20, 40 - body.height + 11 + frame))
    return img


# ───────── 시트 ─────────

SPRITES = [
    # (키, 파일, 프레임 폭, 높이)
    ('party.yuan.battle', 'party/yuan_battle.png', 32, 32),
    ('party.horn.battle', 'party/horn_battle.png', 32, 32),
    ('enemy.herd_dog', 'enemy/herd_dog.png', 32, 20),
    ('enemy.billy_goat', 'enemy/billy_goat.png', 32, 22),
    ('enemy.ibex', 'enemy/ibex.png', 36, 24),
    ('enemy.lynx', 'enemy/lynx.png', 32, 18),
    ('enemy.crow_flock', 'enemy/crow_flock.png', 40, 28),
    ('enemy.deserter', 'enemy/deserter.png', 32, 32),
    ('enemy.deserter_xbow', 'enemy/deserter_xbow.png', 32, 32),
    ('enemy.navy_coat', 'enemy/navy_coat.png', 40, 40),
]


def make_sheets():
    return {
        'party.yuan.battle': breathing(yuan(), 32, 32, 26),
        'party.horn.battle': breathing(horn(), 32, 32, 22),
        'enemy.herd_dog': breathing(herd_dog(), 32, 20, 14),
        'enemy.billy_goat': breathing(billy_goat(), 32, 22, 15),
        'enemy.ibex': breathing(ibex(), 36, 24, 17),
        'enemy.lynx': breathing(lynx(), 32, 18, 12),
        'enemy.crow_flock': strip([crow_flock(0), crow_flock(1)]),
        'enemy.deserter': breathing(deserter(), 32, 32, 19),
        'enemy.deserter_xbow': breathing(deserter_xbow(), 32, 32, 20),
        'enemy.navy_coat': strip([navy_coat(0), navy_coat(1)]),
    }


def preview(sheets, scale=4, frame=0):
    """새 스프라이트의 한 프레임씩을 어두운 바탕에 늘어놓은 확인용 그림(맨 앞은 견줄 켈리·탈영병)."""
    refs = [Image.open(IMG / 'party' / 'kelly_battle.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST),
            Image.open(IMG / 'enemy' / 'marauder.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST)]
    cells = refs + [sheets[key].crop((frame * w, 0, frame * w + w, h)) for key, _, w, h in SPRITES]
    row_w = 260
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
    save(preview(sheets), IMG / 'concept' / 'm9_sprites_x4.png')
    return sheets


# ───────── 전투 배경 ─────────

W, H = 480, 270
FOG = (214, 218, 216)
BARLEY = ((206, 170, 86), (228, 196, 110), (172, 136, 64))
STUBBLE = ((178, 158, 106), (200, 182, 128), (148, 126, 84))
GRASS = ((102, 120, 78), (124, 140, 90), (84, 100, 64))


def wash(img, color, alpha, box=None):
    """안개·어둠 한 겹: 이 뒤(앞쪽)에 그리는 것은 덜 흐리다."""
    overlay(img, lambda od: od.rectangle(box or [0, 0, img.width, img.height], fill=color + (alpha,)))


def mountains(d, x0, x1, base, peaks, color, rnd, snow=None, snow_line=0, jag=2, shadow=0.86):
    """봉우리 [(x, y, 기울기)] 를 이은 산줄기. 오른쪽 면은 그늘, snow 면 snow_line 위를 눈으로 덮는다(아래 끝은 들쭉날쭉)."""
    pts = []
    for x in range(x0, x1 + 4, 4):
        y = min(py + abs(x - px) * sl for px, py, sl in peaks)
        pts.append((x, min(base, y + rnd.randint(-jag, jag))))
    d.polygon([(x0, base)] + pts + [(x1, base)], fill=color)
    for px, py, sl in peaks:
        foot = (base - py) / sl
        d.polygon([(px, py), (px + foot * 0.9, base), (px + foot * 0.25, base)], fill=shade(color, shadow))
    if snow:
        for px, py, sl in peaks:
            if py >= snow_line:
                continue
            reach = (snow_line - py) / sl
            seg = [(x, y) for x, y in pts if abs(x - px) <= reach + 2 and y < snow_line]
            if len(seg) < 2:
                continue
            low = [(x, snow_line + (3 if i % 2 else -1) + rnd.randint(-1, 1)) for i, (x, _) in enumerate(reversed(seg))]
            d.polygon(seg + low, fill=snow)
            shaded = [(x, y) for x, y in low if x > px]
            if len(shaded) >= 2:
                d.polygon([(px, py)] + shaded, fill=shade(snow, 0.88))
    return pts


def drystone(d, x0, x1, y0, y1, color, rnd):
    """마른 돌담(계단밭 축대): 회반죽 없이 쌓은 납작한 돌 — 줄눈은 어둡고 돌 윗가장자리는 밝다, 맨 위는 갓돌."""
    h = y1 - y0
    d.rectangle([x0, y0, x1, y1], fill=shade(color, 0.6))
    if h <= 2:
        d.line([(x0, y0), (x1, y0)], fill=shade(color, 1.1))
        return
    lo, hi = max(2, h // 4), max(3, h // 3 + 1)
    y = y0
    while y < y1:
        rh = rnd.randint(lo, hi)
        x = x0 - rnd.randint(0, rh * 2)
        while x < x1:
            w = rnd.randint(rh + 1, rh * 3 + 1)
            tone = shade(color, rnd.choice((0.84, 0.92, 1.0, 1.0, 1.08, 1.14)))
            a, b = max(x0, x + 1), min(x1, x + w - 1)
            if b > a:
                d.rectangle([a, y + 1, b, min(y1, y + rh - 1)], fill=tone)
                d.line([(a, y + 1), (b, y + 1)], fill=shade(tone, 1.12))
                if hd_draw.current() > 1 and rh > 2:
                    with hd_draw.fine():
                        d.line([(a, min(y1, y + rh - 1) + 0.5), (b + 0.5, min(y1, y + rh - 1) + 0.5)], fill=shade(tone, 0.74))
                        d.line([(b + 0.5, y + 1), (b + 0.5, min(y1, y + rh - 1) + 0.5)], fill=shade(tone, 0.8))
            x += w
        y += rh
    d.line([(x0, y0), (x1, y0)], fill=shade(color, 1.2))


def field(d, x0, x1, y0, y1, colors, rnd, tall=False):
    """계단밭 윗면: 익은 보리(이삭이 선다)·그루터기·풀."""
    base, hi, lo = colors
    d.rectangle([x0, y0, x1, y1], fill=base)
    for _ in range(max(1, (x1 - x0) * (y1 - y0 + 1) // 5)):
        x, y = rnd.randint(x0, x1), rnd.randint(y0, y1)
        if tall:
            d.line([(x, y), (x, y - rnd.randint(1, 3))], fill=rnd.choice((hi, lo)))
        else:
            d.point((x, y), fill=rnd.choice((hi, lo)))
    if hd_draw.current() > 1:
        r = random.Random(x0 * 7 + y0 * 131 + x1)
        with hd_draw.fine():
            for _ in range(max(1, (x1 - x0) * (y1 - y0 + 1) // 3)):
                x, y = r.uniform(x0, x1), r.uniform(y0, y1 + 0.5)
                if tall:
                    d.line([(x, y), (x + r.uniform(-0.5, 0.5), y - r.uniform(1, 2.5))], fill=shade(r.choice((hi, lo)), r.choice((1.0, 1.12))))
                else:
                    d.point((x, y), fill=r.choice((hi, lo, base)))


def stook(d, x, y, s, color=BARLEY[0]):
    """세워 둔 보리 단: 끝이 벌어진 다발과 허리 끈."""
    d.polygon([(x - s, y), (x - s // 2, y - s * 2), (x + s // 2, y - s * 2), (x + s, y)], fill=color)
    d.line([(x - s // 2, y - s * 2), (x - s, y)], fill=shade(color, 1.14))
    d.line([(x + s // 2, y - s * 2), (x + s, y)], fill=shade(color, 0.8))
    d.line([(x - s // 2 - 1, y - s), (x + s // 2 + 1, y - s)], fill=shade(color, 0.62))
    for k in range(-1, 2):
        d.point((x + k * max(1, s // 2), y - s * 2 - 1), fill=shade(color, 1.2))
    if hd_draw.current() > 1 and s >= 2:
        with hd_draw.fine():
            for k in range(-2, 3):
                d.line([(x + k * s * 0.18, y - s * 2 + 0.5), (x + k * s * 0.4, y - 0.5)], fill=shade(color, 0.86 if k % 2 else 1.1))


def terrace(img, rnd, top, field_h, wall_h, colors, wall_color, x0=0, x1=W, amp=4.0, period=80.0, tilt=0.0, phase=0.0, tall=False,
            stooks=0, skirt=16):
    """계단밭 한 층: 위가 밭(윗층의 바닥), 아래가 축대의 앞면. 줄마다 등고선(top + 물결 + 기울기)을 따라 휘어 붙인다.
    축대 아래로 skirt 만큼 돌을 더 쌓아 두어 앞층과 사이에 빈틈이 생기지 않는다(앞층이 덮는다)."""
    sw, sh = x1 - x0, field_h + wall_h + skirt
    strip = Image.new('RGB', hd_draw.size(sw, sh))
    sd = hd_draw.draw(strip)
    field(sd, 0, sw - 1, 0, field_h - 1, colors, rnd, tall=tall)
    for _ in range(stooks):
        stook(sd, rnd.randint(4, sw - 4), field_h - 1 - rnd.randint(0, max(0, field_h // 3)), max(1, field_h // 4))
    drystone(sd, 0, sw - 1, field_h, sh - 1, wall_color, rnd)
    sd.line([(0, field_h + wall_h - 1), (sw, field_h + wall_h - 1)], fill=shade(wall_color, 0.5))
    y_of = lambda x: top + amp * math.sin(x / period + phase) + tilt * (x - W / 2)  # noqa: E731
    s = hd_draw.current()
    for j in range(strip.width):
        img.paste(strip.crop((j, 0, j + 1, strip.height)), (x0 * s + j, round(y_of(x0 + j / s) * s)))
    return y_of


def stubble_floor(img, d, y0, colors, rnd, rows=True, straw=60):
    """서는 자리(이 층의 바닥): 앞으로 밝아지는 띠, 멀리서 가까이로 벌어지는 그루터기 줄, 흩어진 짚."""
    gradient(d, y0, H, colors[0], colors[1], steps=7)
    speckle(img, (0, y0 + 1, W, H), lerp(colors[0], colors[1], 0.5), (-14, -8, 8, 12), 1600, rnd)
    hd_bg.stubble(img, (0, y0 + 2, W, H), (colors[0], colors[1], lerp(colors[0], colors[1], 0.5)), 1400, y0 * 3 + 1)
    if rows:
        y, gap = y0 + 3, 3.0
        while y < H:
            t = (y - y0) / (H - y0)
            base = lerp(colors[0], colors[1], t)
            step = 3 + round(t * 3)
            x = rnd.randint(0, step)
            while x < W:
                h = 1 + round(t * 2)
                d.line([(x, y), (x, y - h)], fill=shade(base, rnd.choice((1.14, 1.2, 0.82))))
                x += step + rnd.randint(0, 2)
            y += round(gap)
            gap = gap * 1.22 + 0.4
    for _ in range(straw):
        x, y = rnd.randint(0, W), rnd.randint(y0 + 4, H)
        ln = 2 + (y - y0) / 30
        d.line([(x, y), (x + ln, y - ln * 0.4)], fill=rnd.choice(BARLEY))


def floor_stones(d, y0, rnd, n, color=(150, 146, 136)):
    """바닥 가장자리의 돌(가운데 서는 자리는 비운다)."""
    for _ in range(n):
        x, y = rnd.randint(0, W), rnd.randint(y0 + 4, 196)
        if 30 < x < 450 and y > y0 + 30:
            continue
        pebble(d, x, y, 1.5 + (y - y0) / 22, color)


def outcrop(img, poly, rock, rnd, grass=None):
    """바위 둔덕: 모난 바위 면을 겹쳐 칠하고(가장자리 밖으로는 넘치지 않는다), 윗가장자리는 밝게, 틈마다 풀."""
    d = hd_draw.draw(img)
    d.polygon(poly, fill=rock)
    layer = img.copy()
    ld = hd_draw.draw(layer)
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    for _ in range(int((max(xs) - min(xs)) * (max(ys) - min(ys)) / 160)):
        cx, cy = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
        w, h = rnd.randint(8, 22), rnd.randint(6, 14)
        quad = [(cx - w / 2 + rnd.randint(-3, 3), cy - h / 2), (cx + w / 2, cy - h / 2 + rnd.randint(-3, 3)),
                (cx + w / 2 + rnd.randint(-3, 3), cy + h / 2), (cx - w / 2, cy + h / 2 + rnd.randint(-3, 3))]
        tone = shade(rock, rnd.choice((0.84, 0.9, 0.96, 1.04, 1.1)))
        ld.polygon(quad, fill=tone)
        ld.line(quad[:2], fill=shade(tone, 1.16))
        ld.line(quad[2:], fill=shade(tone, 0.76))
    if grass:
        for _ in range(int((max(xs) - min(xs)) / 3)):
            x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
            for _ in range(3):
                ld.line([(x, y), (x + rnd.randint(-2, 2), y - rnd.randint(1, 4))], fill=rnd.choice(grass))
    box = (min(xs), min(ys), max(xs), max(ys))
    area = (box[2] - box[0]) * (box[3] - box[1])
    hd_bg.cracks(layer, box, shade(rock, 0.7), int(area / 260), int(box[0] * 13 + box[1]), steps=(2, 4))
    hd_bg.dots(layer, box, (shade(rock, 1.18), shade(rock, 0.82), (130, 146, 104)), int(area / 6), int(box[0] * 17 + box[3]))
    mask = Image.new('L', img.size, 0)
    hd_draw.draw(mask).polygon(poly, fill=255)
    img.paste(layer, mask=mask)
    hd_draw.draw(img).line(poly[1:-1], fill=shade(rock, 1.2))


def edge_fog(img, width, color, alpha, rnd):
    """양옆의 흰 안개 벽: 가장자리에서 짙고 안쪽으로 옅어지는 세 겹, 겹의 안쪽 끝은 물결처럼 들쭉날쭉하다."""
    def draw(od):
        for frac in (1.0, 0.82, 0.64, 0.46, 0.28):
            a = alpha // 5
            ph = rnd.uniform(0, 6)
            for y in range(H):
                reach = width * frac + 9 * math.sin(y / 17 + ph) + 4 * math.sin(y / 5 + ph * 2)
                od.line([(0, y), (reach, y)], fill=color + (a,))
                od.line([(W - 1 - reach, y), (W - 1, y)], fill=color + (a,))
    overlay(img, draw)


def soft_glow(img, x, y, r, color, alpha, squash=1.0):
    """여러 겹으로 옅어지는 불빛(squash 로 납작하게 — 땅에 드리운 빛)."""
    def draw(od):
        for k in range(5):
            rr = r * (1 - k * 0.18)
            od.ellipse([x - rr, y - rr * squash, x + rr, y + rr * squash], fill=color + (alpha // 5,))
    overlay(img, draw)


def pebble(d, x, y, r, color):
    """길 위 잔돌: 납작한 돌, 위는 밝고 아래 한 줄 그늘."""
    d.ellipse([x - r, y - r * 0.5, x + r, y + r * 0.5], fill=color)
    d.line([(x - r * 0.6, y - r * 0.5), (x + r * 0.4, y - r * 0.5)], fill=shade(color, 1.18))
    d.line([(x - r * 0.7, y + r * 0.5 + 1), (x + r * 0.7, y + r * 0.5 + 1)], fill=shade(color, 0.7))


def worn_path(img, top_x0, top_x1, y0, bot_x0, bot_x1, color, alpha, rnd):
    """밟혀 다져진 길: 가장자리가 들쭉날쭉한 띠를 옅게 덧칠한다."""
    def draw(od):
        for y in range(y0, H):
            t = (y - y0) / (H - y0)
            a = top_x0 + (bot_x0 - top_x0) * t + rnd.randint(-2, 2)
            b = top_x1 + (bot_x1 - top_x1) * t + rnd.randint(-2, 2)
            od.line([(a, y), (b, y)], fill=color + (alpha,))
    overlay(img, draw)


def cairn(d, x, base, h, color):
    """돌탑: 납작한 돌을 점점 작게 쌓은 탑."""
    y, w = base, h * 0.55
    while w > 1:
        sh = max(2, round(w * 0.45))
        d.ellipse([x - w, y - sh, x + w, y], fill=color, outline=shade(color, 0.8))
        y -= sh - 1
        w *= 0.72


def watchtower(d, cx, base, w, h, rnd, stone_c=(150, 146, 136), roof_c=(70, 74, 84), wood=(96, 74, 52), lit=False, flag=True):
    """드란 망루: 마른 돌을 둥글게 쌓은 탑, 좁은 살창, 꼭대기에 나무 망대와 판석 지붕, 산과 창 깃발(짙은 녹색)."""
    x0, x1 = cx - w // 2, cx + w // 2
    top = base - h
    for x in range(x0, x1 + 1):
        t = (x - x0) / max(1, x1 - x0)
        d.line([(x, top), (x, base)], fill=shade(stone_c, 1.12 - 0.36 * t))
    y = top + 2
    while y < base:
        x = x0 + rnd.randint(0, 3)
        while x < x1:
            ln = rnd.randint(3, 6)
            d.line([(x, y), (min(x1, x + ln - 1), y)], fill=shade(stone_c, 0.66))
            x += ln + 1
        y += rnd.randint(3, 4)
    d.line([(x0, top), (x0, base)], fill=shade(stone_c, 0.6))
    d.line([(x1, top), (x1, base)], fill=shade(stone_c, 0.5))
    for wy in (top + h // 4, top + h // 2):
        d.rectangle([cx - 1, wy, cx + 1, wy + max(3, h // 12)], fill=(250, 196, 110) if lit else (40, 38, 42))
    dw = max(3, w // 4)
    d.rectangle([cx - dw // 2, base - max(6, h // 6), cx + dw // 2, base], fill=(46, 40, 38))
    ph = max(6, h // 6)
    py = top - ph
    d.rectangle([x0 - 2, top - 1, x1 + 2, top + 1], fill=shade(wood, 1.15))
    for x in (x0 - 1, cx - 1, x1):
        d.line([(x, py), (x, top)], fill=wood, width=1)
    d.line([(x0 - 1, top - ph // 2), (x1 + 1, top - ph // 2)], fill=shade(wood, 0.9))
    d.polygon([(x0 - 5, py + 1), (cx, py - ph - 3), (x1 + 5, py + 1)], fill=roof_c)
    d.line([(x0 - 5, py + 1), (x1 + 5, py + 1)], fill=shade(roof_c, 0.6))
    d.line([(cx, py - ph - 3), (x1 + 5, py + 1)], fill=shade(roof_c, 0.8))
    if flag:
        d.line([(cx, py - ph - 3), (cx, py - ph - 12)], fill=(70, 58, 46))
        d.polygon([(cx + 1, py - ph - 12), (cx + 9, py - ph - 10), (cx + 1, py - ph - 7)], fill=(62, 80, 58))
        d.point((cx + 3, py - ph - 10), fill=(214, 210, 196))


def dran_house(d, x, base, w, h, rnd, stone_c=(146, 140, 128), roof_c=(74, 78, 90), lit=False):
    """드란 돌집: 마른 돌 벽, 낮은 판석 지붕, 작은 깊은 창, 판자 문, 돌 굴뚝. 굴뚝 끝 자리를 돌려준다(연기)."""
    drystone(d, x, x + w, base - h, base, stone_c, rnd)
    rh = max(4, h // 2)
    d.polygon([(x - 3, base - h + 1), (x + w // 2, base - h - rh), (x + w + 3, base - h + 1)], fill=roof_c)
    for k in range(1, rh, 2):
        yy = base - h - rh + k
        half = (w // 2 + 3) * k / rh
        d.line([(x + w // 2 - half, yy), (x + w // 2 + half, yy)], fill=shade(roof_c, 0.84))
    d.line([(x - 3, base - h + 1), (x + w + 3, base - h + 1)], fill=shade(roof_c, 0.6))
    if w >= 10:
        wx = x + w // 4
        d.rectangle([wx, base - h + 3, wx + max(1, w // 8), base - h + 3 + max(1, h // 4)], fill=(240, 190, 110) if lit else (34, 32, 36))
    dw = max(2, w // 6)
    d.rectangle([x + w * 2 // 3, base - max(3, h * 2 // 3), x + w * 2 // 3 + dw, base], fill=(86, 64, 46))
    cx = x + w - max(3, w // 5)
    d.rectangle([cx, base - h - rh + 1, cx + max(1, w // 10), base - h - 1], fill=shade(stone_c, 0.8))
    return (cx, base - h - rh)


def smoke_line(img, x, y, n, rnd, color=(200, 200, 196), alpha=110, straight=False):
    def draw(od):
        for k in range(n):
            r = 1 + k * (0.3 if straight else 0.7)
            cx = x + (0 if straight else k * 0.8 + rnd.uniform(-0.5, 0.5))
            od.ellipse([cx - r, y - k * 4 - r, cx + r, y - k * 4 + r], fill=color + (max(20, alpha - k * 6),))
    overlay(img, draw)


def dran_mist(seed=52):
    """안개 비탈(「한패구나」): 두꺼운 산안개 속 계단밭 비탈. 층층의 마른 돌담이 위로 갈수록 안개에 지워지고, 맨 위에 흐린 돌탑과
    곧게 오르는 연기 한 줄. 양옆은 흰 안개 벽 — 가운데만 조금 맑다. 서는 자리는 벤 보리의 그루터기 층."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    gradient(d, 0, 100, (198, 202, 202), (220, 222, 218), steps=8)
    d = hd_draw.draw(img)
    layers = [(30, 2, 2), (35, 2, 3), (41, 3, 4), (48, 3, 5), (57, 4, 7), (68, 5, 9), (82, 6, 12)]
    for k, (top, fh, wh) in enumerate(layers):
        colors = (STUBBLE, GRASS, BARLEY)[k % 3]
        terrace(img, rnd, top, fh, wh, colors, (120, 118, 112), amp=1 + k * 0.6, period=60 + k * 10, tilt=-0.03, phase=k * 1.3,
                tall=colors is BARLEY, stooks=2 if colors is STUBBLE else 0)
        if k == 1:
            d = hd_draw.draw(img)
            cairn(d, 300, 33, 12, (140, 140, 136))
            smoke_line(img, 300, 20, 8, rnd, color=(160, 160, 158), alpha=100, straight=True)
        wash(img, FOG, 50 if k < len(layers) - 1 else 22)
    d = hd_draw.draw(img)
    stubble_floor(img, d, 99, ((166, 156, 118), (186, 176, 138)), rnd)
    floor_stones(d, 99, rnd, 24, (156, 152, 142))
    overlay(img, lambda od: [od.rectangle([0, 99 + k * 6, W, 99 + k * 6 + 5], fill=FOG + (max(0, 60 - k * 9),)) for k in range(8)])
    edge_fog(img, 96, (236, 238, 234), 100, rnd)
    mist_band(img, 50, 112, (232, 234, 230), 40, rnd, blobs=22)
    mist_band(img, 112, 150, (232, 234, 230), 22, rnd, blobs=8)
    return finish(img)


def tiny_exo(d, x, base):
    """빈 쇠틀(조사대 외골격): 가슴판을 문처럼 연 채 서 있다 — 무릎 판 하나만 하얗다."""
    iron, dark = (86, 88, 90), (52, 54, 58)
    d.rectangle([x, base - 14, x + 7, base - 6], fill=iron, outline=dark)
    d.rectangle([x + 2, base - 12, x + 5, base - 8], fill=(30, 30, 34))
    d.line([(x + 8, base - 13), (x + 11, base - 11)], fill=iron, width=2)
    d.ellipse([x - 3, base - 15, x + 1, base - 9], fill=dark)
    for lx in (x + 1, x + 5):
        d.line([(lx, base - 6), (lx, base)], fill=iron, width=2)
    d.point((x + 5, base - 3), fill=(220, 220, 214))
    d.line([(x - 1, base - 13), (x - 2, base - 5)], fill=iron)
    d.line([(x + 8, base - 13), (x + 9, base - 5)], fill=iron)


def north_tower(seed=54):
    """북쪽 망루(「계약서」): 맑은 여름 아침. 왼쪽 바위 둔덕 위 돌 망루(문 앞에 빈 쇠틀이 서 있다), 그 둘레로 익은 보리와 벤
    그루터기의 계단밭, 먼 산은 눈을 이었다. 해는 왼쪽 산마루 위. 서는 자리는 망루 아래 그루터기 층."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 100
    gradient(d, 0, hz, (136, 176, 208), (238, 224, 190), steps=9)
    overlay(img, lambda od: [od.ellipse([60 - r, 40 - r, 60 + r, 40 + r], fill=(255, 236, 190, 40)) for r in (46, 30, 16)])
    d = hd_draw.draw(img)
    ridge = mountains(d, -10, W + 10, 70, [(70, 34, 0.9), (196, 18, 0.75), (312, 30, 0.85), (430, 20, 0.7)], (150, 162, 180), rnd,
                      snow=(236, 238, 242), snow_line=40)
    hd_bg.rim(img, ridge, (246, 246, 250))
    mountains(d, -10, W + 10, 76, [(40, 56, 0.6), (250, 50, 0.5), (420, 56, 0.55)], (118, 128, 124), rnd, jag=1)
    mist_band(img, 64, 78, (236, 230, 210), 44, rnd, blobs=16)
    for k, (top, fh, wh) in enumerate(((66, 3, 4), (73, 4, 5), (81, 5, 6), (90, 6, 8))):
        terrace(img, rnd, top, fh, wh, STUBBLE if k == 2 else BARLEY, (152, 146, 132), amp=1 + k, period=60 + k * 20, tilt=0.02,
                phase=k, tall=k != 2, stooks=4 if k == 2 else 0)
    outcrop(img, [(30, 104), (52, 80), (78, 62), (104, 54), (140, 50), (170, 56), (196, 72), (214, 92), (226, 104)], (128, 124, 112), rnd,
            grass=GRASS)
    d = hd_draw.draw(img)
    watchtower(d, 128, 54, 22, 40, rnd)
    tiny_exo(d, 146, 56)
    d.line([(132, 56), (128, 72), (138, 90), (150, 104)], fill=(170, 156, 120), width=2)
    stubble_floor(img, d, 103, ((168, 150, 102), (190, 172, 122)), rnd)
    d = hd_draw.draw(img)
    for x, y, s in ((250, 108, 3), (290, 106, 3), (330, 110, 3), (420, 112, 4), (462, 130, 5), (14, 132, 5), (236, 118, 4)):
        stook(d, x, y, s)
    floor_stones(d, 103, rnd, 14)
    return finish(img)


def dran_path(seed=56):
    """드란 산길(습격): 맑은 한낮. 눈 인 회색 바위산, 왼쪽 비탈은 계단밭과 돌담, 오른쪽은 너덜과 바위, 가운데로 염소 길이
    지그재그로 오른다. 앞은 다져진 흙길, 왼쪽에 길을 따라 쌓은 마른 돌담."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 96
    gradient(d, 0, hz, (112, 154, 204), (210, 222, 228), steps=8)
    for _ in range(5):
        y, x = rnd.randint(10, 40), rnd.randint(-40, W)
        d.line([(x, y), (x + rnd.randint(40, 100), y)], fill=(226, 232, 236))
    hd_bg.wisps(img, (-40, 6, W, 46), ((230, 236, 240), (196, 214, 230)), 40, 561, length=(14, 44))
    ridge = mountains(d, -10, W + 10, 80, [(110, 16, 0.8), (230, 30, 0.9), (360, 8, 0.75), (470, 34, 0.9)], (132, 136, 146), rnd,
                      snow=(240, 242, 246), snow_line=40, jag=3)
    hd_bg.rim(img, ridge, (176, 180, 190))
    hd_bg.cracks(img, (0, 30, W, 78), (116, 120, 130), 50, 562, steps=(2, 5))
    outcrop(img, [(180, 104), (210, 74), (260, 60), (320, 62), (380, 56), (440, 64), (W + 10, 70), (W + 10, 104)], (124, 122, 112), rnd)
    for k, (top, fh, wh) in enumerate(((62, 3, 4), (69, 4, 5), (77, 4, 6), (86, 5, 8))):
        terrace(img, rnd, top, fh, wh, GRASS if k % 2 else BARLEY, (146, 142, 130), x0=0, x1=230, amp=1.5, period=50, tilt=0.05,
                phase=k, tall=k % 2 == 0)
    d = hd_draw.draw(img)
    for _ in range(70):
        x, y = rnd.randint(250, W), rnd.randint(70, 102)
        r = rnd.uniform(1, 2 + (y - 70) / 14)
        c = rnd.choice(((150, 148, 138), (118, 116, 108), (170, 166, 154)))
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=c)
    track = [(262, 102), (296, 94), (270, 86), (304, 78), (282, 70), (312, 62)]
    d.line(track, fill=(184, 168, 132), width=2)
    hd_bg.rim(img, track, (214, 200, 166), dy=-0.5)
    for x, y, r in ((340, 90, 8), (410, 80, 6), (456, 96, 10)):
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.5], fill=(132, 132, 124), outline=(92, 92, 88))
        d.arc([x - r + 2, y - r * 0.7 + 1, x + r - 2, y + r * 0.3], 200, 300, fill=(170, 170, 160))
    # 앞: 흙길 — 가운데가 밟혀 밝다
    gradient(d, 100, H, (150, 134, 100), (176, 158, 120), steps=7)
    speckle(img, (0, 101, W, H), (164, 148, 112), (-14, -8, 8, 12), 1800, rnd)
    hd_bg.dots(img, (0, 101, W, H), ((140, 124, 92), (190, 174, 136), (150, 146, 134)), 2200, 563)
    hd_bg.tufts(img, (0, 104, W, H), GRASS, 50, 564, h=(2, 6), avoid=(40, 100, 440, 200))
    d = hd_draw.draw(img)
    for _ in range(30):
        x = rnd.randint(150, 400)
        y = rnd.randint(110, 196)
        d.point((x, y), fill=(120, 104, 80))
        d.point((x + 2, y), fill=(120, 104, 80))
    # 왼쪽 길가 돌담(앞으로 높아진다)과 오른쪽 길가 바위
    wall = Image.new('RGB', hd_draw.size(190, 24))
    drystone(hd_draw.draw(wall), 0, 189, 0, 23, (150, 146, 134), rnd)
    s = hd_draw.current()
    for j in range(190 * s):
        t = (j / s) / 189
        hh = round((22 - 15 * t) * s)
        y = round((132 - 30 * t) * s)
        img.paste(wall.crop((j, 0, j + 1, hh)), (j, y - hh))
    d = hd_draw.draw(img)
    for x, y, r in ((470, 150, 14), (440, 118, 7), (12, 196, 16)):
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.5], fill=(138, 136, 128), outline=(96, 94, 88))
        d.arc([x - r + 2, y - r * 0.7 + 1, x + r - 2, y + r * 0.3], 200, 300, fill=(176, 174, 164))
    for _ in range(50):
        x, y = rnd.randint(0, W), rnd.randint(104, H)
        if 40 < x < 440 and y < 200:
            continue
        for _ in range(4):
            d.line([(x, y), (x + rnd.randint(-2, 2), y - rnd.randint(2, 6))], fill=rnd.choice(GRASS))
    return finish(img)


def bend(night, seed=57):
    """굽이의 땅 모양(밤·한낮이 같다): 왼쪽 사람 키 서넛의 바위벽(위에 윗길의 돌담), 오른쪽은 골짜기로 떨어지는 비탈(길가에 낮은
    돌담), 그 사이를 돌아 나가는 길. 골짜기에는 안개."""
    rnd = random.Random(seed)
    if night:
        sky, rock, far, earth, fog, wall_c = ((12, 16, 30), (34, 42, 62)), (60, 62, 72), (30, 36, 52), ((60, 54, 54), (82, 74, 68)), (96, 106, 128), (90, 90, 94)
    else:
        sky, rock, far, earth, fog, wall_c = ((128, 168, 210), (214, 222, 222)), (128, 130, 128), (118, 130, 136), ((162, 146, 112), (186, 170, 134)), (226, 230, 228), (152, 148, 136)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    gradient(d, 0, 104, sky[0], sky[1], steps=8)
    if night:
        for _ in range(40):
            d.point((rnd.randint(150, W), rnd.randint(2, 60)), fill=rnd.choice(((150, 160, 190), (96, 104, 132))))
        hd_bg.stars(img, (150, 0, W, 64), ((150, 160, 190), (96, 104, 132), (190, 196, 220)), 120, 571)
        soft_glow(img, 420, 24, 22, (190, 200, 236), 60)
        d = hd_draw.draw(img)
        d.ellipse([414, 18, 426, 30], fill=(214, 218, 230))
        d.ellipse([418, 16, 430, 28], fill=sky[0])
        overlay(img, lambda od: [od.ellipse([x0, y0, x0 + w, y0 + 7], fill=(40, 48, 70, 150)) for x0, y0, w in ((372, 30, 70), (400, 36, 60), (180, 40, 90))])
    else:
        hd_bg.wisps(img, (100, 6, W, 50), ((230, 236, 240), (200, 216, 228)), 40, 572, length=(14, 40))
    d = hd_draw.draw(img)
    # 골짜기 건너 먼 산줄기와 골짜기를 메운 안개
    mountains(d, 120, W + 10, 92, [(250, 44, 0.7), (360, 32, 0.6), (460, 42, 0.7)], far, rnd, jag=2,
              snow=None if night else (232, 236, 240), snow_line=44)
    mountains(d, 120, W + 10, 104, [(300, 70, 0.5), (430, 64, 0.45)], shade(far, 0.82), rnd, jag=1)
    mist_band(img, 84, 112, fog, 130 if night else 100, rnd, blobs=30)
    d = hd_draw.draw(img)
    # 길(바위벽 발치에서 오른쪽 골짜기 끝 돌담까지)과 오른쪽 비탈
    path = [(120, 98), (300, 96), (390, 100), (W + 10, 120), (W + 10, H), (-10, H), (-10, 150)]
    layer = Image.new('RGB', hd_draw.size(W, H))
    gradient(hd_draw.draw(layer), 96, H, earth[0], earth[1], steps=7)
    mask = Image.new('L', hd_draw.size(W, H), 0)
    hd_draw.draw(mask).polygon(path, fill=255)
    img.paste(layer, mask=mask)
    speckle(img, (100, 100, W, H), lerp(earth[0], earth[1], 0.5), (-14, -8, 8, 12), 1500, rnd)
    hd_bg.dots(img, (110, 102, W, H), (shade(earth[0], 0.86), shade(earth[1], 1.1), lerp(earth[0], earth[1], 0.4)), 2000, 573)
    d = hd_draw.draw(img)
    d = hd_draw.draw(img)
    for _ in range(26):
        x, y = rnd.randint(130, 470), rnd.randint(104, 196)
        if 200 < x < 440 and y > 130:
            continue
        pebble(d, x, y, 1.2 + (y - 96) / 34, shade(earth[1], 0.9))
    # 골짜기 쪽 길가의 낮은 돌담: 멀리(굽이 너머)는 낮고 앞으로 높아진다
    rim = Image.new('RGB', hd_draw.size(W - 300, 12))
    drystone(hd_draw.draw(rim), 0, W - 301, 0, 11, wall_c, rnd)
    s = hd_draw.current()
    for j in range((W - 300) * s):
        t = (j / s) / (W - 301)
        y = round((96 + 4 * min(1, t * 1.6) + 18 * max(0, t - 0.5) * 2) * s)
        hh = round((3 + 8 * t) * s)
        img.paste(rim.crop((j, 0, j + 1, hh)), (300 * s + j, y - hh))
    # 왼쪽 바위벽
    edge, x_shift = [], 0
    for y in range(-4, 106, 6):
        if rnd.random() < 0.25:
            x_shift = rnd.randint(-6, 6)
        edge.append((186 - 60 * (y + 4) / 110 + x_shift + rnd.randint(-2, 2), y))
    foot = [(edge[-1][0], 100), (60, 126), (-10, 150)]
    poly = [(-20, -4)] + edge + foot
    outcrop(img, poly, rock, rnd)
    d = hd_draw.draw(img)
    for _ in range(10):
        x, y = rnd.uniform(0, 110), rnd.randint(0, 110)
        d.line([(x, y), (x + rnd.randint(-3, 3), y + rnd.randint(8, 22))], fill=shade(rock, 0.66))
    d.line(edge, fill=shade(rock, 0.6 if night else 1.24), width=2)
    d.line(foot, fill=shade(rock, 0.56), width=2)
    top_wall = Image.new('RGB', hd_draw.size(200, 10))
    drystone(hd_draw.draw(top_wall), 0, 199, 0, 9, wall_c, rnd)
    img.paste(top_wall.crop((0, 0, (int(edge[1][0]) + 2) * s, 10 * s)), (0, 2 * s))
    return img, rnd


def bend_night(seed=57):
    """굽이의 밤(「제1조!」): 왼쪽 바위벽, 오른쪽은 안개 찬 골짜기로 떨어지는 비탈. 길가에 꽂은 횃불 넷, 달은 구름에 반쯤 가렸다."""
    img, rnd = bend(True, seed)
    d = hd_draw.draw(img)
    for x, y, h in ((196, 104, 16), (300, 102, 18), (404, 110, 22), (462, 140, 28)):
        soft_glow(img, x, y + 1, 14 + h, (250, 150, 70), 40, squash=0.25)
        soft_glow(img, x, y - h - 3, 10 + h // 3, (250, 160, 70), 90)
        d = hd_draw.draw(img)
        d.line([(x, y), (x, y - h)], fill=(70, 52, 38), width=2)
        d = hd_draw.draw(img)
        d.polygon([(x - 2, y - h), (x, y - h - 7), (x + 2, y - h)], fill=(250, 168, 72))
        d.point((x, y - h - 2), fill=(255, 232, 160))
        with hd_bg.fine_draw(img) as fd:
            if fd is not None:
                fd.polygon([(x - 1, y - h - 0.5), (x, y - h - 5), (x + 1, y - h - 0.5)], fill=(255, 214, 120))
                fd.line([(x - 1, y - h + 2), (x + 1, y - h + 2)], fill=(120, 96, 70))
    wash(img, (10, 14, 30), 30)
    return finish(img)


def scale_wall(d, x0, x1, base, h, rnd, color=(132, 134, 132)):
    """쇠비늘의 벽: 큰 물고기 옆구리를 세워 놓은 듯한 잿빛 비늘 벽 — 줄마다 엇갈린 반원 비늘, 비늘 윗가장자리가 밝다."""
    d.rectangle([x0, base - h, x1, base], fill=shade(color, 0.7))
    r = max(3, h // 5)
    row = 0
    y = base - h
    while y < base:
        off = (row % 2) * r
        for x in range(x0 - off, x1 + r, 2 * r):
            d.pieslice([x, y - r, x + 2 * r, y + r], 0, 180, fill=shade(color, rnd.choice((0.92, 1.0, 1.06))), outline=shade(color, 0.62))
            d.arc([x + 1, y - r + 1, x + 2 * r - 1, y + r - 1], 30, 150, fill=shade(color, 1.22))
            if hd_draw.current() > 1:
                with hd_draw.fine():
                    d.arc([x + 2, y - r + 2, x + 2 * r - 2, y + r - 2], 60, 120, fill=shade(color, 0.84))
        y += r
        row += 1
    d.line([(x0, base - h), (x1, base - h)], fill=shade(color, 1.25))
    d.line([(x1, base - h), (x1, base)], fill=shade(color, 0.5), width=2)


def dran_gap(seed=57):
    """틈(「쓸만하네」): 같은 굽이의 한낮. 바위벽 발치에서 골짜기 쪽으로 가슴 높이의 잿빛 비늘 벽이 서 있고, 그 끝과 비탈 길가
    돌담 사이에 사람 하나 폭의 틈. 위쪽 길과 비탈 길가에 마른 돌담."""
    img, rnd = bend(False, seed)
    strip = Image.new('RGB', hd_draw.size(200, 22))
    scale_wall(hd_draw.draw(strip), 0, 172, 21, 20, rnd)
    mask = Image.new('L', strip.size, 0)
    hd_draw.draw(mask).rectangle([0, 0, 173, 21], fill=255)
    s = hd_draw.current()
    img.paste(strip, (130 * s, 84 * s), mask)
    d = hd_draw.draw(img)
    overlay(img, lambda od: od.polygon([(130, 106), (304, 106), (318, 112), (124, 112)], fill=(40, 40, 40, 70)))
    d = hd_draw.draw(img)
    # 틈 너머: 길가 돌담 끝돌 셋(사람 하나 폭을 두고 선다)
    for k in range(3):
        d.rectangle([322 + k * 6, 92 - k, 327 + k * 6, 101], fill=(150, 146, 134), outline=(104, 100, 92))
    return finish(img)


def harlm_town(seed=55):
    """할름(마을 그림): 맑은 아침. 눈 인 먼 산, 익은 보리가 층층이 앉은 계단밭 비탈, 그 사이에 판석 지붕의 돌집들(연기),
    왼쪽 둔덕 위 돌 망루, 마을로 드는 길."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 86
    gradient(d, 0, hz, (132, 172, 206), (232, 224, 196), steps=8)
    mountains(d, -10, W + 10, hz, [(90, 20, 0.8), (240, 34, 0.9), (380, 12, 0.7)], (148, 158, 176), rnd, snow=(238, 240, 244), snow_line=44)
    mountains(d, -10, W + 10, hz + 10, [(60, 62, 0.5), (300, 58, 0.45), (460, 66, 0.5)], (110, 120, 112), rnd, jag=1)
    houses = []
    tops = [(84, 4, 4), (92, 5, 5), (102, 6, 6), (114, 7, 8), (129, 8, 10), (147, 10, 12), (169, 12, 14)]
    for k, (top, fh, wh) in enumerate(tops):
        colors = BARLEY if k % 3 != 2 else STUBBLE
        y_of = terrace(img, rnd, top, fh, wh, colors, (150, 144, 130), amp=2 + k * 0.5, period=70 + k * 6, tilt=0.04 - k * 0.01,
                       phase=k * 0.9, tall=colors is BARLEY, stooks=3 if colors is STUBBLE else 0)
        d = hd_draw.draw(img)
        if 2 <= k <= 5:
            for _ in range(2 + (k > 3)):
                x = rnd.randint(170, 430)
                hw = 10 + k * 4
                base = round(y_of(x)) + fh - 1
                houses.append(dran_house(d, x, base, hw, 6 + k * 2, rnd, lit=rnd.random() < 0.3))
    for x, y in houses:
        smoke_line(img, x + 1, y - 2, 7, rnd, alpha=90)
    outcrop(img, [(-10, 160), (-10, 96), (20, 82), (50, 70), (80, 70), (108, 84), (130, 110), (150, 140), (156, 160)], (126, 122, 110), rnd,
            grass=GRASS)
    d = hd_draw.draw(img)
    watchtower(d, 64, 72, 22, 50, rnd)
    stubble_floor(img, d, 186, ((168, 150, 106), (186, 168, 124)), rnd, rows=False, straw=20)
    worn_path(img, 214, 270, 186, 150, 330, (196, 178, 138), 255, rnd)
    mist_band(img, hz - 6, hz + 10, (236, 232, 216), 40, rnd, blobs=12)
    return finish(img)


BACKGROUNDS = [
    # (함수, 파일) — 에셋 키는 img/manifest.json 의 bg.* · town.harlm
    (dran_mist, 'bg/dran_mist.png'),
    (north_tower, 'bg/north_tower.png'),
    (dran_path, 'bg/dran_path.png'),
    (bend_night, 'bg/bend_night.png'),
    (dran_gap, 'bg/dran_gap.png'),
    (harlm_town, 'town/harlm.png'),
]


def build_backgrounds():
    # 전투 배경은 2배(설계서 24.5). 마을 그림(town/*)은 화면에 쓰지 않아 1배 그대로.
    for draw, path in BACKGROUNDS:
        with hd_draw.scale(2 if path.startswith('bg/') else 1):
            save(draw(), IMG / path)


def preview_backgrounds(out):
    thumbs = [draw() for draw, _ in BACKGROUNDS]
    sheet = Image.new('RGB', (W * 2 + 12, (H + 6) * ((len(thumbs) + 1) // 2) + 6), (13, 15, 26))
    for i, t in enumerate(thumbs):
        sheet.paste(t, (4 + (i % 2) * (W + 4), 4 + (i // 2) * (H + 6)))
    sheet.save(out)


def build():
    build_sprites()
    build_backgrounds()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        sheets = make_sheets()
        preview(sheets, scale=int(sys.argv[3]) if len(sys.argv) > 3 else 4).save(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == 'preview_bg':
        preview_backgrounds(sys.argv[2])
    else:
        build()
