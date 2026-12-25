# animated-fetch-gallery

[![CI](https://github.com/BeshoyEhab/animated-fetch-gallery/actions/workflows/ci.yml/badge.svg)](https://github.com/BeshoyEhab/animated-fetch-gallery/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/animated-fetch-gallery?color=blue&logo=pypi&logoColor=white)](https://pypi.org/project/animated-fetch-gallery/)

More animations for [animated-fetch](https://github.com/BeshoyEhab/animated-fetch). Install both and the scenes appear automatically.

## Install

```bash
pip install animated-fetch-gallery
animated-fetch --list
animated-fetch --art comet -o logo=rust
animated-fetch --art pacman
```

This installs `animated-fetch` too if you don't have it yet. If you installed `animated-fetch` with pipx, add the gallery to it:

```bash
pipx inject animated-fetch animated-fetch-gallery
```

## Demo

`asciinema play demo/demo.cast` replays the 80x24 recording. Re-record with `scripts/record-demo.sh`.

For development from sibling checkouts:

```bash
pip install -e ../animated-fetch -e '.[dev]'
python -m pytest -q
```

| Scene | What it is |
|---|---|
| `mug-python` `mug-rust` `mug-javascript` `mug-typescript` `mug-go` | The framework mug wearing a language logo, with gently rocking, rippling coffee. Works with `-o view=top` (the logo becomes latte art that follows the liquid). |
| `comet` | One big fiery comet flying a gentle loop, tail streaming behind, with a pulsing corona and drifting embers; sized so a logo fits in its head. |
| `os-arch` `os-windows` `os-apple` | OS logos spinning like a coin, with cylindrical shading, a moving glossy sheen and a shadow. |
| `asteroids` | Autopilot ship with a recharging shield splits rocks, shoots down a firing flying saucer and starts new waves. |
| `pacman` | Attract mode in a brick maze: eat dots with two ghosts behind you, grab the power pellet, chase the frightened ghosts down (200, 400), collect a bonus fruit (100) each loop, repeat. |

| comet | asteroids | pacman | os-arch | mug-rust |
|---|---|---|---|---|
| ![](https://raw.githubusercontent.com/BeshoyEhab/animated-fetch-gallery/main/previews/comet.gif) | ![](https://raw.githubusercontent.com/BeshoyEhab/animated-fetch-gallery/main/previews/asteroids.gif) | ![](https://raw.githubusercontent.com/BeshoyEhab/animated-fetch-gallery/main/previews/pacman.gif) | ![](https://raw.githubusercontent.com/BeshoyEhab/animated-fetch-gallery/main/previews/os-arch.gif) | ![](https://raw.githubusercontent.com/BeshoyEhab/animated-fetch-gallery/main/previews/mug-rust.gif) |

Any logo also works on the base mug: `animated-fetch --art mug -o logo=arch`.
Every scene accepts `-o logo=<name>` or `-o logo=none`: mugs, the comet and the water tank place it on the artwork, the OS scene spins it (or a plain glowing orb for `none`), and Pac-Man/Asteroids show a dim emblem behind the action.

## Notes

* Logos are **simplified vector approximations**, not trademark-exact. Text-based ones (Go, Rust) need a reasonably large mug to be legible; at a tiny size they blur into a shape. That is where the dynamic zoom helps.
* Add your own: write a `Scene` (see the framework README), put it in `fetch_gallery/`, and register it under `[project.entry-points."animated_fetch.scenes"]` in `pyproject.toml`.
* `pytest` also runs a 2.5-minute simulated soak test for each game so state machines cannot get stuck.
