"""전투 동작 프레임: 동료·적의 전투 시트(대기 2칸)에 동작 4칸을 덧붙여 6칸으로 만든다.

칸 순서: 0·1 대기 · 2 공격(치는 쪽으로 몸을 숙이고 휘두른 자국) · 3 술법(몸이 떠오르며 빛 테두리) ·
4 피격(뒤로 젖혀지며 붉은 기) · 5 쓰러짐(옆으로 눕는다 — 칸에 안 들어가면 주저앉는다).
대기 그림(0칸)에서 만들므로, 대기 그림을 고치면 이 단계만 다시 돌리면 된다(build_assets.py 가 스프라이트 다음에 돌린다).
동료는 왼쪽(적 쪽)을 보고, 적은 오른쪽을 본다. 이미 6칸이면 앞 2칸만 읽어 다시 만든다.
"""
import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel import IMG, recolor, save, strip  # noqa: E402

SWING = (255, 244, 214)
AURA = (170, 214, 255)
HURT = (255, 110, 100)
FOLDERS = {'party': -1, 'enemy': 1}

# 다른 옷: 대기 그림의 색만 바꿔 새 시트를 만든다(동작 칸은 그다음에 덧붙인다).
# 켈리 — 에필로그에서 난민이 정해 준 값: 짝이 안 맞는 옷(갈색 외투·붉은 소맷단·황토 덧댄 조각·녹색 속옷). 원작 10_외형설정 「옷을 얻는 날」.
FREE_CLOTHES = {
    (36, 50, 92): (128, 96, 62),
    (24, 32, 62): (92, 68, 44),
    (58, 76, 128): (156, 122, 84),
    (232, 230, 220): (168, 72, 60),
    (184, 194, 208): (196, 166, 92),
    (128, 126, 120): (104, 124, 86),
}
VARIANTS = [('party/kelly_battle.png', 'party/kelly_free_battle.png', 32, 32, FREE_CLOTHES)]


def make_variants():
    for src, dst, fw, fh, mapping in VARIANTS:
        path = IMG / src
        if path.exists():
            save(strip([recolor(f, mapping) for f in frames_of(path, fw, fh)]), IMG / dst)


def frames_of(path, fw, fh):
    sheet = Image.open(path).convert('RGBA')
    return [sheet.crop((i * fw, 0, (i + 1) * fw, fh)) for i in range(min(2, sheet.width // fw))]


def lean(f, dx):
    """위쪽일수록 dx 만큼 옆으로 민다(발은 그대로)."""
    box = f.getbbox()
    if not box:
        return f.copy()
    top, bottom = box[1], box[3]
    out = Image.new('RGBA', f.size, (0, 0, 0, 0))
    for y in range(f.height):
        t = (y - top) / max(1, bottom - top)
        shift = round(dx * max(0.0, 1 - t / 0.75)) if top <= y < bottom else 0
        out.alpha_composite(f.crop((0, y, f.width, y + 1)), (shift, y))
    return out


def silhouette_edge(f, color, alpha):
    """그림 둘레 바깥 한 칸에 색을 두른다."""
    out = Image.new('RGBA', f.size, (0, 0, 0, 0))
    src = f.load()
    dst = out.load()
    for y in range(f.height):
        for x in range(f.width):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < f.width and 0 <= ny < f.height and src[nx, ny][3]:
                    dst[x, y] = color + (alpha,)
                    break
    return out


def tint(f, color, k):
    out = f.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (round(r + (color[0] - r) * k), round(g + (color[1] - g) * k), round(b + (color[2] - b) * k), a)
    return out


def darken(f, k):
    return tint(f, (0, 0, 0), 1 - k)


def attack(f, face):
    out = lean(f, 2 * face)
    box = out.getbbox()
    if not box:
        return out
    # 휘두른 자국: 앞쪽 가장자리 바깥으로 짧은 빛줄기 세 줄
    px = out.load()
    h = box[3] - box[1]
    for i, frac in enumerate((0.3, 0.42, 0.54)):
        y = box[1] + round(h * frac)
        row = [x for x in range(out.width) if px[x, y][3]]
        if not row:
            continue
        edge = row[0] if face < 0 else row[-1]
        for k in range(1, 4 - i % 2):
            x = edge + face * (k + 1)
            if 0 <= x < out.width:
                px[x, y] = SWING + (220 - k * 50,)
    return out


def cast(f):
    lifted = Image.new('RGBA', f.size, (0, 0, 0, 0))
    lifted.alpha_composite(f, (0, -1))
    out = silhouette_edge(lifted, AURA, 200)
    out.alpha_composite(tint(lifted, AURA, 0.12))
    return out


def hit(f, face):
    return tint(lean(f, -2 * face), HURT, 0.22)


def knocked_out(f, face, lie=False):
    box = f.getbbox()
    out = Image.new('RGBA', f.size, (0, 0, 0, 0))
    if not box:
        return out
    body = f.crop(box)
    # 사람처럼 세로로 긴 그림은 머리가 적과 반대쪽으로 가게 눕힌다(lie 면 칼을 앞으로 뻗어 옆으로 긴 사람도)
    lying = body.rotate(-90 if face < 0 else 90, expand=True)
    if (body.height > body.width or lie) and lying.width <= f.width and lying.height <= f.height:
        out.alpha_composite(darken(lying, 0.8), ((f.width - lying.width) // 2, f.height - lying.height))
        return out
    # 짐승처럼 옆으로 긴 그림은 납작하게 주저앉힌다
    squat = body.resize((body.width, max(1, round(body.height * 0.55))), Image.NEAREST)
    out.alpha_composite(darken(squat, 0.8), (box[0], f.height - squat.height))
    return out


# 칼을 앞으로 길게 뻗어 그림이 옆으로 긴 사람: 쓰러짐 칸에서 주저앉히지 않고 눕힌다(img/ 기준 경로).
LIE_DOWN = ('enemy/wieg.png', 'enemy/dock_blade.png', 'enemy/dock_boss.png', 'enemy/inspector.png', 'enemy/han_noma.png', 'enemy/bianca.png')


def extend(path, fw, fh, face):
    frames = frames_of(path, fw, fh)
    if len(frames) < 2:
        return False
    base = frames[0]
    lie = Path(path).relative_to(IMG).as_posix() in LIE_DOWN
    sheet = strip(frames[:2] + [attack(base, face), cast(base), hit(base, face), knocked_out(base, face, lie)])
    save(sheet, path)
    return True


# 마을 거리에서 걷는 동료(전투 시트 대기 그림에서 만든다). 짐승 모습·손님(가브릴·호른 가르)은 걷지 않는다.
NO_WALK = ('gavril', 'gosh_wolf', 'gosh_egret', 'horn')


def stride(f, s):
    """다리(그림 아래 6줄)를 가운데에서 갈라 앞뒤로 s 칸씩 벌린다(s < 0 이면 엇갈린다)."""
    box = f.getbbox()
    out = f.copy()
    if not box:
        return out
    cx = (box[0] + box[2]) // 2
    legs_top = box[3] - 6
    out.paste((0, 0, 0, 0), (0, legs_top, f.width, f.height))
    for y in range(legs_top, f.height):
        left = f.crop((0, y, cx, y + 1))
        right = f.crop((cx, y, f.width, y + 1))
        out.paste(left, (-s, y), left)
        out.paste(right, (cx + s, y), right)
    return out


def bob(f, dy):
    """몸(다리 위)만 dy 칸 들어 올린다."""
    box = f.getbbox()
    if not box:
        return f.copy()
    legs_top = box[3] - 6
    out = Image.new('RGBA', f.size, (0, 0, 0, 0))
    body = f.crop((0, 0, f.width, legs_top))
    legs = f.crop((0, legs_top, f.width, f.height))
    out.paste(legs, (0, legs_top), legs)
    out.paste(body, (0, -dy), body)
    return out


def walk_sheets():
    """걷기 4칸: 디딤(다리 벌림) · 지나감(몸 1칸 위) · 반대 디딤 · 지나감. party/<id>_walk.png — 왼쪽을 본다."""
    for src in sorted((IMG / 'party').glob('*_battle.png')):
        name = src.stem[: -len('_battle')]
        if name in NO_WALK:
            continue
        base = frames_of(src, 32, 32)[0]
        save(strip([stride(base, 1), bob(base, 1), stride(base, -1), bob(base, 1)]), IMG / 'party' / f'{name}_walk.png')


def targets():
    manifest = json.loads((IMG / 'manifest.json').read_text(encoding='utf-8'))
    for key, entry in manifest['images'].items():
        folder = entry['file'].split('/')[0]
        if folder not in FOLDERS or not entry.get('frameWidth'):
            continue
        if folder == 'party' and not entry['file'].endswith('_battle.png'):
            continue
        yield IMG / entry['file'], entry['frameWidth'], entry['frameHeight'], FOLDERS[folder]


def build():
    make_variants()
    for path, fw, fh, face in targets():
        if path.exists():
            extend(path, fw, fh, face)
    walk_sheets()


def preview(out, scale=3):
    rows = []
    for path, fw, fh, face in targets():
        if path.exists():
            rows.append(Image.open(path).convert('RGBA'))
    width = max(r.width for r in rows) * scale
    height = sum(r.height * scale + 4 for r in rows)
    board = Image.new('RGBA', (width, height), (60, 66, 84, 255))
    y = 0
    for r in rows:
        board.alpha_composite(r.resize((r.width * scale, r.height * scale), Image.NEAREST), (0, y))
        y += r.height * scale + 4
    board.save(out)
    print(out, board.size)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        preview(sys.argv[2])
    else:
        build()
