"""`mug-<language>` scenes: the framework's mug wearing a language logo."""

from __future__ import annotations

from animated_fetch.scenes.mug import MugScene


def _mug(logo: str):
    def factory(**opts):
        return MugScene(**{"logo": logo, **opts})
    factory.__name__ = f"mug_{logo}"
    factory.description = f"The animated-fetch mug wearing the {logo} logo"  # type: ignore[attr-defined]
    return factory


mug_python = _mug("python")
mug_rust = _mug("rust")
mug_javascript = _mug("javascript")
mug_typescript = _mug("typescript")
mug_go = _mug("go")
