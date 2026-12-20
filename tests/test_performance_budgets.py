"""Performance regression budgets for gallery scenes.

Budgets are deliberately generous so slow CI runners do not flake, while still
catching order-of-magnitude regressions.
"""

from __future__ import annotations

import statistics
import time

import pytest
from animated_fetch.frame import Size
from animated_fetch.panels.base import RenderContext
from animated_fetch.panels.scene import ScenePanel

SCENE_BUDGET_SECONDS = 0.30


def _median_seconds(call, repeats: int = 5) -> float:
    timings = []
    for index in range(repeats):
        start = time.perf_counter()
        call(index)
        timings.append(time.perf_counter() - start)
    return statistics.median(timings)


@pytest.mark.parametrize("name", ["comet", "asteroids", "pacman", "os-arch", "mug-python"])
def test_scene_frame_stays_within_budget(name):
    panel = ScenePanel(name, eggs=False, seed=1, max_scale=None, color="truecolor")
    panel.render(Size(64, 24), RenderContext(0, 0.0, 10))       # warm caches
    elapsed = _median_seconds(
        lambda index: panel.render(Size(64, 24), RenderContext(10 + index, 1.0 + index / 10, 10))
    )
    assert elapsed < SCENE_BUDGET_SECONDS, f"{name} frame took {elapsed * 1000:.1f} ms"
