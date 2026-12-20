"""Golden frame snapshots for gallery scenes.

Run ``UPDATE_SNAPSHOTS=1 python -m pytest tests/test_snapshots.py`` after an
intentional visual change, then review the snapshot diff before committing it.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from animated_fetch.frame import Size
from animated_fetch.panels.base import RenderContext
from animated_fetch.panels.scene import ScenePanel

SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"

CASES = [
    ("comet", "comet", {"logo": "rust", "seed": 3}, 48, 18, 30),
    ("asteroids", "asteroids", {"logo": "none", "seed": 3}, 48, 18, 30),
    ("pacman", "pacman", {"logo": "none", "seed": 3}, 48, 18, 30),
    ("os-arch", "os-arch", {"logo": "none", "seed": 3}, 48, 18, 30),
]


@pytest.mark.parametrize("name,scene,options,cols,rows,tick", CASES, ids=[c[0] for c in CASES])
def test_gallery_scene_matches_golden_frame(name, scene, options, cols, rows, tick):
    panel = ScenePanel(scene, eggs=False, max_scale=None, color="truecolor", **options)
    frame = panel.render(Size(cols, rows), RenderContext(tick, tick / 10, 10))
    actual = {"scene": scene, "options": options, "cols": cols, "rows": rows,
              "tick": tick, "lines": frame.lines}
    path = SNAPSHOTS / f"{name}.json"
    if os.environ.get("UPDATE_SNAPSHOTS") == "1":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(actual, indent=2) + "\n", encoding="utf-8")
    assert path.exists(), f"missing golden snapshot {path}; run UPDATE_SNAPSHOTS=1 pytest"
    expected = json.loads(path.read_text(encoding="utf-8"))
    assert actual == expected
