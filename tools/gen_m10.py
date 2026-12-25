"""M10 그림(13~14장): 로엔 북부 — 새 적 10종, 전투 배경 6장.

적은 오른쪽을 본다(gen_battle.py·gen_m2.py·gen_m4.py·gen_m7.py 와 같은 약속). 모두 2프레임 대기 동작 — 6칸 동작 시트(공격·술법·피격·
쓰러짐)는 gen_anims.py 가 덧붙인다. 격자 문자는 pixel.PALETTE · gen_m4.M4_COLORS · gen_m7.M7_COLORS · gen_m8.M8_COLORS ·
gen_m9.M9_COLORS 에 아래 M10_COLORS(그리스 대문자·소문자 몇)를 더한 것.
  - 곡물청 인부: 스무 살 남짓 젊은 일꾼. 헝클어진 머리, 볕에 탄 팔, 밀짚 빛 셔츠, 새끼줄 허리띠, 걷어 올린 바짓단.
    급히 깎은 장작 몽둥이(나무껍질이 남았고 깎은 자리가 하얗다).
  - 징발 기병: 자플랜 징발대의 기병. 작은 밤색 말(검은 갈기), 각진 강철 철모, 강철 청색 웃옷에 진홍 깃, 강철 청색 안장 깔개,
    겨드랑이에 낀 기병창(창끝 아래 작은 진홍 깃발).
  - 징발관(우두머리): 서른 남짓. 외투 없이 셔츠 바람(소매를 걷었다), 강철 청색 멜빵과 바지, 가죽 장갑, 강철 청색 약모에 황동 표,
    가는 콧수염. 앞손에 진홍 밀랍 도장을 찍은 징발 문서, 뒷손은 허리에.
  - 위그(우두머리): 벨류엔 추적조. 무릎까지 오는 회색 여행 외투(목에 젖힌 두건), 짧게 친 머리, 가는 눈, 숫자를 세는 입술.
    앞손에 짧은 칼, 겨드랑이에 종이 뭉치, 앞 손목에 검푸른 멍.
  - 추적조 칼잡이: 벨류엔 추적조의 칼잡이. 엉덩이까지 오는 회색 외투, 목에 감은 회색 천, 무늬 없는 곧은 칼을 세워 들었다.
  - 분필 사내: 타르실 노름판의 판쟁이. 납작모, 귀 뒤에 꽂은 분필, 거뭇한 수염, 씩 웃는 입, 붉은 조끼에 무명 셔츠.
    앞손에 돌추 달린 쇠실 그물 뭉치.
  - 앞니 빠진 짐꾼: 부두 짐꾼. 떡 벌어진 어깨, 민머리, 거뭇한 수염, 앞니 하나 빠진 웃음, 소매 없는 무명 웃옷,
    천을 감은 앞 팔뚝, 큰 주먹.
  - 주머니 많은 소년: 열넷쯤, 마른 몸. 헝클어진 밤색 머리, 주머니가 잔뜩 달린 조끼, 짧은 바지에 맨 정강이, 앞손에 돌.
  - 그물잡이: 현상금 사냥꾼. 챙 넓은 가죽 모자, 수염 그루, 어깨에 건 밧줄 타래, 갈색 가죽 웃옷, 앞손에 쇠실 그물 뭉치.
  - 부두 칼잡이: 타르실 부두의 칼잡이. 바닷볕에 탄 얼굴, 푸른 두건, 바다 쪽 흰·파랑 줄무늬 셔츠 위에 거친 갈색 코트,
    끝이 휜 칼.
  - 현상금 칼잡이(갈대밭 우두머리): 부두 칼잡이를 44×44 칸에 도트를 새로 찍은 그림(엔진은 적 그림을 확대하지 않는다).
    코트가 더 짙고, 허리띠에 접은 현상금 공고 한 장을 꽂았다.
배경(둑길·방앗간·장터 골목·창고 마을 뒷골목·버드나무 우물·갈대밭)은 아래쪽에서 코드로 그린다 — 대화·명령 창이 덮는 y 198 아래는
단순하게 둔다. 로엔 북부는 늦여름이라 밀밭이 마르고 누렇다.
"""
import math
import random
import sys

from PIL import Image, ImageDraw

from gen_m4 import M4_COLORS, breathing
from gen_m4_bg import crate, finish, gradient, lantern, lerp, sack, shade, speckle
from gen_m7 import M7_COLORS, far_trees, mist_band, outlined, overlay, reeds, ripples
from gen_m8 import M8_COLORS
from gen_m9 import M9_COLORS, pebble, smoke_line, soft_glow, stook, wash, worn_path
import hd_bg
import hd_draw
from pixel import IMG, PALETTE, breathe, grid_to_image, pad_to, recolor, save, strip

M10_COLORS = {
    'α': (212, 186, 120),   # 밀짚 빛 셔츠
    'β': (166, 140, 84),    # 밀짚 빛 그늘
    'ε': (96, 116, 142),    # 자플랜 징발대 강철 청색
    'ζ': (64, 78, 102),     # 강철 청색 그늘
    'η': (134, 154, 180),   # 강철 청색 밝은 면
    'ο': (118, 120, 124),   # 벨류엔 회색 여행 외투
    'π': (84, 86, 92),      # 회색 외투 그늘
    'ω': (152, 154, 158),   # 회색 외투 밝은 면
    'υ': (132, 90, 58),     # 밤색 말
    'Φ': (92, 62, 42),      # 말 그늘
    'ς': (50, 38, 32),      # 말갈기·꼬리
    'Γ': (180, 152, 100),   # 밧줄·새끼줄
    'Δ': (128, 104, 66),    # 밧줄 그늘
    'Θ': (104, 84, 62),     # 부두 칼잡이 거친 코트
    'Λ': (72, 58, 44),      # 거친 코트 그늘
    'Ξ': (86, 70, 118),     # 손목의 검푸른 멍
    'Π': (244, 242, 232),   # 분필
}
PAL = dict(PALETTE, **M4_COLORS, **M7_COLORS, **M8_COLORS, **M9_COLORS, **M10_COLORS)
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


def stick(size, a, b, body, tip=None, tip_len=0, width=1):
    """a → b 로 곧게 뻗은 자루(창·칼): body 색으로 칠하고 둘레에 외곽선. 끝 tip_len 칸은 tip 색."""
    img = Image.new('RGBA', size, (0, 0, 0, 0))
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0))
    for k in range(n + 1):
        x = round(x0 + (x1 - x0) * k / n)
        y = round(y0 + (y1 - y0) * k / n)
        ch = tip if tip and k > n - tip_len else body
        for w in range(width):
            dot(img, x, y + w, ch)
    return outlined(img)


# ───────── 곡물청 인부 (오른쪽을 본다) ─────────

# 스무 살 남짓. 헝클어진 갈색 머리(정수리에 삐친 한 올), 볕에 탄 얼굴과 팔, 밀짚 빛 셔츠(소매를 걷었다), 새끼줄 허리띠,
# 걷어 올린 바짓단 아래 맨 정강이. 앞손은 몽둥이(PORTER_CLUB_STICK)를 쥐었다.
PORTER = [
    ".........OOOO",
    "........OHHhHO.O",
    ".......OHHHHHHOHO",
    "......OHHhHHHHHHO",
    "......OHHHH;;;;;O",
    "......OHH;;;;;E;O",
    "......OHH;;;;;;;;O",
    ".......OH;;;;;<;O",
    "........O;;;<<<O",
    "........OOO;;;OO",
    "......OOααα;αααOO",
    ".....OααααβααααααO",
    "....OαααααβαααααααO",
    "....OααOααβααααααα;O",
    "....Oαα;OαβαααααOO;;O",
    "....Oα;;OαβαααααO.O;;;O",
    "....O;;;OαβαααααO..O;;;O",
    "....O;;;OααβααααO...OOO",
    "....O<;;OαββααααO",
    ".....OOOΓΓΔΓΓΓΓΓO",
    "......OPPPPPPPPPO",
    "......OPPPPPPPPPO",
    "......OPPPPOOPPPO",
    "......OPPPO.OPPPO",
    "......OPPPO.OPPPO",
    "......O;;;O.O;;;O",
    ".....OBBBBO.OBBBBO",
    ".....OOOOOO.OOOOOO",
]
# 급히 깎은 장작 몽둥이: 굵기가 들쭉날쭉, 나무껍질(@·w)이 남고 칼로 깎은 자리(#)가 희다.
PORTER_CLUB_STICK = [
    "......OOO",
    ".....O#@wO",
    "....Ow#@wO",
    "...Ow@#wO",
    "...Ow#wO",
    "..Ow@wO",
    ".Ow#wO",
    "Ow@wO",
    "OwwO",
    "OOO",
]


def porter_club():
    img = Image.new('RGBA', (28, 28), (0, 0, 0, 0))
    img.alpha_composite(sprite(PORTER, 'porter'), (0, 0))
    img.alpha_composite(sprite(PORTER_CLUB_STICK, 'porter_club_stick'), (18, 6))
    for x, y in ((20, 15), (21, 15), (20, 16), (21, 16)):
        dot(img, x, y, ';')  # 몽둥이 자루를 쥔 손
    dot(img, 22, 16, '<')
    return img


# ───────── 징발 기병 (오른쪽을 본다) ─────────

# 작은 밤색 말: 칠만 한 격자(외곽선은 outlined). 검은 갈기·꼬리, 이마의 흰 점, 발굽.
HORSE = [
    "........................ςς......",
    ".......................ςςυυ.....",
    "......................ςςυυWυ....",
    ".....................ςςυυυOυυ...",
    "....................ςςυυυυυυυυ..",
    "...................ςςυυυυυυυυυυ.",
    "..................ςςυυυυυ..υυυΦΦ",
    "....υυυυυυυυυυυυυυυυυυυυ....ΦΦ..",
    "ς.υυυυυυυυυυυυυυυυυυυυυυ........",
    "ςςυυυυυυυυυυυυυυυυυυυυυΦ........",
    "ςςυυυυυυυυυυυυυυυυυυυυυΦ........",
    "ςςΦυυυυυυυυυυυυυυυυυυυΦΦ........",
    "ς.ΦυυυυυυυυυυυυυυυυυυΦΦ.........",
    "ς..ΦΦυυυυυυυυυυυυυυυΦΦ..........",
    "ς...ΦυυΦ.ΦυυΦ....ΦυυΦυυ.........",
    "....ΦυΦ..ΦυΦ.....ΦυΦ.Φυ.........",
    "....ΦυΦ..ΦυΦ.....ΦυΦ.Φυ.........",
    "....ΦυΦ...Φυ......Φυ..Φυ........",
    "....QQQ...QQ......QQ..QQ........",
]
# 안장 깔개(강철 청색, 진홍 테)와 안장: 말 등 위에 덧칠한다(말 격자 기준 자리).
SADDLE = [
    "..AAAAAAA..",
    "0εεεεεεεεε0",
    "0εηεεεεεηε0",
    "0εεεεεεεεε0",
    ".000000000.",
]
# 말 탄 징발병: 각진 강철 철모, 진홍 깃, 강철 청색 웃옷, 가죽 띠, 앉은 다리(넓적다리가 앞으로, 정강이는 말 옆구리로).
LEVY_RIDER = [
    "....OOOOOO",
    "...OjjjjjjO",
    "..OjiiiiiijO",
    "..OiiiiiiiiO",
    "OOIIIIIIIIIIO",
    "..OIfSSSSSESO",
    "..OIfSSSSSSSSO",
    "...OfSSSSsSSO",
    "....OOsssssO",
    "...OO000000OO",
    "..OζεεεεεεεεεO",
    ".OζεεεεεηεεεεεO",
    ".OζεεεεεηεεεεεεOO",
    ".OζεεεOεηεεεεOSSO",
    ".OζεεεOεηεεεεεOOO",
    ".OζεεεOεηεεεεεO",
    "..OBBBBBBCBBBBO",
    "..OζεεεεεεεεεO",
    "...OPPPPPPPPPPO",
    "...OPPPPPPPPPPPO",
    "........OPPPPO",
    "........OPPPO",
    "........OPPPO",
    "........OBBBO",
    ".......OBBBBO",
    ".......OOOOOO",
]


def levy_rider():
    img = Image.new('RGBA', (40, 36), (0, 0, 0, 0))
    horse = outlined(sprite(HORSE, 'horse'))
    hx, hy = 3, 36 - horse.height
    img.alpha_composite(horse, (hx, hy))
    put(img, SADDLE, 'saddle', (hx + 6, hy + 6))
    img.alpha_composite(sprite(LEVY_RIDER, 'levy_rider'), (hx + 5, hy - 12))
    # 겨드랑이에 낀 기병창: 뒤로 길게, 앞은 위로 비스듬히. 창끝 아래 작은 진홍 깃발.
    lance = stick((40, 36), (1, 28), (39, 8), 'w', tip='j', tip_len=4)
    img.alpha_composite(lance, (0, 0))
    for x, y in ((32, 13), (33, 13), (34, 12), (32, 14), (33, 14), (32, 15)):
        dot(img, x, y, '0')
    for x, y in ((31, 13), (31, 14), (31, 15), (31, 16), (32, 16), (33, 15), (34, 14), (34, 13), (35, 12)):
        if img.getpixel((x, y))[3] == 0:
            dot(img, x, y, 'O')
    for x, y in ((22, 17), (23, 16), (23, 17), (22, 18)):
        dot(img, x, y, 'S')  # 창 자루를 쥔 손
    return img


# ───────── 징발관 (우두머리, 오른쪽을 본다) ─────────

# 서른 남짓. 강철 청색 약모(황동 표), 단정한 짧은 머리, 가는 콧수염, 깃을 연 셔츠(소매를 팔꿈치까지 걷었다), 강철 청색 멜빵과 바지,
# 가죽 장갑, 무릎까지 오는 가죽 장화. 뒷손은 허리에 얹었다. 앞손은 문서(OFFICER_DOC)를 든다.
LEVY_OFFICER = [
    "........OOOOOO",
    ".......OεεεηεεO",
    "......OεεεCεεεεO",
    "......OζζζζζζζζζOO",
    "......O%%SSSSSSOOOO",
    "......O%SSSSSSESO",
    "......O%SSSSSSSSSO",
    "......O%SSSS%%%SO",
    ".......OSSSsssSO",
    "........OOsssOO",
    "......OO##ss##OO",
    ".....O###ζ##ζ###O",
    "....O####ζ##ζ####O",
    "...O####OζC#ζ#####O",
    "...O###O#ζ##ζ#O####O",
    "...O###O#ζ##ζ#O.O###O",
    "...O#SSO#ζ##ζ#O..O#SSO",
    "...OSSSO#ζ##ζ#O...OSSSO",
    "...OSSSO#ζ##ζ#O...OSSSO",
    "...OBbBO#ζ##ζ#O....OBbO",
    "...OBBBOBBBBCBBO....OOO",
    "....OOOεεεεεεεεO",
    "......OεεεεεεεεO",
    "......OεεεζεεεεεO",
    "......OεεεζεεεεεO",
    "......OεεεζOεεεεO",
    "......OεεεO.OεεεO",
    "......OεεεO.OεεεO",
    "......OεεζO.OεεζO",
    "......OBBBO.OBBBO",
    "......OBbBO.OBbBO",
    "......OBbBO.OBbBO",
    ".....OBBBBO.OBBBBO",
    ".....OOOOOO.OOOOOO",
]
# 징발 문서: 접힌 종이 한 장, 글줄, 진홍 밀랍 도장. 장갑 낀 손가락이 아래 귀퉁이를 쥐었다.
OFFICER_DOC = [
    ".OOOOOOO",
    "OWWWWWWWO",
    "OWGGGGGWO",
    "OWWWWWWWO",
    "OWGGGGWWO",
    "OWWWWWWWO",
    "OWGGG00WO",
    "OBbWW00WO",
    "OBBOOOOO",
    ".OO",
]


def levy_officer():
    img = Image.new('RGBA', (40, 40), (0, 0, 0, 0))
    body = sprite(LEVY_OFFICER, 'levy_officer')
    ox, oy = 7, 40 - body.height
    img.alpha_composite(body, (ox, oy))
    img.alpha_composite(sprite(OFFICER_DOC, 'officer_doc'), (ox + 19, oy + 12))
    return img


# ───────── 위그 (우두머리, 오른쪽을 본다) ─────────

# 벨류엔 추적조. 짧게 친 짙은 머리, 가는 눈(한 줄), 숫자를 세는 입술(살짝 벌어졌다), 목에 젖힌 회색 두건, 무릎까지 오는 회색 여행 외투
# (가운데 여밈선·가죽 띠), 겨드랑이에 낀 종이 뭉치(뒷팔), 앞손에 짧은 칼, 앞 손목에 검푸른 멍.
WIEG = [
    "........OOOOO",
    ".......O%%%%%OO",
    "......O%%%%%%%%O",
    "......O%%%SSSSSO",
    "......O%%SSSSSSO",
    "......O%SSSSSOOSO",
    "......O%SSSSSSSSSO",
    ".......OSSSSSs<SO",
    "........OSSssSSO",
    "......OOοOsssOοOO",
    ".....OωοοοππποοοωO",
    "....OοοοοοοποοοοοοO",
    "...OοοοοοοοποοοοοοοO",
    "...OοοOWWWOοποοοοοοοO",
    "...OοοO#W#OοποοοοOοοO",
    "...OοοOW#WOοποοοοO.OοοO",
    "...OποOWWWOοποοοοO..OοSO",
    "...OπSSOOOOοποοοοO..OΞSO",
    "...OπSSOοοοοποοοοO...OOO",
    "...OOOOBBBBBCBBBBO",
    "....OοοοοοοποοοοοO",
    "....OοοοοοοποοοοοO",
    "....OποοοοοποοοοοοO",
    "....OποοοοοποοοοοοO",
    "....OπποοοοποοοοοοO",
    "....OπποοοοOOοοοοοO",
    "....OOOOOOO..OOOOOO",
    ".......OPPO..OPPO",
    ".......OPPO..OPPO",
    "......OBBBO.OBBBO",
    "......OOOOO.OOOOO",
]
# 짧은 칼: 앞으로 낮게 겨눈 곧은 날, 짧은 코등이.
SHORT_SWORD = [
    "OOO..........",
    "OwO.OOOOOOOOO",
    "OwOOjjjjjjjjjOO",
    "OwiOiiiiiiiiiijO",
    "OwO.OOOOOOOOOOO",
    "OOO",
]


def wieg():
    img = Image.new('RGBA', (40, 40), (0, 0, 0, 0))
    body = sprite(WIEG, 'wieg')
    ox, oy = 5, 40 - body.height
    img.alpha_composite(body, (ox, oy))
    img.alpha_composite(sprite(SHORT_SWORD, 'short_sword'), (ox + 22, oy + 15))
    dot(img, ox + 22, oy + 17, 'S')  # 칼자루를 쥔 손
    return img


# ───────── 추적조 칼잡이 (오른쪽을 본다) ─────────

# 엉덩이까지 오는 회색 외투, 목에 감은 회색 천(코 아래까지), 짧게 친 머리. 앞손에 무늬 없는 곧은 칼을 세워 들었다.
TRACKER_BLADE = [
    "...................O",
    "..................OjO",
    "..................OjO",
    "........OOOOO.....OjO",
    ".......O%%%%%O....OjO",
    "......O%%%%%%%O...OjO",
    "......O%%SSSSSO...OjO",
    "......O%SSSSSESO..OjO",
    "......O%SSSSSSSSO.OjO",
    "......O%{{{{{{{O..OjO",
    ".......O}{{{{}{O.OOiOO",
    "......OO{{{}{{OOOjjjjjO",
    ".....OωοοοοποοοοOOOwOO",
    "....OοοοοοοποοοοοOSSO",
    "...OοοοοοοοποοοοοSSSO",
    "...OοοOοοοοποοοοOOOO",
    "...OοοOοοοοποοοοO",
    "...OπSOοοοοποοοοO",
    "...OSSOBBBBBCBBBO",
    "...OOOOοοοοποοοοO",
    "....OπποοοοποοοοO",
    "....OOOPPPPPPPPPO",
    "......OPPPPOOPPPO",
    "......OPPPO.OPPPO",
    "......OPPPO.OPPPO",
    "......OBBBO.OBBBO",
    ".....OBBBBO.OBBBBO",
    ".....OOOOOO.OOOOOO",
]


def tracker_blade():
    return sprite(TRACKER_BLADE, 'tracker_blade')


# ───────── 분필 사내 (오른쪽을 본다) ─────────

# 타르실 노름판의 판쟁이. 숯빛 납작모, 귀 뒤에 꽂은 분필(Π), 거뭇한 수염, 씩 웃는 입(이가 보인다), 붉은 조끼에 무명 셔츠,
# 걷어 올린 소매. 앞손에 돌추 달린 쇠실 그물 뭉치(NET_BUNDLE).
CHALK_MAN = [
    ".......OOOOOOO",
    "......O8888888O",
    ".....O888888889OO",
    ".....OOOOOOOOOOOOO",
    "......O%SSSSSSESO",
    "......OΠSSSSSSSSSO",
    "......OΠSrSSSSSSO",
    ".......OrrrWWWrO",
    "........OrrrrrO",
    "......OOO#ss#OOO",
    ".....O##YYYYYYY##O",
    "....O###YYYCYYYY##O",
    "...O###OYYCCCYYYO##O",
    "...O##OYYYYCYYYYO##O",
    "...O##OYYYYYYYYYOSSO",
    "...OSSOYYYYYYYYYOSSO",
    "...OSSOcYYYYYYYYO.OO",
    "...OOOOcYYYYYYYYO",
    "......OBBBBBCBBBO",
    "......OPPPPPPPPPO",
    "......OPPPPPPPPPO",
    "......OPPPPOOPPPO",
    "......OPPPO.OPPPO",
    "......OPPPO.OPPPO",
    "......OPPPO.OPPPO",
    ".....OBBBBO.OBBBBO",
    ".....OOOOOO.OOOOOO",
]
# 쇠실 그물 뭉치: 손에 쥔 매듭에서 늘어진 마름모 그물코, 귀퉁이마다 돌추(G).
NET_BUNDLE = [
    "..OOO....",
    ".OSSSO...",
    ".OjOjO...",
    "OjOjOjO..",
    "OOjOjOjO.",
    "OjOjOjOjO",
    "OOjOjOjOO",
    "OjOjOjOjO",
    "OOjOjOjOO",
    "OGOOjOOGO",
    "OGGOOOGGO",
    ".OO...OO.",
]


def chalk_man():
    img = Image.new('RGBA', (30, 27), (0, 0, 0, 0))
    img.alpha_composite(sprite(CHALK_MAN, 'chalk_man'), (0, 0))
    img.alpha_composite(sprite(NET_BUNDLE, 'net_bundle'), (17, 13))
    return img


# ───────── 앞니 빠진 짐꾼 (오른쪽을 본다) ─────────

# 부두 짐꾼. 떡 벌어진 어깨, 볕에 탄 민머리, 거뭇한 수염, 씩 웃는 입에 앞니 하나가 빠졌다(흰 이 사이 검은 틈). 소매 없는 무명 웃옷,
# 굵은 팔, 앞 팔뚝을 천(#·~)으로 칭칭 감았다. 새끼줄 허리띠, 짙은 바지.
PORTER_BRUTE = [
    "........OOOOOO",
    ".......O;;;;;;OO",
    "......O;;;;;;;;;O",
    "......O;;;;;;;;;O",
    "......O<;;;;;;E;O",
    "......O<;;;;;;;;;O",
    "......O<r;;;;;;;O",
    ".......OrrWOWWrO",
    ".......OrrrrrrrO",
    "........OrrrrrO",
    "....OOOOO;<<;OOOOO",
    "..OO;;;O#######O;;OO",
    ".O;;;;O#########O;;;O",
    "O;;;;;O#########O;;;;O",
    "O;;;;O##########O;;;;O",
    "O;;;;O##~#######O#~##O",
    "O<;;;O##########O~##~O",
    "O<;;;O##########O#~##O",
    "O;;;;O##~#######O~##~O",
    "O;;;;O##########O#~#~O",
    "O;;;;O##########O;;;;;O",
    "O;;;;OΓΓΓΓΔΓΓΓΓΓO;;;;;O",
    "OO<<OOPPPPPPPPPPPO;;;;O",
    ".OOOO.PPPPPPPPPPPOOOOO",
    ".....OPPPPPPPPPPPO",
    ".....OPPPPPOOPPPPO",
    ".....OPPPPO.OPPPPO",
    ".....OPPPPO.OPPPPO",
    ".....OPPPPO.OPPPPO",
    "....OBBBBBO.OBBBBBO",
    "....OOOOOOO.OOOOOOO",
]


def porter_brute():
    return sprite(PORTER_BRUTE, 'porter_brute', {C['#']: (196, 186, 160)})


# ───────── 주머니 많은 소년 (오른쪽을 본다) ─────────

# 열넷쯤, 마른 몸. 헝클어진 밝은 밤색 머리, 주근깨, 주머니가 잔뜩 달린 짙은 조끼(주머니 덮개 */Q), 무명 셔츠, 짧은 바지에 맨 정강이,
# 앞손에 던질 돌.
POCKET_BOY = [
    "........OOOO",
    "......OOyyyyOO",
    ".....OyyyyyyyyO",
    ".....OyyyySSSSO",
    ".....OyySSSSESO",
    ".....OyySsSSSSSO",
    "......OySSSS<SO",
    ".......OOsssOO",
    "......OO#ss#OO",
    ".....O#//*///#O",
    "....O##/*Q//*/#O",
    "....O#O//*Q/*Q/O#O",
    "....O#O*///*//O.O#O",
    "....OSO*Q//*Q/O..OSSO",
    "....OSO//*////O..OGGO",
    "....OOO/*Q///*O...OO",
    ".......OPPPPPPO",
    ".......OPPOOPPO",
    ".......O;;O.O;;O",
    ".......O;;O.O;;O",
    "......OBBBO.OBBBO",
    "......OOOOO.OOOOO",
]


def pocket_boy():
    return sprite(POCKET_BOY, 'pocket_boy')


# ───────── 그물잡이 (오른쪽을 본다) ─────────

# 현상금 사냥꾼. 챙 넓은 가죽 모자, 수염 그루, 갈색 가죽 웃옷, 어깨에서 허리로 비스듬히 건 밧줄 타래(Γ·Δ), 앞손에 쇠실 그물 뭉치.
NET_HUNTER = [
    "........OOOOO",
    ".......OAAAAAO",
    "......OAAAAaAAO",
    "...OOOAAAAAAAAOOO",
    "..OaaaaaaaaaaaaaaO",
    "...OOOHSSSSSSOOO",
    "......OHSSSSESO",
    "......OHSSSSSSSO",
    "......OHrSSSSSSO",
    ".......OrrrrrrO",
    "........OrrrrO",
    "......OOOqssqOOO",
    ".....OqqΓΓqqqqqqO",
    "....OqqΓΔqΓqqqqqqO",
    "...OqqΓΔqqqΓqqqqqqO",
    "...OqqΓqOqqqΓqqqOqqO",
    "...OqqΓΔOqqqΓqqqOqqO",
    "...OQqqΓΔqqΓΔqqqOSSO",
    "...OSSOqΓΓΓΔqqqqO.OO",
    "...OSSOQqqqqqqqqO",
    "...OOOOBBBBBCBBBO",
    "......OPPPPPPPPPO",
    "......OPPPPOOPPPO",
    "......OPPPO.OPPPO",
    "......OPPPO.OPPPO",
    "......OPPPO.OPPPO",
    ".....OBBBBO.OBBBBO",
    ".....OOOOOO.OOOOOO",
]


def net_hunter():
    img = Image.new('RGBA', (30, 28), (0, 0, 0, 0))
    img.alpha_composite(sprite(NET_HUNTER, 'net_hunter'), (0, 0))
    img.alpha_composite(sprite(NET_BUNDLE, 'net_bundle'), (17, 15))
    return img


# ───────── 부두 칼잡이 (오른쪽을 본다) ─────────

# 타르실 부두. 바닷볕에 탄 얼굴, 푸른 두건(뒤로 늘어진 매듭), 짧은 수염 그루, 거친 갈색 코트(열린 앞섶 사이로 흰·파랑 줄무늬 셔츠),
# 넓은 가죽 띠, 걷어 올린 바짓단. 앞손에 끝이 휜 칼(CURVED_BLADE).
DOCK_BLADE = [
    "........OOOOO",
    ".......OUUUUUOO",
    "......OUUUUUUUUO",
    "...OO.OUUUUUUUUO",
    "..OUUOOH;;;;;;;O",
    "...OU.OH;;;;;E;O",
    "....O.OH;;;;;;;;O",
    "......OHr;;;;<;O",
    ".......OrrrrrrO",
    "........OO<<OO",
    "......OOOWUWUOOO",
    ".....OΘΘΘWUWUΘΘΘO",
    "....OΘΘΘΘUWUWΘΘΘΘO",
    "...OΘΘΘΘΘWUWUΘΘΘΘΘO",
    "...OΘΘOΘΘUWUWΘΘΘOΘΘO",
    "...OΘΘOΘΘWUWUΘΘΘOΘΘO",
    "...OΘΘOΘΘUWUWΘΘΘO;;;O",
    "...OΛΘOΘΘWUWUΘΘΘO;;;O",
    "...O;;OAAAAACAAAAO.OO",
    "...O;;OΘΘΘUWUWΘΘΘO",
    "...OOOOΘΘΛWUWUΛΘΘO",
    "......OΘΘΛPPPPΛΘΘO",
    "......OΛΛOPPPPOΛΛO",
    "......OOOPPPOOPPPO",
    "........OPPPO.OPPPO",
    "........OPPPO.OPPPO",
    "........O;;;O.O;;;O",
    ".......OBBBBO.OBBBBO",
    ".......OOOOOO.OOOOOO",
]
# 끝이 휜 칼: 곧게 나가다 끝이 위로 휘어 뾰족하다. 짧은 놋쇠 코등이와 나무 자루.
CURVED_BLADE = [
    "............OO",
    "...........OjO",
    "OOO.OOOOOOOjjO",
    "OwOCOjjjjjjjjO",
    "OwOCOiiiiiiiO",
    "OOO.OOOOOOOO",
]


def dock_blade():
    img = Image.new('RGBA', (34, 29), (0, 0, 0, 0))
    img.alpha_composite(sprite(DOCK_BLADE, 'dock_blade'), (0, 0))
    img.alpha_composite(sprite(CURVED_BLADE, 'curved_blade'), (19, 13))
    for x, y in ((19, 16), (20, 16), (19, 17), (20, 17)):
        dot(img, x, y, ';')  # 칼자루를 쥔 손
    return img


# ───────── 현상금 칼잡이 (갈대밭 우두머리, 오른쪽을 본다) ─────────

# 부두 칼잡이와 같은 사람을 44×44 칸에 맞게 도트를 새로 찍었다(확대가 아니다). 우두머리 표시로 코트가 더 짙고(DOCK_BOSS_COLORS),
# 허리띠 위에 접은 현상금 공고 한 장을 꽂았다(dock_boss 가 찍는다). 칼도 더 길다.
DOCK_BOSS = [
    "........OOOOOO",
    "......OOUUUUUUOO",
    ".....OUUUUUUUUUUO",
    ".OOO.OUUUUUUUUUUUO",
    "OUUUOOHUUUUUUUUUUO",
    ".OUUOOH;;;;;;;;;;O",
    "..OUOOH;;;;;;;OO;O",
    "...O.OH;;;;;;;;E;;O",
    ".....OH;;;;;;;;;;;O",
    ".....OHr;;;;;;;<;O",
    "......OrrrrrrrrrO",
    ".......OrrrrrrO",
    "........OO<<<OO",
    "......OOOOWUWUWOOOO",
    "....OΘΘΘΘWUWUWΘΘΘΘO",
    "...OΘΘΘΘΘUWUWUΘΘΘΘΘO",
    "..OΘΘΘΘΘΘWUWUWΘΘΘΘΘΘO",
    "..OΘΘOΘΘΘUWUWUΘΘΘΘOΘΘO",
    "..OΘΘOΘΘΘWUWUWΘΘΘΘOΘΘO",
    "..OΘΘOΘΘΘUWUWUΘΘΘΘOΘΘΘO",
    "..OΘΘOΘΘΘWUWUWΘΘΘΘO;;;;O",
    "..OΛΘOΘΘΘUWUWUΘΘΘΘO;;;;O",
    "..O;;OAAAAAAACAAAAOOOOO",
    "..O;;OΘΘΘWUWUWΘΘΘΘO",
    "..O;;OΘΘΛUWUWUΛΘΘΘO",
    "..OOOOΘΘΛWUWUWΛΘΘΘO",
    ".....OΘΘΛPPPPPΛΘΘΘO",
    ".....OΛΛΛPPPPPΛΛΛΛO",
    ".....OOOOPPPPOOOPPPPO",
    "........OPPPPO.OPPPPO",
    "........OPPPPO.OPPPPO",
    "........OPPPPO.OPPPPO",
    "........OPPPPO.OPPPPO",
    "........O;;;;O.O;;;;O",
    ".......OBBBBBO.OBBBBBO",
    ".......OBBBBBO.OBBBBBBO",
    ".......OOOOOOO.OOOOOOOO",
]
# 더 긴 휜 칼: 두 칸 굵기의 날, 끝이 세 칸에 걸쳐 위로 휜다. 놋쇠 코등이가 위아래로 나왔다.
BOSS_BLADE = [
    "..................OO",
    ".................OjO",
    "....O...........OjjO",
    "OOOOCOOOOOOOOOOOjjiO",
    "OwwOCOjjjjjjjjjjjjiO",
    "OwwOCOiiiiiiiiiiiiO",
    "OOOOCOOOOOOOOOOOOOO",
    "....O",
]
DOCK_BOSS_COLORS = {C['Θ']: (74, 58, 46), C['Λ']: (48, 38, 32)}
# 허리띠 위로 비어져 나온 접은 공고(흰 사각형, 가운데 접힌 금): 테두리 · 속 · 접힌 금
BOSS_NOTICE = ([(x, 17) for x in range(13, 19)] + [(13, y) for y in range(18, 22)], [(x, y) for x in range(14, 18) for y in (18, 20, 21)],
               [(x, 19) for x in range(14, 18)])


def dock_boss():
    img = Image.new('RGBA', (42, 37), (0, 0, 0, 0))
    img.alpha_composite(sprite(DOCK_BOSS, 'dock_boss', DOCK_BOSS_COLORS), (0, 0))
    edge, paper, fold = BOSS_NOTICE
    for x, y in edge:
        dot(img, x, y, 'O')
    for x, y in paper:
        dot(img, x, y, 'W')
    for x, y in fold:
        dot(img, x, y, 'z')
    img.alpha_composite(sprite(BOSS_BLADE, 'boss_blade'), (22, 16))
    for x, y in ((22, 20), (23, 20), (22, 21), (23, 21)):
        dot(img, x, y, ';')  # 칼자루를 쥔 손
    dot(img, 24, 21, '<')
    return img


# ───────── 시트 ─────────

SPRITES = [
    # (키, 파일, 프레임 폭, 높이)
    ('enemy.porter_club', 'enemy/porter_club.png', 32, 32),
    ('enemy.levy_rider', 'enemy/levy_rider.png', 40, 36),
    ('enemy.levy_officer', 'enemy/levy_officer.png', 40, 40),
    ('enemy.wieg', 'enemy/wieg.png', 40, 40),
    ('enemy.tracker_blade', 'enemy/tracker_blade.png', 32, 32),
    ('enemy.chalk_man', 'enemy/chalk_man.png', 32, 32),
    ('enemy.porter_brute', 'enemy/porter_brute.png', 36, 36),
    ('enemy.pocket_boy', 'enemy/pocket_boy.png', 28, 28),
    ('enemy.net_hunter', 'enemy/net_hunter.png', 32, 32),
    ('enemy.dock_blade', 'enemy/dock_blade.png', 36, 36),
    ('enemy.dock_boss', 'enemy/dock_boss.png', 44, 44),
]


def make_sheets():
    return {
        'enemy.porter_club': breathing(porter_club(), 32, 32, 20),
        'enemy.levy_rider': breathing(levy_rider(), 40, 36, 31),
        'enemy.levy_officer': breathing(levy_officer(), 40, 40, 33),
        'enemy.wieg': breathing(wieg(), 40, 40, 36),
        'enemy.tracker_blade': breathing(tracker_blade(), 32, 32, 22),
        'enemy.chalk_man': breathing(chalk_man(), 32, 32, 19),
        'enemy.porter_brute': breathing(porter_brute(), 36, 36, 23),
        'enemy.pocket_boy': breathing(pocket_boy(), 28, 28, 16),
        'enemy.net_hunter': breathing(net_hunter(), 32, 32, 21),
        'enemy.dock_blade': breathing(dock_blade(), 36, 36, 23),
        'enemy.dock_boss': breathing(dock_boss(), 44, 44, 28),
    }


def preview(sheets, scale=4, frame=0):
    """새 스프라이트의 한 프레임씩을 어두운 바탕에 늘어놓은 확인용 그림(맨 앞은 견줄 켈리·징발병)."""
    refs = [Image.open(IMG / 'party' / 'kelly_battle.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST),
            Image.open(IMG / 'enemy' / 'levy_soldier.png').convert('RGBA').crop((0, 0, 64, 64)).resize((32, 32), Image.NEAREST)]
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
    save(preview(sheets), IMG / 'concept' / 'm10_sprites_x4.png')
    return sheets


# ───────── 전투 배경 ─────────

W, H = 480, 270
DRY_WHEAT = ((204, 172, 98), (226, 196, 120), (172, 140, 72))
EARTH = ((170, 146, 104), (194, 172, 128))


def wheat_band(img, d, y0, y1, colors, rnd, rows=True):
    """마른 밀밭 띠: 멀수록 촘촘한 이삭 줄(밭고랑)과 흩어진 이삭 점."""
    base, hi, lo = colors
    gradient(d, y0, y1, shade(base, 0.92), base, steps=4)
    for _ in range((y1 - y0) * W // 3):
        x, y = rnd.randint(0, W), rnd.randint(y0, y1 - 1)
        t = (y - y0) / max(1, y1 - y0)
        d.line([(x, y), (x, y - round(t * 3))], fill=rnd.choice((hi, lo)))
    if rows:
        y, gap = y0 + 2, 2.0
        while y < y1:
            d.line([(0, y), (W, y)], fill=shade(base, 0.84))
            y += round(gap)
            gap = gap * 1.3 + 0.4
    if hd_draw.current() > 1:
        # 2배: 반 칸 이삭과 까락(멀수록 짧다)
        r = random.Random(y0 * 31 + y1)
        with hd_draw.fine():
            for _ in range((y1 - y0) * W // 6):
                x, y = r.uniform(0, W), r.uniform(y0 + 0.5, y1)
                t = (y - y0) / max(1, y1 - y0)
                d.line([(x, y), (x + r.uniform(-0.3, 0.6), y - 0.5 - t * 2.5)], fill=r.choice((hi, lo, shade(hi, 1.1))))


def ox(d, x, base, s=1.0, face=1, color=(176, 150, 116)):
    """수레를 끄는 소(옆모습): 네모진 몸, 어깨의 혹, 낮게 내민 머리, 위로 휜 짧은 뿔, 꼬리. face 쪽을 본다."""
    dark = shade(color, 0.7)
    bw, bh = 24 * s, 11 * s
    x0 = x - bw / 2
    top = base - 7 * s - bh
    for lx in (x0 + 2 * s, x0 + 6 * s, x0 + bw - 8 * s, x0 + bw - 4 * s):
        d.rectangle([lx, base - 9 * s, lx + 2 * s, base], fill=dark)
    d.rounded_rectangle([x0, top, x0 + bw, top + bh], radius=max(1, round(4 * s)), fill=color, outline=dark)
    sx = x0 + bw - 6 * s if face > 0 else x0 + 6 * s
    d.ellipse([sx - 5 * s, top - 2 * s, sx + 5 * s, top + 5 * s], fill=color)
    d.line([(x0 + 3 * s, top + bh - 2 * s), (x0 + bw - 3 * s, top + bh - 2 * s)], fill=shade(color, 0.86))
    hx = x0 + bw - 1 if face > 0 else x0 + 1
    d.polygon([(hx, top + 1 * s), (hx + face * 9 * s, top + 4 * s), (hx + face * 10 * s, top + 9 * s), (hx + face * 6 * s, top + 11 * s),
               (hx, top + 8 * s)], fill=color, outline=dark)
    d.rectangle([hx + face * 7 * s, top + 8 * s, hx + face * 10 * s, top + 10 * s], fill=dark)
    horn = (232, 224, 204)
    d.line([(hx + face * 3 * s, top + 2 * s), (hx + face * 2 * s, top - 2 * s)], fill=horn)
    d.line([(hx + face * 5 * s, top + 3 * s), (hx + face * 7 * s, top - 1 * s)], fill=horn)
    d.point((hx + face * 6 * s, top + 5 * s), fill=(30, 26, 24))
    tx = x0 if face > 0 else x0 + bw
    d.line([(tx, top + 2 * s), (tx - face * 2 * s, top + bh + 2 * s)], fill=dark)


def grain_cart(d, x, base, rnd, s=1.0, face=1, ox_color=None, load=(214, 200, 164)):
    """곡물청 수레(옆모습): 바퀴가 크고 짐칸이 깊다. 짐칸 위로 불룩한 곡식 자루, 앞으로 뻗은 끌채와 소."""
    wood, dark = (126, 92, 60), (80, 58, 40)
    bw, bh = 46 * s, 14 * s
    x0 = x - bw / 2
    top = base - 16 * s - bh
    for k in range(4):
        sx = x0 + 4 * s + k * 10 * s
        d.rounded_rectangle([sx, top - 6 * s, sx + 11 * s, top + 2 * s], radius=max(1, round(3 * s)), fill=shade(load, rnd.choice((0.9, 1.0, 1.06))),
                            outline=shade(load, 0.6))
    d.rectangle([x0, top, x0 + bw, top + bh], fill=wood, outline=dark)
    for k in range(1, 3):
        d.line([(x0, top + k * bh / 3), (x0 + bw, top + k * bh / 3)], fill=dark)
    d.line([(x0, top), (x0 + bw, top)], fill=shade(wood, 1.2))
    r = 10 * s
    wx = x0 + bw * 0.42
    wy = base - r
    d.ellipse([wx - r, wy - r, wx + r, wy + r], outline=dark, width=max(1, round(2 * s)))
    for a in range(0, 360, 45):
        d.line([(wx, wy), (wx + r * math.cos(math.radians(a)), wy + r * math.sin(math.radians(a)))], fill=wood)
    d.ellipse([wx - 2 * s, wy - 2 * s, wx + 2 * s, wy + 2 * s], fill=(170, 140, 70))
    sx = x0 + bw if face > 0 else x0
    d.line([(sx, top + bh - 3 * s), (sx + face * 16 * s, top + bh + 1 * s)], fill=dark, width=max(1, round(2 * s)))
    ox(d, sx + face * 29 * s, base, s, face, ox_color or (176, 150, 116))


def dike(seed=61):
    """둑길(「호송」): 8월 한낮, 그림자가 짧다. 높은 흙둑 위의 길 — 둑 너머로 물길이 반짝이고 그 너머 지평선까지 마른 밀밭.
    둑 위 먼 가장자리에 곡물청 수레가 소를 앞세우고 한 줄로 늘어섰다. 서는 자리는 바퀴 자국이 난 둑 위 흙길."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 64
    gradient(d, 0, hz, (138, 178, 214), (236, 228, 200), steps=8)
    for _ in range(4):
        y, x = rnd.randint(8, 30), rnd.randint(-40, W)
        d.line([(x, y), (x + rnd.randint(40, 90), y)], fill=(222, 230, 236))
    hd_bg.wisps(img, (-40, 6, W, 34), ((232, 236, 240), (206, 220, 232)), 36, 601, length=(14, 40))
    far_trees(d, hz + 1, (132, 140, 104), rnd, step=(3, 7), height=(2, 6))
    hd_bg.leaves(img, (0, hz - 6, W, hz + 1), ((150, 156, 118), (116, 124, 92)), 700, 602)
    for x in (40, 96, 330, 410):
        d.rectangle([x, hz - 14, x + 2, hz + 1], fill=(112, 120, 92))
        d.ellipse([x - 4, hz - 22, x + 6, hz - 8], fill=(124, 134, 98))
    wheat_band(img, d, hz + 1, 92, DRY_WHEAT, rnd)
    # 물길: 둑 아래로 반짝이는 띠
    d.rectangle([0, 92, W, 97], fill=(112, 150, 168))
    for _ in range(70):
        x = rnd.randint(0, W)
        d.line([(x, rnd.randint(92, 96)), (x + rnd.randint(2, 6), rnd.randint(92, 96))], fill=rnd.choice(((232, 240, 236), (164, 196, 206))))
    hd_bg.glints(img, (0, 92, W, 97), ((240, 246, 244), (176, 206, 214), (96, 132, 150)), 300, 603, length=(1, 4))
    # 둑의 먼 비탈: 마른 풀
    gradient(d, 97, 106, (138, 132, 88), (160, 148, 98), steps=3)
    for x in range(0, W, 2):
        d.line([(x, 106), (x + rnd.randint(-1, 1), 106 - rnd.randint(1, 5))], fill=rnd.choice(((150, 150, 90), (176, 160, 100), (120, 122, 76))))
    hd_bg.grass(img, (0, 99, W, 107), ((164, 162, 100), (190, 174, 110), (128, 130, 82)), 900, 604, h=(2, 5), lean=1)
    # 둑 위 흙길
    gradient(d, 106, H, EARTH[0], EARTH[1], steps=7)
    speckle(img, (0, 107, W, H), lerp(EARTH[0], EARTH[1], 0.5), (-14, -8, 8, 12), 1800, rnd)
    d = hd_draw.draw(img)
    for ry in (124, 168):
        x = 0
        while x < W:
            w = rnd.randint(30, 90)
            dy = rnd.choice((-1, 0, 0, 1))
            d.line([(x, ry + dy), (x + w, ry + dy)], fill=(150, 126, 88), width=2)
            d.line([(x, ry + dy - 1), (x + w, ry + dy - 1)], fill=(206, 186, 140))
            x += w + rnd.randint(4, 30)
    for _ in range(50):
        x, y = rnd.randint(0, W), rnd.randint(110, H)
        ln = 2 + (y - 106) / 30
        d.line([(x, y), (x + ln, y - ln * 0.4)], fill=rnd.choice(DRY_WHEAT))
    hd_bg.dots(img, (0, 107, W, H), ((150, 128, 92), (204, 184, 140), (168, 146, 106)), 2200, 605)
    # 둑 위 먼 가장자리의 수레 줄(가운데는 비워 사람을 가리지 않는다)
    for x in (-14, 92, 290, 396):
        overlay(img, lambda od, x=x: od.ellipse([x - 28, 104, x + 62, 111], fill=(90, 70, 50, 70)))
        d = hd_draw.draw(img)
        grain_cart(d, x, 109, rnd, s=1.0)
    wash(img, (240, 232, 210), 14, (0, 0, W, 106))
    return finish(img)


def waterwheel(d, cx, cy, r, wood=(54, 46, 40)):
    """멈춘 물레바퀴: 두 겹 테, 살, 물받이 판."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=wood, width=3)
    d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], outline=shade(wood, 1.2), width=2)
    for a in range(0, 360, 30):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        d.line([(cx, cy), (cx + (r - 2) * ca, cy + (r - 2) * sa)], fill=wood, width=2)
        d.line([(cx + (r - 1) * ca, cy + (r - 1) * sa), (cx + (r + 4) * ca, cy + (r + 4) * sa)], fill=shade(wood, 1.3), width=3)
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=shade(wood, 0.7))


def weir_mill(seed=63):
    """방앗간(「물리법사」): 8월 아침, 물길에서 안개가 오른다. 왼쪽 뒤로 방앗간(돌 밑벽·나무 윗벽·초가)과 멈춘 검은 물레,
    물레에서 오른쪽으로 흐르는 물길과 그 위의 나무다리, 물길 너머 버드나무와 밀밭. 서는 자리는 방앗간 담과 물길 사이의 좁은 흙길."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 72
    gradient(d, 0, hz, (170, 186, 196), (236, 222, 196), steps=8)
    far_trees(d, hz, (120, 132, 110), rnd, step=(5, 11), height=(4, 12), x0=180)
    wheat_band(img, d, hz, 94, DRY_WHEAT, rnd)
    d = hd_draw.draw(img)
    for x in (300, 352, 446):
        willow(img, d, x, 96, rnd, h=44, spread=36)
    d = hd_draw.draw(img)
    # 물길(뒤쪽, 물레에서 오른쪽으로)
    d.rectangle([150, 94, W, 110], fill=(86, 112, 116))
    ripples(d, 95, 109, ((120, 146, 146), (70, 92, 98), (190, 206, 200)), 60, rnd, length=(3, 10))
    hd_bg.glints(img, (150, 95, W, 109), ((130, 156, 156), (200, 214, 208), (72, 96, 102)), 240, 613, length=(1.5, 6))
    d.line([(150, 110), (W, 110)], fill=(76, 68, 54), width=2)
    # 나무다리: 물길을 건너 뒤로 간다(가까운 끝이 넓다), 양쪽 난간
    bx, deck, rail = 380, (150, 116, 78), (104, 78, 52)
    d.polygon([(bx - 28, 111), (bx + 28, 111), (bx + 15, 90), (bx - 15, 90)], fill=deck)
    for k in range(7):
        t = k / 6
        y = 111 - 21 * t
        hw = 28 - 13 * t
        d.line([(bx - hw, y), (bx + hw, y)], fill=shade(deck, 0.7))
        hd_bg.rim(img, [(bx - hw + 1, y - 1), (bx + hw - 1, y - 1)], shade(deck, 1.14), dy=0)
    for side in (-1, 1):
        near, far = (bx + side * 28, 111), (bx + side * 15, 90)
        d.line([near, (near[0], near[1] - 14)], fill=rail, width=3)
        d.line([far, (far[0], far[1] - 8)], fill=rail, width=2)
        mid = (bx + side * 21.5, 100.5)
        d.line([mid, (mid[0], mid[1] - 11)], fill=rail, width=2)
        d.line([(near[0], near[1] - 14), (far[0], far[1] - 8)], fill=shade(rail, 1.3), width=2)
    # 방앗간: 돌 밑벽, 나무 윗벽, 초가
    stone, plank = (140, 132, 118), (108, 82, 58)
    d.rectangle([-4, 34, 176, 110], fill=stone)
    y, row = 72, 0
    stones = []
    while y < 110:
        x = -4 - (row % 2) * 6
        while x < 176:
            w = rnd.randint(9, 15)
            c = shade(stone, rnd.choice((0.86, 0.94, 1.0, 1.08)))
            d.rectangle([x + 1, y + 1, x + w - 1, y + 5], fill=c)
            stones.append((x + 1, y + 1, x + w - 1, y + 5, c))
            x += w
        y += 6
        row += 1
    hd_bg.bevel(img, stones)
    for x in range(-4, 176, 6):
        c = shade(plank, rnd.choice((0.9, 1.0, 1.08)))
        d.rectangle([x, 34, x + 5, 72], fill=c)
        d.line([(x, 34), (x, 72)], fill=shade(plank, 0.6))
        hd_bg.grain(img, (x + 1, 34, x + 5, 70), c, 6, 611 + x, vertical=True, length=(6, 18))
    d.rectangle([-4, 70, 176, 73], fill=shade(plank, 0.7))
    d.polygon([(-12, 36), (184, 36), (164, -4), (8, -4)], fill=(170, 142, 92))
    for _ in range(500):
        x, y = rnd.randint(-4, 180), rnd.randint(0, 35)
        d.line([(x, y), (x, y + 2)], fill=rnd.choice(((150, 122, 76), (190, 162, 108), (130, 106, 66))))
    hd_bg.grain(img, (-8, -2, 180, 34), (170, 142, 92), 900, 612, vertical=True, length=(1.5, 4), k=(0.8, 0.9, 1.12, 1.2))
    d.line([(-12, 36), (184, 36)], fill=(110, 88, 56), width=2)
    for wx in (24, 96):
        d.rectangle([wx, 44, wx + 14, 60], fill=(40, 36, 34), outline=(86, 66, 46))
        d.line([(wx + 7, 44), (wx + 7, 60)], fill=(86, 66, 46))
    d.rectangle([118, 80, 140, 110], fill=(70, 52, 38), outline=(96, 76, 54))
    waterwheel(d, 182, 84, 30)
    d.rectangle([150, 108, 214, 112], fill=(70, 62, 52))
    # 맷돌 하나를 담에 기대 세웠다
    d.ellipse([60, 92, 84, 116], fill=(150, 146, 138), outline=(100, 96, 90))
    d.ellipse([69, 101, 75, 107], fill=(90, 86, 82))
    # 좁은 흙길
    gradient(d, 110, H, (140, 124, 96), (170, 152, 118), steps=7)
    speckle(img, (0, 111, W, H), (154, 138, 106), (-14, -8, 8, 12), 1600, rnd)
    hd_bg.dots(img, (0, 111, W, H), ((136, 120, 92), (176, 160, 126), (150, 144, 132)), 2000, 614)
    hd_bg.tufts(img, (0, 114, W, H), ((120, 132, 80), (146, 150, 92), (104, 114, 70)), 40, 615, h=(2, 5), avoid=(40, 112, 440, 200))
    d = hd_draw.draw(img)
    d.line([(0, 110), (W, 110)], fill=(100, 88, 66), width=2)
    for _ in range(26):
        x, y = rnd.randint(0, W), rnd.randint(114, 196)
        if 40 < x < 440 and y > 130:
            continue
        pebble(d, x, y, 1.5 + (y - 110) / 26, (150, 144, 132))
    for x, y, w in ((60, 150, 30), (380, 182, 40)):
        d.ellipse([x, y, x + w, y + 6], fill=(112, 120, 116))
        d.line([(x + 4, y + 2), (x + w - 6, y + 2)], fill=(170, 180, 176))
    mist_band(img, 84, 112, (232, 234, 228), 60, rnd, blobs=26)
    mist_band(img, 104, 124, (232, 234, 228), 30, rnd, blobs=10)
    return finish(img)


def poster(d, x, y, w, h, kind, rnd):
    """벽에 붙은 종이: printed 둥근 도장 찍힌 인쇄물 · hand 손글씨 · picture 수레를 든 큰 여자 그림."""
    paper = {'printed': (232, 228, 216), 'hand': (222, 210, 180), 'picture': (236, 226, 200)}[kind]
    d.rectangle([x, y, x + w, y + h], fill=paper, outline=shade(paper, 0.7))
    if kind == 'printed':
        for k in range(5):
            d.line([(x + 2, y + 3 + k * 3), (x + w - 2, y + 3 + k * 3)], fill=(90, 90, 96))
        d.ellipse([x + w // 2 - 3, y + h - 8, x + w // 2 + 3, y + h - 2], outline=(150, 48, 44))
        for a in range(0, 360, 45):
            d.point((x + w // 2 + round(4 * math.cos(math.radians(a))), y + h - 5 + round(4 * math.sin(math.radians(a)))), fill=(150, 48, 44))
    elif kind == 'hand':
        for k in range(4):
            yy = y + 4 + k * 4
            xx = x + 2
            while xx < x + w - 3:
                ln = rnd.randint(2, 5)
                d.line([(xx, yy + rnd.choice((0, 0, 1))), (xx + ln, yy)], fill=(50, 46, 46))
                xx += ln + 2
    else:
        # 사람 키 두 배의 여자가 수레를 머리 위로 들었다(이를 드러내고 웃는다)
        cx = x + w // 2
        d.rectangle([cx - 9, y + 2, cx + 9, y + 6], fill=(140, 96, 60))
        for wx in (cx - 7, cx + 7):
            d.ellipse([wx - 2, y + 5, wx + 2, y + 9], outline=(80, 56, 40))
        d.line([(cx - 4, y + 7), (cx - 3, y + 10)], fill=(200, 150, 120), width=2)
        d.line([(cx + 4, y + 7), (cx + 3, y + 10)], fill=(200, 150, 120), width=2)
        d.ellipse([cx - 3, y + 9, cx + 3, y + 15], fill=(214, 168, 136))
        d.line([(cx - 1, y + 13), (cx + 1, y + 13)], fill=(250, 250, 240))
        d.polygon([(cx - 5, y + 15), (cx + 5, y + 15), (cx + 6, y + h - 7), (cx - 6, y + h - 7)], fill=(40, 52, 96))
        d.line([(x + 3, y + h - 4), (x + w - 3, y + h - 4)], fill=(30, 26, 26), width=2)


def stall_awning(d, x0, x1, top, colors, depth=10):
    """줄무늬 차양: 앞으로 기운 천, 끝단은 물결."""
    for i, x in enumerate(range(x0, x1, 6)):
        c = colors[i % len(colors)]
        d.polygon([(x, top), (x + 6, top), (x + 7, top + depth), (x - 1, top + depth)], fill=c)
        d.polygon([(x - 1, top + depth), (x + 7, top + depth), (x + 3, top + depth + 3)], fill=c)
    d.line([(x0, top), (x1, top)], fill=(80, 62, 46), width=2)


def market(seed=64):
    """장터 골목 한낮(「세 가지 이름」): 땡볕, 그림자가 짧다. 왼쪽 뒤로 곡물 창고의 누런 흙벽 — 종이 셋이 나란히(둥근 도장의 인쇄물·
    손글씨 수배문·수레를 든 큰 여자 그림), 오른쪽으로 장날 좌판(줄무늬 차양·채소·바구니)과 그 뒤 집들의 지붕. 깃발 줄."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    gradient(d, 0, 60, (120, 166, 214), (226, 226, 214), steps=8)
    # 오른쪽 뒤 집들
    for x0, w, top, wall_c in ((280, 70, 40, (226, 210, 176)), (346, 64, 30, (214, 196, 160)), (406, 84, 44, (230, 214, 182))):
        d.rectangle([x0, top, x0 + w, 112], fill=wall_c)
        for bx in (x0, x0 + w // 2, x0 + w - 3):
            d.rectangle([bx, top, bx + 3, 112], fill=(104, 74, 50))
        d.rectangle([x0, top + 22, x0 + w, top + 25], fill=(104, 74, 50))
        d.polygon([(x0 - 6, top + 1), (x0 + w + 6, top + 1), (x0 + w - 10, top - 18), (x0 + 10, top - 18)], fill=(176, 140, 82))
        d.line([(x0 - 6, top + 1), (x0 + w + 6, top + 1)], fill=(130, 100, 60), width=2)
        d.rectangle([x0 + 12, top + 6, x0 + 22, top + 16], fill=(52, 54, 62), outline=(96, 70, 48))
    # 곡물 창고 옆벽
    wall_c = (204, 176, 116)
    d.rectangle([-4, 22, 270, 112], fill=wall_c)
    speckle(img, (0, 22, 270, 112), wall_c, (-16, -8, 8, 14), 1600, rnd)
    hd_bg.cracks(img, (0, 30, 270, 110), shade(wall_c, 0.8), 24, 621, steps=(2, 4))
    d = hd_draw.draw(img)
    for x in range(-4, 270, 60):
        d.rectangle([x, 22, x + 4, 112], fill=(120, 88, 56))
    d.rectangle([-4, 22, 270, 27], fill=(120, 88, 56))
    d.polygon([(-10, 24), (278, 24), (262, 4), (-10, 4)], fill=(178, 146, 88))
    for _ in range(400):
        x, y = rnd.randint(-4, 270), rnd.randint(4, 22)
        d.line([(x, y), (x, y + 2)], fill=rnd.choice(((156, 126, 74), (198, 168, 108))))
    hd_bg.grain(img, (-8, 4, 272, 22), (178, 146, 88), 900, 622, vertical=True, length=(1.5, 4), k=(0.8, 0.9, 1.12, 1.2))
    d.line([(-10, 24), (278, 24)], fill=(120, 94, 58), width=2)
    for x, y, w, h in ((14, 60, 12, 16), (40, 66, 10, 12), (226, 58, 12, 15)):
        d.rectangle([x, y, x + w, y + h], fill=(190, 176, 146), outline=(160, 146, 116))
    poster(d, 92, 54, 22, 26, 'printed', rnd)
    poster(d, 124, 56, 20, 22, 'hand', rnd)
    poster(d, 154, 46, 26, 36, 'picture', rnd)
    for x, y in ((96, 52), (110, 52), (128, 54), (140, 54), (158, 44), (176, 44)):
        d.point((x, y), fill=(60, 50, 40))
    d.line([(-4, 112), (270, 112)], fill=(150, 124, 80), width=2)
    # 장날 좌판: 차양, 탁자, 채소·바구니
    for x0, x1, colors, goods in ((276, 344, ((188, 64, 52), (232, 222, 196)), ((96, 150, 70), (120, 168, 82))),
                                  (350, 412, ((70, 120, 84), (232, 222, 196)), ((210, 120, 60), (222, 190, 90))),
                                  (418, 484, ((60, 96, 160), (232, 222, 196)), ((200, 184, 150), (176, 90, 70)))):
        for px in (x0 + 2, x1 - 4):
            d.rectangle([px, 70, px + 2, 112], fill=(96, 70, 46))
        stall_awning(d, x0 - 2, x1 + 2, 66, colors)
        d.rectangle([x0 + 2, 96, x1 - 2, 99], fill=(120, 88, 58))
        d.rectangle([x0 + 4, 99, x1 - 4, 112], fill=(92, 68, 46))
        for gx in range(x0 + 5, x1 - 6, 6):
            g = rnd.choice(goods)
            d.ellipse([gx, 91, gx + 5, 96], fill=g, outline=shade(goods[0], 0.6))
            hd_bg.rim(img, [(gx + 1, 92), (gx + 2.5, 92)], shade(g, 1.3), dy=0)
        hd_bg.grain(img, (x0 + 4, 99, x1 - 4, 111), (92, 68, 46), int((x1 - x0) / 2), 624 + x0, vertical=True, length=(3, 10))
    for x, y in ((356, 108), (300, 108)):
        d.ellipse([x, y - 8, x + 14, y + 2], fill=(176, 146, 92), outline=(120, 96, 58))
    # 깃발 줄
    for (ax, ay), (bx, by) in (((250, 30), (330, 40)), ((330, 40), (470, 34))):
        pts = [(ax + (bx - ax) * t / 20, ay + (by - ay) * t / 20 + 6 * math.sin(math.pi * t / 20)) for t in range(21)]
        d.line(pts, fill=(80, 66, 50))
        for i, (px, py) in enumerate(pts[1:-1:2]):
            c = ((196, 64, 52), (238, 200, 80), (70, 120, 170), (236, 232, 220))[i % 4]
            d.polygon([(px - 2, py), (px + 2, py), (px, py + 5)], fill=c)
    # 바닥: 다져진 흙, 짧은 그림자, 흩어진 짚과 배춧잎
    gradient(d, 112, H, (188, 166, 122), (210, 190, 146), steps=7)
    speckle(img, (0, 113, W, H), (198, 178, 134), (-14, -8, 8, 12), 1700, rnd)
    hd_bg.dots(img, (0, 113, W, H), ((176, 156, 116), (222, 204, 160), (160, 146, 120)), 2200, 623)
    d = hd_draw.draw(img)
    overlay(img, lambda od: od.rectangle([0, 112, W, 117], fill=(70, 56, 40, 60)))
    d = hd_draw.draw(img)
    for _ in range(40):
        x, y = rnd.randint(0, W), rnd.randint(118, H)
        d.line([(x, y), (x + 3, y - 1)], fill=rnd.choice(DRY_WHEAT))
    for x, y in ((30, 140), (446, 150), (410, 190), (60, 186)):
        d.ellipse([x, y, x + 6, y + 3], fill=(110, 160, 80))
    crate(d, 8, 112, 14, (132, 98, 64))
    sack(d, 448, 116, 16, 14, (206, 188, 140))
    return finish(img, colors=48)


def depot_alley(seed=65):
    """창고 마을 여관 뒷골목(「두 방」): 자정. 왼쪽에 여관 뒷벽 — 불 켜진 2층 창과 그 아래 낮은 헛간 지붕, 헛간 기둥에 건 등불.
    오른쪽은 큰 창고의 판자벽과 꼴더미, 연료통 넷, 바닥에 굴러 기름이 흐르는 등불 하나. 달빛의 청회색 돌바닥."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    gradient(d, 0, 112, (12, 16, 32), (34, 42, 66), steps=8)
    for _ in range(30):
        d.point((rnd.randint(150, 330), rnd.randint(2, 50)), fill=rnd.choice(((150, 160, 190), (96, 104, 132))))
    hd_bg.stars(img, (196, 0, 324, 60), ((150, 160, 190), (96, 104, 132), (190, 196, 220)), 70, 631)
    soft_glow(img, 262, 20, 18, (190, 200, 236), 60)
    d = hd_draw.draw(img)
    d.ellipse([256, 14, 268, 26], fill=(214, 218, 230))
    overlay(img, lambda od: [od.ellipse([x0, y0, x0 + w, y0 + 6], fill=(40, 48, 70, 140)) for x0, y0, w in ((226, 24, 60), (270, 30, 50))])
    d = hd_draw.draw(img)
    # 골목 끝(가운데 안쪽): 낮은 담과 먼 창 하나
    d.rectangle([200, 62, 320, 112], fill=(40, 44, 58))
    d.rectangle([252, 76, 258, 84], fill=(220, 160, 90))
    for y in range(64, 112, 6):
        d.line([(200, y), (320, y)], fill=(34, 38, 50))
    # 여관 뒷벽(두 층)
    wall_c, beam = (66, 70, 84), (44, 40, 44)
    d.rectangle([-4, 0, 200, 112], fill=wall_c)
    speckle(img, (0, 0, 200, 112), wall_c, (-8, -4, 4, 8), 600, rnd)
    hd_bg.cracks(img, (0, 2, 200, 48), shade(wall_c, 0.8), 14, 632, steps=(2, 4))
    d = hd_draw.draw(img)
    for x in (-4, 64, 132, 196):
        d.rectangle([x, 0, x + 4, 112], fill=beam)
    d.rectangle([-4, 50, 200, 54], fill=beam)
    # 2층 창(불이 켜졌다)
    soft_glow(img, 98, 28, 30, (250, 180, 90), 70)
    d = hd_draw.draw(img)
    d.rectangle([84, 14, 112, 40], fill=(48, 36, 30))
    d.rectangle([87, 17, 109, 37], fill=(244, 184, 96))
    d.line([(98, 17), (98, 37)], fill=(70, 50, 36), width=2)
    d.line([(87, 27), (109, 27)], fill=(70, 50, 36))
    d.rectangle([82, 40, 114, 43], fill=(60, 50, 44))
    d.rectangle([20, 18, 36, 36], fill=(26, 28, 38), outline=beam)
    # 낮은 헛간 지붕과 판자벽
    d.polygon([(-4, 64), (214, 64), (222, 78), (-4, 78)], fill=(48, 50, 60))
    for x in range(-4, 222, 5):
        d.line([(x, 64), (x + 2, 78)], fill=(38, 40, 50))
    d.line([(-4, 78), (222, 78)], fill=(30, 30, 38), width=2)
    for x in range(-4, 210, 6):
        c = shade((70, 62, 58), rnd.choice((0.9, 1.0, 1.1)))
        d.rectangle([x, 79, x + 5, 112], fill=c)
        d.line([(x, 79), (x, 112)], fill=(44, 40, 40))
        hd_bg.grain(img, (x + 1, 79, x + 5, 111), c, 5, 633 + x, vertical=True, length=(5, 14))
    d.rectangle([40, 84, 62, 112], fill=(30, 28, 32), outline=(80, 70, 60))
    d.rectangle([208, 72, 212, 112], fill=(62, 52, 44))
    # 큰 창고 판자벽과 문
    for x in range(320, W + 6, 7):
        c = shade((74, 66, 60), rnd.choice((0.88, 1.0, 1.08)))
        d.rectangle([x, 4, x + 6, 112], fill=c)
        d.line([(x, 4), (x, 112)], fill=(48, 44, 44))
        hd_bg.grain(img, (x + 1, 4, x + 6, 111), c, 10, 634 + x, vertical=True, length=(6, 20))
    d.polygon([(310, 6), (W + 4, 6), (W + 4, -4), (322, -4)], fill=(40, 42, 50))
    d.rectangle([338, 46, 382, 112], fill=(52, 46, 44), outline=(90, 80, 70))
    d.line([(338, 46), (382, 112)], fill=(80, 70, 62), width=2)
    d.line([(382, 46), (338, 112)], fill=(80, 70, 62), width=2)
    # 꼴더미와 연료통 넷
    d.chord([390, 74, 484, 132], 180, 360, fill=(138, 124, 80))
    for _ in range(160):
        x, y = rnd.randint(394, 480), rnd.randint(80, 110)
        d.line([(x, y), (x + rnd.randint(-3, 3), y + 3)], fill=rnd.choice(((160, 146, 96), (110, 98, 64), (176, 160, 108))))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(635)
            for _ in range(500):
                a = r.uniform(math.pi, 2 * math.pi)
                u = r.random() ** 0.5
                x, y = 437 + math.cos(a) * 46 * u, 103 + math.sin(a) * 28 * u
                fd.line([(x, y), (x + r.uniform(-2.5, 2.5), y + r.uniform(1, 3))], fill=r.choice(((176, 160, 106), (120, 106, 70), (196, 180, 124))))
    for k, (bx, by) in enumerate(((292, 96), (304, 96), (298, 84), (316, 96))):
        d.rounded_rectangle([bx, by, bx + 11, by + 15], radius=3, fill=(70, 78, 92), outline=(40, 44, 54))
        d.line([(bx, by + 4), (bx + 11, by + 4)], fill=(110, 118, 130))
    # 돌바닥(달빛)
    gradient(d, 112, H, (62, 68, 86), (88, 94, 112), steps=7)
    y, row = 113, 0
    cobbles = []
    while y < H:
        h = 4 + (y - 112) // 14
        x = -rnd.randint(0, 12)
        while x < W:
            w = rnd.randint(10, 22) + (y - 112) // 10
            c = shade((80, 86, 104), rnd.choice((0.86, 0.94, 1.0, 1.06)))
            d.rectangle([x + 1, y + 1, x + w - 1, y + h - 1], fill=c)
            cobbles.append((x + 1, y + 1, x + w - 1, y + h - 1, c))
            x += w
        y += h
        row += 1
    hd_bg.bevel(img, cobbles, light=1.18)
    hd_bg.dots(img, (0, 113, W, H), ((70, 76, 92), (100, 106, 124)), 1200, 636)
    d.line([(0, 112), (W, 112)], fill=(36, 38, 50), width=2)
    # 헛간 기둥에 건 등불과, 바닥에 굴러 기름이 흐르는 등불
    lantern(img, d, 214, 88, glow=12)
    soft_glow(img, 226, 120, 30, (250, 160, 70), 40, squash=0.3)
    soft_glow(img, 380, 128, 26, (250, 150, 60), 60, squash=0.35)
    d = hd_draw.draw(img)
    d.polygon([(370, 128), (392, 124), (400, 130), (378, 134)], fill=(120, 84, 46))
    d.rectangle([382, 120, 390, 127], fill=(255, 220, 140), outline=(60, 40, 30))
    d.line([(390, 121), (394, 117)], fill=(40, 30, 26))
    wash(img, (20, 26, 50), 26)
    return finish(img)


def willow(img, d, x, base, rnd, h=96, spread=80):
    """버드나무: 굵은 줄기, 둥근 머리에서 늘어진 연두 가지들."""
    trunk = (92, 76, 60)
    d.polygon([(x - 8, base), (x + 8, base), (x + 5, base - h * 0.5), (x + 10, base - h * 0.75), (x - 2, base - h * 0.6),
               (x - 12, base - h * 0.72), (x - 4, base - h * 0.5)], fill=trunk)
    d.line([(x + 2, base), (x + 1, base - h * 0.5)], fill=shade(trunk, 1.25))
    top = base - h
    for _ in range(140):
        sx = x + rnd.uniform(-spread / 2, spread / 2)
        sy = top + rnd.uniform(0, h * 0.25) + abs(sx - x) * 0.2
        ln = rnd.uniform(h * 0.3, h * 0.78)
        c = rnd.choice(((150, 176, 92), (126, 152, 76), (176, 194, 114), (104, 128, 66)))
        d.line([(sx, sy), (sx + rnd.uniform(-2, 3), sy + ln)], fill=c)
    for _ in range(60):
        sx, sy = x + rnd.uniform(-spread / 2.4, spread / 2.4), top + rnd.uniform(-4, h * 0.2)
        d.ellipse([sx - 6, sy - 3, sx + 6, sy + 3], fill=rnd.choice(((140, 166, 86), (116, 142, 70))))
    if hd_draw.current() > 1:
        # 2배: 늘어진 가는 가지(반 칸)와 잎 점
        r = random.Random(int(x * 17 + base))
        with hd_draw.fine():
            for _ in range(int(spread * 3)):
                sx = x + r.uniform(-spread / 2, spread / 2)
                sy = top + r.uniform(0, h * 0.3) + abs(sx - x) * 0.2
                ln = r.uniform(h * 0.2, h * 0.75)
                c = r.choice(((168, 192, 106), (132, 160, 80), (188, 206, 126), (110, 136, 70)))
                d.line([(sx, sy), (sx + r.uniform(-1.5, 2), sy + ln)], fill=c)
            for _ in range(int(spread * 4)):
                sx, sy = x + r.uniform(-spread / 2.2, spread / 2.2), top + r.uniform(-4, h * 0.6)
                d.point((sx, sy), fill=r.choice(((196, 214, 130), (120, 146, 74))))


def willow_well(seed=68):
    """버드나무 우물(「노름꾼」): 늦은 오후, 낮게 드는 금빛. 왼쪽 큰 버드나무와 늘어진 가지, 그 밑 돌 우물(나무 틀·두레박),
    가운데 뒤로 세 발 받침에 건 솥과 작은 모닥불, 오른쪽으로 들길이 갈대밭 쪽으로 열린다. 서는 자리는 그루터기 풀밭."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 80
    gradient(d, 0, hz, (148, 176, 202), (248, 214, 160), steps=8)
    soft_glow(img, 430, 54, 44, (255, 226, 160), 70)
    d = hd_draw.draw(img)
    d.ellipse([420, 44, 440, 64], fill=(255, 238, 190))
    far_trees(d, hz, (126, 132, 96), rnd, step=(3, 8), height=(2, 7))
    # 먼 갈대 띠(오른쪽)
    for x in range(330, W, 2):
        d.line([(x, hz + 2), (x + 1, hz - rnd.randint(4, 10))], fill=rnd.choice(((196, 176, 120), (170, 150, 100))))
    hd_bg.grass(img, (330, hz - 2, W, hz + 2), ((214, 192, 132), (180, 160, 108)), 300, 641, h=(4, 9), lean=0.8)
    hd_bg.leaves(img, (0, hz - 8, W, hz), ((146, 150, 112), (110, 116, 84)), 600, 642)
    wheat_band(img, d, hz + 2, 106, ((190, 170, 106), (214, 192, 126), (160, 140, 84)), rnd)
    # 풀밭 바닥
    gradient(d, 106, H, (150, 146, 92), (176, 168, 110), steps=7)
    speckle(img, (0, 107, W, H), (164, 156, 100), (-14, -8, 8, 12), 1700, rnd)
    hd_bg.tufts(img, (0, 108, W, H), ((134, 150, 80), (160, 166, 96), (116, 128, 70)), 80, 643, h=(2, 6), avoid=(60, 120, 430, 200))
    worn_path(img, 330, 360, 106, 150, 330, (196, 176, 128), 200, rnd)
    d = hd_draw.draw(img)
    for _ in range(80):
        x, y = rnd.randint(0, W), rnd.randint(110, H)
        if 60 < x < 430 and 130 < y < 200:
            continue
        for _ in range(3):
            d.line([(x, y), (x + rnd.randint(-2, 2), y - rnd.randint(2, 6))], fill=rnd.choice(((120, 140, 70), (150, 160, 90), (176, 170, 100))))
    # 버드나무와 그늘
    overlay(img, lambda od: od.ellipse([-30, 100, 170, 128], fill=(60, 70, 40, 80)))
    d = hd_draw.draw(img)
    willow(img, d, 52, 112, rnd, h=108, spread=150)
    # 돌 우물
    wx, wb = 176, 112
    stone = (196, 192, 180)
    d.ellipse([wx - 22, wb - 30, wx + 22, wb - 20], fill=(50, 56, 60), outline=shade(stone, 0.7))
    d.rectangle([wx - 22, wb - 25, wx + 22, wb], fill=stone)
    y = wb - 24
    row = 0
    well = []
    while y < wb:
        x = wx - 22 - (row % 2) * 4
        while x < wx + 22:
            w = rnd.randint(6, 10)
            c = shade(stone, rnd.choice((0.84, 0.92, 1.0, 1.06)))
            d.rectangle([max(wx - 22, x + 1), y + 1, min(wx + 22, x + w - 1), y + 4], fill=c)
            well.append((max(wx - 22, x + 1), y + 1, min(wx + 22, x + w - 1), y + 4, c))
            x += w
        y += 5
        row += 1
    hd_bg.bevel(img, well)
    hd_bg.dots(img, (wx - 22, wb - 24, wx + 22, wb), ((120, 140, 92), (150, 166, 110)), 60, 644)
    for px in (wx - 18, wx + 15):
        d.rectangle([px, wb - 58, px + 3, wb - 25], fill=(110, 84, 58))
    d.rectangle([wx - 20, wb - 60, wx + 20, wb - 57], fill=(120, 92, 62))
    d.line([(wx, wb - 57), (wx, wb - 40)], fill=(80, 70, 56))
    d.rectangle([wx - 4, wb - 40, wx + 4, wb - 33], fill=(126, 92, 60), outline=(74, 54, 36))
    # 솥과 모닥불
    fx, fb = 300, 110
    soft_glow(img, fx, fb - 4, 22, (250, 150, 60), 60)
    d = hd_draw.draw(img)
    for a, b in (((fx - 14, fb), (fx, fb - 30)), ((fx + 14, fb), (fx, fb - 30)), ((fx + 2, fb + 2), (fx, fb - 30))):
        d.line([a, b], fill=(86, 66, 46), width=2)
    d.line([(fx, fb - 30), (fx, fb - 20)], fill=(50, 46, 44))
    d.chord([fx - 10, fb - 22, fx + 10, fb - 4], 0, 180, fill=(40, 40, 44), outline=(26, 26, 30))
    d.rectangle([fx - 10, fb - 14, fx + 10, fb - 12], fill=(56, 56, 60))
    d.polygon([(fx - 6, fb), (fx - 3, fb - 7), (fx, fb - 3), (fx + 3, fb - 8), (fx + 6, fb)], fill=(250, 160, 60))
    d.point((fx, fb - 2), fill=(255, 236, 160))
    smoke_line(img, fx + 2, fb - 26, 8, rnd, color=(214, 210, 200), alpha=100)
    d = hd_draw.draw(img)
    for x in (fx - 8, fx + 8):
        pebble(d, x, fb + 1, 2.5, (130, 124, 114))
    wash(img, (255, 210, 140), 16)
    return finish(img)


def reed_dusk(seed=69):
    """갈대밭 해 질 녘(「표적」): 위는 보랏빛, 아래로 주황, 지평선 가까이 해가 반쯤 걸렸다. 하렌 강이 노을을 비추고(해의 빛기둥),
    건너편 둑은 검은 나무 띠. 양옆과 뒤로 키 큰 갈대(이삭 끝만 주황으로 빛난다), 가운데는 밟혀 눕은 강가 풀밭."""
    rnd = random.Random(seed)
    img = Image.new('RGB', hd_draw.size(W, H))
    d = hd_draw.draw(img)
    hz = 82
    gradient(d, 0, 40, (64, 52, 92), (150, 88, 108), steps=5)
    gradient(d, 40, hz, (186, 100, 90), (248, 170, 92), steps=6)
    soft_glow(img, 352, hz - 2, 50, (255, 200, 120), 90)
    d = hd_draw.draw(img)
    d.pieslice([338, hz - 16, 366, hz + 12], 180, 360, fill=(255, 222, 150))
    for y0, x0, w in ((22, 60, 120), (30, 220, 90), (52, 380, 80), (16, 300, 70)):
        d.line([(x0, y0), (x0 + w, y0)], fill=(196, 110, 110))
        d.line([(x0 + 10, y0 + 1), (x0 + w - 10, y0 + 1)], fill=(120, 70, 96))
    far_trees(d, hz, (58, 40, 52), rnd, step=(3, 8), height=(2, 7))
    # 강: 노을빛과 해의 빛기둥
    gradient(d, hz + 1, 104, (226, 140, 86), (150, 86, 80), steps=4)
    for y in range(hz + 2, 104, 2):
        w = 6 + (y - hz) * 0.8
        d.line([(352 - w, y), (352 + w, y)], fill=(255, 214, 140) if y % 4 else (250, 180, 100))
    ripples(d, hz + 2, 103, ((120, 70, 76), (250, 190, 120)), 60, rnd, length=(3, 12))
    hd_bg.glints(img, (150, hz + 2, W, 103), ((255, 214, 150), (130, 76, 80), (240, 170, 110)), 260, 651, length=(1.5, 6))
    hd_bg.wisps(img, (-20, 8, W, 60), ((200, 120, 118), (140, 84, 104), (230, 150, 110)), 40, 652, length=(14, 40))
    # 강가 풀밭(밟혀 눕은 갈대)
    gradient(d, 104, H, (92, 70, 58), (124, 96, 70), steps=7)
    speckle(img, (0, 105, W, H), (108, 84, 64), (-12, -6, 6, 10), 1600, rnd)
    d = hd_draw.draw(img)
    for _ in range(90):
        x, y = rnd.randint(0, W), rnd.randint(108, H)
        ln = 3 + (y - 104) / 20
        d.line([(x, y), (x + ln, y - ln * 0.3)], fill=rnd.choice(((150, 116, 76), (176, 136, 86), (110, 84, 60))))
    with hd_bg.fine_draw(img) as fd:
        if fd is not None:
            r = random.Random(653)
            for _ in range(700):
                x, y = r.uniform(0, W), r.uniform(106, H)
                ln = 2 + (y - 104) / 26
                fd.line([(x, y), (x + ln, y - ln * 0.3 + r.uniform(-0.5, 0.5))], fill=r.choice(((160, 124, 82), (186, 146, 92), (120, 92, 64))))
    # 갈대: 뒤(낮게)·양옆(높게). 이삭 끝은 노을빛.
    dark = ((70, 52, 46), (84, 62, 50), (58, 44, 42))
    for x in range(150, 330, 7):
        reeds(d, x, 106, rnd.randint(14, 24), rnd, lean=2, colors=dark, n=5, heads=False)
    for x in list(range(-6, 130, 6)) + list(range(390, W + 8, 6)):
        edge = min(abs(x - 130), abs(x - 390)) if 130 <= x <= 390 else min(abs(x - 130) if x < 130 else 999, abs(x - 390) if x > 390 else 999)
        h = 50 + min(60, edge * 0.8) + rnd.randint(-8, 8)
        reeds(d, x, 112 + rnd.randint(0, 8), h, rnd, lean=3, colors=dark, n=6, heads=False)
    for _ in range(140):
        x = rnd.choice((rnd.randint(-6, 130), rnd.randint(390, W)))
        y = rnd.randint(4, 80)
        d.line([(x, y), (x + 2, y + 4)], fill=rnd.choice(((250, 180, 110), (236, 150, 90), (200, 120, 86))), width=2)
    wash(img, (110, 60, 80), 18)
    return finish(img)


BACKGROUNDS = [
    # (함수, 파일) — 에셋 키는 img/manifest.json 의 bg.*
    (dike, 'bg/dike.png'),
    (weir_mill, 'bg/weir_mill.png'),
    (market, 'bg/market.png'),
    (depot_alley, 'bg/depot_alley.png'),
    (willow_well, 'bg/willow_well.png'),
    (reed_dusk, 'bg/reed_dusk.png'),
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
        preview(sheets, scale=int(sys.argv[3]) if len(sys.argv) > 3 else 4).save(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == 'preview_bg':
        preview_backgrounds(sys.argv[2])
    else:
        build()
