"""Pac-Man attract mode: eat dots with the ghosts behind you, grab the power pellet, turn around."""

from __future__ import annotations

import math
import random
from typing import Any, ClassVar

from animated_fetch.canvas import Canvas
from animated_fetch.color import lerp
from animated_fetch.scene import Scene

from . import font

YELLOW = (255, 221, 20)
BLUE = (34, 34, 230)
GHOSTS = ((255, 40, 40), (255, 150, 220))      # two ghosts leave enough maze to flee and be chased down
PELLET_X = 10.0
HOLD_TICKS = 8          # pause after the last ghost is eaten, before the loop restarts
FLICKER_AFTER = 8       # scared ghosts start flashing white after this many feast ticks
CHASE_SPEED = 0.8       # normal Pac-Man speed while eating dots
FEAST_SPEED = 1.4       # powered-up Pac-Man outruns the frightened ghosts from behind
FLEE_SPEED = 0.6        # frightened ghosts only ever run away from Pac-Man
TRAIN_STAGGER = 3.0     # extra gap to Pac-Man so the first ghost is visibly frightened for a beat


class PacmanScene(Scene):
    description = "Pac-Man attract mode: eat dots, grab the power pellet, then chase the frightened ghosts"
    options: ClassVar[dict[str, str]] = {"seed": "integer"}
    width, height, focus_y = 64.0, 20.0, 10.0
    Y = 10.0
    R = 5.0
    FRUIT_XS = (26.0, 38.0, 50.0)
    FRUIT_KINDS = ("cherry", "strawberry")

    def __init__(self, seed: int | None = None) -> None:
        self.seed = 0 if seed is None else seed
        self.rng = random.Random(self.seed)
        self.loop = -1
        self.reset()

    def reset(self) -> None:
        self.loop += 1
        self.phase = "chase"                  # pac runs left with ghosts behind; then "feast"
        self.x = self.width - self.R           # visible from the very first frame
        self.dots = [x for x in range(14, 62, 4) if x < self.x - self.R]
        self.pellet = True
        self.fright = 0
        step = 2 * self.R * 0.95 + 1.1        # body width + clearance so the train never overlaps
        self.ghosts: list[dict[str, Any]] = [
            dict(dx=step * (i + 1) + TRAIN_STAGGER, x=self.x + step * (i + 1) + TRAIN_STAGGER,
                 state="run", age=0) for i in range(len(GHOSTS))
        ]
        self.popups: list[dict[str, Any]] = []
        self.fruit: dict[str, Any] | None = {
            "x": self.rng.choice(self.FRUIT_XS),
            "kind": self.FRUIT_KINDS[self.loop % 2],
        }
        self.eaten = 0
        self.hold = 0                         # ticks left in the "all ghosts eaten" pause
        self.t = 0

    def step(self, tick: int) -> None:
        self.t += 1
        if self.phase == "chase":
            self.x -= CHASE_SPEED
            self.dots = [d for d in self.dots if d < self.x - self.R]
            if self.fruit is not None and self.x - self.R <= self.fruit["x"]:
                self.popups.append(dict(x=self.fruit["x"], text="100", age=0))
                self.fruit = None
            for g in self.ghosts:
                g["x"] = self.x + g["dx"] + 0.5 * math.sin(self.t / 3 + g["dx"])
            if self.x - self.R <= PELLET_X:
                self.phase, self.pellet, self.fright = "feast", False, 0
                for g in self.ghosts:
                    g["state"] = "scared"
        else:
            self.fright += 1
            for g in self.ghosts:
                if g["state"] == "eaten":
                    g["age"] += 1                     # eyes float up, then vanish
            if self.hold:                             # clear beat: Pac-Man stays, last score visible
                self.hold -= 1
                if self.hold == 0:
                    self.reset()                      # restart at once: no empty gap
                    return
            else:
                self.x = min(self.x + FEAST_SPEED, self.width - self.R)
                body_r = self.R * 0.95
                right_wall = self.width - body_r - 1.0
                scared = [g for g in self.ghosts if g["state"] == "scared"]
                # frightened ghosts keep running away from Pac-Man; the powered-up
                # Pac-Man is faster, so he chases them down from behind before the wall
                for g in scared:
                    g["x"] = min(g["x"] + FLEE_SPEED, right_wall)
                for g in self.ghosts:
                    # eat when the mouth reaches the ghost's leading edge, so the
                    # ghost is not hidden inside Pac-Man before it disappears
                    if g["state"] == "scared" and self.x + self.R >= g["x"] - self.R * 0.95:
                        g["state"], g["age"] = "eaten", 0
                        score = ("200", "400", "800", "1600")[self.eaten % 4]
                        self.eaten += 1
                        self.popups.append(dict(x=g["x"], text=score, age=0))
                if all(g["state"] == "eaten" for g in self.ghosts):
                    self.hold = HOLD_TICKS
        for p in self.popups:
            p["age"] += 1
        self.popups = [p for p in self.popups if p["age"] < 10]

    # ---- drawing ----
    def draw(self, cv: Canvas, tick: int) -> None:
        W, Y = self.width, self.Y
        lw = max(0.8, 1.3 / cv.scale)
        self._draw_maze(cv, lw)
        dot = max(0.7, 0.8)
        for d in self.dots:
            cv.rect(d - dot, Y - dot, 2 * dot, 2 * dot, (255, 200, 170))
        if self.pellet and (self.t // 3) % 2 == 0:
            cv.ellipse(PELLET_X, Y, 1.9, 1.9, (255, 200, 170))
        self._draw_fruit(cv)
        for g in self.ghosts:
            self._ghost(cv, g)
        self._pac(cv)
        for p in self.popups:
            tw = font.width(p["text"], 0.6)
            px = min(max(p["x"], tw / 2 + 0.5), W - tw / 2 - 0.5)
            font.text(cv, p["text"], px - tw / 2, Y - 5 - p["age"] * 0.25, 0.6, (80, 230, 230))

    def _draw_maze(self, cv: Canvas, lw: float) -> None:
        W, Y = self.width, self.Y
        wall = max(lw, 0.9)
        edge = lerp(BLUE, (0, 0, 0), 0.35)
        for y in (Y - 8.6, Y + 8.6):                              # outer boundary
            cv.rect(0, y - lw / 2, W, lw, edge)
        for y, out in ((Y - 7.2, Y - 8.6), (Y + 7.2, Y + 8.6)):
            x = 4.0
            while x < W - 4.0:                                     # bricks with gaps and tee stubs
                seg = min(7.2, W - 4.0 - x)
                cv.rect(x, y - wall / 2, seg, wall, BLUE)
                if seg > 4.0:
                    stub_x = x + seg * 0.5
                    cv.rect(stub_x - wall / 2, min(y, out), wall, abs(out - y), BLUE)
                x += seg + 1.4
        for x in (0.6, W - 0.6 - wall):                            # tunnel mouths at both ends
            cv.rect(x, Y - 8.6, wall, 3.3, edge)
            cv.rect(x, Y + 5.3, wall, 3.3, edge)
        hx0, hx1, hy0, hy1 = 0.8, 4.4, Y - 3.4, Y + 3.4            # ghost house off the lane
        cv.rect(hx0, hy0, hx1 - hx0, wall, BLUE)
        cv.rect(hx0, hy1 - wall, hx1 - hx0, wall, BLUE)
        cv.rect(hx0, hy0, wall, hy1 - hy0, BLUE)
        door = 1.1
        cv.rect(hx1 - wall, hy0, wall, (Y - door) - hy0, BLUE)
        cv.rect(hx1 - wall, Y + door, wall, hy1 - (Y + door), BLUE)

    def _draw_fruit(self, cv: Canvas) -> None:
        if self.fruit is None:
            return
        x, Y = self.fruit["x"], self.Y
        red, green = (235, 35, 55), (60, 190, 70)
        if self.fruit["kind"] == "cherry":
            cv.line(x - 0.8, Y + 0.8, x + 0.3, Y - 1.5, 0.45, green)
            cv.line(x + 0.9, Y + 1.0, x + 0.3, Y - 1.5, 0.45, green)
            cv.ellipse(x + 1.1, Y - 1.4, 0.8, 0.4, green)
            for cx, cy in ((x - 0.9, Y + 0.9), (x + 0.9, Y + 1.1)):
                cv.ellipse(cx, cy, 1.05, 1.05, red)
        else:
            cv.poly([(x, Y + 1.9), (x - 1.7, Y + 0.2), (x - 1.8, Y - 0.7),
                     (x - 0.9, Y - 1.2), (x, Y - 0.9), (x + 0.9, Y - 1.2),
                     (x + 1.8, Y - 0.7), (x + 1.7, Y + 0.2)], red)
            cv.poly([(x - 1.4, Y - 1.1), (x, Y - 2.0), (x + 1.4, Y - 1.1), (x, Y - 0.6)], green)
            for sx, sy in ((-0.8, 0.2), (0.7, 0.3), (0.0, 1.0)):
                cv.ellipse(x + sx, Y + sy, 0.28, 0.36, (255, 235, 180))

    def _pac(self, cv: Canvas) -> None:
        mouth = abs(math.sin(self.t * 0.9)) * 0.75                 # radians, opens and closes
        face = math.pi if self.phase == "chase" else 0.0
        cv.sector(self.x, self.Y, self.R, face + mouth, face + math.tau - mouth, YELLOW)

    def _ghost(self, cv: Canvas, g: dict) -> None:
        x, Y, R = g["x"], self.Y, self.R
        if g["state"] == "eaten":
            if g["age"] < 6:                                          # only the eyes survive, drifting up
                for ex in (-1.9, 1.9):
                    cv.ellipse(x + ex, Y - 1.6 - g["age"] * 0.45, 1.35, 1.7, (255, 255, 255))
                    cv.ellipse(x + ex + 0.55, Y - 1.5 - g["age"] * 0.45, 0.65, 0.8, (30, 40, 200))
            return
        idx = self.ghosts.index(g)
        facing = -1 if self.phase == "chase" else 1
        if g["state"] == "scared":
            flicker = self.fright > FLICKER_AFTER and (self.t // 2) % 2 == 0
            body = (240, 240, 250) if flicker else BLUE
        else:
            body = GHOSTS[idx]
        r = R * 0.95
        cy = Y - 0.5
        bottom = cy + r
        points: list[tuple[float, float]] = []
        for k in range(17):                                           # rounded dome
            a = math.pi + math.pi * k / 16
            points.append((x + r * math.cos(a), cy + r * math.sin(a)))
        legs = 3
        for k in range(25):                                           # scalloped feet
            t = k / 24
            px = x + r * (1 - 2 * t)
            wave = 0.5 - 0.5 * math.cos(math.tau * legs * t)
            points.append((px, bottom - R * 0.30 * wave))
        cv.poly(points, body)
        if g["state"] == "scared":
            for ex in (-1.7, 1.7):
                cv.rect(x + ex - 0.55, Y - 2.2, 1.15, 1.15, (255, 200, 170))
            for k in range(5):
                cv.rect(x - 3.2 + k * 1.6, Y + 1.6 + (k % 2) * 0.7, 0.9, 0.65, (255, 200, 170))
        else:
            for ex in (-1.9, 1.9):
                cv.ellipse(x + ex, Y - 1.6, 1.35, 1.7, (255, 255, 255))
                cv.ellipse(x + ex + 0.55 * facing, Y - 1.5, 0.65, 0.8, (30, 40, 200))


def pacman(**opts):
    return PacmanScene(**opts)
