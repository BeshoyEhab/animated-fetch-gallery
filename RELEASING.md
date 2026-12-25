# Releasing animated-fetch-gallery

Pushing a `v<version>` tag runs `.github/workflows/publish.yml`. It checks the tag, tests and builds the package,
uploads it to PyPI with Trusted Publishing (no stored token), and creates a GitHub Release from the changelog.
Nothing is published from ordinary pushes or pull requests.

## One-time setup

Done for this repository on 2026-12-25. You only need it again if the repository, workflow file or environment is renamed.

You need maintainer access to the GitHub repository and to the PyPI account that owns `dotman-git`.

On PyPI, add a pending trusted publisher for the project `animated-fetch-gallery`:

- Publisher: GitHub
- Owner: `BeshoyEhab`
- Repository: `animated-fetch-gallery`
- Workflow name: `publish.yml`
- Environment name: `pypi`

The publisher used by `dotman-git` belongs to `BeshoyEhab/dot-man` and cannot be reused; each package needs its own.
Every field must match exactly: `publish.yaml` instead of `publish.yml` made the first 0.2.0 upload fail.
A pending publisher becomes active after the first successful upload.

On GitHub, open Settings > Environments, create `pypi`, and allow deployments only from tags matching `v*`.

## Prepare a version

1. Start from a clean, up-to-date `main`.
2. Set the same version in:
   - `pyproject.toml`
   - `fetch_gallery/__init__.py`
   - `CHANGELOG.md`, as `## [<version>] - <date>`
3. Update the version written in the tests in `tests/test_packaging.py`.
4. Check it:

   ```bash
   python scripts/check_release.py v<version>
   python -m ruff check fetch_gallery tests
   python -m mypy fetch_gallery
   python -m pytest -q
   ```

5. Commit, push `main`, and wait for CI to pass.

When moving to a new core series, change these together: the `animated-fetch>=0.x,<0.y` range in `pyproject.toml`
and the core `ref:` in `.github/workflows/publish.yml`.


## Release order

Release the matching `animated-fetch` version first, and check that it installs from PyPI. Then release the gallery.

```bash
git tag -a v<version> -m "animated-fetch-gallery <version>"
git push origin v<version>
gh run list --workflow publish.yml --limit 3
gh run watch <run-id> --exit-status
```

## Verify

Install from PyPI in a clean environment:

```bash
python -m venv /tmp/release-check
/tmp/release-check/bin/python -m pip install --no-cache-dir animated-fetch-gallery==<version>
/tmp/release-check/bin/animated-fetch --list
/tmp/release-check/bin/animated-fetch --art os-arch --once --no-color
/tmp/release-check/bin/animated-fetch --art mug-rust --once --no-color
/tmp/release-check/bin/python -m pip check
```

Then check that the badges and preview images show on the PyPI page.

## If something fails

- **The verify job failed:** nothing was uploaded. Fix it, bump the version, and push a new tag.
- **The publish job failed with `invalid-publisher`:** nothing was uploaded. Compare the PyPI publisher fields with the list
  above, fix them on PyPI, then run `gh run rerun <run-id> --failed`. The tag can stay.
- **Only the GitHub Release job failed:** rerun the failed job, or create the release by hand.
- **A published version has a bug:** release a new version. Never move or reuse a tag or version once PyPI has accepted files for it.
