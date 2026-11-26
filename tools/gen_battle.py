"""전투 그림: 동료 옆모습(왼쪽을 봄), 적(오른쪽을 봄), 적 종류 아이콘, 버팀 다이아몬드, 대상 화살표.

모두 임시 도트다. 더 좋은 그림이 생기면 같은 이름·크기로 덮어쓰면 된다(img/manifest.json 참고).
"""
from PIL import Image

from pixel import IMG, PALETTE, breathe, grid_to_image, pad_to, recolor, save, strip

# ───────── 동료 (왼쪽을 본다) ─────────

KELLY_SIDE = [
    "",
    ".........OOOOOO",
    ".......OOHHHHHHOO",
    "......OHHHHHHhHHHO",
    "..OO.OHHHHHHHHhHHHO",
    "..OtOOHSHHSHHHHHHHO",
    "..OtOOSSSSSSHHHHHHO",
    "..OtOOSESSESHHHHHHO",
    "..OtOOSuSSuSsHHHHHO",
    "..OtO.OSSSSsHHHHHHO",
    "..OtO.OSSSssHHHHHO",
    "..OtO..OOsssOHHHO",
    "..OtO...OsssONNO",
    "..OtO..ONNGGNNNNO",
    "..OtO.ONNNNNNNNNNO",
    "..OtOONNNMMNNNNNnNO",
    "..OtONNNMnnMNNNNnNO",
    "..OtONNNNMMNNNNNnNO",
    "..OtONLNNNNNNNNNnNO",
    "..OWWWNNNNNNNNNNnNO",
    "..OSSSONNNNNNNNNnNO",
    "..OSSSONNNNNNNNNnNO",
    "..OtO.ONNNNNNNNNnNO",
    "..OtO.OnNNNLNNNNnNO",
    "..OtO.OnNNNLNNNNNnNO",
    "..OtO.OnNNNNNNNNNnNO",
    "..OtO.OWWWWWWWWWWWWO",
    "..OtO..OggO...OggO",
    "..OtO..OggO...OggO",
    "..OtO..OggO...OggO",
    "..OtO.OBbBO..OBbBO",
    "..OOO.OOOOO..OOOOO",
]

BART_SIDE = [
    "",
    "..........OOOOOO",
    "........OORRRRRROO",
    ".......ORRSSSSSSRRO",
    ".......OSSSSSSSSSSO",
    ".......OSESSESSSSSO",
    ".......OSSSSSSSSSSO",
    ".......OrSssSSrSSSO",
    ".......OrrrrrrrrKsO",
    "........OOrrrrrrOO",
    "......OOOsKssssssOOO",
    "....OOSSSAAAAAAAASSSOO",
    "...OSSSSAAAAAAAAAASSSSO",
    "...OSKSSAAAaAAaAAASSSSO",
    "...OSSSSAAAAAAAAAASSKSO",
    "...OSSSOAAAAAAAAAAOSSSO",
    "...OSSSOAAAAAAAAAAOSSSO",
    "...OSSSOAAAAAAAAAAOSSSO",
    "...OSSSOOCOCOCOCOCOSSSO",
    "...OSSSOVOvOVOvOVOOSSSO",
    "....OOOOVOvOVOvOVOOOOO",
    ".......OAAAAAAAAAAO",
    ".......OAAAAaaAAAAO",
    ".......OPPPPOOPPPPO",
    ".......OPPPPOOPPPPO",
    ".......OPPPO..OPPPO",
    "......OBBbBO..OBbBBO",
    "......OOOOOO..OOOOOO",
]

# ───────── 적 (오른쪽을 본다) ─────────

DOG = [
    "",
    ".................OO",
    "................OkdO",
    "...............OkkkkOO",
    "..............OkkEkkkkO",
    ".O............OkkkkkkkkO",
    "OkO..........OkkkkkdWWO",
    ".OkOOOOOOOOOOkkkkkkOOO",
    "..OkkkkkkkkkkkkkkkkO",
    "..OkklkkkkkkkklkkkkO",
    "..OkkkkkkkkkkkkkkkdO",
    "...OddkkkkkkkkkddO",
    "...OkO.OkO...OkO.OkO",
    "...OkO.OkO...OkO.OkO",
    "...OdO.OdO...OdO.OdO",
    "...OOO.OOO...OOO.OOO",
]

BANDIT = [
    "",
    "........OOOOO",
    ".......OqqqqqO",
    "......OqqqqqqqO",
    "......OqQSSSSSO",
    "......OqSSSSESO",
    "......OqSSSSSSO......w",
    ".......OQSSssO.......ww",
    "........OOssOO......ww",
    "......OOqqqqqqOO....w",
    ".....OqqqqqqqqqqO..ww",
    "....OQqqqqqqqqqqqO.w",
    "....OQqqqqqqqqqqqOww",
    "....OQqqqqqqqqqOSSw",
    "....OQqqqqqqqqqqO",
    "....OQqqqqqqqqqqO",
    "....OBBBBBBBBBBBO",
    "....OPPPPPPPPPPPO",
    ".....OPPPPPPPPPO",
    ".....OPPPO.OPPPO",
    ".....OPPPO.OPPPO",
    ".....OPPPO.OPPPO",
    ".....OBBBO.OBBBO",
    ".....OBBBBOOBBBBO",
    ".....OOOOOOOOOOOO",
]

CART = [
    "......................OO",
    "......................OwO",
    ".....................OwwO",
    "..OOOOOOOOOOOOOOOOOOOOwwO",
    ".OjjjjjjjjjjjjjjjjjjjjOwwzzzzzzO",
    ".OiiiiiiiiiiiiiiiiiiiiOwwOOOOOOO",
    ".OiMiiiiiiMiiiiiiiMiiiOwwO",
    ".OiiiiiiiiiiiiiiiiiiiiOwO",
    ".OIIIIIIIIIIIIIIIIIIIIOO",
    ".OwwwwwwwwwwwwwwwwwwwwO",
    ".OOOOOOOOOOOOOOOOOOOOOO",
    "..OIIIO.........OIIIO",
    ".OIjjIIO.......OIjjIIO",
    ".OIjMjIO.......OIjMjIO",
    ".OIIjIIO.......OIIjIIO",
    "..OIIIO.........OIIIO",
    "...OOO...........OOO",
]

C = PALETTE
LEADER_COLORS = {C['k']: (112, 112, 120), C['d']: (70, 70, 80), C['l']: (170, 170, 178), C['E']: (200, 60, 50)}
BOSS_COLORS = {C['q']: (112, 40, 36), C['Q']: (74, 26, 24), C['E']: C['O']}

# ───────── UI ─────────

KIND_ICONS = [  # 무장, 술사, 짐승, 요괴, 쇠틀 (data/kinds.json 의 icon 순서)
    ((222, 202, 160), [
        "......#.",
        ".....#..",
        "....#...",
        ".#.#....",
        "..#.....",
        ".#.#....",
        "#.......",
        "........",
    ]),
    ((186, 164, 244), [
        "...#....",
        "...#....",
        "#######.",
        ".#####..",
        "..###...",
        ".##.##..",
        "#.....#.",
        "........",
    ]),
    ((222, 144, 92), [
        "..#.#.#.",
        ".#.#.#..",
        ".#.#.#..",
        "#.#.#...",
        "#.#.#...",
        "#.#.#...",
        "........",
        "........",
    ]),
    ((140, 224, 184), [
        "........",
        "..###...",
        ".#...#..",
        "#..#..#.",
        ".#...#..",
        "..###...",
        "........",
        "........",
    ]),
    ((168, 178, 196), [
        ".#.#.#..",
        ".#####..",
        "###.###.",
        "##...##.",
        "###.###.",
        ".#####..",
        ".#.#.#..",
        "........",
    ]),
]

CURSOR = [
    "#######",
    ".#####.",
    "..###..",
    "...#...",
]


def mono(rows, color):
    return grid_to_image(rows, 'icon', palette={'.': None, '#': color})


def two_frames(rows, name, w, h, legs_from, colors=None):
    base = grid_to_image(rows, name)
    if colors:
        base = recolor(base, colors)
    return strip([pad_to(f, w, h) for f in (base, breathe(base, legs_from))])


def build():
    save(two_frames(KELLY_SIDE, 'kelly_side', 32, 32, 27), IMG / 'party' / 'kelly_battle.png')
    save(two_frames(BART_SIDE, 'bart_side', 32, 32, 23), IMG / 'party' / 'bart_battle.png')

    save(two_frames(DOG, 'dog', 32, 20, 12), IMG / 'enemy' / 'wild_dog.png')
    save(two_frames(DOG, 'dog_leader', 32, 20, 12, LEADER_COLORS), IMG / 'enemy' / 'dog_leader.png')
    save(two_frames(BANDIT, 'bandit', 32, 32, 17), IMG / 'enemy' / 'ruin_bandit.png')
    save(two_frames(BANDIT, 'bandit_boss', 32, 32, 17, BOSS_COLORS), IMG / 'enemy' / 'bandit_boss.png')
    save(two_frames(CART, 'cart', 40, 24, 8), IMG / 'enemy' / 'crossbow_cart.png')

    save(strip([pad_to(mono(rows, color), 8, 8) for color, rows in KIND_ICONS]), IMG / 'ui' / 'kind_icons.png')
    save(mono(CURSOR, (232, 185, 95)), IMG / 'ui' / 'cursor.png')

    preview = Image.new('RGBA', (200, 40), (30, 34, 50, 255))
    x = 2
    for name in ('party/kelly_battle', 'party/bart_battle', 'enemy/wild_dog', 'enemy/dog_leader',
                 'enemy/ruin_bandit', 'enemy/bandit_boss', 'enemy/crossbow_cart'):
        sheet = Image.open(IMG / f'{name}.png')
        frame = sheet.crop((0, 0, sheet.width // 2, sheet.height))
        preview.alpha_composite(frame, (x, 40 - frame.height - 2))
        x += frame.width - 4
    preview.resize((preview.width * 4, preview.height * 4), Image.NEAREST).save(IMG / 'concept' / 'battle_sprites_x4.png')


if __name__ == '__main__':
    build()
