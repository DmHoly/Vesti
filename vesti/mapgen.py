"""Génération procédurale de la carte et des colonies."""
from __future__ import annotations

import math
import random

from .model import CANVAS, CENTER, PX_PER_AL, SYSTEMS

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


ZONE_COUNTS = (("coeur", 3, (3.0, 14.0), 1.2), ("couronne", 4, (20.0, 31.0), 1.0), ("confins", 5, (36.0, 47.0), 0.85))
# (zone, nombre, (rayon min, rayon max) en AL, multiplicateur de population, distance minimale en AL, concentration vers le centre)
ZONE_COUNTS_BIG = (("coeur", 45, (2.0, 16.5), 1.2, 3.4, 0.75), ("couronne", 35, (18.0, 32.5), 1.0, 4.6, 1.0),
                   ("confins", 20, (35.0, 48.0), 0.85, 6.0, 1.0))


def _polar(r_al: float, ang: float) -> tuple[float, float]:
    return (CENTER[0] + r_al * PX_PER_AL * math.cos(ang), CENTER[1] + r_al * PX_PER_AL * math.sin(ang))


def generate_world(rng: random.Random, big: bool = False):
    """Mondes de l'univers de Kelora répartis en bulle : cœur, couronne, confins.
    En grand format, une centaine de mondes : très denses au cœur, de plus en plus clairsemés vers les confins,
    avec des amas pour que la répartition ne soit pas uniforme."""
    zones = ZONE_COUNTS_BIG if big else ZONE_COUNTS
    names = list(SYSTEMS)
    extra = {}
    if big:
        for _ in range(sum(z[1] for z in zones) - len(names)):
            n = colony_name(rng, set(names))
            names.append(n)
            extra[n] = rng.uniform(25, 105)
    rng.shuffle(names)
    systems, pts, k = {}, [], 0
    for z in zones:
        zone, count, (r0, r1), pm = z[:4]
        dmin, conc = (z[4], z[5]) if big else (12.5, 1.0)
        clusters = [rng.uniform(0, 2 * math.pi) for _ in range(3)] if big else []
        min_d = dmin * PX_PER_AL
        a0 = rng.uniform(0, 2 * math.pi)
        for i in range(count):
            best = None
            for attempt in range(300):
                if big:
                    ang = rng.gauss(rng.choice(clusters), 0.55) if rng.random() < 0.5 else rng.uniform(0, 2 * math.pi)
                    r = math.sqrt(rng.uniform(r0 ** 2, r1 ** 2)) ** 1.0
                    r = r0 + (r - r0) * (rng.random() ** (conc - 0.3) if conc < 1 else 1.0)
                    p = _polar(r, ang)
                else:
                    ang = a0 + 2 * math.pi * i / count + rng.uniform(-0.35, 0.35)
                    p = _polar(rng.uniform(r0, r1), ang)
                if all(_dist(p, q) >= min_d for q in pts):
                    best = p
                    break
                if attempt % 60 == 59:
                    min_d *= 0.88
            best = best or _polar(rng.uniform(r0, r1), rng.uniform(0, 2 * math.pi))
            pts.append(best)
            name = names[k]
            k += 1
            base = extra[name] if name in extra else SYSTEMS[name][2] * (0.55 if big else 1.0)
            pop = round(base * pm * rng.uniform(0.8, 1.2))
            systems[name] = (round(best[0]), round(best[1]), pop, max(3 if big else 6, int(pop / 25 * rng.uniform(0.8, 1.2))))
    edges = _connect({n: (v[0], v[1]) for n, v in systems.items()}, k=2)
    return systems, edges


def colony_name(rng: random.Random, taken: set[str]) -> str:
    while True:
        n = rng.choice(SYLL) + rng.choice(SYLL).lower()
        if rng.random() < 0.4:
            n += f"-{rng.randint(2, 9)}"
        if n not in taken:
            return n


def place_colony(rng: random.Random, pos: dict[str, tuple[float, float]], anchor: str):
    """Une colonie naît près d'un monde existant, dans la bulle, de préférence plus loin du cœur."""
    ax, ay = pos[anchor]
    best, best_d = None, -1.0
    for _ in range(120):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(4, 12) * PX_PER_AL
        p = (ax + r * math.cos(a), ay + r * math.sin(a))
        if math.hypot(p[0] - CENTER[0], p[1] - CENTER[1]) > 47.5 * PX_PER_AL:
            continue
        d = min(_dist(p, q) for q in pos.values())
        if d >= 3.5 * PX_PER_AL:
            best = p
            break
        if d > best_d:
            best, best_d = p, d
    if best is None:
        best = _polar(46.0, rng.uniform(0, 2 * math.pi))
    near = sorted((n for n in pos if n != anchor), key=lambda n: _dist(best, pos[n]))
    links = [anchor] + [n for n in near[:1] if _dist(best, pos[n]) < 25 * PX_PER_AL]
    return (round(best[0]), round(best[1])), links
