"""2배 그림(설계서 24): 인물(동료 · 적 · 요괴 · 지킬 것)은 설계 1칸을 그림 2×2칸으로 그린다.

img/manifest.json 에서 density 가 2 인 항목은 그림 칸 크기가 frameWidth · frameHeight 의 2배다(목록의 칸 크기는 설계 크기 그대로).
아직 2배로 새로 그리지 않은 그림은 upscale() 이 Scale2x(EPX)로 키운다 — 계단진 대각선만 매끈해지고 디테일은 그대로다.
2배로 새로 그린 그림(gen_hd.py)은 처음부터 2배로 저장되므로 건드리지 않는다(그림 높이로 이미 2배인지 알아본다).
build_assets.py 가 모든 스프라이트를 그린 다음, 동작 칸(gen_anims)을 덧붙이기 전에 돌린다.
"""
import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel import IMG, save, strip  # noqa: E402


def manifest():
    return json.loads((IMG / 'manifest.json').read_text(encoding='utf-8'))


def scale2x(im):
    """Scale2x(EPX): 한 칸을 2×2로 — 이웃이 같은 색으로 꺾이는 모서리만 그 색으로 채워 대각선을 매끈하게 한다(새 색은 만들지 않는다)."""
    w, h = im.size
    p = im.load()
    out = Image.new('RGBA', (w * 2, h * 2))
    o = out.load()

    def g(x, y):
        return p[min(max(x, 0), w - 1), min(max(y, 0), h - 1)]

    for y in range(h):
        for x in range(w):
            c, up, right, left, down = p[x, y], g(x, y - 1), g(x + 1, y), g(x - 1, y), g(x, y + 1)
            o[2 * x, 2 * y] = up if left == up and left != down and up != right else c
            o[2 * x + 1, 2 * y] = right if up == right and up != left and right != down else c
            o[2 * x, 2 * y + 1] = left if down == left and down != right and left != up else c
            o[2 * x + 1, 2 * y + 1] = down if right == down and right != up and down != left else c
    return out


def upscale():
    """density 2 인데 아직 1배인 시트를 칸마다 Scale2x 로 키운다(칸 경계 너머로 번지지 않게 칸을 잘라서)."""
    done = set()
    for key, e in manifest()['images'].items():
        d = e.get('density', 1)
        if d == 1 or not e.get('frameWidth'):
            continue
        if d != 2:
            raise ValueError(f'{key}: 밀도 {d} 는 아직 자동으로 키우지 못한다')
        path = IMG / e['file']
        if path in done or not path.exists():
            continue
        done.add(path)
        fw, fh = e['frameWidth'], e['frameHeight']
        sheet = Image.open(path).convert('RGBA')
        if sheet.height == fh * d:
            continue
        if sheet.height != fh:
            raise ValueError(f'{key}: 그림 높이 {sheet.height} 가 칸 {fh} · {fh * d} 어느 쪽도 아니다')
        frames = [scale2x(sheet.crop((i * fw, 0, (i + 1) * fw, fh))) for i in range(sheet.width // fw)]
        save(strip(frames), path)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    upscale()
