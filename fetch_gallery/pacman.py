"""Pac-Man attract mode: eat dots with the ghosts behind you, grab the power pellet, turn around."""

from __future__ import annotations

import math

from animated_fetch.canvas import Canvas
from animated_fetch.color import lerp
from animated_fetch.scene import Scene

from . import font

YELLOW = (255, 221, 20)
BLUE = (34, 34, 230)
GHOSTS = ((255, 40, 40), (255, 150, 220), (40, 230, 230), (255, 160, 40))   # blinky pinky inky clyde
PELLET_X = 10.0
HOLD_TICKS = 8          # pause after the last ghost is eaten, before the loop restarts
FLICKER_AFTER = 8       # scared ghosts start flashing white after this many feast ticks
FLEE_SPEED = 1.15       # scared ghosts sprint faster than Pac-Man (0.9) and bounce off walls


class PacmanScene(Scene):
    width, height, focus_y = 64.0, 20.0, 10.0
    Y = 10.0
    R = 5.0

    def __init__(self, seed: int | None = None) -> None:
        self.reset()

    def reset(self) -> None:
        self.phase = "chase"                  # pac runs left with ghosts behind; then "feast"
        self.x = self.width - self.R           # visible from the very first frame
        self.dots = [x for x in range(14, 62, 4) if x < self.x - self.R]
        self.pellet = True
        self.fright = 0
        step = 2 * self.R * 0.95 + 1.1        # body width + clearance so the train never overlaps
        self.ghosts = [dict(dx=step * (i + 1), x=self.x + step * (i + 1), state="run", age=0) for i in range(4)]
        self.popups: list[dict] = []
        self.eaten = 0
        self.hold = 0                         # ticks left in the "all ghosts eaten" pause
        self.flee_dir = 1                     # scared convoy direction: +1 right, -1 left
        self.t = 0

    def step(self, tick: int) -> None:
        self.t += 1
        if self.phase == "chase":
            self.x -= 0.8
            self.dots = [d for d in self.dots if d < self.x - self.R]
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
                self.x = min(self.x + 0.9, self.width - self.R)
                body_r = self.R * 0.95
                left_wall, right_wall = body_r + 1.0, self.width - body_r - 1.0
                scared = [g for g in self.ghosts if g["state"] == "scared"]
                if scared:
                    # the whole frightened convoy sprints together so spacing never
                    # compresses; when the lead ghost reaches a wall the convoy
                    # bounces and runs back through Pac-Man instead of freezing
                    hi, lo = max(g["x"] for g in scared), min(g["x"] for g in scared)
                    if hi + self.flee_dir * FLEE_SPEED > right_wall:
                        self.flee_dir = -1
                    elif lo + self.flee_dir * FLEE_SPEED < left_wall:
                        self.flee_dir = 1
                    for g in scared:
                        g["x"] += self.flee_dir * FLEE_SPEED
                for g in self.ghosts:
                    if g["state"] == "scared":
                        # eat when the mouth reaches the ghost's leading edge, so the
                        # ghost is not hidden inside Pac-Man before it disappears
                        if self.x + self.R >= g["x"] - self.R * 0.95:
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
        W, Y, R = self.width, self.Y, self.R
        lw = max(0.8, 1.3 / cv.scale)
        for y in (Y - 7.2, Y + 7.2):                              # maze walls
            cv.rect(0, y - lw / 2, W, lw, BLUE)
        for y in (Y - 8.6, Y + 8.6):
            cv.rect(0, y - lw / 2, W, lw, lerp(BLUE, (0, 0, 0), 0.4))
        dot = max(0.7, 0.8)
        for d in self.dots:
            cv.rect(d - dot, Y - dot, 2 * dot, 2 * dot, (255, 200, 170))
        if self.pellet and (self.t // 3) % 2 == 0:
            cv.ellipse(PELLET_X, Y, 1.9, 1.9, (255, 200, 170))
        for g in self.ghosts:
            self._ghost(cv, g)
        self._pac(cv)
        for p in self.popups:
            tw = font.width(p["text"], 0.6)
            px = min(max(p["x"], tw / 2 + 0.5), W - tw / 2 - 0.5)
            font.text(cv, p["text"], px - tw / 2, Y - 5 - p["age"] * 0.25, 0.6, (80, 230, 230))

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
        facing = -1 if self.phase == "chase" else self.flee_dir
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
