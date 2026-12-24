import itertools
import math

import pytest
from animated_fetch.canvas import Bitmap, Canvas
from animated_fetch.frame import Size, visible_width
from animated_fetch.logos import available_logos, get_logo
from animated_fetch.panels.scene import ScenePanel
from animated_fetch.scene import available_scenes, make_scene

NEW_SCENES = ["mug-python", "mug-rust", "mug-javascript", "mug-typescript", "mug-go",
              "os-arch", "os-windows", "os-apple", "asteroids", "pacman", "comet"]


def test_entry_points_register_everything():
    assert set(NEW_SCENES) <= set(available_scenes())
    assert {"rust", "javascript", "typescript", "go", "arch", "windows", "apple"} <= set(available_logos())


@pytest.mark.parametrize("name", ["rust", "javascript", "typescript", "go", "arch", "windows", "apple"])
def test_logos_have_pixels_and_transparency(name):
    bmp = get_logo(name)
    flat = [c for row in bmp.rows for c in row]
    assert 0.1 < sum(c is not None for c in flat) / len(flat) < 0.95


@pytest.mark.parametrize("name", NEW_SCENES)
@pytest.mark.parametrize("cols,rows", [(24, 10), (80, 30), (160, 60)])
def test_every_scene_renders_at_any_size(name, cols, rows):
    panel = ScenePanel(name, eggs=False, max_scale=None, color="truecolor", seed=1)
    panel.preferred_size(Size(cols, rows))
    for t in (0.0, 1.3, 4.0):
        frame = panel.render(Size(cols, rows), type("C", (), {"elapsed": t, "tick": 0, "fps": 10})())
        assert len(frame.lines) == rows and all(visible_width(line) == cols for line in frame.lines)


@pytest.mark.parametrize("name", ["asteroids", "pacman", "os-arch", "mug-rust"])
def test_long_run_is_stable(name):
    scene = make_scene(name, seed=7)
    cv = Canvas(120, 80, scene.width, scene.height)
    for t in range(1, 1500):                      # 2.5 minutes of simulated time
        scene.step(t)
        if t % 50 == 0:
            scene.draw(cv, t)


def test_asteroids_shoots_splits_and_starts_new_waves():
    scene = make_scene("asteroids", seed=2)
    sizes, waves = set(), 0
    for t in range(1, 2500):
        was_empty = not scene.rocks
        scene.step(t)
        sizes |= {k["size"] for k in scene.rocks}
        waves += was_empty and bool(scene.rocks)
    assert sizes >= {1, 2, 3} and waves >= 1
    assert all(0 <= k["x"] < scene.width and 0 <= k["y"] < scene.height for k in scene.rocks)


def test_pacman_cycle_eats_dots_then_ghosts_then_resets():
    scene = make_scene("pacman")
    phases, min_dots, resets, last_x = set(), 99, 0, scene.x
    for t in range(1, 600):
        scene.step(t)
        phases.add(scene.phase)
        min_dots = min(min_dots, len(scene.dots))
        resets += scene.x > last_x + 20 or (scene.phase == "chase" and last_x < 0 and scene.x > 60)
        last_x = scene.x
    assert phases == {"chase", "feast"} and min_dots == 0
    assert any(g["state"] == "eaten" for g in scene.ghosts) or scene.phase == "chase"


def test_pacman_ghosts_all_eaten_before_exit():
    scene = make_scene("pacman")
    seen_eaten = 0
    for t in range(1, 400):
        scene.step(t)
        if scene.phase == "feast":
            seen_eaten = max(seen_eaten, sum(g["state"] == "eaten" for g in scene.ghosts))
    assert len(scene.ghosts) == 2
    assert seen_eaten == len(scene.ghosts)


def test_os_logo_spins_and_flips():
    scene = make_scene("os-arch")
    widths = []
    for t in range(0, 60, 3):
        cv = Canvas(40, 40, 40, 40)
        scene.draw(cv, t)
        widths.append(sum(c is not None for c in cv.rows[16]))
    assert max(widths) > 3 * min(widths) + 1


def _os_frame(tick, *, os_name="arch", **options):
    scene = make_scene(f"os-{os_name}", seed=1, **options)
    cv = Canvas(80, 80, scene.width, scene.height)
    scene.draw(cv, tick)
    return scene, cv


def _blue_logo_pixels(cv):
    return [
        (i, j, c)
        for j, row in enumerate(cv.rows)
        for i, c in enumerate(row)
        if c and c[2] > c[0] + 30 and c[2] > 100 and c[1] > 60
    ]


def test_os_logo_has_cylindrical_shading_with_darker_edges():
    _, cv = _os_frame(0)
    pts = _blue_logo_pixels(cv)
    assert pts
    by_col = {}
    for i, _, c in pts:
        by_col.setdefault(i, []).append(sum(c) / 3)
    xs = sorted(by_col)
    assert len(xs) > 12
    edges = [lum for x in (xs[0], xs[1], xs[-2], xs[-1]) for lum in by_col[x]]
    inner = [lum for x in xs[3:-3] for lum in by_col[x]]
    assert inner and max(inner) > max(edges) + 20
    assert len({round(sum(c) / 3, 1) for _, _, c in pts}) >= 4


def test_os_logo_sheen_moves_as_it_turns():
    def brightest_fraction(tick):
        _, cv = _os_frame(tick)
        pts = _blue_logo_pixels(cv)
        xs = [i for i, _, _ in pts]
        by_col = {}
        for i, _, c in pts:
            by_col.setdefault(i, []).append(sum(c) / 3)
        best = max(by_col, key=lambda x: sum(by_col[x]) / len(by_col[x]))
        return (best - min(xs)) / max(1, max(xs) - min(xs))

    # Similar face width, opposite sheen side: cos(a) is similar, sin(a) changes sign.
    right = brightest_fraction(8)
    left = brightest_fraction(44)
    assert right - left > 0.2, (right, left)


def _brightest_fraction(pts):
    by_col = {}
    for i, _, c in pts:
        by_col.setdefault(i, []).append(sum(c) / 3)
    xs = sorted(by_col)
    best = max(xs, key=lambda x: sum(by_col[x]) / len(by_col[x]))
    return (best - xs[0]) / max(1, xs[-1] - xs[0])


def test_plain_orb_gets_moving_cylindrical_shading():
    _, right = _os_frame(18, logo="none")
    _, left = _os_frame(34, logo="none")
    pr, pl = _blue_logo_pixels(right), _blue_logo_pixels(left)
    assert len({round(sum(c) / 3, 1) for _, _, c in pr}) >= 4
    assert _brightest_fraction(pr) - _brightest_fraction(pl) > 0.08


def test_os_logo_shading_is_safe_at_small_sizes_and_edge_on_ticks():
    scene = make_scene("os-arch", seed=1)
    for tick in range(0, 52):
        cv = Canvas(20, 20, scene.width, scene.height)
        scene.draw(cv, tick)
        assert any(c is not None for row in cv.rows for c in row)

    face = Canvas(20, 20, scene.width, scene.height)
    scene.draw(face, 0)
    face_blue = [
        (i, j, c) for j, row in enumerate(face.rows) for i, c in enumerate(row)
        if c and c[2] > c[1] > c[0] and c[2] - c[0] > 5
    ]
    assert face_blue
    lums = [sum(c) / 3 for _, _, c in face_blue]
    assert max(lums) - min(lums) >= 20

    face_on = Canvas(80, 80, scene.width, scene.height)
    scene.draw(face_on, 0)
    face_max = max(sum(c) / 3 for _, _, c in _blue_logo_pixels(face_on))
    for tick in (13, 39):
        edge_on = Canvas(80, 80, scene.width, scene.height)
        scene.draw(edge_on, tick)
        edge_blue = [
            (i, j, c) for j, row in enumerate(edge_on.rows) for i, c in enumerate(row)
            if c and c[2] > c[1] > c[0] and c[2] - c[0] > 5
        ]
        assert edge_blue
        assert max(sum(c) / 3 for _, _, c in edge_blue) < face_max - 20


def test_pacman_ghosts_never_overlap_in_the_train():
    scene = make_scene("pacman")
    body_radius = scene.R * 0.95
    for t in range(1, 180):
        scene.step(t)
        if scene.phase == "chase":
            xs = [scene.x] + [g["x"] for g in scene.ghosts]
            gaps = [scene.R + body_radius] + [2 * body_radius] * (len(scene.ghosts) - 1)
            for (left, right), need in zip(itertools.pairwise(xs), gaps, strict=True):
                assert right - left >= need, (t, xs)
        else:
            xs = [g["x"] for g in scene.ghosts if g["state"] == "scared"]
            for left, right in itertools.pairwise(xs):
                assert right - left >= 2 * body_radius, (t, xs)


def test_pacman_dots_are_eaten_when_the_mouth_reaches_them():
    scene = make_scene("pacman")
    for t in range(1, 73):
        scene.step(t)
        if scene.phase != "chase":
            break
        assert all(abs(d - scene.x) >= scene.R - 1e-9 for d in scene.dots), (t, scene.x, scene.dots)


def test_pacman_ghosts_and_score_popups_stay_inside_the_maze():
    scene = make_scene("pacman")
    body_radius = scene.R * 0.95
    for t in range(1, 180):
        scene.step(t)
        if scene.phase == "feast":
            for g in scene.ghosts:
                if g["state"] == "scared":
                    assert body_radius <= g["x"] <= scene.width - body_radius, (t, g)
        for p in scene.popups:
            half = len(p["text"]) * 3 * 0.6 / 2
            assert half <= p["x"] <= scene.width - half, (t, p)


def test_pacman_ghosts_have_no_black_blobs_and_scalloped_bottom():
    scene = make_scene("pacman")
    for state in ("run", "scared"):
        scene.ghosts[0]["state"] = state
        scene.ghosts[0]["x"] = 30
        cv = Canvas(128, 40, scene.width, scene.height)
        scene._ghost(cv, scene.ghosts[0])
        colors = {c for row in cv.rows for c in row if c is not None}
        assert (0, 0, 0) not in colors, (state, colors)
        xs = [i for j, row in enumerate(cv.rows) for i, c in enumerate(row) if c is not None]
        ys = [j for j, row in enumerate(cv.rows) for c in row if c is not None]
        assert xs and ys
        # the lowest body row must not be a solid rectangle: feet are scalloped
        bottom = max(ys)
        bottom_row = [c for c in cv.rows[bottom] if c is not None]
        assert len(bottom_row) < max(xs) - min(xs) + 1


def test_pacman_eaten_ghost_leaves_only_short_lived_eyes():
    scene = make_scene("pacman")
    while not any(g["state"] == "eaten" for g in scene.ghosts):
        scene.step(scene.t + 1)
    t_eat = scene.t
    cv = Canvas(128, 40, scene.width, scene.height)
    scene.draw(cv, t_eat)
    white = sum(1 for row in cv.rows for c in row if c == (255, 255, 255))
    assert white > 0, "eaten ghost should leave eye pixels"
    # no solid old ghost body colours should remain once it is eaten
    body = {c for row in cv.rows for c in row if c is not None}
    assert (255, 40, 40) not in body or any(g["state"] == "run" for g in scene.ghosts)
    # eyes vanish after a few ticks (unless another ghost is eaten in the meantime)
    for _ in range(8):
        scene.step(scene.t + 1)
    if sum(g["state"] == "eaten" for g in scene.ghosts) == 1:
        later = Canvas(128, 40, scene.width, scene.height)
        scene.draw(later, scene.t)
        assert all(c != (255, 255, 255) for row in later.rows for c in row)


def test_pacman_scared_ghosts_run_away_and_faster_pacman_catches_them():
    scene = make_scene("pacman")
    assert 1 <= len(scene.ghosts) <= 2
    prev: dict[int, float] = {}
    prev_x = None
    checked = 0
    for t in range(1, 300):
        scene.step(t)
        if scene.phase != "feast":
            prev, prev_x = {}, scene.x
            continue
        scared = [(i, g["x"]) for i, g in enumerate(scene.ghosts) if g["state"] == "scared"]
        deltas = [x - prev[i] for i, x in scared if i in prev]
        if deltas:
            # ghosts only ever run away (right); they never turn back toward Pac-Man
            assert all(d > 0.05 for d in deltas), (t, deltas)
            # Pac-Man speeds up during the feast and closes the gap from behind
            if prev_x is not None and scene.x < scene.width - scene.R and prev_x < scene.width - scene.R:
                assert scene.x - prev_x > deltas[0], (t, scene.x - prev_x, deltas)
                checked += 1
        prev, prev_x = dict(scared), scene.x
    assert checked >= 5


def test_pacman_fleeing_ghosts_keep_clear_of_the_right_edge():
    scene = make_scene("pacman")
    body_radius = scene.R * 0.95
    for t in range(1, 180):
        scene.step(t)
        if scene.phase == "feast":
            for g in scene.ghosts:
                if g["state"] == "scared":
                    assert g["x"] <= scene.width - body_radius - 1.0, (t, g)


def test_pacman_draws_maze_walls_and_a_bonus_fruit():
    scene = make_scene("pacman", seed=4)
    assert scene.fruit is not None and scene.fruit["kind"] in {"cherry", "strawberry"}
    cv = Canvas(128, 40, scene.width, scene.height)
    scene.draw(cv, 0)
    blue = sum(1 for row in cv.rows for c in row if c == (34, 34, 230))
    red = sum(1 for row in cv.rows for c in row
              if c and c[0] > 170 and c[0] > c[2] + 60)
    assert blue > 100 and red > 0


def test_pacman_collects_the_fruit_and_shows_a_100_popup():
    scene = make_scene("pacman", seed=4)
    fruit = dict(scene.fruit)
    for t in range(1, 120):
        scene.step(t)
        if scene.fruit is None:
            break
    assert scene.fruit is None
    assert any(p["text"] == "100" and abs(p["x"] - fruit["x"]) < 0.01 for p in scene.popups)


def test_pacman_fruit_alternates_between_loops():
    scene = make_scene("pacman", seed=4)
    kinds = [scene.fruit["kind"]]
    for _ in range(2):
        scene.reset()
        kinds.append(scene.fruit["kind"])
    assert set(kinds) == {"cherry", "strawberry"}


def _component_sizes(cv):
    pts = {(i, j) for j, row in enumerate(cv.rows) for i, c in enumerate(row) if c is not None}
    sizes = []
    while pts:
        size = 0
        stack = [pts.pop()]
        while stack:
            i, j = stack.pop()
            size += 1
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    q = (i + di, j + dj)
                    if q in pts:
                        pts.remove(q)
                        stack.append(q)
        sizes.append(size)
    return sorted(sizes, reverse=True)


def test_comet_is_one_large_fiery_body_with_a_logo_in_its_head():
    scene = make_scene("comet", seed=1)
    plain_scene = make_scene("comet", seed=1, logo="none")
    seen = 0
    warm_frames = 0
    biggest = 0
    logo_span = 0
    blues_in_plain = 0
    for t in range(0, scene.PERIOD, 4):
        cv = Canvas(132, 102, scene.width, scene.height)
        scene.draw(cv, t)
        painted = [(i, j, c) for j, row in enumerate(cv.rows) for i, c in enumerate(row) if c is not None]
        plain = Canvas(132, 102, plain_scene.width, plain_scene.height)
        plain_scene.draw(plain, t)
        plain_painted = [(i, j, c) for j, row in enumerate(plain.rows) for i, c in enumerate(row) if c is not None]
        if painted:
            seen += 1
            sizes = _component_sizes(cv)
            biggest = max(biggest, sizes[0])
            # warm fire colour is present
            if any(c[0] > 180 and c[0] > c[2] + 60 for _, _, c in painted):
                warm_frames += 1
        if plain_painted:
            assert _component_sizes(plain)[0] >= 3500, t
            blues_in_plain += sum(c[2] > c[0] + 30 and c[2] > 110 for _, _, c in plain_painted)
            assert all(not (c[2] > c[0] + 30 and c[2] > 110) for _, _, c in plain_painted), t
        blues = [(i, j) for i, j, c in painted if c[2] > c[0] + 30 and c[2] > 110]
        if blues:
            xs, ys = [i for i, _ in blues], [j for _, j in blues]
            logo_span = max(logo_span, max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
    assert seen >= 20 and warm_frames >= 20
    assert biggest >= 3500
    assert logo_span >= 24
    assert blues_in_plain == 0


def test_comet_animates():
    scene = make_scene("comet", seed=1)
    frames = []
    for t in (20, 21, 22):
        cv = Canvas(88, 68, scene.width, scene.height)
        scene.draw(cv, t)
        frames.append([row[:] for row in cv.rows])
    assert frames[0] != frames[1] and frames[1] != frames[2]


def test_every_scene_accepts_a_logo_or_none():
    for name in available_scenes():
        for logo in ("python", "none"):
            panel = ScenePanel(name, eggs=False, logo=logo, color="truecolor", seed=1, max_scale=None)
            pref = panel.preferred_size(Size(90, 36))
            assert pref.columns > 0, (name, logo)
            frame = panel.render(Size(90, 36), type("C", (), {"elapsed": 0.4, "tick": 0, "fps": 10})())
            assert len(frame.lines) == 36 and all(visible_width(line) == 90 for line in frame.lines), (name, logo)


def test_scene_logo_overlay_changes_non_logo_scenes():
    for name in ("pacman", "asteroids"):
        def rows(logo, scene_name=name):
            panel = ScenePanel(scene_name, eggs=False, logo=logo, color="truecolor", seed=3, max_scale=None)
            return panel.build_canvas(Size(96, 48), 0.4).rows

        plain, python, rust = rows("none"), rows("python"), rows("rust")
        assert plain != python and plain != rust and python != rust, name
    with pytest.raises(ValueError, match="available"):
        ScenePanel("pacman", eggs=False, logo="nope")


def test_os_logo_scene_can_swap_its_symbol_or_show_a_plain_orb():
    def snap(**kw):
        scene = make_scene("os-arch", seed=1, **kw)
        cv = Canvas(80, 80, scene.width, scene.height)
        scene.draw(cv, 0)
        return [row[:] for row in cv.rows]

    default, rust, plain = snap(), snap(logo="rust"), snap(logo="none")
    assert default != rust and default != plain and rust != plain
    orb = make_scene("os-arch", logo="none")
    widths = []
    for t in range(0, 60, 3):
        cv = Canvas(80, 80, 40, 40)
        orb.draw(cv, t)
        widths.append(sum(c is not None for c in cv.rows[40]))
    assert max(widths) > 3 * min(widths) + 1


def test_comet_head_flies_in_a_closed_loop():
    scene = make_scene("comet", seed=1)
    points = []
    for t in range(0, scene.FLIGHT_PERIOD + 1, 20):
        scene.step(t)
        points.append((scene.x, scene.y))
    assert max(math.dist(points[0], p) for p in points) > 1.5
    assert math.dist(points[0], points[-1]) < 0.05
    assert 0 < scene.x < scene.width and 0 < scene.y < scene.height


def test_comet_tail_trails_opposite_travel_and_stays_in_frame():
    scene = make_scene("comet", seed=1)
    for t in range(0, scene.FLIGHT_PERIOD, 5):
        scene.step(t)
        speed = math.hypot(scene.vx, scene.vy)
        if speed > 0.01:
            assert (scene.TX * scene.vx + scene.TY * scene.vy) / speed < -0.9
        tip_x = scene.x + scene.TX * scene.tail_len
        tip_y = scene.y + scene.TY * scene.tail_len
        assert 0 <= tip_x <= scene.width and 0 <= tip_y <= scene.height
        assert scene.tail_len <= scene.TAIL


def test_comet_spawns_and_fades_embers():
    scene = make_scene("comet", seed=1)
    for t in range(1, 40):
        scene.step(t)
    assert scene.embers
    assert all(e["life"] > 0 for e in scene.embers)
    for t in range(40, 120):
        scene.step(t)
    assert all(e["age"] < e["life"] for e in scene.embers)


def test_pacman_starts_visible_on_the_first_frame():
    scene = make_scene("pacman")
    cv = Canvas(128, 40, scene.width, scene.height)
    scene.draw(cv, 0)
    yellow = sum(1 for row in cv.rows for c in row if c == (255, 221, 20))
    assert yellow > 40


def test_pacman_loop_has_no_offscreen_or_empty_gap():
    scene = make_scene("pacman")
    resets, prev_x = 0, None
    for t in range(0, 420):
        if t > 0:
            scene.step(t)
        assert scene.R <= scene.x <= scene.width - scene.R, (t, scene.x)
        cv = Canvas(96, 30, scene.width, scene.height)
        scene.draw(cv, t)
        yellow = sum(1 for row in cv.rows for c in row if c == (255, 221, 20))
        assert yellow > 0, f"Pac-Man missing at tick {t}"
        if prev_x is not None and scene.x > prev_x + 5:
            resets += 1
        prev_x = scene.x
    assert resets >= 2


def test_pacman_scared_ghosts_flicker_before_they_are_eaten():
    scene = make_scene("pacman")
    seen = set()
    for t in range(1, 220):
        scene.step(t)
        if scene.phase != "feast":
            continue
        for g in scene.ghosts:
            if g["state"] != "scared":
                continue
            cv = Canvas(128, 40, scene.width, scene.height)
            scene._ghost(cv, g)
            colours = {c for row in cv.rows for c in row if c is not None}
            if (34, 34, 230) in colours:
                seen.add("blue")
            if (240, 240, 250) in colours:
                seen.add("flicker")
    assert seen == {"blue", "flicker"}


def test_comet_plume_geometry_never_leaves_the_frame():
    scene = make_scene("comet", seed=1)
    for tick in range(scene.FLIGHT_PERIOD):
        cv = Canvas(88, 68, scene.width, scene.height)
        cv.glow = lambda *a, **k: None
        pts: list[tuple[float, float]] = []
        original = cv.poly

        def record(points, fill, _orig=original, _pts=pts):
            _pts.extend(points)
            _orig(points, fill)

        cv.poly = record
        scene.draw(cv, tick)
        assert pts and all(0 <= x <= scene.width and 0 <= y <= scene.height for x, y in pts), tick


def test_comet_embers_stay_inside_the_frame():
    for seed in (0, 1, 11):
        scene = make_scene("comet", seed=seed)
        for t in range(1, 320):
            scene.step(t)
            for e in scene.embers:
                assert 0 <= e["x"] <= scene.width and 0 <= e["y"] <= scene.height, (seed, t, e)


def test_comet_flame_is_one_continuous_plume_without_separate_tongues():
    scene = make_scene("comet", seed=1)
    for tick in (0, 17, 41, 73):
        cv = Canvas(132, 102, scene.width, scene.height)
        cv.glow = lambda *a, **k: None          # glow fills gaps; inspect the flame silhouette itself
        scene.draw(cv, tick)
        for s in (0.35, 0.45, 0.55, 0.65, 0.75):
            hits = []
            for k in range(-120, 121):
                w = k * 0.15
                wx = scene.x + scene.TX * scene.tail_len * s + scene.PX * w
                wy = scene.y + scene.TY * scene.tail_len * s + scene.PY * w
                if math.hypot(wx - scene.x, wy - scene.y) <= scene.HEAD_R * 1.02:
                    hits.append(False)
                    continue
                i, j = int(wx * cv.sx), int(wy * cv.sy)
                hits.append(0 <= i < cv.width and 0 <= j < cv.height and cv.rows[j][i] is not None)
            runs = sum(1 for prev, cur in itertools.pairwise([False, *hits]) if cur and not prev)
            assert runs <= 1, (tick, s, runs)


def test_comet_focus_is_centred_on_the_logo_head():
    # a symmetric blue logo: the real Python logo is blue only in its upper-left half,
    # so its blue pixels are not centred even though the whole logo is
    square = Bitmap([[(30, 60, 200)] * 8 for _ in range(8)])
    panel = ScenePanel("comet", eggs=False, max_scale=None, color="truecolor", seed=1, logo=square)
    cv = panel.build_canvas(Size(150, 69), 0)
    blues = [(i, j) for j, row in enumerate(cv.rows) for i, c in enumerate(row)
             if c and c[2] > c[0] + 30 and c[2] > 110]
    ys = [j for _, j in blues]
    head_row = (min(ys) + max(ys) + 1) / 2 / 2
    assert abs(panel.focus_row - head_row) <= 1.0


def test_comet_flames_stream_backward_not_as_a_ring_of_spikes():
    scene = make_scene("comet", seed=1)
    cv = Canvas(132, 102, scene.width, scene.height)
    scene.draw(cv, 23)
    hx, hy = scene.x, scene.y
    # direction of travel (down-left)
    fx, fy = -scene.TX, -scene.TY
    too_far_front = 0
    for j, row in enumerate(cv.rows):
        for i, c in enumerate(row):
            if c is None:
                continue
            wx, wy = (i + 0.5) / cv.sx, (j + 0.5) / cv.sy
            dx, dy = wx - hx, wy - hy
            ahead = dx * fx + dy * fy
            if ahead > 0 and (dx * dx + dy * dy) ** 0.5 > scene.HEAD_R * 1.08:
                too_far_front += 1
    assert too_far_front == 0


def test_asteroids_thruster_burns_while_maneuvering():
    scene = make_scene("asteroids", seed=2)
    longest = run = 0
    for t in range(1, 300):
        scene.step(t)
        run = run + 1 if scene.ship["thrust"] else 0
        longest = max(longest, run)
    assert longest >= 3


def test_asteroids_draws_wrapped_ship_and_bullets_at_edges():
    scene = make_scene("asteroids", seed=2)
    scene.rocks = []
    scene.debris = []
    scene.stars = []                      # background stars would make the pixel counts meaningless
    scene.wave_timer = 0
    scene.ship.update(x=0.5, y=20.0, a=0.0, vx=0.0, vy=0.0, alive=True, respawn=0, thrust=False)
    scene.bullets = [dict(x=0.0, y=5.0, vx=0.0, vy=0.0, life=10)]
    cv = Canvas(128, 80, scene.width, scene.height)
    scene.draw(cv, 0)
    right_ship = sum(1 for j in range(30, 50) for i in range(120, 128)
                     if cv.rows[j][i] is not None)
    right_bullet = sum(1 for j in range(5, 15) for i in range(120, 128)
                       if cv.rows[j][i] is not None)
    assert right_ship > 3
    assert right_bullet > 0


def test_asteroids_explosions_flash_warm_and_fade():
    scene = make_scene("asteroids", seed=2)
    scene.debris = []
    scene.rocks, scene.bullets = [], []
    scene.ship.update(alive=False, respawn=999)     # no live gameplay: only this one explosion
    scene._boom(20, 20, 10)
    cv = Canvas(128, 80, scene.width, scene.height)
    scene.draw(cv, 0)
    warm = sum(1 for row in cv.rows for c in row
               if c and c[0] > 170 and c[0] > c[2] + 40)
    assert warm > 10
    for t in range(1, 30):
        scene.step(t)
    later = Canvas(128, 80, scene.width, scene.height)
    scene.draw(later, 30)
    assert not any(c and c[0] > 170 and c[0] > c[2] + 40 for row in later.rows for c in row)


def test_asteroids_new_wave_shows_a_banner():
    scene = make_scene("asteroids", seed=2)
    for t in range(1, 1000):
        before = scene.wave
        scene.step(t)
        if scene.wave > before:
            assert scene.banner and "WAVE" in scene.banner["text"].upper()
            cv = Canvas(128, 80, scene.width, scene.height)
            scene.draw(cv, t)
            break
    else:
        pytest.fail("no new wave started")


def test_asteroids_shield_absorbs_a_hit_and_recharges():
    scene = make_scene("asteroids", seed=2)
    scene.saucer = None
    scene.saucer_timer = 10**9
    scene.rocks = [scene._rock(scene.ship["x"], scene.ship["y"], 2)]
    scene.bullets, scene.debris, scene.flashes = [], [], []
    scene.step(1)
    assert scene.ship["alive"] is True
    assert scene.shield_ready is False and scene.shield_recharge > 0 and scene.grace > 0
    assert scene.rocks
    for k in scene.rocks:
        assert math.hypot(k["x"] - scene.ship["x"], k["y"] - scene.ship["y"]) > 0.5
    for _ in range(scene.shield_recharge + 1):
        scene.step(scene.t + 1)
    assert scene.shield_ready is True and scene.grace == 0


def test_asteroids_hit_while_shield_is_down_kills_the_ship():
    scene = make_scene("asteroids", seed=2)
    scene.saucer = None
    scene.saucer_timer = 10**9
    scene.shield_ready, scene.shield_recharge, scene.grace = False, 99, 0
    scene.rocks = [scene._rock(scene.ship["x"], scene.ship["y"], 2)]
    scene.bullets, scene.debris, scene.flashes = [], [], []
    scene.step(1)
    assert scene.ship["alive"] is False and scene.ship["respawn"] > 0


def test_asteroids_draws_a_shield_ring_around_the_ship():
    scene = make_scene("asteroids", seed=2)
    scene.rocks, scene.debris, scene.flashes, scene.bullets = [], [], [], []
    scene.ship.update(alive=True, respawn=0, thrust=False)
    cv = Canvas(128, 80, scene.width, scene.height)
    scene.draw(cv, 0)
    cx, cy = scene.ship["x"] * cv.sx, scene.ship["y"] * cv.sy
    ring = sum(1 for j, row in enumerate(cv.rows) for i, c in enumerate(row)
               if c and c[1] > 160 and c[2] > 180 and c[0] < 140
               and 6.0 < math.hypot(i + 0.5 - cx, j + 0.5 - cy) < 11.0)
    assert ring > 20


def test_asteroids_saucer_enters_fires_and_leaves():
    scene = make_scene("asteroids", seed=2)
    for t in range(1, 400):
        scene.step(t)
        if scene.saucer is not None:
            break
    assert scene.saucer is not None
    start_x = scene.saucer["x"]
    fired = False
    for t in range(400, 900):
        scene.step(t)
        fired = fired or bool(scene.saucer_shots)
        if scene.saucer is None:
            break
    else:
        pytest.fail("saucer never left")
    assert abs(scene.saucer["x"] - start_x) > 2 if scene.saucer else True
    assert fired and scene.saucer_timer > 0


def test_asteroids_player_bullet_destroys_saucer_for_a_bonus():
    scene = make_scene("asteroids", seed=2)
    scene.rocks, scene.bullets, scene.debris, scene.flashes = [], [], [], []
    scene._spawn_saucer()
    scene.saucer.update(x=32.0, y=20.0, vx=0.0)
    scene.bullets = [dict(x=31.0, y=20.0, vx=0.0, vy=0.0, life=10)]
    scene._collide()
    assert scene.saucer is None
    assert scene.saucer_bonus and scene.saucer_bonus["text"] == "300"


def test_asteroids_saucer_shot_hits_a_rock():
    scene = make_scene("asteroids", seed=2)
    scene.rocks = [scene._rock(32.0, 20.0, 3)]
    scene.bullets, scene.debris, scene.flashes = [], [], []
    scene.saucer_shots = [dict(x=32.0, y=20.0, vx=0.0, vy=0.0, life=10)]
    scene._collide()
    assert not any(k["size"] == 3 for k in scene.rocks)
    assert scene.saucer_shots == []


def test_asteroids_shield_break_booms_the_rock_like_a_shot():
    for size in (1, 2):
        scene = make_scene("asteroids", seed=2)
        scene.saucer = None
        scene.saucer_timer = 10**9
        scene.saucer_shots = []
        scene.rocks = [scene._rock(scene.ship["x"], scene.ship["y"], size)]
        scene.bullets, scene.debris, scene.flashes = [], [], []
        scene._collide()
        assert scene.ship["alive"] is True and scene.shield_ready is False
        assert any(not f.get("shield") for f in scene.flashes), size
        assert scene.debris, size


def test_asteroids_grace_protects_from_same_event_fragments_and_shots():
    scene = make_scene("asteroids", seed=2)
    scene.saucer = None
    scene.saucer_timer = 10**9
    scene.saucer_shots = []
    scene.rocks = [scene._rock(scene.ship["x"], scene.ship["y"], 1)]
    scene.bullets, scene.debris, scene.flashes = [], [], []
    scene._collide()
    assert scene.ship["alive"] and not scene.shield_ready and scene.grace > 0
    scene.rocks = [scene._rock(scene.ship["x"], scene.ship["y"], 1)]
    scene.saucer_shots = [dict(x=scene.ship["x"], y=scene.ship["y"], vx=0.0, vy=0.0, life=10)
                          for _ in range(2)]
    scene._collide()
    assert scene.ship["alive"] and not scene.shield_ready and scene.grace > 0


def test_richer_game_scenes_are_deterministic_with_and_without_a_seed():
    for seed in (7, None):
        opts = {} if seed is None else {"seed": seed}
        pa, pb = make_scene("pacman", **opts), make_scene("pacman", **opts)
        assert pa.fruit == pb.fruit
        pa.reset()
        pb.reset()
        assert pa.fruit == pb.fruit
        aa, ab = make_scene("asteroids", **opts), make_scene("asteroids", **opts)
        for t in range(1, 180):
            aa.step(t)
            ab.step(t)
        assert aa.saucer == ab.saucer
        assert aa.rocks == ab.rocks
        ca, cb = make_scene("comet", **opts), make_scene("comet", **opts)
        for t in range(1, 80):
            ca.step(t)
            cb.step(t)
        assert ca.embers == cb.embers


def test_asteroids_saucer_shot_breaks_the_shield():
    scene = make_scene("asteroids", seed=2)
    scene.rocks, scene.bullets, scene.debris, scene.flashes = [], [], [], []
    scene.saucer_shots = [dict(x=scene.ship["x"], y=scene.ship["y"], vx=0.0, vy=0.0, life=10)]
    scene._collide()
    assert scene.ship["alive"] is True
    assert scene.shield_ready is False and scene.grace > 0
    assert scene.saucer_shots == []


def test_asteroids_saucer_shot_after_grace_kills_an_unshielded_ship():
    scene = make_scene("asteroids", seed=2)
    scene.rocks, scene.bullets, scene.debris, scene.flashes = [], [], [], []
    scene.shield_ready, scene.shield_recharge, scene.grace = False, 99, 0
    scene.saucer_shots = [dict(x=scene.ship["x"], y=scene.ship["y"], vx=0.0, vy=0.0, life=10)]
    scene._collide()
    assert scene.ship["alive"] is False and scene.ship["respawn"] > 0


def test_text_logos_are_centred_in_their_bitmaps():
    def centre(points, bmp):
        xs = [i for i, _ in points]
        ys = [j for _, j in points]
        return (min(xs) + max(xs) + 1) / 2, (min(ys) + max(ys) + 1) / 2

    js = get_logo("javascript")
    dark = [(i, j) for j, row in enumerate(js.rows) for i, c in enumerate(row) if c == (30, 30, 30)]
    cx, cy = centre(dark, js)
    assert abs(cx - js.width / 2) <= 1.5 and abs(cy - js.height / 2) <= 1.5, (cx, cy)

    ts = get_logo("typescript")
    white = [(i, j) for j, row in enumerate(ts.rows) for i, c in enumerate(row) if c == (255, 255, 255)]
    cx, cy = centre(white, ts)
    assert abs(cx - ts.width / 2) <= 1.5 and abs(cy - ts.height / 2) <= 1.5, (cx, cy)

    go = get_logo("go")
    cyan = [(i, j) for j, row in enumerate(go.rows) for i, c in enumerate(row) if c == (0, 173, 216)]
    cx, cy = centre(cyan, go)
    assert abs(cx - go.width / 2) <= 2.0 and abs(cy - go.height / 2) <= 2.0, (cx, cy)


@pytest.mark.parametrize("name", NEW_SCENES)
def test_every_gallery_scene_has_list_metadata(name):
    from animated_fetch.scene import scene_info

    info = scene_info(name)
    assert len(info["description"]) > 10
    assert "logo" in info["options"]
