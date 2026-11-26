"""도트 그래픽 공용 도구: 경로, 공용 팔레트, 문자 격자 → 이미지, 저장."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / 'img'
PUBLIC = ROOT / 'code' / 'public'
NOVEL_IMG = ROOT.parent / '물리법사켈리' / 'img'

# 원작 10_외형설정.md 의 전속 색을 따른다. 문자 하나 = 색 하나, '.' = 투명.
PALETTE = {
    '.': None,
    'O': (26, 20, 32),      # 외곽선
    'H': (59, 42, 34),      # 켈리 머리 (짙은 갈색)
    'h': (92, 66, 50),      # 머리 하이라이트
    'S': (234, 200, 176),   # 피부
    's': (196, 156, 134),   # 피부 그늘
    'u': (150, 112, 112),   # 눈 밑 그늘
    'E': (52, 70, 62),      # 눈 (회녹색)
    'N': (36, 50, 92),      # 남색 로브
    'n': (24, 32, 62),      # 남색 그늘
    'L': (58, 76, 128),     # 남색 밝은 면
    'W': (232, 230, 220),   # 흰 띠
    'M': (184, 194, 208),   # 은색 문장
    'G': (128, 126, 120),   # 회색 내의
    't': (110, 96, 82),     # 아이언우드 지팡이
    'B': (78, 54, 40),      # 장화
    'b': (110, 80, 58),     # 장화 밝은 면
    'g': (104, 96, 84),     # 각반
    'A': (122, 78, 44),     # 바르트 가죽 앞치마
    'a': (88, 56, 32),      # 앞치마 그늘
    'R': (160, 150, 140),   # 바르트 희끗한 머리
    'r': (120, 110, 104),   # 수염
    'C': (176, 140, 60),    # 황동
    'V': (120, 200, 190),   # 시약병 (청록)
    'v': (200, 120, 160),   # 시약병 (분홍)
    'K': (140, 120, 104),   # 각질·혹
    'P': (96, 84, 70),      # 바지
    'k': (128, 104, 80),    # 들개 털
    'd': (86, 68, 54),      # 들개 털 그늘
    'l': (168, 146, 112),   # 들개 털 밝은 면
    'q': (104, 92, 76),     # 도적 옷
    'Q': (70, 62, 52),      # 도적 옷 그늘
    'w': (128, 94, 60),     # 나무 (몽둥이·수레)
    'i': (92, 98, 108),     # 쇠
    'I': (60, 64, 74),      # 쇠 그늘
    'j': (146, 152, 162),   # 쇠 밝은 면
    'z': (206, 204, 192),   # 쇠뇌 살
    # ── M2: 니카·오벨·린·고슈, 늑대·탈영병·홀림불, 오벨의 요괴 (gen_m2.py) ──
    'D': (40, 36, 50),      # 니카 검은 망토
    'X': (70, 64, 88),      # 검은 천·검은 머리 밝은 면
    'p': (106, 58, 124),    # 니카 자주 안감
    'e': (228, 216, 214),   # 창백한 피부
    'f': (86, 86, 94),      # 찬 회색 그늘 (오벨 코트·늑대·요괴)
    'y': (168, 110, 68),    # 린 밝은 밤색 머리
    'x': (172, 212, 150),   # 연두
    'm': (118, 164, 112),   # 연두 그늘
    'T': (146, 196, 232),   # 하늘색
    'U': (96, 142, 194),    # 하늘색 그늘
    'F': (106, 132, 66),    # 이끼 녹색
    'J': (70, 88, 56),      # 짙은 녹색 (탈영병 군복)
    '2': (46, 58, 40),      # 짙은 녹색 그늘
    'Y': (126, 68, 62),     # 잿빛 붉은 로브
    'c': (86, 46, 46),      # 로브 그늘
    'Z': (206, 60, 52),     # 붉은 눈·핏줄·흉터
    'o': (250, 160, 56),    # 주황 불빛
    '1': (255, 238, 164),   # 불빛 심지
    '3': (30, 78, 90),      # 홀림불 테두리
    '4': (62, 158, 152),    # 홀림불
    '5': (216, 252, 240),   # 홀림불 심지
    '6': (128, 70, 46),     # 녹 (외골격 이음매)
    '7': (42, 46, 58),      # 짙은 쇠 (외골격 그늘)
}

SILVER = (184, 194, 208)
SILVER_HI = (232, 236, 242)
NAVY = (31, 42, 74)
BG = (13, 15, 26)


def grid_to_image(rows, name, palette=PALETTE):
    """문자 격자를 이미지로. 줄 길이가 달라도 되며, 짧은 줄은 오른쪽을 투명으로 채운다."""
    width = max(len(r) for r in rows)
    img = Image.new('RGBA', (width, len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch not in palette:
                raise ValueError(f'{name}: {y}번째 줄에 팔레트에 없는 문자 {ch!r}')
            color = palette[ch]
            if color:
                img.putpixel((x, y), color + (255,))
    return img


def recolor(img, mapping):
    """팔레트 바꿔 칠하기: {원래 색: 새 색}. 같은 그림으로 다른 적을 만든다."""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a and (r, g, b) in mapping:
                px[x, y] = mapping[(r, g, b)] + (a,)
    return out


def breathe(sprite, legs_from):
    """윗몸(legs_from 줄 위)을 1픽셀 내려 숨 쉬는 프레임을 만든다. 다리는 그대로."""
    out = Image.new('RGBA', sprite.size, (0, 0, 0, 0))
    out.alpha_composite(sprite.crop((0, legs_from, sprite.width, sprite.height)), (0, legs_from))
    out.alpha_composite(sprite.crop((0, 0, sprite.width, legs_from)), (0, 1))
    return out


def pad_to(img, w, h, anchor='bottom'):
    """스프라이트를 w×h 칸 안에 놓는다. 기본은 가로 가운데·발 바닥 맞춤."""
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    x = (w - img.width) // 2
    y = h - img.height if anchor == 'bottom' else (h - img.height) // 2
    out.alpha_composite(img, (x, y))
    return out


def strip(frames):
    """프레임들을 가로 한 줄 스프라이트 시트로 잇는다."""
    w, h = frames[0].size
    sheet = Image.new('RGBA', (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.alpha_composite(f, (i * w, 0))
    return sheet


def save(img, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    print(f'  {path.relative_to(ROOT)}  {img.width}x{img.height}')
