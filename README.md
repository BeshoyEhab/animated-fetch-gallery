# animated-fetch-gallery

More animations for [animated-fetch](https://github.com/BeshoyEhab/animated-fetch). Install both and the scenes appear automatically.

## Install

```bash
pip install animated-fetch-gallery
animated-fetch --list
animated-fetch --art comet -o logo=rust
animated-fetch --art pacman
```

## Demo

A 24x80 asciinema recording lives in [`demo/demo.cast`](demo/demo.cast). Replay it with
`asciinema play demo/demo.cast`, or record a fresh one with `scripts/record-demo.sh`.

For development from sibling checkouts:

```bash
pip install -e ../animated-fetch -e '.[dev]'
python -m pytest -q
```

| Scene | What it is |
|---|---|
| `mug-python` `mug-rust` `mug-javascript` `mug-typescript` `mug-go` | The framework mug wearing a language logo. Works with `-o view=top` (the logo becomes latte art). |
| `comet` | One big fiery comet that holds still while its flames flicker and flow, sized so a logo fits in its head. |
| `os-arch` `os-windows` `os-apple` | OS logos spinning like a coin, with a shadow. |
| `asteroids` | Autopilot ship leads its shots, splits rocks, survives collisions, starts new waves. |
| `pacman` | Attract mode: eat dots with two ghosts behind you, grab the power pellet, then powered-up Pac-Man chases the frightened ghosts down from behind (200, 400), repeat. |

| comet | asteroids | pacman | os-arch | mug-rust |
|---|---|---|---|---|
| ![](previews/comet.gif) | ![](previews/asteroids.gif) | ![](previews/pacman.gif) | ![](previews/os-arch.gif) | ![](previews/mug-rust.gif) |

Any logo also works on the base mug: `animated-fetch --art mug -o logo=arch`.
Every scene accepts `-o logo=<name>` or `-o logo=none`: mugs, the comet and the water tank place it on the artwork, the OS scene spins it (or a plain glowing orb for `none`), and Pac-Man/Asteroids show a dim emblem behind the action.

## Notes

* Logos are **simplified vector approximations**, not trademark-exact. Text-based ones (Go, Rust) need a reasonably large mug to be legible; at a tiny size they blur into a shape. That is where the dynamic zoom helps.
* Add your own: write a `Scene` (see the framework README), put it in `fetch_gallery/`, and register it under `[project.entry-points."animated_fetch.scenes"]` in `pyproject.toml`.
* `pytest` also runs a 2.5-minute simulated soak test for each game so state machines cannot get stuck.
