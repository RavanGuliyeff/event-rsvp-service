"""The committed docs/openapi.yaml must match the real application."""

from pathlib import Path

import yaml

from rsvp.main import create_app


def test_openapi_file_matches_app(settings):
    committed = yaml.safe_load((Path(__file__).resolve().parents[1] / "docs" / "openapi.yaml").read_text())
    assert committed == create_app(settings).openapi(), "Run: python scripts/export_openapi.py"


def test_all_api_paths_are_versioned(settings):
    paths = create_app(settings).openapi()["paths"]
    assert all(p.startswith("/v1/") or p == "/health" for p in paths)
