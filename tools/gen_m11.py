"""M11 그림(15~16장): 하렌 하류 — 새 적 8종, 지킬 것 둘, 전투 배경 5장.

적은 오른쪽을, 지킬 것(호위)은 왼쪽을 본다(gen_m4.py·gen_m7.py·gen_m10.py 와 같은 약속). 모두 2프레임 대기 동작 — 6칸 동작
시트(공격·술법·피격·쓰러짐)는 gen_anims.py 가 덧붙인다(지킬 것은 2칸 그대로). 격자 문자는 gen_m10.PAL(pixel.PALETTE · M4 · M7 · M8 ·
M9 · M10) 에 아래 M11_COLORS(그리스 대문자 셋 · 키릴 문자 몇)를 더한 것. 격자의 바깥 테두리는 edge() 가 빠진 자리만 채운다.
  - 패잔병 우두머리(우두머리): 카르소 패잔병. 흠뻑 젖은 누더기(바랜 남색 웃옷·더러운 회색 덧천), 이마에 붙은 젖은 머리, 패인 볼.
    왼팔(앞팔) 위쪽에 완장을 뜯어낸 자리만 하얗다(올이 풀렸다). 뒷손을 머리 위로 들어 돌팔매를 돌린다.
  - 젊은 집검관(우두머리): 벨류엔 마법청 집검관. 몸에 맞춘 짙은 남색 코트(은 깃·은 소맷단), 가죽 어깨받이, 가슴에 은 호루라기,
    뽑아 든 곧은 칼, 뒤허리에 홈 없는 칼집. 규정대로 꼿꼿이 선 자세.
  - 벨류엔 보병: 챙 넓은 쇠 냄비 투구, 남색 군복, 회색 바지, 작은 둥근 방패(은 테·쇠 혹), 세운 창.
  - 벨류엔 군마(짐승): 탄 사람 없이 뒷발로 선 회색 군마. 남색 안장 깔개(은 테), 끊어진 고삐가 재갈에서 늘어졌다.
  - 수송대장(우두머리): 서른쯤. 자플랜 강철 청색 군복에 진홍 깃, 황동 표 약모, 가죽 장갑, 앞손에 뚜껑을 연 회중시계(사슬이 허리띠로),
    관자놀이의 땀 한 방울, 찡그린 눈썹과 벌린 입(「늦었다!」).
  - 베린(우두머리): 카르소에서 난 자플랜 낙오병. 흠뻑 젖은 머리와 수염 그루, 패인 볼, 해진 회색 자플랜 웃옷(바랜 진홍 깃),
    왼팔(앞팔)에 감은 잿빛 완장, 두 손으로 겨눈 쇠뇌, 등의 살통.
  - 하렌 수달(짐승): 낮고 긴 몸, 둥근 머리, 굵게 가늘어지는 꼬리. 물고 달아나는 물고기 한 마리.
  - 왜가리(짐승): 잿빛 등, 흰 목에 검은 줄무늬, 뒤로 날리는 검은 댕기, 노란 단검 부리, 움츠린 S자 목.
  - 화덕 노인의 화덕(지킬 것): 지게에 얹은 둥근 흙 화덕 — 앞(왼쪽) 아궁이에서 숯불이 빛나고, 위에 닭 한 마리가 앉았다.
  - 케이와 사호(지킬 것): 드란 들것꾼 케이(가죽 머리띠·털 어깨걸이)가 왼쪽으로 걷고, 등에 키 크고 마른 사호를 뒤로 향하게
    업었다(누더기, 앞머리에 가린 눈, 가슴의 은빛 동그라미).
배경(개울 판자 다리·지류 합류점·패인 길·모래밭·건너편 버드나무 둑)은 아래쪽에서 코드로 그린다 — 대화·명령 창이 덮는
y 198 아래는 단순하게 둔다. 하렌 하류는 8월 중순, 강물이 누렇고 넓다.
"""
import math
import random
import sys

from PIL import Image, ImageDraw

from gen_m4 import breathing
from gen_m4_bg import finish, gradient, lerp, shade, speckle
from gen_m7 import far_trees, overlay, reeds, ripples
from gen_m9 import pebble, smoke_line, soft_glow, wash
from gen_m10 import PAL as M10_PAL, stick
import hd_bg
import hd_draw
from pixel import IMG, breathe, grid_to_image, pad_to, recolor, save, strip

M11_COLORS = {
    'Σ': (176, 178, 180),   # 벨류엔 군마 회색 털
    'Ψ': (126, 128, 134),   # 회색 털 그늘·얼룩
    'Ω': (220, 220, 216),   # 회색 털 밝은 면·흰 갈기
    'Б': (112, 80, 54),     # 수달 털
    'Ж': (72, 50, 36),      # 수달 털 그늘
    'З': (176, 146, 108),   # 수달 목·배
    'И': (146, 154, 166),   # 왜가리 잿빛 깃
    'Ц': (94, 102, 116),    # 잿빛 깃 그늘
    'Ч': (226, 178, 72),    # 왜가리 부리·다리(노랑)
    'Ш': (170, 104, 70),    # 화덕 흙
    'Щ': (118, 70, 48),     # 흙 그늘
    'Э': (206, 146, 102),   # 흙 밝은 면
    'Ю': (226, 216, 196),   # 닭 흰 깃
    'Я': (178, 162, 136),   # 닭 깃 그늘
}
PAL = dict(M10_PAL, **M11_COLORS)
C = PAL
OUTLINE = C['O']


def sprite(rows, name, colors=None):
    img = grid_to_image(rows, name, PAL)
    return recolor(img, colors) if colors else img


def put(base, rows, name, xy, colors=None):
    base.alpha_composite(sprite(rows, name, colors), xy)
    return base


def dot(img, x, y, ch, alpha=255):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), C[ch] + (alpha,))


def edge(img):
    """외곽선이 빠진 자리만 채운다: 외곽선 색이 아닌 칸과 맞닿은 투명 칸에 외곽선(이미 그은 선 바깥으로 두 겹이 되지 않는다)."""
    out = img.copy()
    src, dst = img.load(), out.load()
    for y in range(img.height):
        for x in range(img.width):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < img.width and 0 <= ny < img.height:
                    r, g, b, a = src[nx, ny]
                    if a == 255 and (r, g, b) != OUTLINE:
                        dst[x, y] = OUTLINE + (255,)
                        break
    return out


def blob(img, pts, ch):
    """다각형 하나를 한 색으로 칠한다(작은 칸이라 계단처럼 찍힌다)."""
    ImageDraw.Draw(img).polygon(pts, fill=C[ch] + (255,))


def oval(img, box, ch):
    ImageDraw.Draw(img).ellipse(box, fill=C[ch] + (255,))


def line(img, pts, ch, width=1):
    ImageDraw.Draw(img).line(pts, fill=C[ch] + (255,), width=width)


# ───────── 패잔병 우두머리 (우두머리, 오른쪽을 본다) ─────────

# 카르소 패잔병. 젖어서 이마에 들러붙은 머리 몇 가닥, 패인 볼(s), 수염 그루(r). 바랜 남색 누더기에 더러운 회색 덧천,
# 새끼줄 허리띠, 들쭉날쭉한 웃옷 자락, 헝겊 감은 발. 앞팔 위쪽의 흰 자리(W)는 완장을 뜯어낸 자리 — 둘레만 바래지 않았다.
DESERTER_CHIEF = [
    "........OOOOOO",
    "......OOHHHHHHOO",
    ".....OHHHHHHHHHHO",
    "....OHHHHhHHHHHHHO",
    "....OHHHHHHHHHHHHO",
    "....OHHHHSHHHSHHSO",
    "....OHHHSSSHSSSSSO",
    "....OHHSSSSSSSOOSO",
    "....OHHSSSSSSSSESSO",
    "....OHHsSSSSSSSSSSO",
    "....OHHsSSSSSSSSuSO",
    ".....OHHsrSSrSuuSO",
    "......OOsrsrssssO",
    "........OOsssOO",
    "......OONNGGNNOOO",
    ".....ONNNNNGNNNNNO",
    "....ONNNNNNNNNNNNNNO",
    "....ONNNNNNNNNNNONNO",
    "....OnNNNNGGNNNNOWWO",
    "....OnNNNNGfNNNNOWWO",
    "....OnNNNNNNNNNNONNO",
    "....OnNNNNNNNNNNOSSO",
    "....OnNNNNNNNNNNOSSO",
    "....OnNNNNNNNNNNOSSSO",
    "....OΓΓΓΓΔΓΓΓΓΓΓOSSSO",
    "....OnNNNNNNNNNNOOOO",
    "....OnNNNNnNNNNNO",
    "....OnNNONNNONNNO",
    ".....OGGGGGGGGGGO",
    ".....OGGGGGGGGGGO",
    ".....OGGGGfOOGGGGO",
    ".....OGGGGO.OGGGGO",
    ".....OGGGGO.OGGGGO",
    ".....OfGGfO.OfGGfO",
    ".....O{{{{O.O{{{{O",
    "....O{{}{{O.O{{}{{O",
    "....OOOOOOO.OOOOOOO",
]
# 머리 위로 든 뒷팔(주먹에 돌팔매 끈 두 가닥): 해진 소매 밖으로 마른 팔뚝.
CHIEF_ARM = [
    ".OOO.....",
    "OSSSO....",
    "OSSSO....",
    "OsSSO....",
    ".OSSO....",
    ".OSSO....",
    ".OSsO....",
    "..OSSO...",
    "..OSSO...",
    "..ONNO...",
    "..ONNNO..",
    "..ONNNO..",
    "...ONNNO.",
    "...ONnNO.",
    "...ONNNNO",
    "....ONNNO",
    "....ONNNO",
]
# 젖은 누더기: 남색은 더 짙게 바래고 회색은 물을 먹었다
SOAKED = {C['N']: (40, 50, 80), C['n']: (28, 34, 56), C['G']: (102, 102, 98), C['f']: (72, 72, 70), C['H']: (44, 32, 28),
          C['h']: (70, 56, 48)}


def deserter_chief(swing=0):
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 9, 44 - len(DESERTER_CHIEF)
    img.alpha_composite(sprite(CHIEF_ARM, 'chief_arm', SOAKED), (ox - 6, oy - 6))
    img.alpha_composite(sprite(DESERTER_CHIEF, 'deserter_chief', SOAKED), (ox, oy))
    # 돌팔매: 주먹에서 나간 끈 두 가닥이 머리 위로 돌고, 끝의 주머니에 돌 하나. 지나간 자리는 옅은 호.
    hx, hy = ox - 4, oy - 6
    cx, cy, rx, ry = ox + 10, oy - 4, 12, 3
    for k in range(40):
        a = math.radians(200 + k * 6)
        px, py = round(cx + rx * math.cos(a)), round(cy + ry * math.sin(a))
        if 0 <= py < img.height and img.getpixel((px, py))[3] == 0:
            dot(img, px, py, 'ψ', 110)
    a = math.radians((330, 250)[swing])
    sx, sy = round(cx + rx * math.cos(a)), round(cy + ry * math.sin(a))
    line(img, [(hx + 1, hy), (sx, sy)], 'Δ')
    for x, y in ((sx - 1, sy - 1), (sx, sy - 1), (sx + 1, sy - 1), (sx - 1, sy), (sx, sy), (sx + 1, sy), (sx, sy + 1)):
        dot(img, x, y, '}')
    dot(img, sx, sy - 1, '{'), dot(img, sx - 1, sy - 1, '{')
    img = edge(img)
    # 물방울: 젖은 머리끝·웃옷 자락에서 떨어진다
    for x, y in ((ox + 4, oy + 11), (ox + 6, oy + 28), (ox + 12, oy + 29), (ox + 9, oy + 31)):
        dot(img, x, y, 'T')
    return img


# ───────── 젊은 집검관 (우두머리, 오른쪽을 본다) ─────────

# 스물 남짓. 단정히 깎은 짙은 머리, 굳은 입(한 줄), 목까지 세운 은 깃, 몸에 맞춘 짙은 남색 코트(가운데 여밈선 L), 두 어깨의
# 가죽 어깨받이(A·a), 은 소맷단(M), 가슴에 줄로 건 은 호루라기(j). 다리를 붙이고 꼿꼿이 섰다.
INSPECTOR = [
    "........OOOOOO",
    "......OO%%%%%%OO",
    ".....O%%%%%%%%%%O",
    ".....O%%%%%%%%%%%O",
    ".....O%%%%%SSSSSSO",
    ".....O%%%%SSSSSSSO",
    ".....O%%%SSSSSSOOSO",
    ".....O%%%SSSSSSSESSO",
    ".....O%%SSSSSSSSSSSO",
    ".....O%%SSSSSSSSssO",
    "......O%SSSSSSSSSO",
    ".......OOsssssssO",
    "........OMMMMMMO",
    "......OONnMMnNOOO",
    "....OAANNNNNLNNNNAAO",
    "...OaAAONNNNLNNNNOAAO",
    "...ONNNONNNNLNNNNONNO",
    "...ONNNONNMNLNNNNONNO",
    "...ONNNONMjNLNNNNONNO",
    "...ONNNONNNNLNNNNONNO",
    "...OMMMONNNNLNNNNOMMO",
    "...OSSSOBBBBMBBBBOSSO",
    "...OOOOONNNNLNNNNOOOO",
    "....ONNNNNNNLNNNNNO",
    "....ONNNNNNNLNNNNNO",
    "....OnNNNNNNLNNNNNO",
    "....OnNNNNNNLNNNNNO",
    "....OnNNNNNNLNNNNNO",
    "....OnNNNNNOONNNNNO",
    "....OOOOOOO..OOOOOO",
    "......OnnO...OnnO",
    "......OnnO...OnnO",
    "......OBBO...OBBO",
    "......OBbO...OBbO",
    ".....OBBBO..OBBBO",
    ".....OOOOO..OOOOO",
]


def inspector():
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 6, 44 - len(INSPECTOR)
    # 뒤허리의 홈 없는 칼집(빈 칼집 — 은 입구와 은 끝마개만)
    sheath = stick((44, 44), (ox + 6, oy + 21), (ox - 2, oy + 33), 'B', tip='M', tip_len=2, width=2)
    img.alpha_composite(sheath, (0, 0))
    img.alpha_composite(sprite(INSPECTOR, 'inspector'), (ox, oy))
    for x, y in ((ox + 4, oy + 23), (ox + 3, oy + 24)):
        dot(img, x, y, 'M')
    # 뽑아 든 곧은 칼: 앞손에서 앞 위로 비스듬히(규정 자세), 은 코등이, 두 겹 날
    hx, hy = ox + 19, oy + 21
    blade = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    line(blade, [(hx + 3, hy - 3), (hx + 15, hy - 15)], 'j')
    line(blade, [(hx + 4, hy - 3), (hx + 15, hy - 14)], 'i')
    for x, y in ((hx + 1, hy - 3), (hx + 2, hy - 2), (hx + 3, hy - 1), (hx + 4, hy)):
        dot(blade, x, y, 'M')
    dot(blade, hx + 1, hy, 'B'), dot(blade, hx + 2, hy - 1, 'B')
    img.alpha_composite(edge(blade))
    dot(img, hx, hy + 1, 'S'), dot(img, hx + 1, hy, 'S'), dot(img, hx, hy, 'S')
    return edge(img)


# ───────── 벨류엔 보병 (오른쪽을 본다) ─────────

# 챙 넓은 쇠 냄비 투구, 은 깃, 남색 군복(가운데 여밈선), 회색 바지, 뒷손에 작은 둥근 방패(BELLUEN_SHIELD), 앞손에 세운 창.
BELLUEN_FOOT = [
    "..................O",
    ".................OjO",
    "................OjjjO",
    "................OjjjO",
    ".................OjO",
    "......OOOOO......OMO",
    ".....OjjjjjO.....OwO",
    "....OjiiiiijO....OwO",
    "..OIIIIIIIIIIIO..OwO",
    "....OHSSSSSSO....OwO",
    "....OHSSSSSESO...OwO",
    "....OHSSSSSSSSO..OwO",
    ".....OHSSSsSSO...OwO",
    "......OOsssssO...OwO",
    "......OMMMMMMO...OwO",
    "....OONNNNNNNNOO.OwO",
    "...ONNNNNNNNNNNNOOwO",
    "...ONNONNNLNNNNNNSSO",
    "...ONNONNNLNNNNNNSSO",
    "...ONNONNNLNNNNnnOwO",
    "...ONNONNNLNNNNNNOwO",
    "...OSSOBBBBCBBBBBOwO",
    "...OOOOnNNNLNNNNNOwO",
    "....OGGGGGGGGGGGGOwO",
    "....OfGGGOOOGGGGGOwO",
    ".....OfGO..OGGfO.OwO",
    ".....OfGO..OGGfO.OwO",
    ".....OBBO..OBBBO.OwO",
    "....OBBBO.OBBBBO.OwO",
    "....OOOOO.OOOOOO.OOO",
]
BELLUEN_SHIELD = [
    "..OOOOO..",
    ".OMMMMMO.",
    "OMNNNNNMO",
    "OMNNLNNMO",
    "OMNLjLNMO",
    "OMNNLNNMO",
    "OMnNNNnMO",
    ".OMMMMMO.",
    "..OOOOO..",
]


def belluen_foot():
    img = sprite(BELLUEN_FOOT, 'belluen_foot')
    canvas = Image.new('RGBA', (img.width + 1, img.height), (0, 0, 0, 0))
    canvas.alpha_composite(img, (1, 0))
    put(canvas, BELLUEN_SHIELD, 'belluen_shield', (0, 15))
    return edge(canvas)


# ───────── 벨류엔 군마 (짐승, 오른쪽을 본다) ─────────

def belluen_horse():
    """뒷발로 선 회색 군마: 엉덩이에서 가슴으로 비스듬히 솟은 몸, 접어 든 앞발, 활처럼 휜 목, 뒤로 날리는 흰 갈기와 꼬리.
    남색 안장 깔개(은 테)와 빈 안장, 재갈에서 끊어진 고삐 한 가닥이 늘어졌다."""
    img = Image.new('RGBA', (40, 40), (0, 0, 0, 0))
    # 꼬리(뒤로 흘러내린다)
    blob(img, [(7, 19), (4, 22), (2, 28), (1, 33), (3, 34), (5, 29), (8, 24)], 'Ω')
    line(img, [(5, 22), (2, 31)], 'Ψ')
    # 뒷다리 둘: 땅을 딛고 버틴다
    blob(img, [(8, 24), (13, 22), (13, 29), (11, 33), (12, 37), (10, 37), (8, 33), (8, 29)], 'Ψ')
    blob(img, [(12, 23), (18, 22), (18, 28), (16, 32), (17, 37), (15, 37), (13, 32), (13, 28)], 'Σ')
    # 엉덩이·몸통(비스듬히)·가슴
    oval(img, (5, 15, 19, 27), 'Σ')
    blob(img, [(10, 16), (22, 7), (28, 12), (17, 25), (11, 24)], 'Σ')
    oval(img, (19, 6, 29, 17), 'Σ')
    # 목과 머리: 목은 위로 솟고 머리는 앞으로 숙였다
    blob(img, [(21, 9), (24, 2), (29, 1), (31, 4), (28, 11), (25, 13)], 'Σ')
    blob(img, [(28, 1), (30, 0), (33, 2), (36, 4), (38, 6), (37, 8), (34, 8), (31, 7), (28, 6)], 'Σ')
    # 앞다리 둘: 접어 들었다(무릎이 앞으로, 정강이는 아래로)
    blob(img, [(25, 13), (30, 15), (33, 18), (32, 20), (29, 17), (25, 16)], 'Ψ')
    blob(img, [(32, 18), (33, 23), (31, 23), (30, 19)], 'Ψ')
    blob(img, [(24, 15), (29, 18), (31, 21), (29, 22), (27, 19), (23, 18)], 'Σ')
    blob(img, [(30, 20), (31, 25), (29, 25), (28, 21)], 'Σ')
    for x, y in ((31, 24), (32, 24), (32, 23), (29, 25), (30, 25), (30, 26)):
        dot(img, x, y, 'Q')
    for x, y in ((10, 37), (11, 37), (12, 37), (15, 37), (16, 37), (17, 37), (10, 36), (16, 36)):
        dot(img, x, y, 'Q')
    # 얼룩·그늘·밝은 면
    for x, y in ((9, 19), (12, 18), (14, 21), (8, 22), (16, 15), (19, 13), (21, 11), (11, 22), (15, 19)):
        dot(img, x, y, 'Ψ')
    line(img, [(11, 25), (16, 24), (23, 19)], 'Ψ')
    line(img, [(22, 8), (25, 3)], 'Ω')
    line(img, [(8, 16), (13, 15)], 'Ω')
    # 흰 갈기: 목 뒤로 날린다
    for k, (x, y) in enumerate(((24, 1), (23, 3), (22, 5), (21, 7), (20, 9), (19, 11))):
        dot(img, x, y, 'Ω'), dot(img, x - 1, y + 1, 'Ω'), dot(img, x - 2 - k % 2, y + 1, 'Ω')
    dot(img, 28, 0, 'Ψ'), dot(img, 29, 0, 'Σ')  # 귀
    # 눈·콧구멍·벌린 입, 코끝은 짙다
    dot(img, 31, 3, 'κ')
    for x, y in ((37, 6), (36, 7), (37, 7)):
        dot(img, x, y, 'Ψ')
    dot(img, 37, 5, 'κ'), dot(img, 35, 8, 'O'), dot(img, 34, 8, 'Z')
    # 안장 깔개와 빈 안장
    blob(img, [(12, 14), (19, 9), (23, 14), (16, 20)], 'N')
    line(img, [(16, 20), (23, 14)], 'M')
    line(img, [(12, 14), (16, 20)], 'M')
    blob(img, [(14, 13), (18, 10), (20, 12), (16, 15)], 'B')
    dot(img, 18, 10, 'b'), dot(img, 19, 11, 'b')
    line(img, [(18, 16), (18, 21)], 'B')
    dot(img, 18, 22, 'j')
    # 코끈·재갈과 끊어진 고삐(재갈에서 늘어져 끝이 해졌다)
    line(img, [(34, 4), (34, 7)], 'B')
    dot(img, 34, 8, 'j')
    line(img, [(34, 9), (33, 12), (34, 15), (33, 18)], 'B')
    dot(img, 34, 19, 'Γ'), dot(img, 32, 19, 'Γ'), dot(img, 33, 20, 'Γ')
    return edge(img)


# ───────── 수송대장 (우두머리, 오른쪽을 본다) ─────────

# 서른쯤. 강철 청색 약모(황동 표, 짙은 띠, 앞으로 나온 챙), 관자놀이의 땀방울(T), 찡그린 눈썹, 「늦었다!」 하고 벌린 입,
# 진홍 깃의 강철 청색 웃옷(가운데 여밈선 η), 가슴을 가로지르는 가죽 끈(A), 가죽 장갑(B), 넓은 허리띠, 무릎까지 오는 장화.
CONVOY_CHIEF = [
    "........OOOOOOO",
    ".......OεεεηεεεO",
    "......OεεεεCεεεεO",
    "......OεεεεεεεεεεO",
    "......OζζζζζζζζζζζOO",
    "......O%%SSSSSSSOOOO",
    "......O%TSSSSOOSSO",
    "......O%TSSSSSSOESO",
    "......O%SSSSSSSSSSSO",
    "......O%SSSSSSSSSSO",
    "......O%SSSSSSSSOZO",
    ".......OSSSSSSSSOO",
    "........OOssssssO",
    "......OOO00000OOO",
    "....OζεεεεεεAεεεεO",
    "...OζεεεεεεεηAεεεεO",
    "...OζεεOεεεεηεAεεOεεO",
    "...OζεεOεεεεηεεAεOεεO",
    "...OζεεOεεεεηεεεAOεεO",
    "...OζεεOεεεεηεεεεOεεO",
    "...OζεεOεεεεηεεεεOεεO",
    "...OBBBOεεεεηεεεεOBBBO",
    "...OBBBOBBBBCBBBBOBBBO",
    "...OOOOOεεεεηεεεεOOOO",
    "....OζεεεεεεηεεεεεO",
    "....OζεεεεεεηεεεεεO",
    "....OζεεεεεεηεεεεεO",
    "....OOOεεεεOOεεεεεO",
    "......OεεεεO.OεεεεO",
    "......OεεεζO.OεεεζO",
    "......OBBBBO.OBBBBO",
    "......OBbBBO.OBbBBO",
    "......OBbBBO.OBbBBO",
    "......OBbBBO.OBbBBO",
    ".....OBBBBBO.OBBBBBO",
    ".....OOOOOOO.OOOOOOO",
]
# 뚜껑을 연 회중시계: 황동 테, 흰 판에 바늘 둘, 위로 젖힌 뚜껑
POCKET_WATCH = [
    "..OOO..",
    ".OCCCO.",
    ".OC!CO.",
    "OOOOOOO",
    "OCWWWCO",
    "OCWOWCO",
    "OCWWOCO",
    "OCWWWCO",
    ".OCCCO.",
    "..OOO..",
]


def convoy_chief():
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 7, 44 - len(CONVOY_CHIEF)
    img.alpha_composite(sprite(CONVOY_CHIEF, 'convoy_chief'), (ox, oy))
    # 앞손을 앞으로 내밀어 시계를 들었다: 장갑 낀 손, 시계 사슬이 허리띠로 늘어진다
    for y in range(oy + 21, oy + 23):
        for x in range(ox + 21, ox + 24):
            dot(img, x, y, 'B')
    img.alpha_composite(sprite(POCKET_WATCH, 'pocket_watch'), (ox + 23, oy + 14))
    for k, (x, y) in enumerate(((ox + 24, oy + 24), (ox + 23, oy + 25), (ox + 21, oy + 25), (ox + 19, oy + 24), (ox + 17, oy + 23))):
        dot(img, x, y, 'C' if k % 2 else '!')
    return edge(img)


# ───────── 베린 (우두머리, 오른쪽을 본다) ─────────

# 카르소에서 난 자플랜 낙오병. 젖어 이마에 붙은 머리, 수염 그루, 패인 볼, 굶은 눈(그늘). 해진 회색 자플랜 웃옷에 바랜 진홍 깃,
# 앞팔(왼팔) 위쪽에 감은 잿빛 완장({·}), 등의 살통(B), 두 손으로 앞을 겨눈 쇠뇌.
BERIN = [
    "........OOOOOO",
    "......OOHHHHHHOO",
    ".....OHHHHHHHHHHO",
    "....OHHHHhHHHHHHHO",
    "....OHHHSHHHSHHHHO",
    "....OHHSSSHSSSSSSO",
    "....OHHSSSSSSSOOSO",
    "....OHHSSSSSSSuESSO",
    "....OHHsSSSSSSSSSSO",
    "....OHHsSSSSSSSSSSO",
    "....OHrsrSSSSSSuuSO",
    ".....OrrsrrrrrrrrO",
    "......OOrrrrrrrO",
    "........OOsssOO",
    "...OOO.OO0000OOO",
    "..OBBBOGGGGGGGGGO",
    "..OBBBOGGGGGGGGGGO",
    "..OBBBOGGGGGGGfGGGO",
    "..OBBBOGGGGGGGfG{{O",
    "..OBBBOGGGGGGGfG}}O",
    "..OBBBOGGGGGGGfGGGO",
    "..OBBBOGGGGGGGGfGGO",
    "...OOOOGGGGGGGGGfO",
    "......OBBBBBCBBBBO",
    "......OfGGGGGGGGGO",
    "......OfGGGGfGGGGO",
    "......OfGGOOfGGGGO",
    "......OfGO.OGfGGO",
    ".......OGO.OGGfO",
    ".......OGO.OGGfO",
    ".......OfO.OfGGO",
    "......O{{O.O{{{O",
    ".....O{{}O.O{}{{O",
    ".....OOOOO.OOOOOO",
]
# 쇠뇌: 나무 몸(w), 쇠 활(i·j)과 시위(z), 걸어 둔 살 하나. 두 손(;)이 몸을 쥐었다.
BERIN_XBOW = [
    "..............O...",
    ".............OiO..",
    ".............OiO..",
    "OOOOOOOOOOOOOOiOOO",
    "O;;wwwwwwwwwwwizzjO",
    "O;;O;;OOOOOOOOiOOO",
    ".OOOOOO......OiO..",
    ".............OiO..",
    "..............O...",
]
BERIN_COLORS = {C['0']: (118, 54, 54), C['G']: (112, 112, 106), C['f']: (80, 80, 78), C['H']: (40, 32, 28), C['h']: (66, 54, 46)}


def berin():
    img = Image.new('RGBA', (44, 44), (0, 0, 0, 0))
    ox, oy = 6, 44 - len(BERIN)
    img.alpha_composite(sprite(BERIN, 'berin', BERIN_COLORS), (ox, oy))
    # 살통에 꽂힌 살 끝
    for x in (ox + 3, ox + 5):
        dot(img, x, oy + 14, 'z'), dot(img, x, oy + 13, 'z')
    img.alpha_composite(sprite(BERIN_XBOW, 'berin_xbow'), (ox + 14, oy + 16))
    img = edge(img)
    for x, y in ((ox + 5, oy + 6), (ox + 9, oy + 13), (ox + 12, oy + 30)):
        dot(img, x, y, 'T')
    return img


# ───────── 하렌 수달 (짐승, 오른쪽을 본다) ─────────

# 낮고 긴 몸, 둥근 머리와 작은 귀, 흰 수염 몇 올, 굵은 데서 가늘어지는 꼬리. 입에 문 은빛 물고기(머리를 물었고 꼬리가 늘어졌다).
OTTER = [
    "............................",
    ".....................ЖЖ.....",
    "..................БББББББ...",
    ".................БББББκББ...",
    "............ББББББББББББЗЗ..",
    "........ЖБББББББББББББББЗЗκ.",
    ".....ЖЖБББББББББББББББББЗЗЗ..",
    "...ЖЖЖБББББББББББББББББЗЗjj..",
    ".ЖЖЖЖ.ЖББББББББББББББЗЗЗjOjj.",
    "ЖЖЖ....ЖББББББББББББЗЗ..jjij.",
    "........ЖББЖЖЖЖЖЖБББЗ...jiij.",
    "........ЖББ.....ЖББ......jj..",
    ".......ЖББЖ.....ЖББЖ....j..j.",
    ".......ЖЖЖ......ЖЖЖ.....jjjj.",
]


def otter():
    img = sprite(OTTER, 'otter')
    img = edge(pad_to(img, 28, 16))
    for x, y in ((27, 6), (27, 8)):
        dot(img, x, y, 'W', 170)  # 수염
    return img


# ───────── 왜가리 (짐승, 오른쪽을 본다) ─────────

# 잿빛 등과 날개(И·Ц), 흰 얼굴·목(Ω)에 검은 줄무늬(κ), 눈 위로 뒤로 날리는 검은 댕기, 노란 단검 부리(Ч), 움츠린 S자 목,
# 가슴의 늘어진 흰 깃, 가늘고 긴 노란 다리.
HERON = [
    "................................",
    "..............κκκ...............",
    ".................κκΩΩΩ..........",
    "..................ΩΩΩκΩ.........",
    "..................ΩΩΩΩΩЧЧЧЧЧЧЧЧ.",
    "...................ΩΩΩЧЧЧЧЧ.....",
    "....................ΩΩ..........",
    "...................ΩκΩ..........",
    "..................ΩΩΩ...........",
    ".................ΩκΩ............",
    ".................ΩΩΩ............",
    "..................ΩκΩ...........",
    "...........ИИИИИИИΩΩΩ...........",
    ".........ИИИИИИИИИИΩΩ...........",
    ".......ЦИИИИИИИИИИИΩΩ...........",
    ".....ЦЦИИИИИИИИИИИΩΩΩ...........",
    "....ЦЦЦЦИИИИИИИИИИΩΩ............",
    "...ЦЦЦЦЦИИИИИИИИИΩΩ.............",
    "..κκЦЦЦЦЦИИИИИИИИΩ..............",
    ".κκκ...ЦЦЦЦИИИИИИ...............",
    ".........ЦЦЦИИИ.................",
    "............ЧЧ..................",
    "............Ч.Ч.................",
    "...........Ч..Ч.................",
    "...........Ч...Ч................",
    "...........Ч...Ч................",
    "..........Ч....Ч................",
    "..........Ч....Ч................",
    ".........ЧЧЧ..ЧЧЧ...............",
]


def heron():
    img = sprite(HERON, 'heron')
    return edge(pad_to(img, 32, 32))


# ───────── 화덕 노인의 화덕 (지킬 것, 왼쪽을 본다) ─────────

# 지게(나무 두 기둥·가로대·멜빵·받친 작대기)에 얹은 둥근 흙 화덕. 앞(왼쪽)의 둥근 아궁이에서 숯불이 빛나고, 위 뚜껑에 흰 닭 한 마리가
# 왼쪽을 보고 앉았다(붉은 볏·노란 부리). 사십 년 된 불 — 흙에 그을음과 금이 갔다. 둘째 칸은 숯불이 일렁이고 닭이 고개를 까딱인다.
HEARTH = [
    "...........ZZ............",
    "..........ZZZ............",
    ".........ЮЮЮЮ............",
    "........θЮκЮЮ......ЯЯ....",
    ".........ZЮЮЮ.....ЯЮЯ....",
    ".........ЮЮЮЮЮЮЮЮЮЮЮЯ.....",
    "........ЮЮЮЮЯЮЮЮЮЮЮЯЮ.....",
    ".........ЮЮЮЯЯЮЮЮЮЯЯ......",
    "..........ЯЯЯЯЯЯЯЯЯЯ......",
    ".......ЩЩЩЩЩЩЩЩЩЩЩЩЩЩЩ....",
    "......ЩЭЭЭЭЭЭЭЭЭЭЭЭЭЭЭЭЩ..",
    ".....ЩЭШШШШШШШШШШШШШШШШШЩ.",
    "....ЩЭШШШШШШШШШШШШШШШШШШШЩ",
    "....ЩЭШOOOOOOШШШШЩШШШШШШЩ",
    "...ЩЭШO::::::OШШШШЩШШШШШЩ",
    "...ЩЭШ:Zo1oZo:ШШШШШЩШШШШЩ",
    "...ЩЭШ:o1111o:ШШШШШШЩШШШЩ",
    "...ЩЭШ:Z1o1oZ:ШШШШШШШШШШЩ",
    "...ЩЭШ:oZoZoZ:ШШШШШШШШШЩЩ",
    "....ЩЭOOOOOOOOШШШШШШШШШЩ.",
    "....ЩЩЭШШШШШШШШШШШШШШШЩЩ.",
    ".....ЩЩЩШШШШШШШШШШШШЩЩЩ..",
    ".......ЩЩЩЩЩЩЩЩЩЩЩЩЩЩ....",
]


def hearth(frame=0):
    img = Image.new('RGBA', (40, 28), (0, 0, 0, 0))
    # 지게: 화덕 뒤(오른쪽)의 두 기둥과 가로대, 땅을 딛는 다리, 받쳐 세운 작대기, 멜빵
    for x in (27, 31):
        line(img, [(x, 4), (x - 1, 27)], 'w')
        line(img, [(x + 1, 4), (x, 27)], '@')
    for y in (9, 17, 23):
        line(img, [(25, y), (33, y)], 'w')
    line(img, [(34, 8), (38, 27)], 'w')
    line(img, [(32, 6), (35, 14), (33, 22)], 'Γ')
    body = sprite(HEARTH, 'hearth')
    if frame:
        body = recolor(body, {C['o']: C['1'], C['1']: C['o'], C['Z']: C['o']})
    img.alpha_composite(body, (2, 5))
    if frame:
        # 닭이 고개를 까딱인다(머리 한 칸 아래로)
        head = img.crop((10, 5, 16, 10))
        img.paste((0, 0, 0, 0), (10, 5, 16, 10))
        img.alpha_composite(head, (10, 6))
    img = edge(img)
    # 아궁이에서 새는 불빛과 그을음 자국
    for x, y in ((6, 19), (7, 25), (16, 24), (17, 19)):
        dot(img, x, y, 'o', 110)
    for x, y in ((9, 16), (10, 15), (12, 15)):
        dot(img, x, y, 'Щ')
    return img


# ───────── 케이와 사호 (지킬 것, 왼쪽을 본다) ─────────

# 케이: 왼쪽으로 걷는 드란 들것꾼 — 가죽 머리띠, 회갈색 털 어깨걸이(μ·ν·ξ), 짙은 웃옷, 가슴을 가로지르는 멜빵, 감은 발.
# 사호: 케이 등에 뒤로 향해 업힌 키 크고 마른 아이 — 헝클어진 검은 머리가 눈을 가렸고, 바랜 누더기((·)), 가슴에 은빛 동그라미(M),
# 긴 다리가 케이 등 뒤로 늘어졌다. 둘째 칸은 걸음에 맞춰 윗몸이 한 칸 내려간다.
KEI_SAHO = [
    "...................OOOOO..........",
    "..................OκκκκκOO........",
    ".................OκκλκκκκκO.......",
    ".................OκκκκκκκκκO......",
    ".................OκκκκκκκκκO......",
    ".................OκκκκκκκκeeO.....",
    "..................OκκκeeeeeO......",
    "....OOOOO..........OκκeeeeO.......",
    "...O%%%%%O..........OOeeeO........",
    "..O%%%%%%%O.......OO(((((OO.......",
    "..OAAAAAA%O......O((((((((((O.....",
    ".O;E;;;;;%O......O(()((M((O(O.....",
    "O;;;;;;;;;%O.....O(()(M(M(OeO.....",
    ".O;<;;;;;%O......O(()((M((OeO.....",
    "..OO;;;;OμμμO....O(()(((((OeO.....",
    "..OμμξμμμμνμμμO..O((((((((OeO.....",
    ".OμμνμμξμμμμμμμOOAAAAAAAAAOO......",
    ".O;;OμqqAqqμμμμO())))))))))))O....",
    ".O;;OqqqqAqqqqqOO)))))))))))))O...",
    ".O;;OqqqqqAqqqqO..OOOOOOOOO)))O...",
    "..OOOBBBBBBBBBBO...........O))O...",
    "....OPPPPPPPPPO............O))O...",
    "....OPPPOOPPPPO............O))O...",
    "...OPPPO..OPPPO............O))O...",
    "..OPPPO....OPPPO...........OeeO...",
    ".OPPPO......OPPO...........OeeeO..",
    "O{{}O.......O{{}O..........OOOOO..",
    "OOOO........OOOOO.................",
]


def kei_saho(frame=0):
    img = Image.new('RGBA', (40, 28), (0, 0, 0, 0))
    body = sprite(KEI_SAHO, 'kei_saho', {C['(']: (178, 168, 142), C[')']: (136, 126, 106)})
    img.alpha_composite(body, (3, 0))
    img = edge(img)
    if frame:
        img = breathe(img, 20)
    return img


# ───────── 시트 ─────────

SPRITES = [
    # (키, 파일, 프레임 폭, 높이)
    ('enemy.deserter_chief', 'enemy/deserter_chief.png', 44, 44),
    ('enemy.inspector', 'enemy/inspector.png', 44, 44),
    ('enemy.belluen_foot', 'enemy/belluen_foot.png', 32, 32),
    ('enemy.belluen_horse', 'enemy/belluen_horse.png', 40, 40),
    ('enemy.convoy_chief', 'enemy/convoy_chief.png', 44, 44),
    ('enemy.berin', 'enemy/berin.png', 44, 44),
    ('enemy.otter', 'enemy/otter.png', 28, 16),
    ('enemy.heron', 'enemy/heron.png', 32, 32),
    ('escort.hearth', 'escort/hearth.png', 40, 28),
    ('escort.kei_saho', 'escort/kei_saho.png', 40, 28),
]


def make_sheets():
    return {
        'enemy.deserter_chief': strip([deserter_chief(0), breathe(deserter_chief(1), 30)]),
        'enemy.inspector': breathing(inspector(), 44, 44, 37),
        'enemy.belluen_foot': breathing(belluen_foot(), 32, 32, 24),
        'enemy.belluen_horse': strip([belluen_horse(), breathe(belluen_horse(), 30)]),
        'enemy.convoy_chief': breathing(convoy_chief(), 44, 44, 36),
        'enemy.berin': breathing(berin(), 44, 44, 36),
        'enemy.otter': breathing(otter(), 28, 16, 11),
        'enemy.heron': breathing(heron(), 32, 32, 22),
        'escort.hearth': strip([hearth(0), hearth(1)]),
        'escort.kei_saho': strip([kei_saho(0), kei_saho(1)]),
    }


def preview(sheets, scale=4, frame=0):
    """새 스프라이트의 한 프레임씩을 어두운 바탕에 늘어놓은 확인용 그림(맨 앞은 견줄 켈리·벨류엔 징발병·자플랜 보병)."""
    refs = [Image.open(IMG / 'party' / 'kelly_battle.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST),
            Image.open(IMG / 'enemy' / 'levy_soldier.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST),
            Image.open(IMG / 'enemy' / 'zaflan_infantry.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST)]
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
    save(preview(sheets), IMG / 'concept' / 'm11_sprites_x4.png')
    return sheets


# ───────── 전투 배경 ─────────

W, H = 480, 270


def rain(img, rnd, n=900, color=(170, 186, 214), alpha=70, slant=3, length=(6, 12)):
    """빗줄기: 비스듬한 짧은 선을 반투명하게 흩뿌린다."""
    def draw(od):
        for _ in range(n):
            x, y = rnd.randint(-20, W), rnd.randint(-10, H)
            ln = rnd.randint(*length)
            od.line([(x, y), (x + slant * ln / 10, y + ln)], fill=color + (alpha,))
    overlay(img, draw)


def torch(img, x, base, h=26, glow=26, s=1):
    """장대 횃불: 나무 장대 끝에 감은 헝겊이 탄다 — 둘레의 주황 불빛(s 는 불꽃 크기 배율)."""
    soft_glow(img, x, base - h - 4 * s, glow, (250, 150, 60), 110)
    soft_glow(img, x, base - h - 4 * s, glow * 0.45, (255, 200, 110), 120)
    d = hd_draw.draw(img)
    d.line([(x, base), (x, base - h)], fill=(70, 52, 38), width=2)
    d.rectangle([x - 2, base - h - 1, x + 2, base - h + 2], fill=(90, 66, 44))
    flame(d, x, base - h, s)
    return d


def flame(d, x, t, s=1):
    """불꽃 하나(색을 줄인 뒤에 다시 찍으면 주황이 다른 색에 묻히지 않는다)."""
    d.polygon([(x - 3 * s, t - 1), (x + 3 * s, t - 1), (x + 2 * s, t - 7 * s), (x, t - 5 * s), (x - 1 * s, t - 10 * s), (x - 2 * s, t - 6 * s)],
              fill=(250, 150, 60))
    d.polygon([(x - 2 * s, t - 1), (x + 2 * s, t - 1), (x + 1 * s, t - 4 * s), (x - 1 * s, t - 6 * s)], fill=(255, 206, 110))
    d.polygon([(x - 1 * s, t - 1), (x + 1 * s, t - 1), (x, t - 3 * s)], fill=(255, 240, 190))


def stake(d, x, top, base, color=(96, 76, 56), w=3, rope=None):
    """말뚝: 끝이 비스듬히 깎인 나무, 물에 잠긴 아래는 짙다. rope 를 주면 허리에 감은 밧줄(끝이 반듯하게 잘렸다)."""
    d.rectangle([x, top + 2, x + w, base], fill=color)
    d.polygon([(x, top + 2), (x + w, top), (x + w, top + 2)], fill=shade(color, 1.2))
    d.line([(x + w, top + 2), (x + w, base)], fill=shade(color, 0.7))
    d.line([(x, base - 2), (x + w, base - 2)], fill=shade(color, 0.6))
    if hd_draw.current() > 1:
        with hd_draw.fine():
            d.line([(x + 0.5, top + 3), (x + 0.5, base - 3)], fill=shade(color, 1.18))
            if w >= 3:
                d.line([(x + w / 2, top + 4), (x + w / 2 + 0.5, base - 4)], fill=shade(color, 0.86))
    if rope:
        ry = top + (base - top) // 3
        d.line([(x - 1, ry), (x + w + 1, ry)], fill=rope)
        d.line([(x - 1, ry + 2), (x + w + 1, ry + 2)], fill=rope)
        d.line([(x + w + 1, ry + 1), (x + w + 5, ry + 3)], fill=rope)


def boat(d, x, y, length=56, wood=(110, 82, 56), load=None, rnd=None):
    """나룻배(옆모습): 바닥이 평평하고 이물·고물이 들렸다. 물에 비친 짙은 그림자. load 면 실은 보따리."""
    dark = shade(wood, 0.66)
    d.polygon([(x, y - 8), (x + 6, y), (x + length - 6, y), (x + length, y - 9), (x + length - 4, y - 6), (x + 4, y - 5)], fill=wood)
    d.line([(x, y - 8), (x + 4, y - 5), (x + length - 4, y - 6), (x + length, y - 9)], fill=shade(wood, 1.3))
    d.line([(x + 6, y), (x + length - 6, y)], fill=dark, width=2)
    for k in range(1, 4):
        sx = x + k * length // 4
        d.line([(sx, y - 5), (sx, y - 1)], fill=dark)
    d.line([(x + 6, y + 2), (x + length - 6, y + 2)], fill=(70, 58, 44))
    if hd_draw.current() > 1:
        with hd_draw.fine():
            for k in (1.8, 3.4):
                d.line([(x + 3 + k, y - 5 + k), (x + length - 3 - k, y - 5.5 + k)], fill=shade(wood, 0.82))
            d.line([(x + 5, y - 5.5), (x + length - 5, y - 6.5)], fill=shade(wood, 1.4))
    if load and rnd:
        for k in range(3):
            bx = x + 12 + k * (length - 24) // 3 + rnd.randint(-2, 2)
            d.ellipse([bx, y - 10, bx + 8, y - 4], fill=rnd.choice(load), outline=shade(load[0], 0.6))


def barrel_cart(d, x, base, s=1.0, rnd=None):
    """기름통 수레(옆모습): 짐칸에 통 넷(둘씩 두 줄), 바퀴 하나, 앞으로 뻗은 끌채."""
    wood, dark = (104, 80, 58), (66, 50, 38)
    bw = 40 * s
    top = base - 14 * s
    for k in range(4):
        bx = x + 3 * s + (k % 2) * 17 * s + (k // 2) * 4 * s
        by = top - 11 * s - (k // 2) * 7 * s
        d.rounded_rectangle([bx, by, bx + 13 * s, by + 12 * s], radius=max(1, round(3 * s)), fill=(92, 98, 110), outline=(50, 54, 62))
        d.line([(bx, by + 3 * s), (bx + 13 * s, by + 3 * s)], fill=(60, 62, 70))
        d.line([(bx, by + 9 * s), (bx + 13 * s, by + 9 * s)], fill=(60, 62, 70))
        d.line([(bx + 3 * s, by + 1), (bx + 3 * s, by + 11 * s)], fill=(132, 140, 152))
    d.rectangle([x, top, x + bw, top + 6 * s], fill=wood, outline=dark)
    r = 7 * s
    wx, wy = x + bw * 0.45, base - r
    d.ellipse([wx - r, wy - r, wx + r, wy + r], outline=dark, width=max(1, round(2 * s)))
    for a in range(0, 360, 60):
        d.line([(wx, wy), (wx + r * math.cos(math.radians(a)), wy + r * math.sin(math.radians(a)))], fill=wood)
    d.line([(x + bw, top + 4 * s), (x + bw + 14 * s, top + 8 * s)], fill=dark, width=max(1, round(2 * s)))


def willow_tree(img, d, x, base, rnd, h=80, spread=60, leaves=((150, 176, 92), (126, 152, 76), (176, 194, 114), (104, 128, 66)),
                trunk=(92, 76, 60), rim=None):
    """버드나무: 굵은 줄기, 둥근 머리에서 늘어진 가지(gen_m10.willow 와 같은 모양 — 빛깔을 바꿀 수 있다). rim 이면 오른쪽 가지 끝이 노을빛."""
    d.polygon([(x - 7, base), (x + 7, base), (x + 4, base - h * 0.5), (x + 9, base - h * 0.75), (x - 2, base - h * 0.6),
               (x - 11, base - h * 0.72), (x - 4, base - h * 0.5)], fill=trunk)
    d.line([(x + 2, base), (x + 1, base - h * 0.5)], fill=shade(trunk, 1.25))
    top = base - h
    for _ in range(int(spread * 1.6)):
        sx = x + rnd.uniform(-spread / 2, spread / 2)
        sy = top + rnd.uniform(0, h * 0.25) + abs(sx - x) * 0.2
        ln = rnd.uniform(h * 0.3, h * 0.75)
        c = rim if rim and sx > x + spread * 0.25 and rnd.random() < 0.5 else rnd.choice(leaves)
        d.line([(sx, sy), (sx + rnd.uniform(-2, 3), sy + ln)], fill=c)
    for _ in range(int(spread * 0.7)):
        sx, sy = x + rnd.uniform(-spread / 2.4, spread / 2.4), top + rnd.uniform(-4, h * 0.2)
        d.ellipse([sx - 5, sy - 3, sx + 5, sy + 3], fill=rnd.choice(leaves[:2]))
    if hd_draw.current() > 1:
        r = random.Random(int(x * 19 + base))
        with hd_draw.fine():
            for _ in range(int(spread * 3)):
                sx = x + r.uniform(-spread / 2, spread / 2)
                sy = top + r.uniform(0, h * 0.3) + abs(sx - x) * 0.2
                ln = r.uniform(h * 0.2, h * 0.72)
                c = rim if rim and sx > x + spread * 0.2 and r.random() < 0.45 else shade(r.choice(leaves), r.choice((0.9, 1.1, 1.2)))
                d.line([(sx, sy), (sx + r.uniform(-1.5, 2), sy + ln)], fill=c)


def creek_water(img, d, poly_x, y0, y1, colors, rnd, foam=(150, 158, 160), n=3):
    """뒤에서 앞으로 넓어지는 물줄기: 줄마다 양 끝(poly_x(y) → (왼쪽, 오른쪽))을 따라 칠하고, 짧은 물살 줄을 긋는다."""
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        a, b = poly_x(y)
        d.line([(a, y), (b, y)], fill=lerp(colors[0], colors[1], t))
    for y in range(y0 + 1, y1, 2):
        t = (y - y0) / max(1, y1 - y0)
        a, b = poly_x(y)
        for _ in range(n):
            x = rnd.uniform(a + 2, max(a + 3, b - 8))
            d.line([(x, y), (x + 2 + 10 * t, y + rnd.choice((0, 0, 1)))], fill=rnd.choice((foam, shade(colors[1], 1.25), shade(colors[1], 0.8))))
        d.line([(a, y), (a + 2, y)], fill=shade(colors[1], 0.6))
        d.line([(b - 2, y), (b, y)], fill=shade(colors[1], 0.6))


def plank_bridge(seed=71):
    """개울 판자 다리(「판자 세 장」): 밤비. 뒤에서 앞으로 넓어지는 개울이 가운데를 흐르고, 통나무 둘 위에 판자 아홉 장을 얹은
    다리가 두 둑을 잇는다 — 가운데 한 장만 밝은 새 나무. 왼쪽(저쪽) 둑에는 횃불 셋이 비에 젖어 탄다. 둑은 젖은 진흙,
    물웅덩이에 횃불빛이 비친다. 서는 자리는 양쪽 둑."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 70
    gradient(d, 0, hz, (12, 14, 26), (36, 42, 62), steps=7)
    for _ in range(7):
        y, x = rnd.randint(6, 40), rnd.randint(-60, W)
        d.line([(x, y), (x + rnd.randint(50, 130), y + rnd.randint(-2, 2))], fill=(46, 52, 74))
    far_trees(d, hz, (20, 24, 30), rnd, step=(8, 16), height=(10, 30))
    far_trees(d, hz + 2, (28, 32, 36), rnd, step=(5, 10), height=(2, 10))
    hd_bg.leaves(img, (0, hz - 28, W, hz + 2), ((30, 36, 42), (16, 20, 26), (40, 46, 54)), 1600, 711)
    # 양쪽 둑: 젖은 진흙
    gradient(d, hz, H, (46, 42, 38), (84, 72, 58), steps=7)
    speckle(img, (0, hz + 1, W, H), (64, 56, 48), (-14, -8, 8, 12), 1800, rnd)
    hd_bg.dots(img, (0, hz + 1, W, H), ((56, 50, 44), (92, 80, 66), (74, 66, 56)), 2000, 712)
    d = hd_draw.draw(img)
    for x, y, w in ((40, 166, 34), (92, 116, 22), (392, 148, 30), (424, 196, 36), (16, 214, 28), (110, 204, 24)):
        d.ellipse([x, y, x + w, y + max(3, w // 6)], fill=(54, 60, 78))
        d.line([(x + w // 5, y + 1), (x + w * 3 // 5, y + 1)], fill=(96, 104, 126))
    # 개울: 뒤에서 앞으로 넓어진다(가장자리는 들쭉날쭉), 둑 가장자리는 젖은 흙 턱과 풀
    def edges(y):
        t = (y - hz) / (H - hz)
        return (204 - 56 * t + 4 * math.sin(y / 9) + 2 * math.sin(y / 3.3),
                280 + 76 * t + 4 * math.sin(y / 11 + 2) + 2 * math.sin(y / 2.9))
    for y in range(hz, H):
        a, b = edges(y)
        d.line([(a - 6, y), (a, y)], fill=(70, 58, 46))
        d.line([(b, y), (b + 6, y)], fill=(70, 58, 46))
    creek_water(img, d, edges, hz, H, ((50, 52, 54), (86, 80, 66)), rnd, foam=(156, 160, 158), n=4)
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(713)
            for _ in range(500):
                y = r.uniform(hz + 1, H)
                a, b = edges(y)
                if b - a < 6:
                    continue
                x = r.uniform(a + 2, b - 4)
                t = (y - hz) / (H - hz)
                fd.line([(x, y), (x + 1 + 5 * t, y + r.choice((0, 0.5)))], fill=r.choice(((170, 172, 168), (110, 106, 92), (70, 72, 70))))
    for _ in range(60):
        y = rnd.randint(hz + 2, H - 2)
        a, b = edges(y)
        x = rnd.choice((a - 4, b + 4))
        d.line([(x, y), (x + rnd.randint(-2, 2), y - rnd.randint(2, 6))], fill=rnd.choice(((62, 80, 56), (80, 96, 66))))
    for _ in range(12):
        y = rnd.randint(hz + 20, H - 4)
        a, b = edges(y)
        pebble(d, rnd.choice((a + 3, b - 3)), y, 1.5 + (y - hz) / 40, (96, 94, 90))
    # 다리: 통나무 둘(앞·뒤) 위에 판자 아홉 장. 가운데 다섯째 판자만 밝은 새 나무.
    x0, x1, top, bottom = 150, 334, 106, 128
    for ly, lw in ((top + 3, 6), (bottom, 8)):
        d.rectangle([x0 - 16, ly, x1 + 16, ly + lw], fill=(56, 42, 32))
        d.line([(x0 - 16, ly), (x1 + 16, ly)], fill=(96, 74, 54))
        d.line([(x0 - 16, ly + lw), (x1 + 16, ly + lw)], fill=(30, 24, 22))
        d.ellipse([x1 + 12, ly - 1, x1 + 21, ly + lw + 1], fill=(120, 94, 66), outline=(56, 42, 32))
        d.ellipse([x1 + 15, ly + 2, x1 + 18, ly + lw - 2], outline=(84, 64, 46))
    pw = (x1 - x0) / 9
    for k in range(9):
        px = x0 + k * pw
        base = (214, 180, 124) if k == 4 else rnd.choice(((96, 76, 56), (86, 68, 52), (104, 84, 62)))
        d.polygon([(px + 1, top), (px + pw - 1, top), (px + pw, bottom + 3), (px, bottom + 3)], fill=base)
        d.line([(px + 1, top), (px + pw - 1, top)], fill=shade(base, 1.25))
        d.line([(px, bottom + 3), (px + pw, bottom + 3)], fill=shade(base, 0.55))
        d.line([(px, top), (px, bottom + 3)], fill=(30, 26, 24))
        for _ in range(2):
            gx = rnd.uniform(px + 4, px + pw - 4)
            d.line([(gx, top + 3), (gx + 1, bottom)], fill=shade(base, 0.84))
        d.point((px + 3, top + 4), fill=(40, 34, 30)), d.point((px + pw - 4, bottom), fill=(40, 34, 30))
        hd_bg.grain(img, (px + 2, top + 1, px + pw - 2, bottom + 2), base, 14, 714 + k, vertical=True, length=(4, 14))
    # 다리 밑을 빠져나오는 흰 물살
    for k in range(40):
        x = rnd.uniform(x0 + 10, x1 - 10)
        y = bottom + 12 + rnd.randint(0, 14)
        d.line([(x, y), (x + rnd.randint(3, 9), y + 1)], fill=rnd.choice(((176, 180, 176), (130, 136, 134))))
    # 둑 가장자리의 젖은 풀
    for _ in range(80):
        x, y = rnd.choice((rnd.randint(0, 140), rnd.randint(350, W))), rnd.randint(hz + 4, H)
        if 40 < x < 440 and 96 < y < 196:
            continue
        for _ in range(3):
            d.line([(x, y), (x + rnd.randint(-2, 2), y - rnd.randint(2, 6))], fill=rnd.choice(((54, 72, 52), (74, 90, 64), (42, 56, 44))))
    wash(img, (18, 24, 50), 22)
    # 저쪽(왼쪽) 둑의 횃불 셋과 물웅덩이에 비친 불빛(밤빛을 덮은 뒤에 켠다)
    torches = ((28, 106, 40), (116, 100, 36), (74, 84, 26))
    for x, base, h in torches:
        torch(img, x, base, h, glow=30, s=2)
    for x, y in ((57, 170), (103, 120)):
        soft_glow(img, x, y, 18, (250, 150, 70), 90, squash=0.3)
    rain(img, rnd, n=600, alpha=44)
    rain(img, rnd, n=200, color=(210, 220, 240), alpha=80, length=(4, 8))
    if hd_bg.active():
        with hd_draw.fine():
            rain(img, random.Random(715), n=500, alpha=40)
        with hd_bg.fine_draw(img) as fd:
            r = random.Random(716)
            for _ in range(140):
                y = r.uniform(hz + 6, H - 2)
                a, b = edges(y)
                if b - a < 8 or bottom - 2 < y < bottom + 26:
                    continue
                x = r.uniform(a + 3, b - 3)
                rr = 1 + (y - hz) / 70
                fd.arc([x - rr, y - rr * 0.35, x + rr, y + rr * 0.35], 0, 360, fill=(112, 118, 130))
    # 땅에 튀는 빗방울
    d = hd_draw.draw(img)
    for _ in range(90):
        x, y = rnd.randint(0, W), rnd.randint(hz + 10, H)
        d.point((x, y), fill=(150, 160, 180))
    out = finish(img, colors=48)
    d = hd_draw.draw(out)
    for x, base, h in torches:
        flame(d, x, base - h, 2)
    return out


def stone_arch(d, x0, x1, deck, water, rnd, stone=(168, 160, 146)):
    """아치 하나짜리 돌다리: 낮은 난간, 다듬은 돌 줄, 가운데 반원 아치(쐐기돌) 아래로 지류가 빠져나온다."""
    d.rectangle([x0, deck - 6, x1, water], fill=stone)
    y, row = deck - 6, 0
    stones = []
    while y < water:
        x = x0 - (row % 2) * 5
        while x < x1:
            w = rnd.randint(8, 12)
            c = shade(stone, rnd.choice((0.86, 0.94, 1.0, 1.06)))
            d.rectangle([max(x0, x + 1), y + 1, min(x1, x + w - 1), y + 3], fill=c)
            stones.append((max(x0, x + 1), y + 1, min(x1, x + w - 1), y + 3, c))
            x += w
        y += 4
        row += 1
    if hd_draw.current() > 1:
        with hd_draw.fine():
            for sx0, sy0, sx1, sy1, c in stones:
                d.line([(sx0, sy0), (sx1, sy0)], fill=shade(c, 1.14))
                d.line([(sx0, sy1 + 0.5), (sx1 + 0.5, sy1 + 0.5)], fill=shade(c, 0.74))
    cx, r = (x0 + x1) / 2, (x1 - x0) * 0.24
    ry = water - deck - 8
    box = [cx - r, water - ry, cx + r, water + ry]
    d.chord(box, 180, 360, fill=(54, 56, 52))
    d.rectangle([cx - r + 2, water - 5, cx + r - 2, water], fill=(96, 86, 66))
    d.line([(cx - r + 6, water - 4), (cx + r - 10, water - 4)], fill=(150, 132, 100))
    for k in range(9):
        a = math.radians(180 + k * 22.5)
        d.line([(cx + r * math.cos(a), water + ry * math.sin(a)), (cx + (r + 5) * math.cos(a), water + (ry + 5) * math.sin(a))],
               fill=shade(stone, 0.74))
    d.arc(box, 180, 360, fill=shade(stone, 0.66), width=2)
    d.rectangle([x0 - 2, deck - 10, x1 + 2, deck - 6], fill=shade(stone, 1.08))
    d.line([(x0 - 2, deck - 10), (x1 + 2, deck - 10)], fill=shade(stone, 1.22))
    d.line([(x0 - 2, deck - 6), (x1 + 2, deck - 6)], fill=shade(stone, 0.8))
    # 물에 비친 다리(아래로 옅게)
    d.rectangle([x0 + 2, water + 1, x1 - 2, water + 3], fill=(118, 104, 80))


def confluence(seed=72):
    """지류 합류점(「말뚝」): 맑은 아침, 흰 구름. 넓고 누런 하렌 강이 가로로 흐르고, 왼쪽 뒤로 아치 하나짜리 돌다리가 지류를 건넌다.
    오른쪽 물굽이(되돌아 도는 물)에 나룻배 셋이 말뚝에 매였고, 물가를 따라 말뚝이 줄지어 섰다. 서는 자리는 풀이 눕은 강가 흙밭."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 56
    gradient(d, 0, hz, (112, 154, 204), (222, 228, 222), steps=8)
    for _ in range(6):
        cx, cy = rnd.randint(-20, W), rnd.randint(6, 34)
        for k in range(5):
            r = rnd.randint(6, 12)
            d.ellipse([cx + k * 9 - r, cy - r * 0.6, cx + k * 9 + r, cy + r * 0.5], fill=(240, 242, 240))
        d.line([(cx - 8, cy + 5), (cx + 50, cy + 5)], fill=(206, 214, 222))
    hd_bg.wisps(img, (-30, 4, W, 44), ((240, 242, 240), (206, 214, 222)), 40, 721, length=(12, 36))
    far_trees(d, hz, (104, 124, 88), rnd, step=(5, 11), height=(3, 12))
    hd_bg.leaves(img, (0, hz - 12, W, hz), ((120, 140, 100), (90, 108, 76), (136, 152, 108)), 1200, 722)
    d.rectangle([0, hz, W, hz + 3], fill=(150, 146, 100))
    # 넓은 누런 강
    gradient(d, hz + 3, 116, (164, 138, 100), (126, 102, 74), steps=6)
    ripples(d, hz + 4, 114, ((184, 160, 120), (130, 106, 78), (204, 194, 168)), 220, rnd, length=(3, 20))
    hd_bg.glints(img, (180, hz + 4, W, 114), ((196, 174, 136), (138, 114, 84), (220, 210, 186)), 700, 723, length=(1.5, 8))
    # 왼쪽 뒤의 지류와 돌다리(물에 비친 아치)
    d.polygon([(0, 86), (186, 86), (204, 104), (0, 108)], fill=(138, 116, 84))
    stone_arch(d, 6, 176, 52, 86, rnd)
    ripples(d, 90, 104, ((160, 138, 102), (112, 94, 70), (200, 188, 160)), 40, rnd, length=(3, 10))
    # 물굽이의 소용돌이와 나룻배 셋, 배를 맨 말뚝
    for k in range(4):
        d.arc([292 + k * 4, 96 + k * 2, 470 - k * 4, 124 - k * 2], 190, 350, fill=(178, 154, 116))
    for bx, by, ln in ((300, 106, 50), (356, 113, 58), (414, 105, 50)):
        d.ellipse([bx - 4, by - 1, bx + ln + 4, by + 5], fill=(110, 90, 66))
        boat(d, bx, by, ln, rnd=rnd)
        stake(d, bx - 8, by - 26, by + 3, rope=(176, 152, 104))
        d.line([(bx - 3, by - 17), (bx + 3, by - 7)], fill=(176, 152, 104))
    for x in range(196, 296, 12):
        stake(d, x, 100 + rnd.randint(-3, 2), 118, w=2)
    # 강가 흙 턱과 흙밭, 눕은 풀, 밟힌 진흙 자리
    d.rectangle([0, 116, W, 121], fill=(104, 88, 62))
    d.line([(0, 116), (W, 116)], fill=(160, 138, 100))
    gradient(d, 121, H, (118, 116, 74), (152, 142, 94), steps=7)
    speckle(img, (0, 122, W, H), (134, 128, 84), (-14, -8, 8, 12), 2000, rnd)
    hd_bg.dots(img, (0, 122, W, H), ((118, 114, 74), (160, 150, 100), (140, 134, 90)), 2000, 724)
    d = hd_draw.draw(img)
    for x, y, w in ((150, 134, 60), (300, 160, 70), (60, 192, 70)):
        d.ellipse([x, y, x + w, y + w // 8], fill=(128, 116, 80))
        d.line([(x + w // 6, y + 1), (x + w // 2, y + 1)], fill=(150, 138, 98))
    for _ in range(160):
        x, y = rnd.randint(0, W), rnd.randint(122, H)
        if 40 < x < 440 and 128 < y < 196 and rnd.random() < 0.7:
            continue
        ln = 3 + (y - 116) / 22
        d.line([(x, y), (x + ln, y - ln * 0.5)], fill=rnd.choice(((104, 116, 62), (140, 140, 84), (164, 156, 100))))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(725)
            for _ in range(600):
                x, y = r.uniform(0, W), r.uniform(122, H)
                if 40 < x < 440 and 128 < y < 196 and r.random() < 0.75:
                    continue
                ln = 2 + (y - 116) / 26
                fd.line([(x, y), (x + ln, y - ln * 0.5 + r.uniform(-0.5, 0.5))], fill=r.choice(((112, 126, 68), (150, 150, 92), (172, 164, 108))))
    for x in list(range(-4, 46, 6)) + list(range(440, W + 6, 6)):
        reeds(d, x, H, rnd.randint(46, 80), rnd, lean=2, colors=((120, 134, 72), (150, 150, 90), (96, 110, 60)), n=6)
    return finish(img)


def sunken_road(seed=73):
    """패인 길(「좁은 길」): 해 뜨기 전. 수레 하나 폭의 길이 양옆 사람 키 흙벽 사이로 내려가고, 맨 끝이 강과 모래벌로 열린다 —
    끝의 하늘만 주황으로 밝다. 흙벽은 켜켜이 쌓인 흙과 늘어진 뿌리, 위에 풀. 길에는 바퀴 자국 두 줄과 하늘을 비추는 물웅덩이."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    vx, hz, gap = 240, 80, 42
    gradient(d, 0, hz, (34, 38, 70), (206, 136, 112), steps=8)
    soft_glow(img, vx, hz, 60, (255, 196, 140), 90, squash=0.5)
    d = hd_draw.draw(img)
    for _ in range(10):
        d.point((rnd.randint(190, 290), rnd.randint(2, 30)), fill=(170, 176, 210))
    # 끝의 강과 모래벌
    d.rectangle([vx - gap - 10, hz - 5, vx + gap + 10, hz + 4], fill=(146, 120, 140))
    d.line([(vx - gap, hz - 2), (vx + gap, hz - 2)], fill=(240, 200, 170))
    d.polygon([(vx - 24, hz + 1), (vx + 20, hz), (vx + 28, hz + 3), (vx - 30, hz + 4)], fill=(220, 190, 152))
    # 길바닥: 끝에서 앞으로 넓어지는 젖은 흙, 패인 바퀴 자국 두 줄(물이 고였다), 하늘을 비추는 웅덩이
    gradient(d, hz + 4, H, (82, 68, 66), (124, 100, 82), steps=7)
    speckle(img, (0, hz + 5, W, H), (100, 84, 74), (-14, -8, 8, 12), 1600, rnd)
    hd_bg.dots(img, (0, hz + 5, W, H), ((90, 74, 70), (134, 110, 90), (110, 92, 80)), 2000, 733)
    d = hd_draw.draw(img)
    for sx in (-1, 1):
        ph = rnd.uniform(0, 6)
        left, right = [], []
        for i in range(41):
            t = i / 40
            y = hz + 4 + (H - hz - 4) * t
            cx = vx + sx * (12 + 56 * t) + 3 * t * math.sin(t * 9 + ph)
            hw = 0.6 + 4.5 * t
            left.append((cx - hw, y))
            right.append((cx + hw, y))
        d.polygon(left + right[::-1], fill=(66, 54, 52))
        d.line(left, fill=(140, 114, 96))
        for i in range(4, 40, 5):
            (ax, ay), (bx, _) = left[i], right[i]
            if rnd.random() < 0.6:
                d.line([(ax + 1, ay), (bx - 1, ay)], fill=(160, 116, 116))
    for x, y, w in ((300, 150, 30), (118, 192, 40), (372, 212, 34)):
        d.ellipse([x, y, x + w, y + max(3, w // 6)], fill=(170, 120, 120))
        d.line([(x + w // 5, y + 1), (x + w * 3 // 5, y + 1)], fill=(230, 180, 150))
        hd_bg.glints(img, (x + 2, y + 0.5, x + w - 4, y + max(3, w // 6) - 0.5), ((236, 196, 166), (150, 104, 106)), w // 2, 734 + x, length=(1, 4))
    for _ in range(30):
        x, y = rnd.randint(0, W), rnd.randint(hz + 30, H)
        if 40 < x < 440 and 100 < y < 196:
            continue
        pebble(d, x, y, 1.5 + (y - hz) / 30, (120, 104, 96))
    # 흙벽(양옆): 앞에서 사람 키보다 높게 서고 끝으로 갈수록 낮아진다
    for side in (-1, 1):
        ex = -2 if side < 0 else W + 2
        ix = vx + side * gap
        face = [(ex, -4), (ix, hz - 22), (ix, hz + 4), (ex, 104)]
        d.polygon(face, fill=(96, 74, 62))
        layer = img.copy()
        ld = hd_draw.draw(layer)
        top_y = lambda t: -4 + (hz - 18) * t  # noqa: E731
        bot_y = lambda t: 104 + (hz + 4 - 104) * t  # noqa: E731
        # 흙덩이: 앞일수록 크다
        earth = ((84, 64, 54), (112, 88, 70), (100, 78, 62), (126, 100, 78), (92, 72, 60), (74, 58, 50))
        for _ in range(700):
            t = rnd.random() ** 1.4
            x = ex + (ix - ex) * t
            y = rnd.uniform(top_y(t), bot_y(t))
            r = 0.8 + 4.5 * (1 - t)
            ld.ellipse([x - r * 1.8, y - r * 0.6, x + r * 1.8, y + r * 0.6], fill=rnd.choice(earth))
        # 켜(흙의 층): 끝으로 모이는 물결진 줄
        for k in range(7):
            f = 0.12 + k * 0.12 + rnd.uniform(-0.03, 0.03)
            pts = []
            for i in range(31):
                t = i / 30
                y = top_y(t) + (bot_y(t) - top_y(t)) * f + rnd.uniform(-1.2, 1.2) * (1 - t)
                pts.append((ex + (ix - ex) * t, y))
            ld.line(pts, fill=(66, 50, 44) if k % 2 else (140, 112, 88), width=2 if k % 2 else 1)
        # 위에서 늘어진 풀뿌리
        for _ in range(34):
            t = rnd.random()
            x = ex + (ix - ex) * t
            y = top_y(t) + rnd.randint(0, 5)
            ld.line([(x, y), (x + rnd.randint(-2, 2), y + rnd.randint(4, 16) * (1 - t * 0.6))], fill=(54, 40, 34))
        for _ in range(16):
            t = rnd.random()
            x = ex + (ix - ex) * t
            y = top_y(t) + (bot_y(t) - top_y(t)) * rnd.uniform(0.3, 0.9)
            pebble(ld, x, y, 1.5 + 2.5 * (1 - t), (140, 126, 112))
        with hd_bg.fine_draw(layer) as fd:
            if fd is not None:
                r = random.Random(731 + side)
                for _ in range(1600):
                    t = r.random() ** 1.3
                    x = ex + (ix - ex) * t
                    y = r.uniform(top_y(t), bot_y(t))
                    fd.point((x, y), fill=r.choice(((70, 54, 46), (134, 108, 84), (110, 86, 68), (150, 124, 96))))
                for _ in range(70):
                    t = r.random()
                    x = ex + (ix - ex) * t
                    y = top_y(t) + r.uniform(0, 4)
                    ln = r.uniform(4, 18) * (1 - t * 0.6)
                    fd.line([(x, y), (x + r.uniform(-1.5, 1.5), y + ln * 0.5), (x + r.uniform(-2, 2), y + ln)], fill=r.choice(((54, 40, 34), (76, 60, 48))))
        mask = Image.new('L', img.size, 0)
        hd_draw.draw(mask).polygon(face, fill=255)
        img.paste(layer, mask=mask)
        d = hd_draw.draw(img)
        # 벽 위의 풀(하늘을 가르는 가장자리)
        for k in range(90):
            t = k / 90
            x = ex + (ix - ex) * t
            y = -4 + (hz - 18) * t
            d.line([(x, y + 2), (x + rnd.randint(-2, 2), y - rnd.randint(2, 7 - round(4 * t)))], fill=rnd.choice(((62, 76, 56), (86, 96, 66), (50, 60, 48))))
        # 벽 밑 그늘
        overlay(img, lambda od, s=side, e=ex, i=ix: od.polygon([(e, 104), (i, hz + 4), (i - s * 10, hz + 6), (e - s * 70, 116)], fill=(24, 20, 30, 110)))
        d = hd_draw.draw(img)
    wash(img, (40, 44, 86), 30)
    return finish(img)


def sand_flat(seed=74):
    """모래밭(「2그램」): 동틀 직후. 넓은 강 한가운데 모래벌 — 물 밑 모래가 줄무늬로 비치고, 얕은 물길 하나가 휘어 건너편으로 간다.
    왼쪽 뒤에는 기름통을 실은 수레 줄, 오른쪽 낮게 해가 뜬다. 서는 자리는 물기 어린 모래와 얕은 물."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 66
    gradient(d, 0, hz, (130, 144, 194), (252, 210, 166), steps=8)
    soft_glow(img, 410, hz - 6, 50, (255, 230, 170), 110)
    d = hd_draw.draw(img)
    d.pieslice([398, hz - 16, 422, hz + 8], 180, 360, fill=(255, 240, 200))
    for y0, x0, w in ((20, 40, 120), (34, 210, 90), (12, 300, 70)):
        d.line([(x0, y0), (x0 + w, y0)], fill=(232, 200, 196))
    far_trees(d, hz, (96, 98, 96), rnd, step=(4, 9), height=(2, 8))
    # 강: 새벽빛을 받은 물, 물 밑으로 비치는 모래 줄무늬, 해의 빛기둥
    gradient(d, hz + 1, 116, (176, 176, 186), (120, 136, 150), steps=5)
    for y in range(hz + 2, 112, 2):
        w = 4 + (y - hz) * 0.6
        d.line([(410 - w, y), (410 + w, y)], fill=(250, 226, 190) if y % 4 else (236, 200, 170))
    for k in range(8):
        y = hz + 6 + k * 5 + k * k // 3
        x = rnd.randint(-40, 80)
        while x < W:
            w = rnd.randint(40, 120)
            if not 380 < x + w // 2 < 440:
                d.line([(x, y), (x + w, y + rnd.choice((0, 1)))], fill=rnd.choice(((196, 180, 150), (180, 168, 142))), width=1 + k // 4)
            x += w + rnd.randint(10, 60)
    ripples(d, hz + 2, 114, ((230, 224, 214), (110, 124, 140)), 90, rnd, length=(3, 12))
    hd_bg.glints(img, (0, hz + 2, W, 114), ((236, 230, 220), (120, 134, 150), (250, 224, 190)), 600, 741, length=(1.5, 7))
    # 왼쪽 뒤의 수레 줄(기름통) — 물가에 바퀴를 담갔다
    for x, base in ((-6, 106), (52, 103), (110, 106), (168, 102)):
        d.ellipse([x - 4, base - 3, x + 60, base + 3], fill=(106, 118, 130))
        barrel_cart(d, x, base, s=0.95)
        hd_bg.grain(img, (x + 1, base - 13, x + 37, base - 8.5), (104, 80, 58), 8, 743 + x, vertical=False, length=(4, 10))
    # 모래(서는 자리): 물기 어린 모래, 모래 물결 자국, 얕은 물웅덩이
    gradient(d, 116, H, (176, 158, 124), (212, 192, 150), steps=7)
    speckle(img, (0, 117, W, H), (194, 174, 136), (-14, -8, 8, 12), 1600, rnd)
    d = hd_draw.draw(img)
    d.line([(0, 116), (W, 116)], fill=(146, 150, 150), width=2)
    for _ in range(140):
        x, y = rnd.randint(0, W), rnd.randint(122, H)
        ln = 3 + (y - 116) / 18
        d.arc([x, y, x + ln * 2, y + ln * 0.6], 180, 360, fill=rnd.choice(((168, 148, 114), (220, 202, 162))))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(742)
            for _ in range(700):
                x, y = r.uniform(0, W), r.uniform(118, H)
                ln = 2 + (y - 116) / 22
                fd.arc([x, y, x + ln * 2, y + ln * 0.5], 190, 350, fill=r.choice(((176, 156, 120), (224, 206, 168), (190, 170, 134))))
    for k in range(5):
        y = 128 + k * 16 + k * k * 3
        x = rnd.randint(-60, 20)
        while x < W:
            w = rnd.randint(50, 130)
            if not (50 < x + w // 2 < 430 and 136 < y < 196):
                d.ellipse([x, y, x + w, y + 3 + k], fill=(150, 162, 166))
                d.line([(x + 6, y + 1), (x + w // 2, y + 1)], fill=(222, 222, 210))
            x += w + rnd.randint(30, 90)
    # 휘어 건너는 얕은 물길(린이 잡은 물): 앞에서 건너편 둑으로
    def path(od):
        for i in range(121):
            t = i / 120
            x = 300 + 130 * t - 70 * math.sin(math.pi * t)
            y = 206 - 140 * t
            w = 30 * (1 - t) + 4
            od.ellipse([x - w, y - 2, x + w, y + 2], fill=(120, 160, 186, 90))
        for i in range(121):
            t = i / 120
            x = 300 + 130 * t - 70 * math.sin(math.pi * t)
            y = 206 - 140 * t
            w = 30 * (1 - t) + 4
            od.point((x - w, y), fill=(236, 240, 236, 200))
            od.point((x + w, y), fill=(236, 240, 236, 200))
    overlay(img, path)
    wash(img, (255, 220, 180), 12)
    return finish(img)


def far_willows(seed=76):
    """건너편 버드나무 둑(「건넨 사람들」): 해 질 녘. 오른쪽 뒤로 노을을 비추는 강, 왼쪽 뒤로 길게 누운 둑, 둑 밑에 버드나무 일곱 그루가
    줄지어 섰다(노을을 등진 짙은 그림자, 가지 끝만 주황). 가운데 조금 뒤에 솥을 건 모닥불. 서는 자리는 짓밟혀 눕은 물가 풀밭."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 84
    gradient(d, 0, 44, (70, 56, 100), (170, 96, 110), steps=5)
    gradient(d, 44, hz, (204, 110, 92), (250, 176, 100), steps=6)
    soft_glow(img, 408, hz - 4, 48, (255, 200, 120), 90)
    d = hd_draw.draw(img)
    d.pieslice([396, hz - 14, 420, hz + 10], 180, 360, fill=(255, 224, 150))
    for y0, x0, w in ((20, 40, 110), (30, 230, 80), (54, 300, 70)):
        d.line([(x0, y0), (x0 + w, y0)], fill=(206, 120, 116))
        d.line([(x0 + 10, y0 + 1), (x0 + w - 10, y0 + 1)], fill=(120, 70, 96))
    far_trees(d, hz, (78, 50, 62), rnd, step=(3, 8), height=(2, 6), x0=300)
    # 강(오른쪽 뒤): 노을빛과 해의 빛기둥
    gradient(d, hz, 106, (232, 150, 96), (150, 90, 90), steps=4)
    for y in range(hz + 1, 106, 2):
        w = 5 + (y - hz) * 0.7
        d.line([(408 - w, y), (408 + w, y)], fill=(255, 214, 140) if y % 4 else (250, 180, 100))
    ripples(d, hz + 1, 105, ((128, 74, 80), (250, 190, 120)), 60, rnd, length=(3, 10))
    hd_bg.glints(img, (240, hz + 1, W, 105), ((255, 214, 150), (136, 80, 84), (240, 170, 110)), 360, 751, length=(1.5, 6))
    hd_bg.wisps(img, (-20, 8, W, 60), ((210, 126, 118), (140, 84, 104), (232, 150, 110)), 36, 752, length=(14, 40))
    # 왼쪽 뒤의 둑: 길게 누워 오른쪽으로 낮아진다(윗선만 노을을 받는다)
    dike = [(0, 36), (70, 40), (250, 74), (330, 100), (0, 106)]
    d.polygon(dike, fill=(78, 56, 66))
    d.line(dike[:4], fill=(196, 122, 96), width=2)
    for k in range(120):
        t = k / 120
        if t < 0.2:
            x, y = 70 * t / 0.2, 36 + 4 * t / 0.2
        elif t < 0.8:
            x, y = 70 + 180 * (t - 0.2) / 0.6, 40 + 34 * (t - 0.2) / 0.6
        else:
            x, y = 250 + 80 * (t - 0.8) / 0.2, 74 + 26 * (t - 0.8) / 0.2
        d.line([(x, y), (x + rnd.randint(-1, 1), y - rnd.randint(1, 4))], fill=rnd.choice(((150, 96, 84), (96, 66, 70))))
    # 둑 밑의 버드나무 일곱(멀수록 작고 옅다) — 노을을 등져 짙고 오른쪽 가지 끝만 주황
    dark = ((58, 62, 48), (70, 72, 52), (48, 52, 42), (84, 80, 56))
    for i, x in enumerate((24, 66, 106, 144, 182, 218, 252)):
        s = 1 - i * 0.07
        willow_tree(img, d, x, 108 - i * 2, rnd, h=round(66 * s), spread=round(34 * s), leaves=dark, trunk=(52, 40, 40), rim=(214, 140, 88))
    # 물가 풀밭
    gradient(d, 106, H, (88, 68, 60), (124, 96, 72), steps=7)
    speckle(img, (0, 107, W, H), (104, 80, 64), (-12, -6, 6, 10), 1800, rnd)
    d = hd_draw.draw(img)
    d.line([(0, 106), (W, 106)], fill=(70, 52, 52), width=2)
    for _ in range(130):
        x, y = rnd.randint(0, W), rnd.randint(110, H)
        if 40 < x < 440 and 122 < y < 196 and rnd.random() < 0.7:
            continue
        ln = 3 + (y - 104) / 20
        d.line([(x, y), (x + ln, y - ln * 0.3)], fill=rnd.choice(((140, 110, 74), (170, 128, 84), (104, 80, 60))))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(753)
            for _ in range(600):
                x, y = r.uniform(0, W), r.uniform(108, H)
                if 40 < x < 440 and 122 < y < 196 and r.random() < 0.7:
                    continue
                ln = 2 + (y - 104) / 26
                fd.line([(x, y), (x + ln, y - ln * 0.3 + r.uniform(-0.5, 0.5))], fill=r.choice(((150, 118, 80), (180, 138, 90), (112, 88, 64))))
    for x in list(range(-6, 40, 6)) + list(range(446, W + 6, 6)):
        reeds(d, x, H, rnd.randint(40, 64), rnd, lean=3, colors=((70, 52, 46), (84, 62, 50), (58, 44, 42)), n=5, heads=False)
    # 솥을 건 모닥불(가운데 조금 뒤)
    fx, fb = 250, 118
    soft_glow(img, fx, fb - 4, 34, (250, 150, 60), 90)
    soft_glow(img, fx, fb + 6, 40, (250, 140, 60), 50, squash=0.3)
    d = hd_draw.draw(img)
    for a, b in (((fx - 13, fb), (fx, fb - 26)), ((fx + 13, fb), (fx, fb - 26)), ((fx + 2, fb + 2), (fx, fb - 26))):
        d.line([a, b], fill=(62, 46, 36), width=2)
    d.line([(fx, fb - 26), (fx, fb - 19)], fill=(40, 36, 36))
    d.chord([fx - 9, fb - 20, fx + 9, fb - 4], 0, 180, fill=(36, 34, 38), outline=(20, 20, 24))
    d.rectangle([fx - 9, fb - 12, fx + 9, fb - 10], fill=(52, 50, 54))
    d.polygon([(fx - 7, fb), (fx - 4, fb - 8), (fx - 1, fb - 3), (fx + 3, fb - 9), (fx + 7, fb)], fill=(250, 160, 60))
    d.polygon([(fx - 3, fb), (fx, fb - 5), (fx + 3, fb)], fill=(255, 230, 150))
    smoke_line(img, fx + 1, fb - 24, 7, rnd, color=(214, 190, 186), alpha=90)
    d = hd_draw.draw(img)
    for x in (fx - 9, fx + 9, fx - 4, fx + 5):
        pebble(d, x, fb + 1, 2.5, (110, 94, 88))
    wash(img, (120, 60, 80), 14)
    out = finish(img)
    flame(hd_draw.draw(out), fx, fb + 1, 2)
    return out


BACKGROUNDS = [
    # (함수, 파일) — 에셋 키는 img/manifest.json 의 bg.*
    (plank_bridge, 'bg/plank_bridge.png'),
    (confluence, 'bg/confluence.png'),
    (sunken_road, 'bg/sunken_road.png'),
    (sand_flat, 'bg/sand_flat.png'),
    (far_willows, 'bg/far_willows.png'),
]


def build_backgrounds():
    with hd_draw.scale(2):
        for draw, path in BACKGROUNDS:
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
        preview(sheets, scale=int(sys.argv[3]) if len(sys.argv) > 3 else 4, frame=int(sys.argv[4]) if len(sys.argv) > 4 else 0).save(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == 'preview_bg':
        preview_backgrounds(sys.argv[2])
    else:
        build()
