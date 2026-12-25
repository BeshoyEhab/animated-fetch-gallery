# Contributing

Thanks for adding scenes and logos to `animated-fetch-gallery`!

## Development setup

Install the core package and this gallery in editable mode from sibling checkouts:

```bash
python -m pip install -e ../animated-fetch -e '.[dev]'
python -m pytest -q
```

The test suite runs from source without installing the gallery (see `tests/conftest.py`) and mirrors the entry points declared in `pyproject.toml`.

## Guidelines

- Add new scenes/logos in `fetch_gallery/` and register them in the `[project.entry-points]` tables in `pyproject.toml`.
- Add the scene name to `tests/test_gallery.py` and keep scenes deterministic when given a `seed`.
- Provide `description`/`options` metadata so `animated-fetch --list` stays useful.
- Include a preview GIF for new visual scenes and refresh affected previews when drawing changes.
- Update `CHANGELOG.md` for user-visible additions and fixes.

## Releases

Maintainers: see [RELEASING.md](RELEASING.md).

By contributing, you agree your work is licensed under the MIT License.
