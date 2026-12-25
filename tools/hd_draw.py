"""2배 배경(설계서 24.5): 배경 그리기 함수는 설계 좌표(480×270)를 그대로 쓰고, 그림은 2배 캔버스(960×540)에 그린다.

    with hd_draw.scale(2):          # 이 안에서 그린 배경은 2배
        img = Image.new('RGB', hd_draw.size(W, H))
        d = hd_draw.draw(img)       # 설계 좌표를 받아 2배 자리에 그리는 대리 객체(1배면 그냥 ImageDraw)
        d.line(...)                 # 굵기 1 선 · 점은 2칸 굵기 — 1배와 같은 모양(면은 테두리가 매끈해진다)
        with hd_draw.fine():
            d.line(...)             # 1칸 굵기(반 칸) — 풀잎 · 까락 · 빗줄기 · 줄눈 같은 가는 디테일

gen_m4_bg.gradient · speckle, gen_m7.overlay 도 지금 배율을 따른다(점은 반 칸 크기로 네 배 촘촘하게). 배율이 1이면 지금과 똑같다.
"""
from contextlib import contextmanager

from PIL import ImageDraw

_state = {'s': 1, 'fine': False}


def current():
    return _state['s']


def is_fine():
    return _state['fine']


def size(w, h):
    return (w * _state['s'], h * _state['s'])


@contextmanager
def scale(s):
    prev = _state['s']
    _state['s'] = s
    try:
        yield
    finally:
        _state['s'] = prev


@contextmanager
def fine(on=True):
    prev = _state['fine']
    _state['fine'] = on
    try:
        yield
    finally:
        _state['fine'] = prev


def _flat(xy):
    """[(x, y), …] · [x, y, …] · (x0, y0, x1, y1) 를 점 목록으로"""
    pts = list(xy)
    if pts and not isinstance(pts[0], (tuple, list)):
        pts = [(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)]
    return [tuple(p) for p in pts]


class Scaled:
    """ImageDraw 대리: 설계 좌표 → s배 캔버스. 칸(픽셀) 하나는 s×s 칸이 된다."""

    def __init__(self, d, s):
        self.d, self.s = d, s

    def _pts(self, xy):
        s = self.s
        return [(x * s + (s - 1) / 2, y * s + (s - 1) / 2) for x, y in _flat(xy)]

    def _box(self, box):
        (x0, y0), (x1, y1) = _flat(box)
        s = self.s
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        return [x0 * s, y0 * s, x1 * s + s - 1, y1 * s + s - 1]

    def _w(self, width):
        return width if _state['fine'] else width * self.s

    def line(self, xy, fill=None, width=1, joint=None):
        pts = _flat(xy)
        if _state['fine'] or width > 1:
            self.d.line(self._pts(pts), fill=fill, width=self._w(width), joint=joint)
            return
        # 굵기 1 선은 1배 선을 s×s 로 옮겨 찍은 것과 같게(가로 · 세로 줄이 칸 경계에 꼭 맞는다)
        s = self.s
        for oy in range(s):
            for ox in range(s):
                self.d.line([(x * s + ox, y * s + oy) for x, y in pts], fill=fill, width=1)

    def point(self, xy, fill=None):
        s = self.s
        for x, y in _flat(xy):
            if _state['fine']:
                self.d.point((round(x * s), round(y * s)), fill=fill)
            else:
                self.d.rectangle([round(x * s), round(y * s), round(x * s) + s - 1, round(y * s) + s - 1], fill=fill)

    def rectangle(self, box, fill=None, outline=None, width=1):
        self.d.rectangle(self._box(box), fill=fill, outline=outline, width=self._w(width))

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1, **kw):
        self.d.rounded_rectangle(self._box(box), radius=radius * self.s, fill=fill, outline=outline, width=self._w(width), **kw)

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self._box(box), fill=fill, outline=outline, width=self._w(width))

    def polygon(self, xy, fill=None, outline=None, width=1):
        self.d.polygon(self._pts(xy), fill=fill, outline=outline if outline is not None else fill, width=self._w(width))

    def arc(self, box, start, end, fill=None, width=1):
        self.d.arc(self._box(box), start, end, fill=fill, width=self._w(width))

    def chord(self, box, start, end, fill=None, outline=None, width=1):
        self.d.chord(self._box(box), start, end, fill=fill, outline=outline, width=self._w(width))

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        self.d.pieslice(self._box(box), start, end, fill=fill, outline=outline, width=self._w(width))


def image_of(d):
    """그리기 객체(ImageDraw 또는 대리 객체)가 칠하는 그림."""
    return d.d._image if isinstance(d, Scaled) else d._image


def wrap(d):
    """지금 배율에 맞는 그리기 객체: 1배면 그대로, 2배면 대리 객체."""
    return Scaled(d, _state['s']) if _state['s'] > 1 else d


def draw(img):
    return wrap(ImageDraw.Draw(img))
