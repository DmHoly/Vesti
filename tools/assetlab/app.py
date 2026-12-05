"""Atelier d'assets de Vesti : liste ce qu'il faut produire, génère des candidats, range l'image choisie au bon endroit.

    python tools/assetlab/app.py            # http://127.0.0.1:8800
    ASSETLAB_PRESET=mock python tools/assetlab/app.py   # test sans GPU
"""
from __future__ import annotations

import io
import json
import os
import random
import shutil
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402

import backend  # noqa: E402
import specs as S  # noqa: E402

HERE = Path(__file__).resolve().parent
for _k in ("PYTORCH_ALLOC_CONF", "PYTORCH_HIP_ALLOC_CONF"):   # moins de fragmentation de la mémoire vidéo
    os.environ.setdefault(_k, "expandable_segments:True")
if os.environ.get("ASSETLAB_ATTN", "1") != "0":   # attention optimisée sur AMD (AOTriton, expérimental) ; ASSETLAB_ATTN=0 pour désactiver
    os.environ.setdefault("TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL", "1")
OUT = HERE / "out"
STATE = HERE / "state.json"
CFG_FILE = HERE / "config.json"
ASSETS = S.ASSETS

DEFAULT_CFG = {"preset": os.environ.get("ASSETLAB_PRESET", "sdxl"), "model_path": "", "style": S.STYLE, "negative": S.NEGATIVE,
               "steps": 0, "guidance": -1.0, "count": 4}
LOCK = threading.Lock()
JOB = {"state": "idle", "msg": "", "id": None, "done": 0, "total": 0, "files": [], "log": []}
BE = {"obj": None, "preset": None}


def jread(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def get_cfg() -> dict:
    return {**DEFAULT_CFG, **jread(CFG_FILE, {})}


def log(msg: str) -> None:
    JOB["msg"] = msg
    JOB["log"] = (JOB["log"] + [msg])[-30:]


# ---------- traitement d'image ----------
def cover(im: Image.Image, w: int, h: int) -> Image.Image:
    r = max(w / im.width, h / im.height)
    nw, nh = round(im.width * r), round(im.height * r)
    im = im.resize((nw, nh), Image.LANCZOS)
    x, y = (nw - w) // 2, (nh - h) // 2
    return im.crop((x, y, x + w, y + h))


def cut_background(im: Image.Image) -> Image.Image:
    """Détourage : rembg s'il est installé, sinon clé de couleur sur le fond uni."""
    try:
        from rembg import remove
        return remove(im.convert("RGB")).convert("RGBA")
    except Exception:
        pass
    im = im.convert("RGB")
    w, h = im.size
    px = im.load()
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    bg = tuple(sum(c[i] for c in corners) // 4 for i in range(3))
    out = im.convert("RGBA")
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            d = ((r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2) ** .5
            a = 0 if d < 28 else 255 if d > 70 else int(255 * (d - 28) / 42)
            op[x, y] = (r, g, b, a)
    return out


def spec_of(sid: str) -> dict | None:
    return next((s for s in S.load_specs(ASSETS) if s["id"] == sid), None)


def apply_candidate(sid: str, cand: str) -> dict:
    sp = spec_of(sid)
    if not sp:
        return {"error": "asset inconnu"}
    src = (OUT / "cand" / cand).resolve()
    if not src.is_file() or OUT.resolve() not in src.parents:
        return {"error": "candidat introuvable"}
    im = Image.open(src)
    if sp["transparent"]:
        im = cut_background(im)
    im = cover(im.convert("RGBA" if sp["transparent"] else "RGB"), sp["w"], sp["h"])
    dst = ASSETS / sp["file"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_file():
        bk = OUT / "backup" / (sp["file"].replace("/", "__") + f".{int(time.time())}.png")
        bk.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dst, bk)
    im.save(dst, optimize=True)
    st = jread(STATE, {})
    st[sid] = {"at": int(time.time()), "from": cand}
    STATE.write_text(json.dumps(st, indent=1), encoding="utf-8")
    return {"ok": True}


def validate(sid: str, on: bool) -> dict:
    if not spec_of(sid):
        return {"error": "asset inconnu"}
    st = jread(STATE, {})
    e = st.get(sid, {})
    if on:
        e["valid"] = True
        st[sid] = e
    else:
        e.pop("valid", None)
        e.pop("from", None)
        st.pop(sid, None) if not e else st.__setitem__(sid, e)
    STATE.write_text(json.dumps(st, indent=1), encoding="utf-8")
    return {"ok": True}


def revert(sid: str) -> dict:
    sp = spec_of(sid)
    bks = sorted((OUT / "backup").glob(sp["file"].replace("/", "__") + ".*.png")) if sp else []
    if not bks:
        return {"error": "aucune sauvegarde"}
    shutil.copy2(bks[-1], ASSETS / sp["file"])
    st = jread(STATE, {})
    st.pop(sid, None)
    STATE.write_text(json.dumps(st, indent=1), encoding="utf-8")
    return {"ok": True}


def listing() -> list[dict]:
    st = jread(STATE, {})
    out = []
    for sp in S.load_specs(ASSETS):
        f = ASSETS / sp["file"]
        e = st.get(sp["id"], {})
        status = "lab" if e.get("from") else "valid" if e.get("valid") else "present" if f.is_file() else "missing"
        out.append({**sp, "status": status, "mtime": int(f.stat().st_mtime) if f.is_file() else 0})
    return out


# ---------- génération ----------
LOAD_LOCK = threading.Lock()


def ensure_loaded(cfg: dict) -> None:
    with LOAD_LOCK:
        if BE["obj"] is None or BE["preset"] != (cfg["preset"], cfg["model_path"]):
            BE["obj"] = None
            obj = backend.make(cfg["preset"])
            obj.load(cfg, log)
            BE["obj"], BE["preset"] = obj, (cfg["preset"], cfg["model_path"])


def unload() -> dict:
    if JOB["state"] in ("loading", "generating") and JOB.get("id"):
        return {"error": "une génération est en cours"}
    with LOAD_LOCK:
        BE["obj"] = None
        BE["preset"] = None
    import gc
    gc.collect()
    try:
        import torch
        torch.cuda.empty_cache()
    except Exception:
        pass
    return {"ok": True}


def start_preload() -> dict:
    if JOB["state"] in ("loading", "generating"):
        return {"error": "déjà en cours"}
    threading.Thread(target=preload, daemon=True).start()
    return {"ok": True}


def preload() -> None:
    """Charge le modèle au démarrage pour que la première image sorte tout de suite."""
    JOB.update(state="loading", id="", files=[], done=0, total=0, log=[])
    try:
        ensure_loaded(get_cfg())
        log("modèle préchargé, prêt")
    except Exception as e:
        log(f"préchargement impossible : {type(e).__name__}: {e}")
    if not JOB.get("id"):
        JOB.update(state="idle")


def worker(sid: str, prompt: str, seed: int | None, count: int) -> None:
    cfg = get_cfg()
    sp = spec_of(sid)
    try:
        preset = backend.PRESETS[cfg["preset"]]
        if BE["obj"] is None or BE["preset"] != (cfg["preset"], cfg["model_path"]):
            JOB.update(state="loading")
        ensure_loaded(cfg)
        gw, gh = backend.gen_size(sp["w"], sp["h"])
        steps = cfg["steps"] or preset["steps"]
        guid = preset["guidance"] if cfg["guidance"] < 0 else cfg["guidance"]
        full = f"{prompt}, {cfg['style']}"
        if sp["transparent"]:
            full += ", isolated on a plain flat light-gray background, centered, no shadow"
        JOB.update(state="generating", total=count, done=0, files=[])
        d = OUT / "cand"
        d.mkdir(parents=True, exist_ok=True)
        base = seed if seed is not None else random.randrange(1 << 30)
        for i in range(count):
            s = base + i
            log(f"image {i + 1}/{count} (seed {s}, {gw}x{gh}, {steps} pas)")
            t0 = time.time()
            im = BE["obj"].generate(full, cfg["negative"], gw, gh, s, steps, guid)
            log(f"image {i + 1} faite en {time.time() - t0:.0f} s")
            name = f"{sid.replace('/', '__')[:-4]}__{int(time.time())}_{s}.png"
            im.save(d / name)
            JOB["files"].append({"name": name, "seed": s})
            JOB["done"] = i + 1
        JOB.update(state="done")
        log("terminé")
    except Exception as e:  # le détail va dans l'interface
        JOB.update(state="error")
        log(f"erreur : {type(e).__name__}: {e}")
        BE["obj"] = None


def start(sid: str, prompt: str, seed, count: int) -> dict:
    with LOCK:
        if JOB["state"] in ("loading", "generating") and JOB.get("id"):
            return {"error": "une génération est déjà en cours"}
        if not spec_of(sid):
            return {"error": "asset inconnu"}
        JOB.update(state="loading" if BE["obj"] is None else "generating", id=sid, files=[], done=0, total=count, log=[])
    threading.Thread(target=worker, args=(sid, prompt, seed, max(1, min(count, 12))), daemon=True).start()
    return {"ok": True}


# ---------- HTTP ----------
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body: bytes, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, o, code=200):
        self._send(code, json.dumps(o, ensure_ascii=False).encode())

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/":
            self._send(200, (HERE / "ui.html").read_bytes(), "text/html; charset=utf-8")
        elif p == "/api/specs":
            self._json({"specs": listing(), "cfg": get_cfg(), "presets": {k: v["label"] for k, v in backend.PRESETS.items()}})
        elif p == "/api/job":
            self._json({**JOB, "loaded": BE["obj"] is not None})
        elif p.startswith("/img/"):
            rel = p[5:]
            root = ASSETS if rel.startswith("a/") else OUT / "cand" if rel.startswith("c/") else None
            f = (root / rel[2:]).resolve() if root else None
            if f and f.suffix == ".png" and f.is_file() and root.resolve() in f.parents:
                self._send(200, f.read_bytes(), "image/png")
            else:
                self._json({"error": "introuvable"}, 404)
        else:
            self._json({"error": "introuvable"}, 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            b = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self._json({"error": "JSON invalide"}, 400)
        p = self.path.split("?")[0]
        if p == "/api/generate":
            seed = b.get("seed")
            self._json(start(str(b.get("id")), str(b.get("prompt") or ""), int(seed) if str(seed or "").lstrip("-").isdigit() else None, int(b.get("count") or get_cfg()["count"])))
        elif p == "/api/apply":
            self._json(apply_candidate(str(b.get("id")), str(b.get("cand"))))
        elif p == "/api/validate":
            self._json(validate(str(b.get("id")), bool(b.get("on", True))))
        elif p == "/api/preload":
            self._json(start_preload())
        elif p == "/api/unload":
            self._json(unload())
        elif p == "/api/revert":
            self._json(revert(str(b.get("id"))))
        elif p == "/api/config":
            cfg = get_cfg()
            for k in DEFAULT_CFG:
                if k in b:
                    cfg[k] = type(DEFAULT_CFG[k])(b[k])
            if cfg["preset"] not in backend.PRESETS:
                cfg["preset"] = "sdxl"
            CFG_FILE.write_text(json.dumps(cfg, indent=1, ensure_ascii=False), encoding="utf-8")
            BE["obj"] = None
            self._json({"ok": True, "cfg": cfg})
        else:
            self._json({"error": "introuvable"}, 404)


def main():
    port = int(os.environ.get("ASSETLAB_PORT", "8800"))
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    print(f"Atelier d'assets : http://127.0.0.1:{port}  (Ctrl+C pour arrêter)")
    if "--no-open" not in sys.argv:
        threading.Timer(.5, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    if os.environ.get("ASSETLAB_PRELOAD", "0") == "1":   # préchargement automatique (sinon : bouton dans l'interface)
        threading.Thread(target=preload, daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
