"""One big fiery comet with a logo in its head; it flies while its flames flow."""

from __future__ import annotations

import math
import random
from typing import ClassVar

from animated_fetch.canvas import Bitmap, Canvas
from animated_fetch.color import lerp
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
    description = "A big fiery comet with a logo in its head and a flowing flame tail"
    options: ClassVar[dict[str, str]] = {"logo": "logo name or none (default: python)", "seed": "integer"}
    width, height, focus_y = 44.0, 34.0, 20.0          # centred on the logo head (HEAD_Y)
    HEAD_R = 11.5
    TAIL = 27.0
    HEAD_X, HEAD_Y = 22.0, 20.0
    PERIOD = 112
    FLIGHT_PERIOD = 160
    EMBER_LIFE = 18

    # tail direction (up-right) and its perpendicular; refreshed by _flight
    TX, TY = 0.793, -0.608
    PX, PY = -0.608, -0.793
    TAIL_ANGLE = math.atan2(TY, TX)

    def __init__(self, logo: str | Bitmap | None = "python", seed: int | None = None) -> None:
        self.logo = resolve_logo(logo)
        self.core = _backing(self.logo) if self.logo is not None else (255, 246, 210)
        self.seed = 0 if seed is None else seed
        self.rng = random.Random(self.seed)
        self.embers: list[dict] = []
        self.vx = self.vy = 0.0
        self.tail_len = self.TAIL
        self.reset()

    def reset(self) -> None:
        self.t = 0
        self.embers = []
        self.rng = random.Random(self.seed)
        self._flight(0)

    def _flight(self, tick: int) -> None:
        k = math.tau / self.FLIGHT_PERIOD
        ang = tick * k
        self.x = self.HEAD_X + 2.0 * math.sin(ang)
        self.y = self.HEAD_Y + 1.0 * math.sin(2.0 * ang)
        self.vx = 2.0 * k * math.cos(ang)
        self.vy = 2.0 * k * math.cos(2.0 * ang)
        speed = math.hypot(self.vx, self.vy)
        if speed > 1e-9:
            self.TX, self.TY = -self.vx / speed, -self.vy / speed
        self.PX, self.PY = self.TY, -self.TX
        self.TAIL_ANGLE = math.atan2(self.TY, self.TX)
        limits = []
        if self.TX > 1e-9:
            limits.append((self.width - self.x) / self.TX)
        elif self.TX < -1e-9:
            limits.append(-self.x / self.TX)
        if self.TY > 1e-9:
            limits.append((self.height - self.y) / self.TY)
        elif self.TY < -1e-9:
            limits.append(-self.y / self.TY)
        edge = min(limits) if limits else self.TAIL
        self.tail_len = min(self.TAIL, max(0.0, edge - 1.0))

    def step(self, tick: int) -> None:
        self.t = tick
        self._flight(tick)
        if tick % 2 == 0:
            s = self.rng.uniform(0.25, 0.95)
            spread = self.rng.uniform(-1.0, 1.0) * self.HEAD_R * 0.5 * (1.0 - 0.6 * s)
            ex = self.x + self.TX * self.tail_len * s + self.PX * spread
            ey = self.y + self.TY * self.tail_len * s + self.PY * spread
            drift = self.rng.uniform(0.18, 0.45)
            side = self.rng.uniform(-0.22, 0.22)
            self.embers.append(dict(x=ex, y=ey, vx=self.TX * drift + self.PX * side,
                                    vy=self.TY * drift + self.PY * side, age=0,
                                    life=self.rng.randint(12, self.EMBER_LIFE)))
        for e in self.embers:
            e["x"] += e["vx"]
            e["y"] += e["vy"]
            e["age"] += 1
        self.embers = [e for e in self.embers if e["age"] < e["life"]]

    def _flame(self, cv: Canvas, ang: float, length: float, width: float, power: float,
               phase: float, colour, flutter: float = 1.0) -> None:
        """One layer of the single flame plume: a wavy teardrop streaming back from the head.

        Every layer shares the same centreline so the nested cores stay inside the outer
        silhouette and the whole plume reads as one continuous fire shape, not separate jets.
        """
        n = 28
        cx, cy = self.x, self.y
        bend = -0.11 * width                       # curl the tip gently to one side
        pts: list[tuple[float, float]] = []
        for side in (1, -1):
            seq = range(n + 1) if side == 1 else range(n, -1, -1)
            for k in seq:
                s = k / n
                arch = math.sin(math.pi * s)
                half = width * (1 - s) ** power
                # licking edges, strongest mid-plume, zero at base and tip; sides differ slightly
                half *= 1.0 + 0.17 * flutter * arch * math.sin(s * 10.5 - ang * 7 + phase + side * 0.8)
                half = max(0.0, half)
                # the centreline itself ripples and curls near the tip
                centre = bend * s * s + 0.08 * width * flutter * arch * math.sin(s * 7.5 - ang * 9 + phase)
                dist = length * s
                px = cx + self.TX * dist + self.PX * (centre + side * half)
                py = cy + self.TY * dist + self.PY * (centre + side * half)
                pts.append((px, py))
        cv.poly(pts, colour)

    def _streaks(self, cv: Canvas, ang: float) -> None:
        """Bright embers sliding down the middle of the plume, always inside its silhouette."""
        r = self.HEAD_R
        for k in range(7):
            u = (ang / math.tau * 3 + k / 7) % 1.0
            s = 0.14 + 0.72 * u
            half = r * 0.95 * (1 - s) ** 1.25
            lat = math.sin(ang * 8 + k * 2.3) * half * 0.34
            centre = -0.11 * r * s * s + 0.08 * r * math.sin(math.pi * s) * math.sin(s * 7.5 - ang * 9)
            dist = self.tail_len * s
            px = self.x + self.TX * dist + self.PX * (centre + lat)
            py = self.y + self.TY * dist + self.PY * (centre + lat)
            rad = max(0.35, min(1.5, half * 0.35))
            colour = (255, 246, 196) if k % 2 == 0 else (255, 214, 112)
            cv.ellipse(px, py, rad * 1.6, rad, colour)

    def draw(self, cv: Canvas, tick: int) -> None:
        self.t = tick
        self._flight(tick)
        ang = (tick % self.PERIOD) * math.tau / self.PERIOD
        r = self.HEAD_R
        cx, cy = self.x, self.y
        for e in self.embers:                             # drifting embers cool and shrink
            u = e["age"] / e["life"]
            col = lerp((255, 232, 150), (150, 44, 16), u)
            rad = max(0.25, 0.75 * (1.0 - 0.55 * u))
            if u < 0.4:
                cv.glow(e["x"], e["y"], 1.5, 1.5, (255, 130, 40), 0.3 * (1.0 - u / 0.4))
            cv.ellipse(e["x"], e["y"], rad, rad, col)
        pulse = 0.5 + 0.5 * math.sin(tick * 0.32)
        # warm glow: a tight halo plus a soft plume pushed back behind the head
        # (both plume glows sit on the tail axis and stay behind the head's front line)
        cv.glow(cx + self.TX * r * 1.6, cy + self.TY * r * 1.6, r * (1.85 + 0.15 * pulse),
                r * (1.85 + 0.15 * pulse), (255, 118, 28), 0.24 + 0.06 * pulse)
        cv.glow(cx + self.TX * self.tail_len * 0.5, cy + self.TY * self.tail_len * 0.5, r * 0.85, r * 0.85,
                (255, 90, 24), 0.12)
        cv.glow(cx, cy, r * (1.02 + 0.06 * pulse), r * (1.02 + 0.06 * pulse),
                (255, 160, 60), 0.18 + 0.08 * pulse)
        # one continuous flame plume: dark outer envelope with nested hotter cores
        self._flame(cv, ang, self.tail_len, r * 1.0, 1.25, 0.0, (168, 34, 18), flutter=1.0)
        self._flame(cv, ang, self.tail_len * 0.86, r * 0.78, 1.18, 1.3, (226, 70, 20), flutter=1.05)
        self._flame(cv, ang, self.tail_len * 0.68, r * 0.54, 1.08, 2.4, (255, 132, 28), flutter=1.1)
        self._flame(cv, ang, self.tail_len * 0.50, r * 0.34, 0.98, 3.2, (255, 202, 78), flutter=1.15)
        self._flame(cv, ang, self.tail_len * 0.34, r * 0.18, 0.88, 4.1, (255, 240, 180), flutter=1.2)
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
