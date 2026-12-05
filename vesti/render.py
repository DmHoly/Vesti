"""Rendu de la campagne en images et en GIF (Pillow)."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .model import CANVAS, EDGES, RESEARCH_NAMES

W, H = CANVAS
BG = (10, 12, 22)
EDGE = (45, 52, 80)
STATUS = {"ok": (88, 196, 140), "contaminated": (240, 170, 60),
          "fallen": (225, 70, 70), "destroyed": (70, 70, 80)}
HIVE = (235, 60, 90)
TEXT = (225, 228, 240)
DIM = (130, 138, 165)
SUB = 3  # sous-images par manche


def _font(size: int) -> ImageFont.ImageFont:
    for path in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def draw_frame(game, idx: int, frac: float = 1.0, scale: float = 1.0) -> Image.Image:
    """Dessine la manche `idx` de l'historique ; `frac` anime les ruches entre deux manches."""
    snap = game.history[idx]
    prev = game.history[idx - 1] if idx > 0 else snap
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f_s, f_m, f_l = _font(13), _font(16), _font(22)
    tf = (idx - 1) + frac if idx > 0 else 0

    for a, b in EDGES:
        d.line([snap["systems"][a]["pos"], snap["systems"][b]["pos"]], fill=EDGE, width=2)

    # ruches : celles de la manche précédente avancent, celles qui arrivent disparaissent au contact
    live = {h["id"]: h for h in snap["hives"]}
    for h in prev["hives"] + [x for x in snap["hives"] if x["id"] not in {y["id"] for y in prev["hives"]}]:
        if h["held"] is not None and h["id"] in live:
            continue
        t = snap["systems"][h["target"]]["pos"]
        span = max(1, h["arrival"] - h["spawn_turn"])
        p = min(1.0, max(0.0, (tf - h["spawn_turn"]) / span))
        if h["id"] not in live and frac >= 1.0:
            continue
        x = h["spawn"][0] + (t[0] - h["spawn"][0]) * p
        y = h["spawn"][1] + (t[1] - h["spawn"][1]) * p
        d.line([h["spawn"], (x, y)], fill=(90, 30, 50), width=1)
        d.polygon([(x, y - 9), (x + 7, y), (x, y + 9), (x - 7, y)], fill=HIVE)

    for name, s in snap["systems"].items():
        x, y = s["pos"]
        r = 8 + 14 * math.sqrt(max(s["pop"], 0) / 900)
        col = STATUS[s["status"]]
        if s["status"] == "destroyed":
            d.ellipse([x - 7, y - 7, x + 7, y + 7], outline=col, width=2)
            d.line([x - 6, y - 6, x + 6, y + 6], fill=col, width=2)
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)
            d.ellipse([x - r + 4, y - r + 4, x + r - 4, y + r - 4], fill=BG)
            n = min(s["ships"], 40)
            for i in range(n):
                a = 2 * math.pi * i / max(n, 1)
                d.ellipse([x + (r + 6) * math.cos(a) - 1.5, y + (r + 6) * math.sin(a) - 1.5,
                           x + (r + 6) * math.cos(a) + 1.5, y + (r + 6) * math.sin(a) + 1.5], fill=TEXT)
        d.text((x, y + r + 16), name, fill=DIM, font=f_s, anchor="mm")

    d.text((20, 14), f"An {snap['year']}", fill=TEXT, font=f_l)
    saved = snap["pop"] / snap["pop0"]
    d.text((20, 44), f"Population sauvée : {saved:.0%}", fill=STATUS["ok"] if saved > .5 else STATUS["contaminated"], font=f_m)
    d.text((20, 68), f"Janus opérationnels : {snap['janus']}", fill=DIM, font=f_s)
    d.text((20, 88), f"Ce que l'on croit des Zhol : {RESEARCH_NAMES[snap['level']]}", fill=DIM, font=f_s)
    for i, e in enumerate(snap["events"][-3:]):
        d.text((20, H - 66 + 20 * i), e, fill=TEXT, font=f_s)
    if scale != 1.0:
        img = img.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
    return img


def save_gif(game, path: str, scale: float = 0.67, fps: int = 8) -> None:
    frames = []
    for idx in range(len(game.history)):
        for k in range(1, SUB + 1) if idx > 0 else [SUB]:
            frames.append(draw_frame(game, idx, k / SUB, scale))
    frames.extend([frames[-1]] * 12)
    pal = [f.quantize(colors=32, method=Image.MEDIANCUT) for f in frames]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / fps), loop=0, optimize=True)
