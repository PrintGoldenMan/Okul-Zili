"""Programın kendi çizdiği simgeler.

Emoji ve sembol yazı tipleri her bilgisayarda farklı (bazılarında hiç) görünür; bu simgeler Pillow ile
çizildiği için Windows ve Linux'ta aynıdır. Çizim 24x24'lük bir ızgarada yapılır.
"""

from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw

_SS = 4          # kenarlar yumuşak olsun diye büyük çizilip küçültülür


class _Pen:
    def __init__(self, size, color):
        self.k = size * _SS / 24
        self.color = color
        self.img = Image.new("RGBA", (size * _SS, size * _SS), color[:7] + "00")
        self.d = ImageDraw.Draw(self.img)

    def line(self, *pts, w=2.0):
        p = [(x * self.k, y * self.k) for x, y in pts]
        self.d.line(p, fill=self.color, width=round(w * self.k), joint="curve")
        r = w * self.k / 2
        for x, y in (p[0], p[-1]):
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=self.color)

    def poly(self, *pts):
        self.d.polygon([(x * self.k, y * self.k) for x, y in pts], fill=self.color)

    def _box(self, x0, y0, x1, y1):
        return tuple(v * self.k for v in (x0, y0, x1, y1))

    def circle(self, x, y, r, w=None):
        box = self._box(x - r, y - r, x + r, y + r)
        if w:
            self.d.ellipse(box, outline=self.color, width=round(w * self.k))
        else:
            self.d.ellipse(box, fill=self.color)

    def rect(self, x0, y0, x1, y1, r=1.5, w=None):
        box = self._box(x0, y0, x1, y1)
        if w:
            self.d.rounded_rectangle(box, r * self.k, outline=self.color, width=round(w * self.k))
        else:
            self.d.rounded_rectangle(box, r * self.k, fill=self.color)

    def arc(self, x, y, r, a, b, w=2.0):
        self.d.arc(self._box(x - r, y - r, x + r, y + r), a, b, fill=self.color, width=round(w * self.k))

    def pie(self, x, y, r, a, b):
        self.d.pieslice(self._box(x - r, y - r, x + r, y + r), a, b, fill=self.color)

    def erase(self, x, y, r):
        self.d.ellipse(self._box(x - r, y - r, x + r, y + r), fill=(0, 0, 0, 0))


def _home(p):
    p.line((3, 11.5), (12, 3.5), (21, 11.5))
    p.line((5.5, 10), (5.5, 20), (18.5, 20), (18.5, 10))
    p.rect(10, 13.5, 14, 20.5, r=.6)


def _list(p):
    for y in (6, 12, 18):
        p.circle(4.5, y, 1.6)
        p.line((9.5, y), (20.5, y))


def _bell(p):
    p.circle(12, 3.6, 1.6)
    p.pie(12, 10.5, 6.5, 180, 360)
    p.poly((5.5, 10.3), (18.5, 10.3), (18.9, 15), (20.8, 18), (3.2, 18), (5.1, 15))
    p.pie(12, 19.2, 2.6, 0, 180)


def _bell_off(p):
    _bell(p)
    p.d.line([(3 * p.k, 2.5 * p.k), (22 * p.k, 21.5 * p.k)], fill=(0, 0, 0, 0), width=round(5 * p.k))
    p.line((3, 2.8), (21, 20.8))


def _music(p):
    p.circle(7, 18, 3)
    p.circle(17.5, 16, 3)
    p.line((9.1, 18), (9.1, 6), (19.6, 4), (19.6, 16))
    p.line((9.1, 9), (19.6, 7))


def _history(p):
    p.circle(12, 12, 9, w=2)
    p.line((12, 7), (12, 12.4), (15.8, 14.4))


def _gear(p):
    import math
    for i in range(8):
        a = math.pi * i / 4
        p.line((12 + 6 * math.cos(a), 12 + 6 * math.sin(a)), (12 + 8.8 * math.cos(a), 12 + 8.8 * math.sin(a)), w=3.4)
    p.circle(12, 12, 7)
    p.erase(12, 12, 3.1)


def _help(p):
    p.circle(12, 12, 9.4, w=2)
    p.arc(12, 9.6, 3.2, 180, 400)
    p.line((14.1, 11.6), (12, 13.2), (12, 14.2))
    p.circle(12, 17.3, 1.3)


def _screen(p):
    p.rect(2.5, 4, 21.5, 16.5, r=2, w=2)
    p.line((12, 16.5), (12, 20))
    p.line((8, 20.3), (16, 20.3))


def _power(p):
    p.arc(12, 13, 8, -55, 235, w=2.2)
    p.line((12, 3.5), (12, 11.5), w=2.2)


def _stop(p):
    p.rect(5, 5, 19, 19, r=2.5)


def _play(p):
    p.poly((7, 4), (20, 12), (7, 20))


def _flag(p):
    p.line((5, 3.5), (5, 21))
    p.poly((6, 4), (20.5, 4), (17, 9), (20.5, 14), (6, 14))


def _speaker(p):
    p.poly((3, 9), (7, 9), (12, 4.5), (12, 19.5), (7, 15), (3, 15))
    p.arc(12, 12, 5, -45, 45)
    p.arc(12, 12, 9, -45, 45)


def _megaphone(p):
    p.poly((3, 9.5), (9, 9.5), (19, 4.5), (19, 18.5), (9, 14.5), (3, 14.5))
    p.line((7, 14.5), (8.6, 20))
    p.arc(18.5, 11.6, 3.4, -70, 70)


def _check(p):
    p.line((4.5, 12.5), (10, 18), (19.8, 6.5), w=3)


def _warning(p):
    p.poly((12, 2.5), (22.5, 21), (1.5, 21))
    p.d.line([(12 * p.k, 9.5 * p.k), (12 * p.k, 14.5 * p.k)], fill=(0, 0, 0, 0), width=round(2.2 * p.k))
    p.erase(12, 17.7, 1.3)


def _info(p):
    p.circle(12, 12, 9.4, w=2)
    p.circle(12, 7.6, 1.3)
    p.line((12, 11.3), (12, 16.8))


def _short(p):
    p.circle(12, 13.5, 7.8, w=2)
    p.line((12, 9.5), (12, 13.7))
    p.line((9.5, 2.8), (14.5, 2.8))


def _left(p):
    p.line((15, 5), (8, 12), (15, 19), w=2.6)


def _right(p):
    p.line((9, 5), (16, 12), (9, 19), w=2.6)


def _download(p):
    p.line((12, 3.5), (12, 14.5), w=2.4)
    p.line((7, 10), (12, 15), (17, 10), w=2.4)
    p.line((4.5, 20), (19.5, 20), w=2.4)


_DRAW = {name[1:]: fn for name, fn in list(globals().items())
         if name.startswith("_") and not name.startswith("__") and callable(fn) and name != "_Pen"}


def draw(name, size, color) -> Image.Image:
    pen = _Pen(size, color)
    _DRAW[name](pen)
    return pen.img.resize((size * 2, size * 2), Image.LANCZOS)


@lru_cache(maxsize=256)
def icon(name, size=22, color="#ffffff"):
    """CTkImage. color tek renk ya da (açık tema, koyu tema) çifti."""
    light, dark = color if isinstance(color, tuple) else (color, color)
    return ctk.CTkImage(light_image=draw(name, size, light), dark_image=draw(name, size, dark), size=(size, size))
