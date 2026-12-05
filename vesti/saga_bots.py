"""Joueurs automatiques du mode saga, pour équilibrer le jeu par simulation."""
from __future__ import annotations

import random

from .doctrine import DEFAULT, REFERENCE_QUEUE, Doctrine, apply_posture
from .game import Game
from .synergy import POSTURES, TECH_TAG, age_index, age_index_at, coverage


def _best_posture(g: Game, rng: random.Random, kind: str) -> str:
    if kind == "random":
        return rng.choice(list(POSTURES))
    if kind.startswith("fixed:"):
        return kind.split(":", 1)[1]
    need = g.needs[age_index(g)]
    nxt = g.needs[min(3, age_index(g) + 1)]
    pure = {p["tags"][0]: k for k, p in POSTURES.items() if len(p["tags"]) == 1}
    if kind == "informed":
        return pure[need["primary"]]
    # « expert » : couvre le principal en pur et le secondaire si une stratégie/voie ne suffit pas
    return pure[need["primary"]] if need["primary"] != nxt["primary"] or True else pure[nxt["primary"]]


def _council(g: Game, rng: random.Random, kind: str) -> tuple[str, str | None]:
    c = g.pending_council
    if kind == "random" or kind.startswith("fixed:"):
        return rng.choice(c["strategies"])["id"], (rng.choice(c["techs"])["id"] if c["techs"] else None)
    need = g.needs[age_index_at(g, g.turn + 10)]
    cov = coverage(g)
    wants = sorted((need["primary"], need["secondary"]), key=lambda t: cov[t])  # le moins couvert d'abord
    strat = next((s["id"] for t in wants for s in c["strategies"] if s["tag"] == t), c["strategies"][0]["id"])
    tech = None
    if c["techs"]:
        later = g.needs[min(3, age_index_at(g, g.turn + 10) + 1)]
        order = [need["primary"], need["secondary"], later["primary"], later["secondary"]]
        tech = min(c["techs"], key=lambda t: order.index(t["tag"]) if t["tag"] in order else 9)["id"]
    return strat, tech


def play(kind: str, seed: int, doctrine: dict | None = None) -> Game:
    rng = random.Random(seed * 9973 + 5)
    g = Game(seed, saga=True)
    d = Doctrine({**DEFAULT, **(doctrine or {}), "event_style": "safe", "pause_wave": False, "dilemma": (doctrine or {}).get("dilemma", "smart")})
    from .council import apply as apply_council
    while not g.finished:
        if g.pending_age:
            pid = _best_posture(g, rng, kind)
            g.set_posture(pid, free=True)
            apply_posture(d.data, pid)
        if g.pending_council:
            s, t = _council(g, rng, kind)
            apply_council(g, s, t)
        d.data["research_queue"] = [i for i in g.available_techs() if i in TECH_TAG] + ["soc_travel"] + REFERENCE_QUEUE
        g.step(d.decide(g))
    return g
