"""Let the gallery test suite run from a source checkout without an editable install."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT.parent / "animated-fetch"
for path in (ROOT, CORE):
    if path.is_dir() and str(path) not in sys.path:
        sys.path.insert(0, str(path))

from animated_fetch.logos import register_logo  # noqa: E402
from animated_fetch.scene import register_scene  # noqa: E402

from fetch_gallery import asteroids, comet, logos, mugs, os_logos, pacman  # noqa: E402

# Same names as the [project.entry-points] tables in pyproject.toml.
for _name, _factory in (
    ("javascript", logos.javascript),
    ("typescript", logos.typescript),
    ("rust", logos.rust),
    ("go", logos.go),
    ("arch", logos.arch),
    ("windows", logos.windows),
    ("apple", logos.apple),
):
    register_logo(_name, _factory)

for _name, _factory in (
    ("mug-python", mugs.mug_python),
    ("mug-rust", mugs.mug_rust),
    ("mug-javascript", mugs.mug_javascript),
    ("mug-typescript", mugs.mug_typescript),
    ("mug-go", mugs.mug_go),
    ("os-arch", os_logos.os_arch),
    ("os-windows", os_logos.os_windows),
    ("os-apple", os_logos.os_apple),
    ("asteroids", asteroids.asteroids),
    ("pacman", pacman.pacman),
    ("comet", comet.comet),
):
    register_scene(_name, _factory)
