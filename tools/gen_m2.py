"""M2 전투 그림: 니카·오벨·린·고슈(+늑대 고슈), 늑대·탈영병·홀림불·자플랜 외골격, 오벨의 요괴 다섯.

동료는 왼쪽을, 적과 요괴는 오른쪽을 본다(gen_battle.py 와 같은 약속). 모두 2프레임 대기 동작.
격자 문자는 pixel.PALETTE 참고. 모습은 원작 10_외형설정 「동료 여섯」, 04_마법체계 「오벨의 요괴」를 따른다.
"""
from PIL import Image, ImageOps

from pixel import IMG, PALETTE, breathe, grid_to_image, pad_to, recolor, save, strip

# ───────── 동료 (왼쪽을 본다) ─────────

NIKA_SIDE = [
    "",
    ".......OOOOO",
    ".....OODDDDDOO",
    "....ODDDDDDDDDO",
    "...ODDDXXXDDDDDO",
    "..ODDXXDDDDDDDDDO",
    "..OpOOOOODDDDDDDDO",
    ".OpOXOXOXODDDDDDDO",
    ".OpOXOOXOODDDDDDDO",
    ".OpeOeeOMODDDDDDDO",
    ".OpeeeeeMODDDDDDO",
    "..OpeeeMMODDDDDO",
    "...OOWWWWODDDDDO",
    "..ODDDOCODpDDDDO",
    ".ODDDOAAAOpDDDDO",
    ".OeWXXXXXXOpDDDO",
    ".ODDDDDDDDDpDDDO",
    ".ODXDDDDDDDpDDDO",
    "..ODDDDDDDDpDDO",
    "..OppppppppppO",
    "...OIIO..OIIO",
    "...OIIO..OIIO",
    "..OBBBO.OBBBO",
    "..OOOOO.OOOOO",
]

OBEL_SIDE = [
    "",
    ".....OO",
    "....OlO",
    ".....OlOOOO",
    ".....OllllllOO",
    "....OllllllllkO",
    "....OSlllllllkkO",
    "....OSSSSllllkkO",
    "...OSSSSSSSlllkO",
    "...OMEMMEMSSllkO",
    "...OSMSSMSSSSlkO",
    "....OSSSSSSSSkO",
    ".....OSSSsSSOO",
    "......OOssOO",
    ".....OGOWWOGO",
    "....OGGGOWOGGGO",
    "...OjGGGGOGGGGfO",
    "OWWWWOGGGGGGGGfO",
    "OWGGWSGGGGGGGGfO",
    "OWWWWSGGOGGGGGfO",
    "OWGGWOGGGGGGGGfO",
    "OzzzzOGGOGGGGGfO",
    ".OOOOOGGGGGGGOSOAAO",
    "....OGGGOGGGGOSOAAAAO",
    "....OGGGGGGGGfOOACAAO",
    "....OGGGOGGGGfOOAAAAO",
    "....OjGGGGGGGGfOOOOOO",
    "....OGGGGGGGGGfO",
    ".....OIIO.OIIO",
    "....OBBBO.OBBBO",
    "....OOOOO.OOOOO",
]

RIN_SIDE = [
    "",
    ".......OOOOO",
    ".....OOyyyyyOO",
    "....OyyyyyyyyyO",
    "...OyyyyyyAyyyyO",
    "...OySyySyyyyAyO",
    "...OSSSSSSyyyAyyO",
    "...OSESSESyyyyAyO",
    "...OSSSSSSyyAOyOyO",
    "....OSSSSsyOyOyOyO",
    ".....OSssOOVOyOVO",
    "......OsOOOyOVOyO",
    ".....OxxxxOvO.OvO",
    "....OxxxxxxOO..O",
    "...OxxxxxxxmmO",
    "...OSxxxxxxmmO",
    "..OVvOxxxxxmmO",
    "..OSSOWWvWWWO",
    "...OOOTTTTTTUO",
    "....OTTTTTTTUO",
    "....OTTTUOTTUO",
    "....OSSO.OSSO",
    "....OVvO.OvVO",
    "....OSO..OSO",
    "...OSO..OSO",
    "...OO...OO",
]

GOSH_SIDE = [
    "",
    "......O.O..O.O",
    ".....OzOzOOROROO",
    "....OzRzRRRRRRrRO.O",
    "...OzRRRRRRRRRrRrORO",
    "..OzRRRRRRRRRRrRRrrRO",
    "..ORRRRRRRRRRRrRRrRrO",
    ".ORRRRRRRRRRRrRRrRrrrO",
    ".ORSCSSCSRRRRrRRrRrrO",
    "ORRSSSsSSRRRrRRrRrrrO",
    ".OrRRRRRRRRRrRRrRrrrO",
    "OrRRRrRRRRrRRrRRrrrrO",
    ".OSORRRrRRrROkkrrrrrSO",
    "OSSSORRrRRRROkkkrrrOSSO",
    "OSSSSORRRrRROSkklkkOSSSO",
    "OSSSSOORRRrOSSSkkkkkOSSO",
    "OSSSzOOORrOSSSSSkkkkOSSO",
    "OSSOWzOOOOzSzSzSkkkkOSSO",
    "OSSOOFFFFFFFFFFFFFFFOSSO",
    "OzSO.OAAaAAAAAAAaAAAOzSO",
    ".OO..OAAAAAAAAAAAAAAOOO",
    "....OaaaaaaOOOOaaaaaO",
    "...OaaaaaO....OaaaaaO",
    "..OaaaaO......OaaaaO",
    ".OSSSSSO.....OSSSSSO",
    ".OOOOOOO.....OOOOOOO",
]

# 늑대가 된 고슈 — 오른쪽을 보게 그리고 좌우를 뒤집는다. 목의 이끼 끈·뼈 장식이 고슈라는 표시.
GOSH_WOLF = [
    "......................O..O",
    ".....................OROORO",
    "................O.O.ORRRRRO",
    "...............ORORORRRRRRRO",
    "......O.O.O.O.ORRRRRRRRRCRRRO",
    "...OOORORORORORORRRRRRRRRRRRRO",
    "..ORRRRRRRRRRRRRRRRRRRRRRffffO",
    ".ORRRRRRRRRRRRRRRRRRRRGGGGOOO",
    "ORRRRRRRRRRRRRRRRFzFzFRROO",
    "ORROGRRRRRRRRRRRRRRRRRFRO",
    "ORGOGGGGGGGGGGGGGGGGGGzRO",
    "OGO.OfGGGGOGOGOGfGGGGGRORO",
    ".O..OffOGGOO.O.OffOGGRO.O",
    "...OffOOGGO...OffOOGGO",
    "...OffOOGGO...OffOOGGO",
    "...OffOOGGO...OffOOGGO",
    "...OffOOGGO...OffOOGGO",
    "...OfffOGGGO..OfffOGGGO",
    "...OOOOOOOOO..OOOOOOOOO",
]

# ───────── 적 (오른쪽을 본다) ─────────

WOLF = [
    "",
    "........................OO.O",
    ".......................OKOOKO",
    ".......................OKKOKKO",
    "......................OKKKKKKOO",
    "......................OKKKKCKKKO",
    "....................OOKKKKKKKKKKOOO",
    "..........OOOOOOOOOOKKKKKKKKKKKKKKKO",
    ".......OOOllllllllllKKKKKKKKKKKPPOOO",
    "..OO.OOlllKKKKKKKKKKKKKKKKKKKKOWOO",
    ".OKKOKKKKKKKKKKKKKKKKKKKKKKKKKO",
    ".OKKKKKKKKKKPKPKPKKKKKKKKKKKKO",
    "OKKO.OKKKKKKPKPKPKKKKKKKKKKKO",
    "OKO..OKKKKOOOOOOOPPPPPKKKKKO",
    "OO...OKKKKO......OOOOOKKKKKO",
    ".....OKKOKKO.........OKKOKO",
    ".....OKO.OPO.........OKO.OPO",
    ".....OKO.OPO.........OKO.OPO",
    ".....OKO.OPO.........OKO.OPO",
    ".....OPO.OPO.........OPO.OPO",
    "....OOOO.OOOO.......OOOO.OOOO",
]

MARAUDER = [
    "",
    "........OOOOO",
    ".......OjiiiiO",
    "......OjiiiiiiO",
    ".....OIIIIIIIIIO",
    "......OJSSSSSO",
    "......OJSSSESO",
    "......OJSSSSSO......Oj",
    ".......O2SssO......OjO",
    "........OOssOO....OjO",
    "......OOJJJJJJOO.OjO",
    ".....OJJJJJJJJJJOCO",
    "....O2JJJJJJJJJJJOO",
    "....O2JJJJJJJJJOSSO",
    "....O2JJJJJJJJJJJO",
    "....O2JJJJJJJJJJJO",
    "....OBBBBBBBBCBBBO",
    "....O2JJJJJJJJJJJO",
    "....O2J2JJJJ2JJJJO",
    ".....O2O2JO.O2JO2O",
    ".....OPPPO.OPPPO",
    ".....OPPPO.OPPPO",
    ".....OBBBO.OBBBO",
    ".....OBBBBOOBBBBO",
    ".....OOOOOOOOOOOO",
]

BATTLE_MAGE = [
    "",
    ".......OOOO",
    "......OYYYYOO..........o",
    ".....OYYYYYYYO.......o.1.o",
    "....OYYYYYYYYYO.......o1o",
    "....OYYYYcccccO......o111o",
    "....OcYYcSSSSSO.......o1o",
    "....OcYcSSSSoSO......o.Oo.o",
    "....OcYcSSSSSSO.......OSO",
    "....OcYYcsssSO.......OSO",
    ".....OcYOOOOO........OYO",
    ".....OYYYYYYOO......OYYO",
    "....OcYYYYYYYYOO...OYYO",
    "....OcYYYYYYYYYYOOOYYO",
    "....OcYYYYYYYYYYYYYYO",
    "....OcYYYYYYYYYYOOOO",
    "....OcYYYYYYYYYO",
    "....OBBBBBBCBBBO",
    "....OcYYYYYYYYYO",
    "....OcYYYYYYYYYYO",
    "...OcYYYYYYYYYYYO",
    "...OcYYYYYcYYYYYO",
    "...OcYYYYYcYYYYYYO",
    "..OccYYYYYcYYYYYYO",
    "..OOOOOOOOOOOOOOOO",
]

# 홀림불: 숨 쉬는 대신 불꽃 모양이 바뀐다.
WISP_A = [
    "........3.......",
    ".......33.......",
    ".......343......",
    "......3443......",
    "......34V43..3..",
    ".....34VV43.33..",
    ".....34VVV4343..",
    "..3.34VVVVVV43..",
    "..3344VV55VVV43.",
    "..34VV55555VV43.",
    "..34V5O555O5V43.",
    "..34V5O555O5V43.",
    "..34VV55555VV43.",
    "..344VV555VV443.",
    "...344VVVVV443..",
    "....3444444433..",
    ".....33444433...",
    ".......3333.....",
]

WISP_B = [
    "......3.........",
    "......33........",
    ".....343........",
    ".....3443.......",
    ".3...34V43......",
    ".33..34VV43.....",
    "..3434VVVV43....",
    "...34VVVVVV43.3.",
    "..344VV55VVV4433",
    "..34VV55555VV43.",
    "..34V5O555O5V43.",
    "..34V5O555O5V43.",
    "..34VV55555VV43.",
    "..344VV555VV443.",
    "...344VVVVV443..",
    "...34444444443..",
    "....334444433...",
    "......33333.....",
]

# ───────── 오벨의 요괴 (오른쪽을 본다) ─────────

# 서기: 팔꿈치까지만 있는 팔 둘. 색이 없고 손끝에 잉크.
SEOGI = [
    "...O.O.O",
    "..OnOnOnO",
    "..OnOnOnO",
    "..OMOMOMOO",
    "..OMOMOMOnO",
    "..OWMMMMOMO...O.O.O",
    "..OMMMMMMMO..OnOnOnO",
    "..OMMMMMMjO..OMOMOMnO",
    "...OMMMMjO..OnMOMOMMO",
    "....OMMjO...OMMMMMMjO",
    "...OWMMjO...OMMMMMMjO",
    "...OWMMjO....OMMMMjO",
    "...OWMMjO.....OMMjO",
    "...OMMMjO....OWMMjO",
    "...OMMMjO....OWMMjO",
    "...OMMMjO....OWMMjO",
    "...OMMMjO....OMMMjO",
    "...OMMMjO....OMMMjO",
    "...OMMMjO....OMMMjO",
    "...OMMMjO....OMMMjO",
    ".OdddddddOOOddddddOO",
    "OdBdddBddddddBdddBddO",
    ".OOOOOOOOOOOOOOOOOOO",
]

# 눈: 흰자(핏줄)와 눈동자를 따로 그려, 둘째 프레임에서 눈동자만 굴린다.
EYE_BALL = [
    ".....OOOOOO",
    "...OOWWWWWWOO",
    "..OWWWWWWWWWWO",
    ".OZWWWWWWWWWWWO",
    "OWWZWWWWWWWWWWzO",
    "OZZWZWWWWWWWWWzO",
    "OWWWWWWWWWWWWWzO",
    "OWWWWWWWWWWWWWzO",
    "OZWWWWWWWWWWWWzO",
    "OWZZWWWWWWWWWzzO",
    ".OWWZWWWWWWWzzO",
    "..OzWWWWWWzzzO",
    "...OOzzzzzzOO",
    ".....OOOOOO",
]

EYE_IRIS = [
    ".CCC.",
    "CFFFC",
    "CFOOC",
    "CFOWC",
    "CFFFC",
    ".CCC.",
]

GULIM = [
    "........OOOOOO",
    "......OORRRRRROO",
    ".....ORRRRRRRRRRO",
    "....ORRRGGGGRRRRRO",
    "...ORRGGGGGGGGGRRRO",
    "...ORGGGGfGGGGGGGGGO",
    "..ORGGGGGGGGGGGfGGGGO",
    "..OGGGGfGGGGGGGGGGGGGO",
    ".OGGGGGGGGGGGGGGGGGGGOOOO",
    "OfGfGGGGGGGfGGGGGGGGORRRRO",
    ".OfGGGGGGGGGGGGGGGGOGGGGCGO",
    "OffGGfGGGGGGGGGGGGGOGGGGGGO",
    ".OffGGGGGGGGGGGGGGGOfGGGGfO",
    "OffGGGGGGGGGfGGGGGGOOffffO",
    ".OfGGGGGGGGGGGGGGGOGGOOOOO",
    "OffGGGGGGfGGGGGGGOGGGGOOOOO",
    ".OffGGGGGGGGGGGGOOGGGGOKKKKO",
    "OfffGGGGGGGGGGOlOGGGGOKKKKKKO",
    ".OffGGGGGGGGGOlKKOGGGGOKKgKKKO",
    "..OffGGGGGGGOKKKKKOGGGGOKKgKKO",
    "..OfffGGGGGGOKKKKKKOGGGGOKKKKO",
    "...OffGGGGGOKKKKKKKKOGGGGOKKKO",
    "...OffOGGGOOKKKKKKKKKOGGGGOOKO",
    "...OffOGGGOOPPKKKKKKKKOGGGGGOO",
    "...OffOGGGO.OPPPPPPPPPOOGGOGGO",
    "..OfffOGGGGO.OOPPPPPPPPOGOGGO",
    "..OOOOOOOOOO...OOOOOOOOOOOOO",
]

TTUKSAE = [
    "..........OOOOO",
    ".........OGGGGGO",
    "........OGOOGGCGOOOOOOO",
    "........OGOvOGGGCCCCCCCO",
    "........OGGOGGGGOOOOOOO",
    ".........OGGGGGO",
    "..........OGGO",
    ".........OGGO",
    "........OGGO",
    "........OGGO",
    "........OGGO",
    ".........OGGO",
    ".........OGGGO",
    "....OOOOOOGGGO",
    "...OffRRRRRRGGO",
    "..OfffRRRRRRRGGO",
    ".OfffRRRRRRRRRGO",
    "OffffRRRRRRRRGGO",
    ".OOfffRRRRRRGGO",
    "...OOffffRGGGO",
    ".....OOOOOOOO",
    ".......OK.OK",
    ".......OK.OK",
    ".......OK.OK",
    ".......OK.OK",
    ".......OK.OK",
    ".......OK.OK",
    "......OKKOKKO",
    "......OOOOOOO",
]

SOEMEOGI = [
    "........j.j.j",
    "......jOjOjOjOj",
    ".....OjGjGjGjGjO.j",
    "....jGGGGGGGGGGGOjO",
    "...OjGGjGGjGGjGGGjGO",
    "..jGGGGGGGGGGGGGGGGGO",
    ".OGGGjGGGGjGGGGGGOGGGO",
    "jGGGGGGGGGGGGGGGGGGGKKO",
    "OGGfGGGGGGGfGGGGGGGKKKKO",
    "OGGGGGGGGGGGGGGGGGOKKOKKO",
    "OGGGGfGGGGGGGGfGGOWWOOKKO",
    ".OGGGGGGGGGGGGGGGOjjWO.OKO",
    ".OfffffffffffffffOOOO..OO",
    "..OGGO.OGGO..OGGO.OGGO",
    "..OGGO.OGGO..OGGO.OGGO",
    "..OOOO.OOOO..OOOO.OOOO",
]
# 자플랜 외골격 (최종 보스, 쇠틀): 사람 키 두 배의 걷는 쇠틀. 원작 삽화 65 의 둥근 어깨판·리벳 철판·녹슨 이음매를 따른다.
# 열린 조종석에 투구 쓴 병사, 등에 연료통(황동 계기)과 배기관, 몸통 뒤에 달아오른 통풍구, 집게 주먹.
EXOSKELETON = [
    ".........OOOOO",
    "........OiiiiiO",
    "........O77777O",
    ".........OiIIO",
    ".........OiIIO..............OOOOOOO",
    ".........OiIIO...........OOOIIIIIIIOOO",
    ".........OiIIO..........OIIIIIiIIIIIIIO",
    ".........OiIIO.........OIIiiijiiiiiIIIIOOOOOOOOOOO",
    ".........OiIOO........OIijjjjjjjjjiiiIIIOjjjjjjjijO",
    "........OOOOIOOOO.OOOOIiijjjjjjjjjiiiiIIIOjjjjjjijO",
    ".......OIIIIIIIIIOiiiOIiijjjjjjjjjiiiiIIIO777777ijO",
    "......OiiIIIIII77OiiiOiiijjjjjjjjjiiiiiIIOJJO777ijO",
    ".....OiiiIIIIII77OIiOIIiiiiiijiiiiiiiiIIIIOJJ777ijO",
    ".....OiiiIIIIII77OIIIOIijiiiiiijiiiiiijIIOJJJO77ijO",
    ".....OiiiIIIIII77OIIIO7777777777777777777OSSS7Z7ijO",
    ".....O66666666666OIjIIOOOOOOOOOOOOOOOOOOOSSOS7i7ijO",
    ".....OiiiIIIIII77OIIIoOoOoOiiIIIII77O77OOOSsS7i7ijO",
    ".....OiiiIIIIII77OIIIoOoOoOiiIIIII77O77O2JJJJOi7IjO",
    ".....OiiiIIIIII77OIjIoO1OoO777777777O7722JJJJJi7IjO",
    ".....OiiiIICCCI77OIIIoO1OoOiiIIIII77O772JJJJSSiIijO",
    ".....OiiiICWWOC77OIIIoO1OoOiiIIIII77O772JJJJJJiIijO",
    ".....OiiiICWOWC77OIjIoO1OoOiiIIIII77O7722JJJJJI7ijO",
    ".....OiiiICWWWC77OIIIoO1OoO7777O7OOOO777777777I7ijO",
    ".....OiiiICWWWC77OIIIoOoOoOiiOOOOiiiOO7777777II7ijO",
    ".....OiiiIICCCI77OIjIoOoOoOiO7OIiiiiiiOO77777Ii7ijO",
    ".....OiiiIIIIII77OIIIIIIIIOO77OIIIiiiiiiO777IIi7ijO",
    ".....OiiiIIIIII77OIIjIIjIIO777OIIIIIiiiiiOOiIiiiiiO",
    ".....OiiiIIIIII77O66666666O77COIIIIIIIiiiiiOO7OOOOOOO",
    ".....O66666666666O77777777O777OIIIIIIIIIIiiiiOIIIIiiiO",
    ".....OiiiIIIIII777O77777777O77OIIIIIIIIIIIIiOIiiiiijjiO",
    ".....OiiiIIIIII7777O77777777O7OIIIII6IIIIIIOIIiiiIIIjjiO",
    ".....OiiiIIIIII7777OO77777777OOOIIIII666IIIOIIIIIIOOOOiiO",
    "......OiiIIIIII777O..O77777OOOOOOOOIIIII6IIOIIIIIO....OO",
    ".......OiIIIIII77O....O777O77j77OiiOOIIII66OIIIIO",
    "........OOOOOOOOO......OOOO77j77OjiiiOOIIIIOIIIIO",
    "",
    ".....................OOOOOOOOOOOOOOOjjjOOOOOIIIIIO....OO",
    "...................OOiiiiiiiiiiiiiiiOOjjjOOOI7IIIIOOOO7IO",
    "..................O7OIIjIIIIIIIIjIIIIIOOOjjO7777III7777IO",
    "..................OO666666666666666666666OOjO77777777777O",
    "..................OOIIIIIIIIIIIOOOOOOOOOOIIOOO777777777O",
    "..................O7OOOOOOOOOOOiiiIIIIIIIOOO..OOOOOOOOO",
    "..................O77777777OOiOiiiIIIIIIIO",
    "...................O7777777OOjOiiiIIIIIIIO",
    "...................O7777777OOjOiiiIIIIIIIO",
    "...................O7777777OOjOiiiIIIIIIIO",
    "...................O7777777OOjOiiiIIIIIIIO",
    "...................O7777777OOjOiiiIIIIIIIO",
    "...................O7IIIIIIOOjOiiiiiiiiIIO",
    "...................OIIIIIIIIOjOiiiiiiiiiO",
    "..................OOIIIiIIIIOjOOOiiCCCiiO",
    ".................O777777777IOjOOOiiCCCiiOO",
    ".................O777777777OOjOiiIIIIIIIIIO",
    ".................O777777777OOjOiiIIIIIIIIIO",
    "................O77777777777OiOiiIIIIIIIIIO",
    "................O77777777777OO6666666666666O",
    "...........OOOOOO77777777777OOiiiIIIIIIIIIIOOOOOOOO",
    "..........OIIIIIIIIIIIIIIIIOiiiiiiiiiiiiiiiiiiiiiiiO",
    "..........O7777777777777777OIIIIIIIIIIIIIIIII777777O",
    "..........O7777777777777777OIIIIIIIIIIIIIIIII777777O",
    "..........O7777777777777777O77777777777777777777777O",
    "...........OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
]

# 둘째 프레임에 배기관에서 나오는 김.
STEAM_PUFF = [
    "..MM",
    ".MWWM",
    "MWWM.",
]

C = PALETTE


def sprite(rows, name, colors=None):
    img = grid_to_image(rows, name)
    return recolor(img, colors) if colors else img


def breathing(img, w, h, legs_from):
    return strip([pad_to(f, w, h) for f in (img, breathe(img, legs_from))])


def floating(frames, w, h, gap):
    """바닥에서 gap 픽셀 떠 있는 프레임들."""
    out = []
    for f in frames:
        cell = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        cell.alpha_composite(f, ((w - f.width) // 2, h - gap - f.height))
        out.append(cell)
    return strip(out)


SPRITES = [
    # (키, 파일, 프레임 폭, 높이)
    ('party.nika.battle', 'party/nika_battle.png', 32, 32),
    ('party.obel.battle', 'party/obel_battle.png', 32, 32),
    ('party.rin.battle', 'party/rin_battle.png', 32, 32),
    ('party.gosh.battle', 'party/gosh_battle.png', 32, 32),
    ('party.gosh_wolf.battle', 'party/gosh_wolf_battle.png', 32, 32),
    ('enemy.wolf', 'enemy/wolf.png', 36, 22),
    ('enemy.wolf_leader', 'enemy/wolf_leader.png', 40, 24),
    ('enemy.marauder', 'enemy/marauder.png', 32, 32),
    ('enemy.battle_mage', 'enemy/battle_mage.png', 32, 32),
    ('enemy.wisp', 'enemy/wisp.png', 20, 24),
    ('summon.seogi', 'summon/seogi.png', 24, 24),
    ('summon.eye', 'summon/eye.png', 20, 20),
    ('summon.gulim', 'summon/gulim.png', 32, 32),
    ('summon.ttuksae', 'summon/ttuksae.png', 24, 32),
    ('summon.soemeogi', 'summon/soemeogi.png', 28, 20),
    ('enemy.exoskeleton', 'enemy/exoskeleton.png', 64, 64),
]


def widen(rows, col, n):
    """col 번째 칸을 n번 더 되풀이해 그림을 가로로 늘인다."""
    return [r[:col] + r[col] * n + r[col:] if len(r) > col else r for r in rows]


def heighten(rows, row, n):
    """row 번째 줄을 n번 더 되풀이해 그림을 세로로 늘인다."""
    return rows[:row] + [rows[row]] * n + rows[row:]


# 우두머리 늑대: 늑대 그림을 늘이고(몸통 3칸·몸 1줄·다리 1줄) 흰 털·붉은 눈으로 칠한 뒤 눈에 흉터를 긋는다.
WOLF_LEADER = heighten(heighten(widen(WOLF, 18, 3), 10, 1), 18, 1)
LEADER_COLORS = {C['K']: C['z'], C['l']: C['W'], C['P']: C['R'], C['C']: C['Z']}
LEADER_SCAR = ((28, 3), (29, 4), (31, 6), (32, 7))


def wolf_leader():
    img = sprite(WOLF_LEADER, 'wolf_leader', LEADER_COLORS)
    for p in LEADER_SCAR:
        img.putpixel(p, C['c'] + (255,))
    return img


def eye_frame(iris_at):
    img = sprite(EYE_BALL, 'eye_ball')
    img.alpha_composite(sprite(EYE_IRIS, 'eye_iris'), iris_at)
    return pad_to(img, 20, 20, 'center')


GLOW_SWAP = {C['o']: C['1'], C['1']: C['o']}
EXO_KNEE = 52   # 프레임 안에서 무릎 줄: 둘째 프레임에서 이 위가 1픽셀 내려앉는다(피스톤·관절이 눌림).
EXO_PIPE = 9    # 격자에서 배기관 입구 왼쪽 칸


def exoskeleton():
    body = sprite(EXOSKELETON, 'exoskeleton')
    base = pad_to(body, 64, 64)
    moved = recolor(breathe(base, EXO_KNEE), GLOW_SWAP)
    moved.alpha_composite(sprite(STEAM_PUFF, 'steam_puff'), ((64 - body.width) // 2 + EXO_PIPE, 0))
    return strip([base, moved])


def make_sheets():
    mage = sprite(BATTLE_MAGE, 'battle_mage')
    return {
        'party.nika.battle': breathing(sprite(NIKA_SIDE, 'nika'), 32, 32, 20),
        'party.obel.battle': breathing(sprite(OBEL_SIDE, 'obel'), 32, 32, 28),
        'party.rin.battle': breathing(sprite(RIN_SIDE, 'rin'), 32, 32, 21),
        'party.gosh.battle': breathing(sprite(GOSH_SIDE, 'gosh'), 32, 32, 21),
        'party.gosh_wolf.battle': breathing(ImageOps.mirror(sprite(GOSH_WOLF, 'gosh_wolf')), 32, 32, 12),
        'enemy.wolf': breathing(sprite(WOLF, 'wolf'), 36, 22, 15),
        'enemy.wolf_leader': breathing(wolf_leader(), 40, 24, 16),
        'enemy.marauder': breathing(sprite(MARAUDER, 'marauder'), 32, 32, 20),
        'enemy.battle_mage': strip([pad_to(mage, 32, 32),
                                    pad_to(recolor(breathe(mage, 19), GLOW_SWAP), 32, 32)]),
        'enemy.wisp': floating([sprite(WISP_A, 'wisp_a'), sprite(WISP_B, 'wisp_b')], 20, 24, 4),
        'summon.seogi': breathing(sprite(SEOGI, 'seogi'), 24, 24, 20),
        'summon.eye': strip([eye_frame((8, 3)), eye_frame((9, 4))]),
        'summon.gulim': breathing(sprite(GULIM, 'gulim'), 32, 32, 15),
        'summon.ttuksae': breathing(sprite(TTUKSAE, 'ttuksae'), 24, 32, 21),
        'summon.soemeogi': breathing(sprite(SOEMEOGI, 'soemeogi'), 28, 20, 13),
        'enemy.exoskeleton': exoskeleton(),
    }


def preview(sheets, scale=4, frame=0):
    """새 스프라이트의 한 프레임씩을 어두운 바탕에 늘어놓은 확인용 그림."""
    cells = []
    for key, _, w, h in SPRITES:
        sheet = sheets[key]
        cells.append(sheet.crop((frame * w, 0, frame * w + w, h)))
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


def build():
    sheets = make_sheets()
    for key, path, w, h in SPRITES:
        sheet = sheets[key]
        assert sheet.size == (w * 2, h), (key, sheet.size)
        save(sheet, IMG / path)
    preview(sheets).save(IMG / 'concept' / 'm2_sprites_x4.png')
    exo = sheets['enemy.exoskeleton']
    exo_sheet = Image.new('RGBA', (exo.width + 8, exo.height + 8), (30, 34, 50, 255))
    exo_sheet.alpha_composite(exo, (4, 4))
    exo_sheet.resize((exo_sheet.width * 4, exo_sheet.height * 4), Image.NEAREST).save(IMG / 'concept' / 'exo_x4.png')


if __name__ == '__main__':
    build()
