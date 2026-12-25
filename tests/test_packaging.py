"""Publish-readiness checks for gallery metadata and repository docs."""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_gallery_package_metadata_is_publish_ready():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    assert project["readme"] == "README.md"
    assert project["license"] == "MIT"
    assert project["authors"] and project["keywords"] and project["classifiers"]
    assert project.get("urls")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "pip install animated-fetch-gallery" in readme


def test_gallery_repository_docs_and_ci_are_present():
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text and "Bishoy Ehab" in license_text
    assert (ROOT / "CHANGELOG.md").exists()
    assert (ROOT / "CONTRIBUTING.md").exists()
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "pytest" in workflow and "3.11" in workflow


def test_gallery_version_and_core_requirement_for_020_release():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    version = project["version"]
    assert version == "0.2.0"
    assert "animated-fetch>=0.2,<0.3" in project["dependencies"]
    init = (ROOT / "fetch_gallery" / "__init__.py").read_text(encoding="utf-8")
    assert f'__version__ = "{version}"' in init
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{version}]" in changelog


def test_gallery_readme_and_release_runbook_are_pypi_ready():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "](previews/" not in readme
    for name in ("comet", "asteroids", "pacman", "os-arch", "mug-rust"):
        assert (
            f"https://raw.githubusercontent.com/BeshoyEhab/animated-fetch-gallery/main/previews/{name}.gif"
            in readme
        )
    assert "https://img.shields.io/pypi/v/animated-fetch-gallery" in readme
    assert "actions/workflows/ci.yml/badge.svg" in readme
    assert "pipx inject animated-fetch animated-fetch-gallery" in readme
    runbook = (ROOT / "RELEASING.md").read_text(encoding="utf-8")
    assert "publish.yml" in runbook
    assert "Repository: `animated-fetch-gallery`" in runbook
    assert "Environment name: `pypi`" in runbook
