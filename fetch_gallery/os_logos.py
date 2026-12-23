"""OS logos that spin like a coin."""

from __future__ import annotations

import math
from typing import ClassVar

from animated_fetch.canvas import Canvas
from animated_fetch.color import lerp, scale
from animated_fetch.logos import get_logo, resolve_logo
from animated_fetch.scene import Scene

_DEFAULT = object()


class OSLogoScene(Scene):
    accepts_logo = True
    description = "An OS logo spinning like a coin with a moving shadow"
    options: ClassVar[dict[str, str]] = {"os": "logo key or name", "logo": "logo name or none", "seed": "integer"}
    width = height = 40.0
    min_scale = 0.4
    SPIN_SPEED = 0.12

    def __init__(self, os: str = "arch", seed: int | None = None, logo: object = _DEFAULT) -> None:
        if logo is _DEFAULT:
            self.bmp = get_logo(os)
            self.os = os
        else:
            self.bmp = resolve_logo(logo)
            self.os = "orb" if self.bmp is None else os

    def _light(self, tick: int, u: float, v: float) -> float:
        u = max(0.0, min(1.0, u))
        v = max(0.0, min(1.0, v))
        nx = 2.0 * u - 1.0
        cyl = math.sqrt(max(0.0, 1.0 - nx * nx))
        key = 1.16 - 0.18 * v
        base = 0.60 + 0.40 * cyl
        center = 0.5 + 0.36 * math.sin(tick * self.SPIN_SPEED)
        sheen = 0.28 * math.exp(-((u - center) / 0.13) ** 2) * cyl
        return base * key + sheen

    def _draw_orb(self, cv: Canvas, tick: int, c: float) -> None:
        rx = 12.8 * abs(c) + 0.8
        shade = 0.55 + 0.45 * abs(c)
        cv.glow(20, 19, rx * 1.45, 17.5, (90, 180, 255), 0.28)
        cv.ellipse(20, 35.5, 9 * abs(c) + 2, 1.1, (46, 46, 46))

        def orb(u: float, v: float):
            d = math.hypot((u - 0.40) * 2, (v - 0.36) * 2)
            k = max(0.0, min(1.0, 1 - d * 0.85))
            col = lerp((20, 54, 138), (132, 232, 255), k)
            return scale(col, shade * self._light(tick, u, v))

        cv.ellipse(20, 19, rx, 13, orb)

    def draw(self, cv: Canvas, tick: int) -> None:
        c = math.cos(tick * self.SPIN_SPEED)
        if self.bmp is None:
            self._draw_orb(cv, tick, c)
            return
        w = 26 * abs(c) + 0.8
        shade = 0.55 + 0.45 * abs(c)
        x, y, h = 20 - w / 2, 6.0, 26.0
        cv.ellipse(20, 35.5, 9 * abs(c) + 2, 1.1, (46, 46, 46))      # shadow squeezes as it turns
        flip = (lambda u: 1 - u) if c < 0 else None                  # show the back when facing away
        cv.bitmap(self.bmp, x, y, w, h, u_map=flip,
                  post=lambda col, wx, wy: scale(col, shade * self._light(tick, (wx - x) / w, (wy - y) / h)))


def _os(name: str):
    def factory(**opts):
        return OSLogoScene(**{"os": name, **opts})
    factory.__name__ = f"os_{name}"
    factory.description = f"The {name} logo spinning like a coin with a moving shadow"  # type: ignore[attr-defined]
    return factory


os_arch, os_windows, os_apple = _os("arch"), _os("windows"), _os("apple")
