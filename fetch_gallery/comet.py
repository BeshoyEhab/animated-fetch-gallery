"""One big fiery comet with a logo in its head; it hovers while its flames flow."""

from __future__ import annotations

import math

from animated_fetch.canvas import Bitmap, Canvas
from animated_fetch.logos import resolve_logo
from animated_fetch.scene import Scene


def _backing(colour_logo: Bitmap) -> tuple[int, int, int]:
    """Pick a dark or light medallion behind the logo so every logo stays readable."""
    cols = [c for row in colour_logo.rows for c in row if c is not None]
    if not cols:
        return (40, 20, 28)
    lum = sum(sum(c) for c in cols) / (3 * len(cols))
    return (238, 210, 158) if lum < 120 else (40, 20, 28)


class CometScene(Scene):
    accepts_logo = True
    width, height, focus_y = 44.0, 34.0, 20.0          # centred on the logo head (HEAD_Y)
    HEAD_R = 11.5
    TAIL = 27.0
    HEAD_X, HEAD_Y = 22.0, 20.0
    PERIOD = 112

    # tail direction (up-right) and its perpendicular
    TX, TY = 0.793, -0.608
    PX, PY = -0.608, -0.793
    TAIL_ANGLE = math.atan2(TY, TX)

    def __init__(self, logo: str | Bitmap | None = "python", seed: int | None = None) -> None:
        self.logo = resolve_logo(logo)
        self.core = _backing(self.logo) if self.logo is not None else (255, 246, 210)
        self.t = 0
        self.x, self.y = self.HEAD_X, self.HEAD_Y

    def reset(self) -> None:
        self.t = 0
        self.x, self.y = self.HEAD_X, self.HEAD_Y

    def step(self, tick: int) -> None:
        self.t = tick

    def _tail(self, cv: Canvas, ang: float, length: float, width: float, power: float,
              phase: float, colour, offset: float = 0.0, drift: float = 0.0,
              ripple: float = 1.0) -> None:
        """One flame tongue: wavy, licking edges and a tip that curls as it streams."""
        n = 20
        pts: list[tuple[float, float]] = []
        cx, cy = self.x, self.y
        for side in (1, -1):
            seq = range(n + 1) if side == 1 else range(n, -1, -1)
            for k in seq:
                s = k / n
                half = width * (1 - s) ** power
                # asymmetric licking along the two edges, growing toward the tip
                half *= 1.0 + 0.22 * ripple * math.sin(s * 8.5 + ang * 9 + phase + side * 0.85) \
                    * (0.25 + 0.75 * s)
                half = max(0.0, half)
                # waves travel from head to tip, and the tongue drifts sideways
                wave = math.sin(s * 9.5 - ang * 11 + phase) * 0.15 * width * math.sin(math.pi * s)
                w = offset + drift * s * s + wave + side * half
                pts.append((cx + self.TX * length * s + self.PX * w,
                            cy + self.TY * length * s + self.PY * w))
        cv.poly(pts, colour)

    def _streaks(self, cv: Canvas, ang: float) -> None:
        """Bright embers sliding down the tail without leaving its silhouette."""
        r = self.HEAD_R
        for k in range(6):
            u = ((ang / math.tau) * 4 + k / 6) % 1.0
            if u > 0.74:
                continue
            sy = u / 0.74
            half = r * 0.82 * (1 - sy) ** 1.05
            rad = min(1.55, max(0.35, half * 0.42))
            lat = math.sin(ang * 14 + k * 2.3) * max(0.0, half - rad) * 0.62
            dist = self.TAIL * 0.72 * u
            px = self.x + self.TX * dist + self.PX * lat
            py = self.y + self.TY * dist + self.PY * lat
            colour = (255, 244, 190) if k % 2 == 0 else (255, 214, 112)
            cv.ellipse(px, py, rad * 1.6, rad, colour)

    def _corona(self, cv: Canvas, ang: float) -> None:
        """Short flames licking off the rear of the fireball, swept back into the tail."""
        r = self.HEAD_R
        cx, cy = self.x, self.y
        for k in range(7):
            spread = (k - 3) / 3 * 1.55
            a = self.TAIL_ANGLE + spread + 0.14 * math.sin(ang * 5 + k * 1.3)
            sweep = self.TAIL_ANGLE + (a - self.TAIL_ANGLE) * 0.52
            base = 0.16
            p0 = (cx + r * 0.96 * math.cos(a - base), cy + r * 0.96 * math.sin(a - base))
            p1 = (cx + r * 0.96 * math.cos(a + base), cy + r * 0.96 * math.sin(a + base))
            tip_r = r * (1.09 + 0.10 * math.sin(ang * 8 + k * 1.7))
            p2 = (cx + tip_r * math.cos(sweep), cy + tip_r * math.sin(sweep))
            cv.poly([p0, p1, p2], (236, 72, 22) if k % 2 else (255, 126, 28))

    def draw(self, cv: Canvas, tick: int) -> None:
        self.t = tick
        ang = (tick % self.PERIOD) * math.tau / self.PERIOD
        r = self.HEAD_R
        cx, cy = self.x, self.y
        # warm glow: a tight halo plus a soft plume pushed back behind the head
        # (both plume glows sit on the tail axis and stay behind the head's front line)
        cv.glow(cx + self.TX * r * 1.6, cy + self.TY * r * 1.6, r * 1.9, r * 1.9,
                (255, 118, 28), 0.24 + 0.035 * math.sin(ang * 8))
        cv.glow(cx + self.TX * self.TAIL * 0.5, cy + self.TY * self.TAIL * 0.5, r * 0.85, r * 0.85,
                (255, 90, 24), 0.12)
        cv.glow(cx, cy, r * 1.02, r * 1.02, (255, 140, 40), 0.22)
        # streaming flames behind the head: side tongues peel off and curl back
        self._tail(cv, ang, self.TAIL, r * 0.92, 1.14, 0.0, (188, 42, 22))
        self._tail(cv, ang, self.TAIL * 0.78, r * 0.45, 0.95, 1.7, (176, 38, 22),
                   offset=r * 0.54, drift=r * 0.62, ripple=1.25)
        self._tail(cv, ang, self.TAIL * 0.72, r * 0.43, 0.95, 3.0, (182, 40, 22),
                   offset=-r * 0.52, drift=-r * 0.60, ripple=1.25)
        self._tail(cv, ang, self.TAIL * 0.86, r * 0.68, 1.04, 1.25, (255, 106, 24))
        self._tail(cv, ang, self.TAIL * 0.64, r * 0.34, 0.92, 2.5, (250, 96, 22),
                   offset=r * 0.42, drift=r * 0.44, ripple=1.2)
        self._tail(cv, ang, self.TAIL * 0.58, r * 0.33, 0.92, 3.6, (248, 92, 22),
                   offset=-r * 0.40, drift=-r * 0.42, ripple=1.2)
        self._tail(cv, ang, self.TAIL * 0.68, r * 0.43, 0.98, 2.3, (255, 192, 56))
        self._tail(cv, ang, self.TAIL * 0.46, r * 0.22, 0.86, 3.1, (255, 236, 164))
        self._corona(cv, ang)
        self._streaks(cv, ang)
        # fireball rings (fixed position, gently breathing glow)
        cv.ellipse(cx, cy, r, r, (188, 42, 22))
        cv.ellipse(cx, cy, r * 0.94, r * 0.94, (255, 104, 24))
        cv.ellipse(cx, cy, r * 0.87, r * 0.87, (255, 174, 44))
        cv.ellipse(cx, cy, r * 0.80, r * 0.80, (255, 226, 128))
        if self.logo is not None:
            # dark/light medallion fitted inside the head, with the logo centred on it
            cv.ellipse(cx, cy, r * 0.76, r * 0.76, (255, 214, 108))
            cv.ellipse(cx, cy, r * 0.72, r * 0.72, self.core)
            size = r * 1.36
            cv.bitmap(self.logo, cx - size / 2, cy - size / 2, size, size)
        else:
            # no logo: the core is just white-hot fire
            cv.ellipse(cx, cy, r * 0.56, r * 0.56, (255, 246, 210))
            cv.ellipse(cx, cy, r * 0.34, r * 0.34, (255, 255, 245))


def comet(**opts):
    return CometScene(**opts)
