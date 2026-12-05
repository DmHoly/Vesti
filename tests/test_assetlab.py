import importlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def _lab(tmp_path, monkeypatch):
    import shutil
    shutil.copytree(ROOT / "assets", tmp_path / "assets")
    monkeypatch.setenv("ASSETLAB_ASSETS", str(tmp_path / "assets"))
    sys.path.insert(0, str(ROOT / "tools" / "assetlab"))
    for m in ("specs", "backend", "app"):
        sys.modules.pop(m, None)
    app = importlib.import_module("app")
    monkeypatch.setattr(app, "OUT", tmp_path / "out")
    monkeypatch.setattr(app, "STATE", tmp_path / "state.json")
    return app


def test_specs_cover_manifest_and_todo(tmp_path, monkeypatch):
    app = _lab(tmp_path, monkeypatch)
    files = {s["file"] for s in app.S.load_specs(app.ASSETS)}
    manifest = {e["file"] for e in json.loads((ROOT / "assets" / "manifest.json").read_text(encoding="utf-8"))}
    assert manifest <= files
    assert "story/story_3.png" in files and "ui/achievement_totale.png" in files


def test_apply_resizes_cuts_and_backs_up(tmp_path, monkeypatch):
    app = _lab(tmp_path, monkeypatch)
    cand = tmp_path / "out" / "cand"
    cand.mkdir(parents=True)
    Image.new("RGB", (1024, 1024), (200, 200, 200)).save(cand / "a.png")
    assert app.apply_candidate("ui/achievement_first.png", "a.png") == {"ok": True}
    im = Image.open(app.ASSETS / "ui/achievement_first.png")
    assert im.size == (96, 96) and im.mode == "RGBA"
    assert any(p.name.startswith("ui__achievement_first") for p in (tmp_path / "out" / "backup").iterdir())
    assert app.revert("ui/achievement_first.png") == {"ok": True}
    assert "error" in app.apply_candidate("ui/achievement_first.png", "../../x.png")


def test_gen_size_is_multiple_of_64():
    sys.path.insert(0, str(ROOT / "tools" / "assetlab"))
    sys.modules.pop("backend", None)
    backend = importlib.import_module("backend")
    for w, h in ((96, 96), (960, 300), (1920, 1080), (1280, 360)):
        gw, gh = backend.gen_size(w, h)
        assert gw % 64 == 0 and gh % 64 == 0 and 512 <= gw <= 2048
