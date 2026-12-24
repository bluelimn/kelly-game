"""이벤트 컷: 원작 삽화(../물리법사켈리/img/N.png)를 대화 장면 뒤에 까는 480×270 도트 그림으로 바꾼다.

컷은 화면 전체를 덮고, 아래 78픽셀(설계 y 192~ · 그림 y 384~)은 대화창이 가린다 — 인물·사물이 위쪽 7할 안에 들어오게 자른다.
자르는 법: 원본에서 16:9 상자를 잡는다. zoom = 상자 너비 / 원본 너비(1이면 가로 전체),
fx·fy = 상자를 놓을 자리(0 = 왼쪽·위 끝, 1 = 오른쪽·아래 끝). 너무 어두운 원본은 bright(밝기 배율)로 끌어올린다.
대사 데이터(data/story.json)에서는 ["@cut", "cut.<이름>"] 한 줄로 부른다. 새 컷은 CUTS 에 한 줄 + manifest 에 키 하나.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel import IMG, NOVEL_IMG, save  # noqa: E402

# 2배(설계서 24): 원작 삽화 원본이 커서 960×540 으로 바로 자른다 — 화면에는 480×270 설계 크기로 깔린다
SIZE = (960, 540)
BOX_TOP = 384

CUTS = [
    # 프롤로그 — 저울 위에 선 켈리(1장 「저울 위에서」), 가브릴의 칼집 일곱 줄(2장), 오발의 폭광(4장 「손」)
    {'name': 'scale', 'src': 1, 'zoom': 1.0, 'fy': 0.02},
    {'name': 'grooves', 'src': 2, 'zoom': 1.0, 'fy': 0.2},
    {'name': 'blast', 'src': 4, 'zoom': 1.0, 'fy': 0.68},
    # 1장 먹는 법(6장 물가의 열매) · 2장 폐허(9장) · 바르트의 화로(10장)
    {'name': 'berries', 'src': 6, 'zoom': 1.0, 'fy': 0.0},
    {'name': 'ruins', 'src': 9, 'zoom': 1.0, 'fy': 0.25},
    {'name': 'hearth', 'src': 10, 'zoom': 1.0, 'fy': 0.3},
    # 3장 타르실 — 빵(13장), 접은 로브(24장), 도박장(18장), 지팡이(15장 「때리는 편이 싸다」), 저울과 서류(19장)
    {'name': 'bread', 'src': 13, 'zoom': 1.0, 'fy': 0.22},
    {'name': 'robe', 'src': 24, 'zoom': 1.0, 'fy': 0.4},
    {'name': 'casino', 'src': 18, 'zoom': 1.0, 'fy': 0.25},
    {'name': 'staff', 'src': 15, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'desk', 'src': 19, 'zoom': 1.0, 'fy': 0.2},
    # 4장 로엔 — 밀밭(22장), 조가비 예물(23장), 숯으로 쓴 한 글자(26장)
    {'name': 'wheat', 'src': 22, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'offering', 'src': 23, 'zoom': 1.0, 'fy': 0.7},
    {'name': 'charcoal', 'src': 26, 'zoom': 1.0, 'fy': 0.75},
    # 5장 젖은 길(27장 진창), 늪에 빠진 일행(35장 「사십 분」)
    {'name': 'mud', 'src': 27, 'zoom': 1.0, 'fy': 0.15},
    {'name': 'swamp', 'src': 35, 'zoom': 0.8, 'fy': 1.0},
    # 최종장 — 피란 행렬(28장), 불길 속 외골격(47장)
    {'name': 'refugees', 'src': 28, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'exo', 'src': 47, 'zoom': 1.0, 'fy': 0.2},
    # 에필로그 — 난민이 옷을 건넨다(33장), 촛불 아래 다른 남색(12장 — 회수 명령), 안개 속 흰 옷의 사내(52장)
    {'name': 'clothes', 'src': 33, 'zoom': 1.0, 'fy': 0.2},
    {'name': 'candle', 'src': 12, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'mist', 'src': 52, 'zoom': 1.0, 'fy': 0.67},
    # 막간(국가 이야기) — 등잔 아래 서류(8장), 비앙카의 칼(12장), 참호의 망치(16장), 잡보 한 장(21장),
    # 어전의 지도(25장), 젖은 나무다리(29장), 수레바퀴 옆의 요른(31장)
    {'name': 'int_ch8', 'src': 8, 'zoom': 1.0, 'fy': 0.35},
    {'name': 'int_ch12', 'src': 12, 'zoom': 1.0, 'fy': 0.05},
    {'name': 'int_ch16', 'src': 16, 'zoom': 1.0, 'fy': 0.35},
    {'name': 'int_ch21', 'src': 21, 'zoom': 1.0, 'fy': 0.2},
    {'name': 'int_ch25', 'src': 25, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'int_ch29', 'src': 29, 'zoom': 1.0, 'fy': 0.1},
    {'name': 'int_ch31', 'src': 31, 'zoom': 1.0, 'fy': 0.62},
    # 7~8장 — 나루터의 붉은 천(33장), 늪풀 나눠 엮기(34장), 늪에 잠긴 일행(35장), 해오라기(36장),
    # 막간 참호의 술통(37·38장), 소아레 빨래터의 밤(39장), 모라 — 소각 표시가 된 지도(40장), 물 뜨는 국자(41장),
    # 숲지기(42장), 마을의 청 회의 탁자(43장)
    {'name': 'm7_ferry', 'src': 33, 'zoom': 1.0, 'fy': 0.2},
    {'name': 'm7_share', 'src': 34, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm7_sink', 'src': 35, 'zoom': 1.0, 'fy': 0.62},
    {'name': 'm7_egret', 'src': 36, 'zoom': 1.0, 'fy': 0.35},
    {'name': 'int_ch37', 'src': 37, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'int_ch38', 'src': 38, 'zoom': 1.0, 'fy': 0.2},
    {'name': 'm7_laundry', 'src': 39, 'zoom': 1.0, 'fy': 0.18},
    {'name': 'm7_mora', 'src': 40, 'zoom': 1.0, 'fy': 0.5},
    {'name': 'm7_ladle', 'src': 41, 'zoom': 1.0, 'fy': 0.45},
    {'name': 'm7_keeper', 'src': 42, 'zoom': 1.0, 'fy': 0.6, 'bright': 1.4},
    {'name': 'm7_table', 'src': 43, 'zoom': 1.0, 'fy': 0.3},
    # 9~10장 — 9장 카드(44장 잿빛 개울의 두 손), 개울 위쪽의 누운 사슴과 고슈(44장), 구덩이 턱 너머 내려다보는 회색 천의 얼굴(45장),
    # 갈라지는 들보(45장), 「지휘자 1. 계급장 없음.」 — 서기의 글씨(46장), 등불과 쇠뇌에 둘러싸인 켈리(47장 쇠 테, 어두워서 밝힌다),
    # 10장 카드(48장 장부의 칸 머리), 바위 밑 — 연필을 끼운 두 손(48장), 찬 계곡물 건너기(49장),
    # 막간 키엔 여울(50장 — 망루의 반지 낀 손), 묻힌 종이(51장 — 줄 선 사람들과 창구)
    {'name': 'm8_ch9', 'src': 44, 'zoom': 1.0, 'fy': 0.05},
    {'name': 'm8_creek', 'src': 44, 'zoom': 0.45, 'fx': 0.47, 'fy': 0.1},
    {'name': 'm8_camp', 'src': 45, 'zoom': 0.55, 'fx': 1.0, 'fy': 0.0},
    {'name': 'm8_pit', 'src': 45, 'zoom': 1.0, 'fy': 0.16},
    {'name': 'm8_scribe', 'src': 46, 'zoom': 1.0, 'fy': 0.05},
    {'name': 'm8_ring', 'src': 47, 'zoom': 1.0, 'fy': 0.15, 'bright': 1.4},
    {'name': 'm8_ch10', 'src': 48, 'zoom': 1.0, 'fy': 0.15},
    {'name': 'm8_shelter', 'src': 48, 'zoom': 1.0, 'fy': 0.92},
    {'name': 'm8_ridge', 'src': 49, 'zoom': 1.0, 'fy': 0.1},
    {'name': 'int_ch50', 'src': 50, 'zoom': 1.0, 'fy': 0.75},
    {'name': 'int_ch51', 'src': 51, 'zoom': 1.0, 'fy': 0.2},
    # 11~12장 — 11장 카드(53장 새벽 계단밭의 한 줄기 단들), 안개를 가른 바람의 길잡이(52장 — 주홍 종이가 재로 날리고 두 사람 폭의 길),
    # 망루의 로브(54장 — 무릎 위에 펼친 남색 로브의 원과 아홉 갈래), 은실 테(54장 — 지팡이에 감는 흐린 테 두 줄과 놋쇠 저울),
    # 장대 저울(60장 — 처마 밑 같은 높이의 보리 주머니 둘), 12장 카드(55장 — 양 끝이 빈 장대 너머 갈림길의 두 등),
    # 돌구유(56장 — 돌아온 고슈와 손목의 끈), 부엉이(57장 — 붓과 수첩을 든 유안 뒤 늙은 소나무의 부엉이), 따뜻한 돌(57장 — 먹 동그라미 안),
    # 틈(58장 — 비늘 벽과 비탈 사이에서 밑창째 굳은 남색 코트), 막간 ch59(바위목 양 끝의 등불 둘), ch60(반듯한 장대 아래 모인 사람들)
    {'name': 'm9_ch11', 'src': 53, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm9_mist', 'src': 52, 'zoom': 1.0, 'fy': 0.5},
    {'name': 'm9_robe', 'src': 54, 'zoom': 0.6, 'fx': 0.2, 'fy': 0.87, 'bright': 1.15},
    {'name': 'm9_ring', 'src': 54, 'zoom': 0.62, 'fx': 0.72, 'fy': 0.35, 'bright': 1.2},
    {'name': 'm9_scale', 'src': 60, 'zoom': 0.7, 'fy': 0.0},
    {'name': 'm9_ch12', 'src': 55, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm9_return', 'src': 56, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm9_owl', 'src': 57, 'zoom': 0.6, 'fx': 0.55, 'fy': 0.0},
    {'name': 'm9_stone', 'src': 57, 'zoom': 0.7, 'fx': 0.48, 'fy': 0.73},
    {'name': 'm9_gap', 'src': 58, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'int_ch59', 'src': 59, 'zoom': 1.0, 'fy': 0.85, 'bright': 1.2},
    {'name': 'int_ch60', 'src': 60, 'zoom': 1.0, 'fy': 0.5},
    # 13~14장 — 13장 카드(61장 곡물청 창고 앞 공터 전체), 갈라진 몽둥이(61장 — 공중의 위쪽 반과 「내리—」 하다 굳은 헤델·반쪽을 내려다보는
    # 인부), 둑길(62장 — 허리띠를 쥐고 버티는 바르트), 짐수레 뒤집기(63장 — 끌채를 밀어 올린 켈리), 14장 카드(64장 — 벽의 종이 셋과
    # 올려다보는 켈리), 장터 벽(64장 전체), 무릎(65장 — 이음매에서 튕겨 나가는 흰 반원 쇠판, 달밤이라 밝힌다), 그물(68장 — 그물 안에서
    # 지팡이를 세워 든 바르트), 칼등(68장 전체), 막간 ch66(값표 테두리에 적는 손), ch67(열람 도장)
    {'name': 'm10_ch13', 'src': 61, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm10_club', 'src': 61, 'zoom': 0.7, 'fx': 0.85, 'fy': 0.0},
    {'name': 'm10_dike', 'src': 62, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm10_cart', 'src': 63, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm10_ch14', 'src': 64, 'zoom': 0.62, 'fx': 0.52, 'fy': 0.0},
    {'name': 'm10_wall', 'src': 64, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm10_knee', 'src': 65, 'zoom': 1.0, 'fy': 0.3, 'bright': 1.2},
    {'name': 'm10_net', 'src': 68, 'zoom': 0.32, 'fx': 0.0, 'fy': 0.13},
    {'name': 'm10_blade', 'src': 68, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'int_ch66', 'src': 66, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'int_ch67', 'src': 67, 'zoom': 1.0, 'fy': 0.3},
    # 15~16장 — 15장 카드(69장 왼쪽 — 비, 다리목에 선 빛나는 흰 옷의 사람, 피란민), 판자 다리(69장 — 부서진 판자 다리, 가슴까지 물에 잠겨
    # 손을 든 켈리, 저쪽 둑의 횃불), 합류점(71장 — 배 위의 아이들, 키 큰 아이 사호, 잿빛 수염의 장교, 새 — 세로 그림이라 위쪽을 자른다),
    # 16장 카드(73장 위쪽 — 모래벌 위로 뜨는 해, 흙벽 위의 늑대, 뒤집힌 수레), 굴림(73장 — 진창에 엎드린 일행, 뒤집힌 수레들, 화덕 불),
    # 저울(74장 왼쪽 — 통 옆에 무릎 꿇고 작은 저울을 든 바르트, 들여다보는 철모의 쇠뇌병들), 물길(74장 — 물에 무릎 꿇은 린과 곁의 켈리,
    # 건너는 피란민), 버드나무 둑(76장 — 해 질 녘 불의 띠, 지팡이로 칼을 받는 켈리, 업힌 아이, 작은 짐승),
    # 막간 ch70(타르실 응접실의 문 둘), ch72(김 속의 쇠 — 계단), ch75(무릎 꿇은 쇠와 장대 — 세로 그림)
    {'name': 'm11_ch15', 'src': 69, 'zoom': 0.55, 'fx': 0.0, 'fy': 0.1},
    {'name': 'm11_bridge', 'src': 69, 'zoom': 0.75, 'fx': 0.55, 'fy': 0.8, 'bright': 1.15},
    {'name': 'm11_boats', 'src': 71, 'zoom': 1.0, 'fy': 0.17},
    {'name': 'm11_ch16', 'src': 73, 'zoom': 0.7, 'fx': 1.0, 'fy': 0.0},
    {'name': 'm11_gulim', 'src': 73, 'zoom': 1.0, 'fy': 0.55},
    {'name': 'm11_scale', 'src': 74, 'zoom': 0.6, 'fx': 0.0, 'fy': 0.55},
    {'name': 'm11_water', 'src': 74, 'zoom': 0.62, 'fx': 0.9, 'fy': 0.35},
    {'name': 'm11_fire', 'src': 76, 'zoom': 1.0, 'fy': 0.5},
    {'name': 'int_ch70', 'src': 70, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'int_ch72', 'src': 72, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'int_ch75', 'src': 75, 'zoom': 1.0, 'fy': 0.25},
    # M12 — 17장 카드(77장 해 질 녘 협곡 · 숯 동그라미), 문(77장 — 팔을 든 켈리), 헛간(78장 — 등불 하나와 누운 일곱),
    # 18장 카드(79장 밀밭), 하늘로 간 칼(79장 오른쪽 위), 두 줄(80장 — 칼을 든 비앙카와 켈리), 빗속 여울(81장),
    # 19장 카드(82장 — 뒤집힌 짐칸과 횃불), 그물(82장 오른쪽 — 그물 속 켈리), 막간 ch83(지도 위의 손),
    # 세 손(84장 안장 고개), 문을 닫는다(85장 — 문짝을 미는 손들), 해 질 녘 관문(85장 오른쪽 — 닭과 바깥 노을)
    {'name': 'm12_ch17', 'src': 77, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm12_door', 'src': 77, 'zoom': 0.6, 'fx': 0.45, 'fy': 0.1},
    {'name': 'm12_barn', 'src': 78, 'zoom': 1.0, 'fy': 0.35, 'bright': 1.2},
    {'name': 'm12_ch18', 'src': 79, 'zoom': 1.0, 'fy': 0.25},
    {'name': 'm12_sky', 'src': 79, 'zoom': 0.6, 'fx': 0.7, 'fy': 0.0},
    {'name': 'm12_duel', 'src': 80, 'zoom': 1.0, 'fy': 0.2},
    {'name': 'm12_ford', 'src': 81, 'zoom': 1.0, 'fy': 0.4, 'bright': 1.1},
    {'name': 'm12_ch19', 'src': 82, 'zoom': 1.0, 'fy': 0.2},
    {'name': 'm12_net', 'src': 82, 'zoom': 0.55, 'fx': 0.95, 'fy': 0.35},
    {'name': 'int_ch83', 'src': 83, 'zoom': 1.0, 'fy': 0.3},
    {'name': 'm12_hands', 'src': 84, 'zoom': 1.0, 'fy': 0.2},
    {'name': 'm12_gate', 'src': 85, 'zoom': 0.62, 'fx': 0.3, 'fy': 0.3},
    {'name': 'm12_dawn', 'src': 85, 'zoom': 0.55, 'fx': 1.0, 'fy': 0.45},
]


def crop_box(src_size, spec):
    sw, sh = src_size
    w = sw * spec.get('zoom', 1.0)
    h = w * SIZE[1] / SIZE[0]
    if h > sh:
        h = sh
        w = h * SIZE[0] / SIZE[1]
    x = (sw - w) * spec.get('fx', 0.5)
    y = (sh - h) * spec.get('fy', 0.5)
    return (round(x), round(y), round(x + w), round(y + h))


def convert(spec):
    src = Image.open(NOVEL_IMG / f"{spec['src']}.png").convert('RGB')
    im = src.crop(crop_box(src.size, spec)).resize(SIZE, Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
    im = ImageEnhance.Contrast(im).enhance(spec.get('contrast', 1.05))
    if 'bright' in spec:
        im = ImageEnhance.Brightness(im).enhance(spec['bright'])
    # 팔레트(P) 그대로 저장하면 RGB 저장의 3분의 1쯤 크기다.
    return im.quantize(colors=spec.get('colors', 48), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def build():
    if not NOVEL_IMG.exists():
        print(f'  (건너뜀) 원작 이미지 폴더 없음: {NOVEL_IMG}')
        return
    for spec in CUTS:
        save(convert(spec), IMG / 'cut' / f"{spec['name']}.png")


def preview(out):
    """모든 컷을 한 장에 — 대화창이 가리는 아래 띠를 어둡게 표시한다."""
    cols = 4
    tw, th = SIZE[0] // 2, SIZE[1] // 2
    rows = (len(CUTS) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * (th + 12)), (16, 16, 20))
    d = ImageDraw.Draw(sheet)
    for i, spec in enumerate(CUTS):
        im = convert(spec)
        shade = Image.new('RGBA', SIZE, (0, 0, 0, 0))
        ImageDraw.Draw(shade).rectangle((0, BOX_TOP, SIZE[0], SIZE[1]), fill=(0, 0, 40, 150))
        im = Image.alpha_composite(im.convert('RGBA'), shade).convert('RGB').resize((tw, th), Image.NEAREST)
        x, y = (i % cols) * tw, (i // cols) * (th + 12)
        sheet.paste(im, (x, y + 12))
        d.text((x + 3, y), f"{spec['name']} ({spec['src']})", fill=(255, 220, 0))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        preview(sys.argv[2])
    else:
        build()
