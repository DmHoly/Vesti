"""Génération procédurale de la carte et des colonies."""
from __future__ import annotations

import math
import random

from .model import CANVAS, SYSTEMS

W, H = CANVAS
SYLL = ["Ael", "Ori", "Vash", "Keth", "Mir", "Sol", "Thal", "Eon", "Ur", "Nym", "Cael", "Dra", "Ith", "Zen",
        "Lor", "Vey", "Ash", "Bel", "Cor", "Fen", "Gal", "Hel", "Ixa", "Jun", "Kor", "Lum", "Nox", "Pyr"]


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _connect(pos: dict[str, tuple[float, float]], k: int = 2) -> list[tuple[str, str]]:
    names = list(pos)
    edges: set[tuple[str, str]] = set()
    for n in names:
        near = sorted((m for m in names if m != n), key=lambda m: _dist(pos[n], pos[m]))[:k]
        for m in near:
            edges.add(tuple(sorted((n, m))))
    # relie les composantes entre elles
    parent = {n: n for n in names}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in edges:
        parent[find(a)] = find(b)
    while len({find(n) for n in names}) > 1:
        best = min(((a, b) for a in names for b in names if find(a) != find(b)), key=lambda e: _dist(pos[e[0]], pos[e[1]]))
        edges.add(tuple(sorted(best)))
        parent[find(best[0])] = find(best[1])
    return sorted(edges)


def generate_world(rng: random.Random):
    """Mêmes mondes que dans l'univers de Kelora, mais disposés et dimensionnés au hasard."""
    names = list(SYSTEMS)
    rng.shuffle(names)
    pts: list[tuple[float, float]] = []
    min_d, tries = 120.0, 0
    while len(pts) < len(names):
        tries += 1
        p = (rng.uniform(90, W - 90), rng.uniform(80, H - 110))
        if all(_dist(p, q) >= min_d for q in pts):
            pts.append(p)
        if tries % 400 == 0:
            min_d *= 0.9
    systems = {}
    for name, (x, y) in zip(names, pts):
        base = SYSTEMS[name][2]
        pop = round(base * rng.uniform(0.75, 1.25))
        systems[name] = (round(x), round(y), pop, max(6, int(pop / 25 * rng.uniform(0.8, 1.2))))
    edges = _connect({n: (v[0], v[1]) for n, v in systems.items()})
    return systems, edges


def colony_name(rng: random.Random, taken: set[str]) -> str:
    while True:
        n = rng.choice(SYLL) + rng.choice(SYLL).lower()
        if rng.random() < 0.4:
            n += f"-{rng.randint(2, 9)}"
        if n not in taken:
            return n


def place_colony(rng: random.Random, pos: dict[str, tuple[float, float]], anchor: str):
    """Position d'une nouvelle colonie près d'un système existant et ses liaisons."""
    ax, ay = pos[anchor]
    best = None
    for _ in range(60):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(85, 150)
        p = (ax + r * math.cos(a), ay + r * math.sin(a))
        if not (40 < p[0] < W - 40 and 40 < p[1] < H - 60):
            continue
        d = min(_dist(p, q) for q in pos.values())
        if d >= 70:
            best = p
            break
        if best is None or d > min(_dist(best, q) for q in pos.values()):
            best = p
    if best is None:
        best = (min(W - 40, max(40, ax + 90)), min(H - 60, max(40, ay + 90)))
    near = sorted((n for n in pos if n != anchor), key=lambda n: _dist(best, pos[n]))
    links = [anchor] + [n for n in near[:1] if _dist(best, pos[n]) < 230]
    return (round(best[0]), round(best[1])), links
