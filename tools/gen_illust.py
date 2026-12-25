"""원작 삽화(../물리법사켈리/img/N.png 또는 Title.png)를 게임용 도트 그림으로 변환한다.

방법: 자르기 → 목표 크기로 축소 → 흐림·밝기·대비 보정 → 색 수 제한(디더링 없음) → 선택적 왼쪽 어둡게.
전투 배경은 캐릭터가 묻히지 않도록 살짝 흐리고 어둡게 한다(Octopath의 배경 흐림처럼).
새 배경·컷을 추가하려면 ILLUSTRATIONS 에 한 줄을 더한다.
density 2(설계서 24.5) 면 크기 · 흐림 · 왼쪽 어둡게 폭을 두 배로 — 화면에는 같은 크기로 깔리고 원작 삽화의 결이 두 배로 남는다
(manifest 의 같은 키에 density 2). 색 수도 조금 늘린다.
"""
from PIL import Image, ImageEnhance, ImageFilter

from pixel import IMG, NOVEL_IMG, save

ILLUSTRATIONS = [
    {
        # 타이틀: 노을 아래 지팡이를 쥔 켈리(가운데 오른쪽)와 뒤따르는 일행(왼쪽), 멀리 군대(오른쪽).
        # 원본(1919×820)이 가로로 길어 왼쪽부터 16:9로 자른다. 일행 위에 제목·메뉴를 두므로 왼쪽을 어둡게 한다.
        'src': 'Title', 'box': (0, 0, 1458, 820), 'size': (480, 270), 'colors': 48, 'density': 2,
        'contrast': 1.05, 'left_shade': (210, 0.5),
        'out': 'title/title_bg.png',
    },
    {
        # 전투 배경: 로엔 밀밭 (들개 무리). 왼쪽 아래 작은 인물은 잘라낸다.
        'src': 22, 'box': (300, 80, 1536, 775), 'size': (480, 270), 'colors': 32, 'density': 2,
        'blur': 1.0, 'brightness': 0.8, 'contrast': 1.05,
        'out': 'bg/field.png',
    },
    {
        # 마을 배경: 타르실 거리. 줄 선 사람들이 가득하므로 오른쪽 위 지붕·깃발·탑만 잘라 흐리게 쓴다.
        'src': 17, 'box': (860, 0, 1312, 254), 'size': (480, 270), 'colors': 32,
        'blur': 1.2, 'brightness': 0.75, 'contrast': 1.05,
        'out': 'town/tarsil.png',
    },
    {
        # 전투 배경: 어두운 숲 (늑대·홀림불). 왼쪽 일행과 아래쪽 웅크린 인물을 빼고 가운데 나무줄기만.
        'src': 42, 'box': (560, 0, 1280, 405), 'size': (480, 270), 'colors': 32, 'density': 2,
        'blur': 1.0, 'brightness': 0.85, 'contrast': 1.05,
        'out': 'bg/forest.png',
    },
    {
        # 전투 배경: 실뱅 늪. 원본은 세 사람이 화면을 채워, 사람이 없는 오른쪽 아래 물웅덩이·풀만 쓴다(지평선 없음).
        'src': 34, 'box': (870, 761, 1448, 1086), 'size': (480, 270), 'colors': 32, 'density': 2,
        'blur': 1.0, 'brightness': 0.8, 'contrast': 1.05,
        'out': 'bg/swamp.png',
    },
    {
        # 전투 배경: 말뚝 박힌 여울. 건너편 군대와 앞쪽 인물을 빼고 강물과 말뚝만.
        'src': 50, 'box': (545, 285, 1009, 546), 'size': (480, 270), 'colors': 32, 'density': 2,
        'blur': 1.0, 'brightness': 0.8, 'contrast': 1.05,
        'out': 'bg/ford.png',
    },
]


def cover_box(src_size, target_size):
    """목표 비율에 맞게 가운데를 잘라내는 상자."""
    sw, sh = src_size
    tw, th = target_size
    if sw / sh > tw / th:
        w = round(sh * tw / th)
        return ((sw - w) // 2, 0, (sw - w) // 2 + w, sh)
    h = round(sw * th / tw)
    return (0, (sh - h) // 2, sw, (sh - h) // 2 + h)


def shade_left(img, width, strength):
    """왼쪽 width 픽셀을 strength 배 밝기에서 시작해 점점 원래 밝기로 되돌린다(글자 가독성)."""
    px = img.load()
    for x in range(min(width, img.width)):
        k = strength + (1 - strength) * (x / width)
        for y in range(img.height):
            r, g, b = px[x, y]
            px[x, y] = (int(r * k), int(g * k), int(b * k))
    return img


def convert(spec):
    src = Image.open(NOVEL_IMG / f"{spec['src']}.png").convert('RGB')
    box = spec['box'] or cover_box(src.size, spec['size'])
    k = spec.get('density', 1)
    im = src.crop(box).resize((spec['size'][0] * k, spec['size'][1] * k), Image.LANCZOS)
    if spec.get('blur'):
        im = im.filter(ImageFilter.GaussianBlur(spec['blur'] * k))
    im = ImageEnhance.Brightness(im).enhance(spec.get('brightness', 1.0))
    im = ImageEnhance.Contrast(im).enhance(spec.get('contrast', 1.0))
    if 'left_shade' in spec:
        width, strength = spec['left_shade']
        im = shade_left(im, width * k, strength)
    colors = spec['colors'] if k == 1 else round(spec['colors'] * 1.5)
    im = im.quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                     dither=Image.Dither.NONE).convert('RGB')
    save(im, IMG / spec['out'])


def build():
    if not NOVEL_IMG.exists():
        print(f'  (건너뜀) 원작 이미지 폴더 없음: {NOVEL_IMG}')
        return
    for spec in ILLUSTRATIONS:
        convert(spec)


if __name__ == '__main__':
    build()
