"""Asteroids on autopilot: a ship shoots rocks into smaller rocks, forever."""

from __future__ import annotations

import itertools
import math
import random
from typing import ClassVar

from animated_fetch.canvas import Canvas
from animated_fetch.color import lerp, scale
from animated_fetch.scene import Scene

from . import font

RADIUS = {3: 6.0, 2: 3.4, 1: 1.8}
WHITE = (232, 232, 232)
ROCK_FILL = (34, 36, 46)
SHIP = (96, 222, 255)            # cyan hull: cool colours for the player, warm ones only for explosions
SHIP_FILL = (18, 54, 74)
FLAME_OUT, FLAME_IN = (70, 150, 255), (210, 244, 255)
BANNER = (120, 225, 255)
BANNER_TICKS = 22
FLASH_TICKS = 7
SHIELD = (110, 235, 255)
SHIELD_TICKS = 45
SHIELD_GRACE = 10
SAUCER_PERIOD = 90
SAUCER_FIRE_EVERY = 7
SAUCER_SPEED = 0.8
SAUCER_BONUS = 300
SAUCER_SHOT_SPEED = 1.3
SAUCER_SHOT_LIFE = 18


def _wrap_delta(d: float, size: float) -> float:
    return (d + size / 2) % size - size / 2


class AsteroidsScene(Scene):
    description = "Autopilot ship shoots and splits asteroids, surviving collisions and starting new waves"
    options: ClassVar[dict[str, str]] = {"seed": "integer", "rocks": "number of rocks (default: 5)"}
    width, height, focus_y = 64.0, 40.0, 20.0

    def __init__(self, seed: int | None = None, rocks: int = 5) -> None:
        self.seed = 0 if seed is None else seed
        self.rng = random.Random(self.seed)
        self.n_rocks = rocks
        crng = random.Random(7)                  # decoration uses its own RNG so gameplay stays reproducible
        self.stars = [(crng.uniform(0, self.width), crng.uniform(0, self.height), crng.random())
                      for _ in range(26)]
        self.reset()

    # ---- state ----
    def reset(self) -> None:
        self.rocks: list[dict] = []
        self.bullets: list[dict] = []
        self.debris: list[dict] = []
        self.flashes: list[dict] = []
        self.ship = dict(x=32.0, y=20.0, a=-math.pi / 2, vx=0.0, vy=0.0, alive=True, respawn=0, thrust=False)
        self.cooldown = 0
        self.thrust_hold = 0
        self.wave = 1
        self.banner: dict | None = None
        self.shield_ready = True
        self.shield_recharge = 0
        self.grace = 0
        self.t = 0
        self.saucer: dict | None = None
        self.saucer_timer = 40
        self.saucer_shots: list[dict] = []
        self.saucer_bonus: dict | None = None
        self._spawn_rocks()

    def _spawn_rocks(self) -> None:
        self.wave_timer = 0
        for _ in range(self.n_rocks):
            side = self.rng.random()
            x, y = (self.rng.choice([2.0, self.width - 2]), self.rng.uniform(0, self.height)) if side < 0.5 \
                else (self.rng.uniform(0, self.width), self.rng.choice([2.0, self.height - 2]))
            self.rocks.append(self._rock(x, y, 3))

    def _rock(self, x: float, y: float, size: int) -> dict:
        r = self.rng
        n = r.randint(9, 11)
        radii = [RADIUS[size] * r.uniform(0.72, 1.15) for _ in range(n)]
        heading, speed = r.uniform(0, math.tau), r.uniform(0.10, 0.22) * (4 - size) ** 0.6
        crng = random.Random(radii[0])
        craters = [(crng.uniform(0, math.tau), crng.uniform(0.15, 0.5), crng.uniform(0.12, 0.2))
                   for _ in range(2)] if size >= 2 else []
        return dict(x=x, y=y, size=size, a=r.uniform(0, math.tau), spin=r.uniform(-0.1, 0.1),
                    vx=speed * math.cos(heading), vy=speed * math.sin(heading), radii=radii,
                    craters=craters)

    def _boom(self, x: float, y: float, n: int = 6) -> None:
        self.flashes.append(dict(x=x, y=y, age=0, r=1.4 + 0.22 * n))
        for _ in range(n):
            a = self.rng.uniform(0, math.tau)
            self.debris.append(dict(x=x, y=y, vx=math.cos(a) * self.rng.uniform(0.2, 0.7),
                                    vy=math.sin(a) * self.rng.uniform(0.2, 0.7), age=0))

    def _break_shield(self, x: float, y: float) -> None:
        self.shield_ready = False
        self.shield_recharge = SHIELD_TICKS
        self.grace = SHIELD_GRACE
        self.flashes.append(dict(x=x, y=y, age=0, r=3.4, shield=True))

    def _split_rock(self, k: dict, away_from: tuple[float, float] | None = None) -> None:
        self.rocks.remove(k)
        if k["size"] <= 1:
            return
        W, H = self.width, self.height
        for sign in (-1, 1):
            child = self._rock(k["x"], k["y"], k["size"] - 1)
            if away_from is not None:
                ax = _wrap_delta(k["x"] - away_from[0], W)
                ay = _wrap_delta(k["y"] - away_from[1], H)
                angle = math.atan2(ay, ax) if math.hypot(ax, ay) > 1e-6 else -math.pi / 2
                ux, uy = math.cos(angle), math.sin(angle)
                heading = angle + 0.55 * sign
                child["vx"], child["vy"] = 0.38 * math.cos(heading), 0.38 * math.sin(heading)
                child["x"] = (k["x"] + ux * 1.6 - uy * sign * 0.8) % W
                child["y"] = (k["y"] + uy * 1.6 + ux * sign * 0.8) % H
            self.rocks.append(child)

    def _spawn_saucer(self) -> None:
        from_left = self.rng.random() < 0.5
        self.saucer = dict(
            x=-4.0 if from_left else self.width + 4.0,
            y=self.rng.choice((8.0, 12.0, 28.0, 32.0)),
            vx=SAUCER_SPEED if from_left else -SAUCER_SPEED,
            fire=SAUCER_FIRE_EVERY,
        )

    def _step_saucer(self) -> None:
        sc = self.saucer
        if sc is None:
            return
        sc["x"] += sc["vx"]
        if (sc["vx"] > 0 and sc["x"] > self.width + 4.0) or (sc["vx"] < 0 and sc["x"] < -4.0):
            self.saucer = None
            self.saucer_timer = SAUCER_PERIOD
            return
        s = self.ship
        if not s["alive"]:
            return
        sc["fire"] -= 1
        if sc["fire"] > 0:
            return
        sc["fire"] = SAUCER_FIRE_EVERY
        dx, dy = s["x"] - sc["x"], s["y"] - sc["y"]
        d = math.hypot(dx, dy) or 1.0
        self.saucer_shots.append(dict(x=sc["x"], y=sc["y"],
                                      vx=SAUCER_SHOT_SPEED * dx / d, vy=SAUCER_SHOT_SPEED * dy / d,
                                      life=SAUCER_SHOT_LIFE))

    # ---- simulation ----
    def step(self, tick: int) -> None:
        W, H = self.width, self.height
        self.t = tick
        if self.grace > 0:
            self.grace -= 1
        if self.shield_recharge > 0:
            self.shield_recharge -= 1
            if self.shield_recharge == 0:
                self.shield_ready = True
        for k in self.rocks:
            k["x"], k["y"], k["a"] = (k["x"] + k["vx"]) % W, (k["y"] + k["vy"]) % H, k["a"] + k["spin"]
        s = self.ship
        if s["alive"]:
            self._autopilot()
        else:
            s["respawn"] -= 1
            if s["respawn"] <= 0:
                s.update(x=W / 2, y=H / 2, vx=0.0, vy=0.0, alive=True)
                self.shield_ready, self.shield_recharge, self.grace = True, 0, 0
        for b in self.bullets:
            b["x"], b["y"], b["life"] = (b["x"] + b["vx"]) % W, (b["y"] + b["vy"]) % H, b["life"] - 1
        for shot in self.saucer_shots:
            shot["x"] += shot["vx"]
            shot["y"] += shot["vy"]
            shot["life"] -= 1
        self.saucer_shots = [sh for sh in self.saucer_shots if sh["life"] > 0
                             and -2 <= sh["x"] <= W + 2 and -2 <= sh["y"] <= H + 2]
        if self.saucer is not None:
            self._step_saucer()
        if self.saucer is None:
            self.saucer_timer -= 1
            if self.saucer_timer <= 0:
                self._spawn_saucer()
        self._collide()
        self.bullets = [b for b in self.bullets if b["life"] > 0]
        self.saucer_shots = [sh for sh in self.saucer_shots if sh["life"] > 0]
        for d in self.debris:
            d["x"] += d["vx"]
            d["y"] += d["vy"]
            d["age"] += 1
        self.debris = [d for d in self.debris if d["age"] < 9]
        for f in self.flashes:
            f["age"] += 1
        self.flashes = [f for f in self.flashes if f["age"] < FLASH_TICKS]
        if self.banner:
            self.banner["age"] += 1
            if self.banner["age"] >= BANNER_TICKS:
                self.banner = None
        if self.saucer_bonus:
            self.saucer_bonus["age"] += 1
            if self.saucer_bonus["age"] >= BANNER_TICKS:
                self.saucer_bonus = None
        if not self.rocks:
            self.wave_timer += 1
            if self.wave_timer > 15:
                self.n_rocks = min(7, self.n_rocks + (1 if self.n_rocks < 7 else 0))
                self.bullets = []
                self.wave += 1
                self.banner = dict(text=f"WAVE {self.wave}", age=0)
                self._spawn_rocks()

    def _autopilot(self) -> None:
        s, W, H = self.ship, self.width, self.height
        s["x"] = (s["x"] + s["vx"]) % W
        s["y"] = (s["y"] + s["vy"]) % H
        s["vx"] += (W / 2 - s["x"]) * 0.0015
        s["vy"] += (H / 2 - s["y"]) * 0.0015
        s["vx"] *= 0.97
        s["vy"] *= 0.97
        self.thrust_hold = max(0, self.thrust_hold - 1)
        s["thrust"] = self.thrust_hold > 0
        def dist(k):
            return math.hypot(_wrap_delta(k["x"] - s["x"], W), _wrap_delta(k["y"] - s["y"], H))
        tgt = None
        if self.saucer is not None and dist(self.saucer) <= 34:
            tgt = self.saucer
        elif self.rocks:
            tgt = min(self.rocks, key=dist)
        if tgt is None:
            return
        dx, dy = _wrap_delta(tgt["x"] - s["x"], W), _wrap_delta(tgt["y"] - s["y"], H)
        tgt_vy = tgt.get("vy", 0.0)
        for _ in range(2):                       # lead the target: aim where it will be when the bullet arrives
            t_hit = math.hypot(dx, dy) / 2.4
            dx = _wrap_delta(tgt["x"] + tgt["vx"] * t_hit - s["x"], W)
            dy = _wrap_delta(tgt["y"] + tgt_vy * t_hit - s["y"], H)
        want = math.atan2(dy, dx)
        diff = (want - s["a"] + math.pi) % math.tau - math.pi
        s["a"] += max(-0.45, min(0.45, diff))
        if abs(diff) > 0.3:                      # swinging round to a new target: burn the thruster
            self.thrust_hold = max(self.thrust_hold, 3)
        self.cooldown -= 1
        target_radius = 2.4 if tgt is self.saucer else RADIUS[tgt["size"]]
        tolerance = max(0.05, math.atan2(target_radius * 0.7, max(dist(tgt), 1.0)))
        if abs(diff) < tolerance and self.cooldown <= 0 and math.hypot(dx, dy) < 34:
            self.bullets.append(dict(x=s["x"] + 2.6 * math.cos(s["a"]), y=s["y"] + 2.6 * math.sin(s["a"]),
                                     vx=2.4 * math.cos(s["a"]), vy=2.4 * math.sin(s["a"]), life=14))
            self.cooldown = 3
            self.thrust_hold = 4                 # recoil burn keeps the flame lit between shots
            s["vx"] -= 0.04 * math.cos(s["a"])
            s["vy"] -= 0.04 * math.sin(s["a"])

    def _swept_circle(self, b: dict, x: float, y: float, radius: float) -> bool:
        """Does the shot's path during this tick pass through the circle? (no tunnelling)"""
        x1, y1 = _wrap_delta(b["x"] - x, self.width), _wrap_delta(b["y"] - y, self.height)
        x0, y0 = x1 - b["vx"], y1 - b["vy"]
        sx, sy = x1 - x0, y1 - y0
        speed2 = sx * sx + sy * sy
        t = 0.0 if speed2 == 0 else max(0.0, min(1.0, -(x0 * sx + y0 * sy) / speed2))
        return math.hypot(x0 + t * sx, y0 + t * sy) < radius

    def _swept_hit(self, b: dict, k: dict) -> bool:
        return self._swept_circle(b, k["x"], k["y"], RADIUS[k["size"]] * 0.95)

    def _collide(self) -> None:
        W, H = self.width, self.height
        s = self.ship
        if self.saucer is not None:
            for b in list(self.bullets):
                if self._swept_circle(b, self.saucer["x"], self.saucer["y"], 2.4):
                    sc = self.saucer
                    self.saucer = None
                    self.saucer_timer = SAUCER_PERIOD
                    self._boom(sc["x"], sc["y"], 6)
                    self.saucer_bonus = dict(text=str(SAUCER_BONUS), x=sc["x"], y=sc["y"], age=0)
                    b["life"] = 0
                    break
        if s["alive"] and self.grace == 0:
            for k in list(self.rocks):
                if math.hypot(_wrap_delta(k["x"] - s["x"], W), _wrap_delta(k["y"] - s["y"], H)) < RADIUS[k["size"]] + 1.2:
                    if self.shield_ready:
                        self._break_shield(s["x"], s["y"])
                        self._boom(k["x"], k["y"], 5 + 2 * k["size"])
                        self._split_rock(k, away_from=(s["x"], s["y"]))
                    else:
                        s["alive"], s["respawn"] = False, 22
                        self._boom(s["x"], s["y"], 10)
                    break
        for shot in list(self.saucer_shots):
            if shot["life"] <= 0:
                continue
            for k in list(self.rocks):
                if self._swept_circle(shot, k["x"], k["y"], RADIUS[k["size"]] * 0.95):
                    shot["life"] = 0
                    self._boom(k["x"], k["y"], 5 + 2 * k["size"])
                    self._split_rock(k)
                    break
        if s["alive"] and self.grace == 0:
            for shot in list(self.saucer_shots):
                if shot["life"] <= 0:
                    continue
                if math.hypot(shot["x"] - s["x"], shot["y"] - s["y"]) < 2.2:
                    shot["life"] = 0
                    if self.shield_ready:
                        self._break_shield(s["x"], s["y"])
                    else:
                        s["alive"], s["respawn"] = False, 22
                        self._boom(s["x"], s["y"], 10)
                    break
        for b in list(self.bullets):
            for k in list(self.rocks):
                if self._swept_hit(b, k):
                    b["life"] = 0
                    self._boom(k["x"], k["y"], 5 + 2 * k["size"])
                    self._split_rock(k)
                    break
        self.saucer_shots = [shot for shot in self.saucer_shots if shot["life"] > 0]

    # ---- drawing ----
    def _draw_saucer(self, cv: Canvas, tick: int, lw: float) -> None:
        if self.saucer is None:
            return
        sc = self.saucer
        for cx, cy in self._copies(sc["x"], sc["y"], 6.0):
            hull = [(cx - 4.4, cy), (cx - 2.7, cy + 1.25), (cx + 2.7, cy + 1.25), (cx + 4.4, cy),
                    (cx + 2.3, cy - 1.05), (cx - 2.3, cy - 1.05)]
            cv.poly(hull, (88, 100, 124))
            cv.ellipse(cx, cy - 1.15, 1.9, 1.05, (160, 205, 232))
            cv.line(cx - 1.1, cy - 1.6, cx + 0.9, cy - 1.6, lw, (225, 245, 255))
            for i in range(5):
                blink = (tick // 3 + i) % 2 == 0
                cv.ellipse(cx - 3.0 + i * 1.5, cy + 0.35, 0.36, 0.36,
                           (255, 196, 82) if blink else (255, 108, 46))
            for p0, p1 in itertools.pairwise([*hull, hull[0]]):
                cv.line(*p0, *p1, lw, (222, 232, 246))

    def _draw_shield(self, cv: Canvas, tick: int, lw: float) -> None:
        s = self.ship
        if not s["alive"]:
            return
        if self.shield_ready:
            pulse = 0.25 + 0.25 * math.sin(tick * 0.35)
            col = lerp(SHIELD, (160, 245, 255), pulse)
            radius = 4.0 + 0.25 * math.sin(tick * 0.35)
        elif self.shield_recharge > 0:
            if (tick // 2) % 2 == 0:
                return
            col = lerp((30, 90, 120), (90, 200, 230), 0.5)
            radius = 4.0
        else:
            return
        for cx, cy in self._copies(s["x"], s["y"], radius + 1.0):
            for k in range(12):
                a0 = k * math.tau / 12
                a1 = a0 + math.tau / 12 * 0.64
                pts = [(cx + radius * math.cos(a0 + (a1 - a0) * q / 4),
                        cy + radius * math.sin(a0 + (a1 - a0) * q / 4)) for q in range(5)]
                for p0, p1 in itertools.pairwise(pts):
                    cv.line(*p0, *p1, lw * 1.2, col)

    def _copies(self, x: float, y: float, margin: float):
        """Yield (x, y) for the object and for any wrapped copy that pokes into the view."""
        W, H = self.width, self.height
        for ox in (-W, 0.0, W):
            for oy in (-H, 0.0, H):
                cx, cy = x + ox, y + oy
                if -margin <= cx <= W + margin and -margin <= cy <= H + margin:
                    yield cx, cy

    def draw(self, cv: Canvas, tick: int) -> None:
        lw = max(0.7, 1.2 / cv.scale)
        for sx, sy, ph in self.stars:                                   # faint twinkling backdrop
            tw = 0.55 + 0.45 * math.sin(tick * 0.3 + ph * 20)
            cv.ellipse(sx, sy, 0.32, 0.32, scale((120, 135, 190), tw * (0.5 + 0.5 * ph)))
        for k in self.rocks:
            n = len(k["radii"])
            pts = [(math.cos(k["a"] + i * math.tau / n) * r, math.sin(k["a"] + i * math.tau / n) * r)
                   for i, r in enumerate(k["radii"])]
            for cx, cy in self._copies(k["x"], k["y"], RADIUS[k["size"]] * 1.2):
                cv.poly([(cx + px, cy + py) for px, py in pts], ROCK_FILL)
                for ca, cd, cr in k["craters"]:
                    a = k["a"] + ca
                    rr = RADIUS[k["size"]]
                    cv.ellipse(cx + math.cos(a) * cd * rr, cy + math.sin(a) * cd * rr,
                               cr * rr, cr * rr, (20, 22, 30))
                for i in range(n):
                    (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
                    cv.line(cx + ax, cy + ay, cx + bx, cy + by, lw, WHITE)
        for d in self.debris:                                           # sparks: hot yellow cooling to red
            col = lerp((255, 236, 150), (170, 40, 16), d["age"] / 8)
            cv.line(d["x"], d["y"], d["x"] + d["vx"] * 2, d["y"] + d["vy"] * 2, lw, col)
        for f in self.flashes:                                          # fireball plus an expanding ring
            u = f["age"] / FLASH_TICKS
            r = f["r"]
            if f.get("shield"):
                cv.glow(f["x"], f["y"], r * (1.5 + 1.6 * u), r * (1.5 + 1.6 * u), (150, 240, 255), 0.7 * (1 - u))
                ring = r * (0.7 + 2.2 * u)
                pts = [(f["x"] + ring * math.cos(q * math.tau / 20), f["y"] + ring * math.sin(q * math.tau / 20))
                       for q in range(21)]
                for p0, p1 in itertools.pairwise(pts):
                    cv.line(*p0, *p1, lw, lerp((170, 245, 255), (30, 80, 140), u))
                continue
            cv.glow(f["x"], f["y"], r * (1.6 + 1.4 * u), r * (1.6 + 1.4 * u), (255, 120, 30), 0.8 * (1 - u))
            cv.ellipse(f["x"], f["y"], r * 0.9 * (1 - u) + 0.3, r * 0.9 * (1 - u) + 0.3,
                       lerp((255, 244, 190), (255, 150, 50), u))
            ring = r * (0.8 + 2.4 * u)
            pts = [(f["x"] + ring * math.cos(q * math.tau / 20), f["y"] + ring * math.sin(q * math.tau / 20))
                   for q in range(21)]
            for p0, p1 in itertools.pairwise(pts):
                cv.line(*p0, *p1, lw, lerp((255, 200, 90), (120, 40, 20), u))
        self._draw_saucer(cv, tick, lw)
        self._draw_shield(cv, tick, lw)
        s = self.ship
        if s["alive"] or (s["respawn"] < 8 and tick % 2):               # blink while respawning
            a = s["a"]
            for x, y in self._copies(s["x"], s["y"], 4.0):
                def P(r, da=0.0, x=x, y=y):
                    return (x + r * math.cos(a + da), y + r * math.sin(a + da))
                if s["thrust"]:
                    flick = 0.8 + 0.5 * ((tick * 7) % 3) / 2
                    cv.poly([P(1.1, math.pi + 0.55), P(3.4 * flick, math.pi), P(1.1, math.pi - 0.55)], FLAME_OUT)
                    cv.poly([P(1.1, math.pi + 0.3), P(2.2 * flick, math.pi), P(1.1, math.pi - 0.3)], FLAME_IN)
                nose, left, tail, right = P(2.8), P(2.2, 2.5), P(1.0, math.pi), P(2.2, -2.5)
                cv.poly([nose, left, tail, right], SHIP_FILL)
                for p, q in ((nose, left), (left, tail), (tail, right), (right, nose)):
                    cv.line(*p, *q, lw, SHIP)
        dot = max(0.5, 0.7 / cv.scale)
        for b in self.bullets:
            for cx, cy in self._copies(b["x"], b["y"], 2.0):
                if b["life"] >= 13:                                      # muzzle flash on the first frames
                    cv.glow(cx, cy, 2.4, 2.4, (170, 235, 255), 0.7)
                cv.ellipse(cx, cy, dot, dot, (235, 252, 255))
        for shot in self.saucer_shots:
            for cx, cy in self._copies(shot["x"], shot["y"], 2.0):
                cv.glow(cx, cy, 2.2, 2.2, (255, 140, 40), 0.55)
                cv.line(cx - shot["vx"] * 1.6, cy - shot["vy"] * 1.6, cx, cy, lw, (255, 150, 60))
                cv.ellipse(cx, cy, dot * 1.35, dot * 1.35, (255, 194, 96))
        if self.banner:
            text = self.banner["text"]
            fade = min(1.0, (BANNER_TICKS - self.banner["age"]) / 8)
            cell = 0.9
            tw = font.width(text, cell)
            font.text(cv, text, (self.width - tw) / 2, 6.0, cell, scale(BANNER, fade))
        if self.saucer_bonus:
            bonus = self.saucer_bonus
            fade = min(1.0, (BANNER_TICKS - bonus["age"]) / 8)
            cell = 0.9
            tw = font.width(bonus["text"], cell)
            bx = min(max(bonus["x"] - tw / 2, 1.0), self.width - tw - 1.0)
            by = max(0.5, bonus["y"] - 6.0 - bonus["age"] * 0.2)
            font.text(cv, bonus["text"], bx, by, cell, scale((120, 235, 255), fade))


def asteroids(**opts):
    return AsteroidsScene(**opts)
