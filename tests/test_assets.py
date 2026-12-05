import json
from pathlib import Path

import pytest

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def test_manifest_matches_files():
    pil = pytest.importorskip("PIL.Image")
    manifest = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
    assert manifest
    for item in manifest:
        path = ASSETS / item["file"]
        assert path.exists(), item["file"]
        with pil.open(path) as img:
            assert img.size == (item["width"], item["height"]), item["file"]
        assert item["file"] in (ASSETS / "README.md").read_text(encoding="utf-8")
