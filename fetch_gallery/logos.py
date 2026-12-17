"""Vector logos, rasterized once into bitmaps. They are simplified, not trademark-exact."""

from __future__ import annotations

import math

from animated_fetch.canvas import ERASE, Bitmap

from . import font


def _bmp(draw, size: int = 64) -> Bitmap:
    return Bitmap.from_draw(draw, size)


def javascript() -> Bitmap:
    def draw(cv):
        cv.rect(6, 6, 88, 88, (247, 223, 30))
        font.text(cv, "JS", 22, 30, 8, (30, 30, 30))
    return _bmp(draw)


def typescript() -> Bitmap:
    def draw(cv):
        cv.rect(6, 6, 88, 88, (49, 120, 198))
        font.text(cv, "TS", 22, 30, 8, (255, 255, 255))
    return _bmp(draw)


def rust() -> Bitmap:
    def draw(cv):
        dark = (44, 38, 36)
        cv.ellipse(50, 50, 38, 38, dark)
        for k in range(10):                       # gear teeth
            a = math.radians(k * 36)
            pts = []
            for r, da in ((34, -11), (48, -8), (48, 8), (34, 11)):
                b = a + math.radians(da)
                pts.append((50 + r * math.cos(b), 50 + r * math.sin(b)))
            cv.poly(pts, dark)
        cv.ellipse(50, 50, 33, 33, ERASE)
        cv.ellipse(50, 50, 25, 25, dark)
        font.text(cv, "R", 39.5, 32.5, 7, (255, 255, 255))
    return _bmp(draw)


def go() -> Bitmap:
    def draw(cv):
        cyan = (0, 173, 216)
        font.text(cv, "GO", 34, 30, 8, cyan)
        for y, x, w in ((34, 10, 20), (46, 16, 14), (58, 12, 18)):  # speed lines
            cv.rect(x, y, w, 4.0, cyan)
    return _bmp(draw)


def arch() -> Bitmap:
    def draw(cv):
        blue = (23, 147, 209)
        cv.poly([(50, 3), (96, 96), (4, 96)], blue)
        cv.poly([(50, 46), (78, 96), (22, 96)], ERASE)
        cv.poly([(50, 58), (64, 88), (36, 88)], blue)
    return _bmp(draw)


def windows() -> Bitmap:
    def draw(cv):
        blue = (0, 150, 230)
        for x, y in ((8, 10), (52, 6)):
            cv.rect(x, y, 40, 40, blue)
        for x, y in ((8, 54), (52, 54)):
            cv.rect(x, y, 40, 40, blue)
    return _bmp(draw)


def apple() -> Bitmap:
    def draw(cv):
        grey = (170, 172, 180)
        cv.ellipse(38, 60, 25, 33, grey)
        cv.ellipse(62, 60, 25, 33, grey)
        cv.ellipse(95, 40, 13, 13, ERASE)           # the bite
        cv.poly([(50, 28), (50, 14), (62, 3), (70, 8), (62, 22)], grey)
    return _bmp(draw)
