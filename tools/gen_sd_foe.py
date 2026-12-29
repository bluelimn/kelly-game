"""적 · 손님 · 짐승 2배 그림 — 정면 · 큰 얼굴(설계서 24.7, 일행과 같은 약 2.5등신).

gen_hd 의 그림 함수를 그대로 돌리되 그림판을 Track 으로 바꿔 끼운다. 다 그린 뒤 그림을 뽑을 때(`image`):
  사람 — 머리 격자(*_HEAD)가 칠한 칸을 지우고, 목 아래 몸에서 줄을 뺀다(바로 위 줄과 가장 비슷한 줄부터 — 발은 바닥에 그대로,
         위의 것(창끝 · 쇠뇌)은 함께 내려온다). 그 자리에 정면 큰 머리(`head`)를 얹는다. 머리 모양(쓰개 · 머리카락 · 수염)은
         원래 머리 격자에서 정한다(`STYLES`) — 같은 격자를 쓰던 적은 같은 머리, 색은 그 적의 팔레트.
  짐승 — 다리 줄을 몇 줄 빼고, 눈을 크게(빛점 하나).
그림 함수 안의 뒷손질(색 바꾸기 · 숨 · 둘째 칸 · 점 찍기)은 새 그림 위에서 그대로 돈다. 요괴 · 수레 · 지킬 것 · 떼는 그대로.

    python tools/gen_sd_foe.py                 # 저장(gen_hd 다음에)
    python tools/gen_sd_foe.py preview x.png   # 원래 · 새로 나란히
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_hd  # noqa: E402
import pixel  # noqa: E402
from gen_hd import Canvas  # noqa: E402
from gen_sd import face  # noqa: E402
from pixel import IMG, save, strip  # noqa: E402


def darker(c, k=0.72):
    return tuple(max(0, round(v * k)) for v in c)


def lighter(c, k=1.28):
    return tuple(min(255, round(v * k + 8)) for v in c)


# ───────── 머리 모양: 원래 머리 격자 → 정면 머리 ─────────
# hair/gear/beard: 모양, *c: (바탕, 그늘, 빛) — 그 적 팔레트의 글자(같은 글자면 그늘 · 빛을 만든다)

STYLES = {
    'BALD_HEAD': dict(hair='bald', beard='stubble', beardc='b'),
    'GAP_HEAD': dict(hair='bald', beard='stubble', beardc='b', mouth='gap'),
    'BANDIT_HEAD': dict(gear='hood', gearc=('q', 'Q', 'r'), beard='stubble', beardc='b', hairc=('b', 'b', 'b')),
    'MAGE_HEAD': dict(gear='hood', gearc=('H', 'q', 'J'), hairc=('h', 'h', 'h')),
    'BAND_HEAD': dict(hair='short', hairc=('h', 'h', 'H'), gear='band', gearc=('r', 'r', 'r'), beard='chin', beardc='b'),
    'BEARD_HEAD': dict(hair='short', hairc=('A', 'a', 'J'), beard='full', beardc='B', eye='e', eyes='small', brows='flat'),
    'BIANCA_HEAD': dict(hair='long_tail', hairc=('h', 'h', 'H')),
    'BOAT_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='straw', gearc=('Y', 'y', 'Y'), beard='full', beardc='b', drop=('STRAW_HAT',)),
    'CAPTAIN_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='tall_cap', gearc=('I', 'i', 'j'), trim='M', beard='mustache', beardc='h'),
    'CAP_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='cap', gearc=('I', 'i', 'j')),
    'CONVOY_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='tall_cap', gearc=('I', 'i', 'j'), badge='K'),
    'GAUNT_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='garrison', gearc=('I', 'i', 'j'), cheeks=True),
    'GRIN_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='cap', gearc=('I', 'i', 'j'), beard='stubble', beardc='b', mouth='grin'),
    'HAIR_HEAD': dict(hair='short', hairc=('h', 'h', 'H')),
    'HAT_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='hat', gearc=('A', 'a', 'A'), beard='stubble', beardc='b'),
    'HELMET_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='helmet', gearc=('I', 'i', 'j')),
    'KERCHIEF_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='kerchief', gearc=('T', 't', 'T'), beard='chin', beardc='b'),
    'KETTLE_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='kettle', gearc=('I', 'i', 'j')),
    'MESSY_HEAD': dict(hair='messy', hairc=('h', 'h', 'H')),
    'NEAT_HEAD': dict(hair='neat', hairc=('h', 'h', 'H')),
    'NOEL_HEAD': dict(hair='long', hairc=('h', 'h', 'H'), bags=True),
    'NOMA_HEAD': dict(hair='dense', hairc=('h', 'h', 'h')),
    'OFFICER_HEAD': dict(hair='short', hairc=('h', 'h', 'h'), gear='tall_cap', gearc=('I', 'i', 'j'), badge='K', beard='mustache', beardc='h'),
    'WET_HEAD': dict(hair='wet', hairc=('h', 'h', 'H'), beard='stubble', beardc='b', cheeks=True),
}
HEAD_NAMES = list(STYLES)

# 머리 격자가 없는 사람(머리를 타원 · 다각형으로 그렸다): 지울 칸(상자 · 글자), 원래 턱 줄, 얼굴 가운데, 머리 모양
MANUAL = {
    'pocket_boy': dict(box=(12, 0, 38, 19), bottom=20, cx=26, style=dict(hair='messy', hairc=('h', 'h', 'H'), brows='flat', eyes='small')),
    'collector_chief': dict(box=(12, 0, 64, 25), bottom=26, cx=38,
                            style=dict(hair='short', hairc=('b', 'b', 'b'), gear='wide_hat', gearc=('H', 'H', 'J'), trim='K', beard='mustache', beardc='h')),
    'levy_rider': dict(box=(33, 0, 55, 13), bottom=14, cx=44,
                       style=dict(hair='short', hairc=((70, 56, 46),) * 3, gear='helmet', gearc=('I', 'i', 'j'))),
    'pascal': dict(box=(38, 9, 59, 25), bottom=26, cx=48, style=dict(hair='messy', hairc=('h', 'h', 'h'), brows='flat', mouth='open', eyes='small')),
    'kei_saho': dict(box=(12, 0, 32, 17), chars='ShUKbs', bottom=18, cx=22, mirror=False,
                     style=dict(hair='short', hairc=('h', 'h', 'h'), gear='band', gearc=('U', 'U', 'U'), brows='flat', eyes='small')),
}

# 같은 그림 함수를 부르는 것(색만 다른 것)
ALIAS = {'bandit_boss': 'ruin_bandit', 'dog_leader': 'wild_dog', 'sick_wolf': 'wolf', 'sick_boar': 'boar', 'survey_crossbow': 'zaflan_crossbow'}

HUMANS = (
    'gavril', 'horn', 'ruin_bandit', 'bandit_boss', 'marauder', 'battle_mage', 'zaflan_crossbow', 'casino_guard', 'collector',
    'collector_chief', 'ferry_thug', 'hook_boatman', 'levy_crossbow', 'levy_captain', 'survey_crossbow', 'grey_coat', 'survey_chief',
    'deserter', 'deserter_xbow', 'navy_coat', 'levy_soldier', 'porter_club', 'levy_rider', 'levy_officer', 'tracker_blade', 'chalk_man',
    'porter_brute', 'pocket_boy', 'net_hunter', 'wieg', 'dock_blade', 'dock_boss', 'zaflan_infantry', 'deserter_chief', 'belluen_foot',
    'convoy_chief', 'berin', 'inspector', 'kei_saho', 'han_noma', 'i_noma', 'yo_noma', 'noel', 'bianca', 'pascal',
)
BEASTS = (
    'gosh_wolf', 'wild_dog', 'dog_leader', 'wolf', 'wolf_leader', 'boar', 'sick_wolf', 'sick_boar', 'hound', 'herd_dog', 'billy_goat',
    'ibex', 'lynx', 'otter', 'belluen_horse',
)
# 그림 함수마다 따로: remove(뺄 줄 수), chin(턱을 더 내림), style(머리 모양 덧붙임)
TUNE = {
    'i_noma': dict(style=dict(mouth='open')),     # 셈하느라 벌린 입
    'yo_noma': dict(style=dict(hair='messy')),    # 뻗친 머리
}


def remove_for(h):
    """몸에서 뺄 줄 수 — 칸 높이에 맞춰(64칸이면 9줄 → 일행과 같은 약 2.5등신, 큰 칸은 덜 빼서 우두머리가 크다)."""
    return 9 + (h - 64) // 3


# ───────── 그림판: 머리 격자를 기억하고, 그림을 뽑을 때 바꾼다 ─────────

STATE = {'name': None, 'shift': 0, 'cut': 0}


class Track(Canvas):
    def __init__(self, w=64, h=64):
        super().__init__(w, h)
        self.grids = []     # (격자, x, y, {칸: 글자})
        self.masked = False
        self.done = False

    def grid(self, x, y, rows):
        super().grid(x, y, rows)
        cells = {(x + i, y + j): ch for j, r in enumerate(rows) for i, ch in enumerate(r) if ch != ' '}
        self.grids.append((rows, x, y, cells))

    def image(self, pal):
        if not self.done:
            self.done = True
            name = STATE['name']
            if name in HUMANS:
                return human(self, pal, name)
            if name in BEASTS:
                return beast(self, pal, name)
        return super().image(pal)


def grid_name(rows):
    """이 격자와 가장 닮은 gen_hd 의 이름 있는 격자."""
    best, score = None, -1
    for n in [k for k in dir(gen_hd) if k.isupper() and isinstance(getattr(gen_hd, k), list)]:
        g = getattr(gen_hd, n)
        if not g or not isinstance(g[0], str):
            continue
        s = sum(a == b for r1, r2 in zip(rows, g) for a, b in zip(r1, r2)) - abs(len(rows) - len(g)) * 8
        if s > score:
            best, score = n, s
    return best


def squash(c, remove, neck, keep_bottom=6):
    """목 아래(neck+2 ~ 바닥 keep_bottom 줄 위)에서 remove 줄을 뺀다 — 바로 위 줄과 가장 비슷한 줄부터, 몰리지 않게. 바닥에 붙인다."""
    H = c.h
    rows = {y: tuple(c.px.get((x, y)) for x in range(c.w)) for y in range(H)}
    removed = []
    for _ in range(remove):
        best, score = None, None
        for y in range(neck + 2, H - keep_bottom):
            if y in removed:
                continue
            prev = y - 1
            while prev in removed:
                prev -= 1
            s = sum(1 for a, b in zip(rows[y], rows[prev]) if a != b) + sum(3 for r in removed if abs(r - y) <= 2)
            if score is None or s < score:
                best, score = y, s
        if best is None:
            break
        removed.append(best)
    kept = [y for y in range(H) if y not in removed]
    c.px = {(x, ny): rows[y][x] for ny, y in zip(range(H - len(kept), H), kept) for x in range(c.w) if rows[y][x] is not None}
    return removed


def runs_of(c, y):
    xs = sorted(x for (x, yy) in c.px if yy == y)
    runs, cur = [], []
    for x in xs:
        if cur and x != cur[-1] + 1:
            runs.append(cur)
            cur = []
        cur.append(x)
    if cur:
        runs.append(cur)
    return runs


def shoulders(c, bottom, near):
    """머리 아래로 내려가며 처음 나오는 넓은 줄(어깨 — 8칸 이상)과 그 가운데. 목이 긴 그림(이 노마)은 목 줄에 화살통만 있어
    머리 바로 아래 줄로 가운데를 잡으면 얼굴이 화살통 위에 얹혔다(사용자). 넓은 칸이 여럿이면 머리 가운데에 가까운 것."""
    for y in range(bottom + 1, bottom + 16):
        wide = [r for r in runs_of(c, y) if len(r) >= 8]
        if wide:
            run = min(wide, key=lambda r: 0 if r[0] <= near <= r[-1] else min(abs(r[0] - near), abs(r[-1] - near)))
            return y, round((run[0] + run[-1]) / 2)
    return bottom + 1, near


def human(c, pal, name):
    base = ALIAS.get(name, name)
    tune = TUNE.get(name, TUNE.get(base, {}))
    man = MANUAL.get(base)
    if man:
        x0, y0, x1, y1 = man['box']
        for (x, y), ch in list(c.px.items()):
            if x0 <= x <= x1 and y0 <= y <= y1 and ('chars' not in man or ch in man['chars']):
                del c.px[(x, y)]
        bottom, cx, style = man['bottom'], man['cx'], dict(man['style'])
        top = bottom
    else:
        heads = [g for g in c.grids if len(g[0]) >= 8 and any('S' in r for r in g[0])]
        rows, gx, gy, cells = heads[-1]
        style = dict(STYLES[grid_name(rows)])
        for drop in style.get('drop', ()):
            for g in c.grids:
                if grid_name(g[0]) == drop:
                    for k, ch in g[3].items():
                        if c.px.get(k) == ch:
                            del c.px[k]
        for k, ch in cells.items():
            if c.px.get(k) == ch:
                del c.px[k]
        bottom = max(y for _, y in cells)
        top, cx = shoulders(c, bottom, gx + 9)
        if not any(ch in ('E', 'e') for ch in cells.values()):
            style['eyes'] = 'closed'
    style.update(tune.get('style', {}))
    if c.masked:
        style['mask'] = True
    remove = tune.get('remove', remove_for(c.h))
    removed = squash(c, remove, bottom)
    STATE.update(shift=len(removed), cut=bottom)
    # 턱은 어깨 줄에 붙인다(어깨 줄이 뺀 줄 아래로 내려간 만큼)
    chin = top + sum(1 for r in removed if r > top) + tune.get('chin', 0)
    body = Canvas.image(c, pal)
    hc = Canvas(c.w, c.h)
    head(hc, cx - 7, chin - 10, style)
    body.alpha_composite(hc.image(head_pal(pal, style)))
    return body


# ───────── 정면 큰 머리 ─────────

HEAD_BASE = {
    'S': (234, 200, 176), 's': (196, 156, 134), 'k': (40, 32, 34), 'w': (242, 240, 232), 'q': (150, 96, 86),
    'W': (236, 232, 222), 'x': (52, 36, 34), 'K': (196, 160, 72), 'p': (226, 170, 156),
}


def head_pal(pal, st):
    p = dict(HEAD_BASE)
    for k in ('S', 's'):
        if k in pal:
            p[k] = pal[k]
    p['z'] = darker(p['s'], 0.86)
    p['u'] = darker(p['s'], 0.8)
    eye = pal.get(st.get('eye', 'E'), (52, 70, 62))
    p.update(E=eye, f=darker(eye, 0.7), e=lighter(eye, 1.2))
    if 'm' in pal:
        p['q'] = pal['m']

    def col(key):
        return key if isinstance(key, tuple) else pal.get(key, (70, 56, 46))

    hb, hs, hl = st.get('hairc', ('h', 'h', 'H'))
    p['H'] = col(hb)
    p['h'] = col(hs) if hs != hb else darker(p['H'])
    p['J'] = col(hl) if hl != hb else lighter(p['H'])
    if 'gearc' in st:
        gb, gs, gl = st['gearc']
        p['C'] = col(gb)
        p['c'] = col(gs) if gs != gb else darker(p['C'])
        p['D'] = col(gl) if gl != gb else lighter(p['C'])
        p['d'] = darker(p['c'], 0.75)
    if 'trim' in st:
        p['T'] = col(st['trim'])
        p['t'] = darker(p['T'])
    if 'badge' in st:
        p['K'] = col(st['badge'])
    b = col(st.get('beardc', 'b'))
    p['B'], p['b'] = b, darker(b, 0.82)
    p['y'] = darker(p['H'], 0.8) if st.get('hair') != 'bald' else p['b']   # 눈썹
    if st.get('mask'):
        p['M'], p['m'] = pal.get('c', (128, 126, 120)), pal.get('C', (96, 96, 100))
    return p


def dome(c, x0, y0, top, bottom, ch, shade, light):
    """머리통(머리카락 덩어리): 빛은 왼쪽 위, 오른쪽 그늘."""
    c.oval([x0 - 5, top, x0 + 18, bottom], ch)
    c.oval([x0 + 11, top + 2, x0 + 18, bottom - 1], shade)
    c.oval([x0 - 3, top + 1, x0 + 7, top + 7], light)
    c.oval([x0 - 2, top + 3, x0 + 12, bottom - 2], ch)
    c.oval([x0 - 3, top + 1, x0 + 4, top + 4], light)


def head(c, x0, y0, st):
    """정면 큰 머리: 얼굴 x0..x0+13, 눈꺼풀 줄 y0+1, 턱 y0+10. 쓰개 · 머리카락 · 수염 · 입은 st 대로.
    쓰개의 챙은 y0-2 줄까지 — 이마 두 줄(y0-1 · y0)에 눈썹이 보이게(적은 찌푸린 눈썹)."""
    hair, gear = st.get('hair', 'short'), st.get('gear')
    long = hair in ('long', 'long_tail')
    # 1) 뒷머리 · 머리통
    if gear == 'hood':
        c.oval([x0 - 7, y0 - 12, x0 + 20, y0 + 15], 'C')
        c.oval([x0 + 12, y0 - 8, x0 + 20, y0 + 13], 'c')
        c.oval([x0 - 5, y0 - 11, x0 + 6, y0 - 2], 'D')
        c.oval([x0 - 2, y0 - 3, x0 + 15, y0 + 13], 'd')
    elif hair == 'bald':
        c.oval([x0 - 2, y0 - 10, x0 + 15, y0 + 6], 'S')
        c.oval([x0 + 10, y0 - 8, x0 + 15, y0 + 5], 's')
        c.row(x0 + 1, y0 - 7, 'ww')
        c.put(x0, y0 - 6, 'w')
    else:
        if hair == 'long_tail':
            c.poly([(x0 + 15, y0 - 4), (x0 + 21, y0), (x0 + 20, y0 + 16), (x0 + 16, y0 + 14)], 'h')
        dome(c, x0, y0, y0 - 12, y0 + (13 if long else 6), 'H', 'h', 'J')
    # 2) 얼굴
    mouth = st.get('mouth')
    face(c, x0, y0, eyes=st.get('eyes', 'narrow'), blush=False, mouth='q' if mouth in (None, 'grin', 'gap') else None)
    if mouth == 'open':
        c.row(x0 + 6, y0 + 7, 'qq')
        c.row(x0 + 6, y0 + 8, 'xx')
    if mouth == 'grin':
        c.row(x0 + 4, y0 + 7, 'qWWWWq')
    if mouth == 'gap':
        c.row(x0 + 4, y0 + 7, 'qWxWWq')
    if st.get('cheeks'):
        for y in (y0 + 5, y0 + 6):
            c.put(x0 + 1, y, 'z')
            c.put(x0 + 12, y, 'z')
    if st.get('bags'):
        c.row(x0 + 2, y0 + 3, 'uuu')
        c.row(x0 + 9, y0 + 3, 'uuu')
    # 귀(머리를 넘기거나 · 밀었거나 · 쓰개를 쓴 사람)
    if hair in ('bald', 'wet', 'neat') or gear not in (None, 'hood'):
        for y in (y0 + 2, y0 + 3, y0 + 4):
            c.put(x0 - 1, y, 'S' if y < y0 + 4 else 's')
            c.put(x0 + 14, y, 's')
    # 3) 수염 · 천 가리개
    beard = st.get('beard')
    if beard in ('stubble', 'chin'):
        for y in range(y0 + (8 if beard == 'chin' else 6), y0 + 11):
            for x in range(x0, x0 + 14):
                if c.px.get((x, y)) in ('S', 's') and not (y == y0 + 7 and x0 + 5 <= x <= x0 + 8):
                    if beard == 'chin' or y >= y0 + 8 or x <= x0 + 2 or x >= x0 + 11:
                        c.put(x, y, 'b' if (x + y) % 3 else 'B')
    if beard == 'full':
        for y in range(y0 + 3, y0 + 11):
            for x in range(x0, x0 + 14):
                if c.px.get((x, y)) in ('S', 's') and (y >= y0 + 6 or x <= x0 or x >= x0 + 13):
                    c.put(x, y, 'B' if x < x0 + 10 else 'b')
        c.oval([x0 + 1, y0 + 8, x0 + 12, y0 + 14], 'B')
        c.oval([x0 + 8, y0 + 9, x0 + 12, y0 + 13], 'b')
        c.row(x0 + 6, y0 + 7, 'qq')
        for x in range(x0 + 3, x0 + 12, 3):
            c.put(x, y0 + 12, 'b')
    if beard == 'mustache':
        c.row(x0 + 4, y0 + 6, 'BBBBBB')
        c.put(x0 + 3, y0 + 7, 'b')
        c.put(x0 + 10, y0 + 7, 'b')
    if st.get('mask'):
        for y in range(y0 + 5, y0 + 11):
            for x in range(x0 - 1, x0 + 15):
                if c.px.get((x, y)) is not None:
                    c.put(x, y, 'M' if x < x0 + 10 else 'm')
        c.span(y0 + 7, x0, x0 + 13, 'm')
    # 4) 앞머리 · 쓰개
    if gear in (None, 'band'):
        fringe(c, x0, y0, hair)
    if gear == 'band':
        c.span(y0 - 4, x0 - 4, x0 + 17, 'C')
        c.span(y0 - 3, x0 - 4, x0 + 17, 'c')
        for y in range(y0 - 3, y0 + 4):
            c.put(x0 + 18 + (y - y0) // 3, y, 'C')
            c.put(x0 + 19 + (y - y0) // 3, y + 1, 'c')
    if gear == 'hood':
        c.oval([x0 - 4, y0 - 11, x0 + 17, y0 - 2], 'C')
        c.oval([x0 - 3, y0 - 10, x0 + 6, y0 - 5], 'D')
        c.span(y0 - 2, x0 - 1, x0 + 14, 'c')
        for y in range(y0 - 1, y0 + 12):
            c.put(x0 - 2, y, 'C')
            c.put(x0 + 15, y, 'c')
    if gear in ('cap', 'garrison'):
        c.oval([x0 - 3, y0 - 12, x0 + 16, y0 - 2], 'C')
        c.oval([x0 - 1, y0 - 11, x0 + 6, y0 - 6], 'D')
        c.oval([x0 + 10, y0 - 10, x0 + 16, y0 - 3], 'c')
        c.span(y0 - 3, x0 - 3, x0 + 16, 'c')
        sides(c, x0, y0 - 1)
        if gear == 'cap':
            c.span(y0 - 2, x0 - 2, x0 + 15, 'd')
            c.row(x0 + 6, y0 - 7, 'KK')
    if gear == 'tall_cap':
        c.poly([(x0 - 2, y0 - 3), (x0 - 4, y0 - 15), (x0 + 17, y0 - 15), (x0 + 15, y0 - 3)], 'C')
        c.poly([(x0 - 4, y0 - 15), (x0 + 5, y0 - 15), (x0 + 3, y0 - 10), (x0 - 3, y0 - 10)], 'D')
        c.poly([(x0 + 11, y0 - 15), (x0 + 17, y0 - 15), (x0 + 15, y0 - 3), (x0 + 12, y0 - 3)], 'c')
        if st.get('trim'):
            c.span(y0 - 6, x0 - 3, x0 + 16, 'T')
            c.span(y0 - 5, x0 - 3, x0 + 16, 't')
        c.span(y0 - 3, x0 - 3, x0 + 16, 'c')
        sides(c, x0, y0 - 1)
        c.span(y0 - 2, x0 - 3, x0 + 16, 'd')
        c.row(x0 + 6, y0 - 11, 'KK')
        c.row(x0 + 6, y0 - 10, 'KK')
    if gear == 'helmet':
        sides(c, x0, y0 - 1)
        c.oval([x0 - 3, y0 - 14, x0 + 16, y0 - 2], 'C')
        c.oval([x0 - 1, y0 - 13, x0 + 7, y0 - 7], 'D')
        c.oval([x0 + 10, y0 - 12, x0 + 16, y0 - 3], 'c')
        c.row(x0, y0 - 11, 'ww')
        c.span(y0 - 3, x0 - 6, x0 + 19, 'C')
        c.span(y0 - 2, x0 - 6, x0 + 19, 'c')
    if gear == 'kettle':
        c.oval([x0 - 1, y0 - 12, x0 + 14, y0 - 2], 'C')
        c.oval([x0 + 1, y0 - 11, x0 + 7, y0 - 6], 'D')
        c.oval([x0 + 9, y0 - 10, x0 + 14, y0 - 3], 'c')
        c.span(y0 - 3, x0 - 8, x0 + 21, 'C')
        c.span(y0 - 2, x0 - 8, x0 + 21, 'c')
        c.put(x0 - 8, y0 - 3, 'c')
        c.put(x0 + 21, y0 - 3, 'c')
        sides(c, x0, y0 - 1)
    if gear == 'kerchief':
        c.oval([x0 - 4, y0 - 12, x0 + 17, y0], 'C')
        c.oval([x0 - 2, y0 - 11, x0 + 5, y0 - 6], 'D')
        c.oval([x0 + 11, y0 - 10, x0 + 17, y0 - 1], 'c')
        c.span(y0 - 2, x0 - 3, x0 + 16, 'c')
        c.poly([(x0 + 16, y0 - 5), (x0 + 22, y0 - 2), (x0 + 21, y0 + 4), (x0 + 17, y0)], 'C')
        c.put(x0 + 20, y0 + 2, 'c')
        for y in (y0 - 1, y0):
            c.span(y, x0, x0 + 13, 'S')
            c.put(x0 + 13, y, 's')
    if gear in ('hat', 'wide_hat'):
        w = 9 if gear == 'wide_hat' else 7
        c.poly([(x0 - 1, y0 - 5), (x0 - 2, y0 - 14), (x0 + 15, y0 - 14), (x0 + 14, y0 - 5)], 'C')
        c.poly([(x0 - 2, y0 - 14), (x0 + 4, y0 - 14), (x0 + 3, y0 - 7), (x0 - 1, y0 - 7)], 'D')
        c.poly([(x0 + 10, y0 - 14), (x0 + 15, y0 - 14), (x0 + 14, y0 - 5), (x0 + 11, y0 - 5)], 'c')
        c.span(y0 - 6, x0 - 1, x0 + 14, 'T' if gear == 'wide_hat' else 'c')
        c.span(y0 - 5, x0 - 1, x0 + 14, 'T' if gear == 'wide_hat' else 'c')
        sides(c, x0, y0 - 1)
        c.span(y0 - 4, x0 - w, x0 + 13 + w, 'C')
        c.span(y0 - 3, x0 - w + 1, x0 + 12 + w, 'c')
        c.span(y0 - 2, x0 - 1, x0 + 14, 'd')
    if gear == 'straw':
        sides(c, x0, y0 - 1)
        c.poly([(x0 + 6.5, y0 - 16), (x0 + 23, y0 - 3), (x0 - 10, y0 - 3)], 'C')
        for k in range(1, 6):
            y = y0 - 16 + k * 2.6
            half = (y - (y0 - 16)) / 13 * 16.5
            c.span(round(y), round(x0 + 6.5 - half), round(x0 + 6.5 + half), 'c')
        c.span(y0 - 2, x0 - 9, x0 + 22, 'c')
        c.span(y0 - 2, x0 - 1, x0 + 14, 'd')
    # 5) 눈썹(쓰개 위로 — 이마 두 줄). 앞머리가 이마를 덮으면 앞머리 아래 눈머리만 찌푸린다.
    br = st.get('brows', 'angry')
    fringed = gear in (None, 'band') and hair in ('short', 'messy', 'dense', 'long')
    if br == 'angry' and fringed:
        for x in (x0 + 4, x0 + 9):
            c.put(x, y0, 'k')
    elif br == 'angry':
        for x, y in ((x0 + 1, y0 - 1), (x0 + 2, y0 - 1), (x0 + 3, y0), (x0 + 4, y0), (x0 + 12, y0 - 1), (x0 + 11, y0 - 1), (x0 + 10, y0), (x0 + 9, y0)):
            c.put(x, y, 'y')
    elif br == 'flat' and not fringed:
        c.span(y0, x0 + 1, x0 + 4, 'y')
        c.span(y0, x0 + 9, x0 + 12, 'y')


def sides(c, x0, y0):
    """쓰개 아래로 보이는 옆머리(귀 앞)."""
    for y in range(y0, y0 + 4):
        c.put(x0 - 1, y, 'H')
        c.put(x0, y, 'h' if y > y0 + 1 else 'H')
        c.put(x0 + 13, y, 'h' if y > y0 + 1 else 'H')
        c.put(x0 + 14, y, 'h')


def fringe(c, x0, y0, hair):
    """앞머리 · 옆머리(쓰개가 없을 때)."""
    if hair == 'bald':
        for y in range(y0 + 1, y0 + 5):
            c.span(y, x0 - 2, x0 - 1, 'h')
            c.span(y, x0 + 14, x0 + 15, 'h')
        return
    side = 10 if hair in ('long', 'long_tail') else 5
    if hair in ('short', 'messy', 'dense', 'long'):
        c.span(y0 - 2, x0 - 1, x0 + 14, 'H')
        c.span(y0 - 1, x0 - 1, x0 + 14, 'H')
        for x in range(x0, x0 + 14):
            if hair == 'dense' or (x - x0) % 3 != 2:
                c.put(x, y0, 'H' if x < x0 + 10 else 'h')
        if hair == 'messy':
            for x in range(x0 + 1, x0 + 14, 3):
                c.put(x, y0 + 1, 'h')
            for x, up, lean in ((x0 - 4, 3, -2), (x0, 5, -1), (x0 + 5, 4, 1), (x0 + 9, 5, 2), (x0 + 14, 3, 3)):
                c.poly([(x, y0 - 10), (x + 2 + lean, y0 - 11 - up), (x + 5, y0 - 10)], 'H')
        for x in range(x0 + 2, x0 + 14, 4):
            c.put(x, y0 - 2, 'h')
            c.put(x + 1, y0 - 1, 'h')
    elif hair == 'neat':
        c.span(y0 - 3, x0 - 1, x0 + 14, 'H')
        c.span(y0 - 2, x0 + 5, x0 + 14, 'H')
        c.span(y0 - 2, x0 - 1, x0 + 3, 'H')
        c.put(x0 + 4, y0 - 3, 'h')
        c.span(y0 - 1, x0 + 7, x0 + 14, 'h')
    elif hair == 'long_tail':
        c.span(y0 - 3, x0 - 1, x0 + 14, 'H')
        c.span(y0 - 2, x0 + 3, x0 + 14, 'H')
        c.span(y0 - 1, x0 + 7, x0 + 14, 'H')
        c.put(x0 + 3, y0 - 2, 'h')
        c.put(x0 + 7, y0 - 1, 'h')
    elif hair == 'wet':
        c.span(y0 - 4, x0 - 1, x0 + 14, 'H')
        for x in (x0 + 1, x0 + 5, x0 + 10):
            for y in range(y0 - 3, y0 + 1):
                c.put(x + (1 if y > y0 - 2 else 0), y, 'H' if x < x0 + 8 else 'h')
    for y in range(y0, y0 + side):
        c.put(x0 - 2, y, 'H')
        c.put(x0 - 1, y, 'H' if y < y0 + side - 1 else 'h')
        c.put(x0 + 14, y, 'h')
        c.put(x0 + 15, y, 'h')
    if hair in ('long', 'long_tail'):
        for y in range(y0 + 2, y0 + side + 3):
            c.put(x0 - 3, y, 'H')
            c.put(x0 + 16, y, 'h')


# ───────── 짐승: 다리를 줄이고 눈을 크게 ─────────

def beast(c, pal, name):
    pal = dict(pal)
    pal.setdefault('w', (246, 244, 236))
    pal.setdefault('K', (26, 22, 24))
    ek = 'E' if 'E' in pal else 'e'
    eyes = sorted((y, x) for (x, y), ch in c.px.items() if ch == ek)
    if eyes:
        y, x = eyes[0]
        xs = [xx for yy, xx in eyes if yy == y]
        x = min(xs)
        for dx, dy, ch in ((0, 0, 'w'), (1, 0, 'K'), (0, 1, ek), (1, 1, 'K'), (-1, 0, ek), (-1, 1, ek), (2, 0, ek), (2, 1, ek)):
            c.put(x + dx, y + dy, ch)
    cut = int(c.h * 0.6)
    n = len(squash(c, TUNE.get(name, {}).get('remove', max(2, c.h // 12)), cut - 2, keep_bottom=1))
    STATE.update(shift=n, cut=cut)
    return Canvas.image(c, pal)


# ───────── 빌드 ─────────

def render(fn):
    """gen_hd 그림 함수를 Track 그림판으로 돌린다. 그 안의 숨 · 점 찍기는 뺀 줄만큼 옮겨 준다."""
    name = fn.__name__
    STATE.update(name=name, shift=0, cut=0)
    real = gen_hd.Canvas, gen_hd.cloth_mask, gen_hd.breathe, gen_hd.dots

    def mask(c, hx, hy):
        getattr(c, 'c', c).masked = True

    def breathe(img, legs_from):
        return real[2](img, legs_from + STATE['shift'])

    def dots(img, pts, color):
        s, cut = STATE['shift'], STATE['cut']
        return real[3](img, [(x, y + s if y < cut else y + s // 2) for x, y in pts], color)

    gen_hd.Canvas, gen_hd.cloth_mask, gen_hd.breathe, gen_hd.dots = Track, mask, breathe, dots
    try:
        out = fn()
    finally:
        gen_hd.Canvas, gen_hd.cloth_mask, gen_hd.breathe, gen_hd.dots = real
    return out


def targets():
    return [(fn, path, legs) for fn, path, legs in gen_hd.SPRITES if fn.__name__ in HUMANS + BEASTS]


def build():
    for fn, path, legs_from in targets():
        base = render(fn)
        if isinstance(base, list):
            frames = base
        else:
            frames = [base, pixel.breathe(base, min(base.height - 4, legs_from + STATE['shift']))]
        save(strip(frames), IMG / path)


def preview(out, names=None):
    """원래(gen_hd) · 새로 나란히 — 사람 · 짐승 모두(names 로 고른다)."""
    from PIL import ImageDraw
    items = [(fn, p) for fn, p, _ in targets() if not names or fn.__name__ in names]
    cells = []
    for fn, p in items:
        new = render(fn)
        new = new[0] if isinstance(new, list) else new
        old = fn()
        old = old[0] if isinstance(old, list) else old
        cells.append((fn.__name__, old, new))
    cw = max(max(o.width, n.width) for _, o, n in cells)
    ch = max(max(o.height, n.height) for _, o, n in cells)
    cols = 6
    S = 2
    W = cols * (cw * 2 + 10) * S
    rows = (len(cells) + cols - 1) // cols
    board = Image.new('RGBA', (W, rows * (ch * S + 16)), (48, 52, 66, 255))
    d = ImageDraw.Draw(board)
    for i, (n, o, nw) in enumerate(cells):
        x, y = (i % cols) * (cw * 2 + 10) * S, (i // cols) * (ch * S + 16)
        board.alpha_composite(o.resize((o.width * S, o.height * S), Image.NEAREST), (x, y + (ch - o.height) * S))
        board.alpha_composite(nw.resize((nw.width * S, nw.height * S), Image.NEAREST), (x + cw * S, y + (ch - nw.height) * S))
        d.text((x + 2, y + ch * S + 2), n, fill=(230, 230, 230, 255))
    board.save(out)
    print(out, board.size, len(cells))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 2 and sys.argv[1] == 'preview':
        preview(sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else None)
    else:
        build()
