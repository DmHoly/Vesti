"""Bots pour la campagne : un hasard pur et une heuristique de défense."""
from __future__ import annotations

import random

from .game import Game
from .model import COST_JANUS, JANUS_POWER, Turn


class RandomBot:
    name = "aléatoire"

    def __init__(self, seed: int = 0):
        self.rng = random.Random(seed)

    def decide(self, g: Game) -> Turn:
        names = [n for n, s in g.systems.items() if s.status in ("ok", "contaminated")]
        t = Turn()
        if names:
            t.fortify[self.rng.choice(names)] = int(g.budget * self.rng.random())
        t.research = g.budget * self.rng.random() * 0.3
        t.decisions = {n: self.rng.choice(["purge", "hold"]) for n in g.pending_dilemmas()}
        return t


class HeuristicBot:
    """Renforce les systèmes menacés, investit dans la recherche et les Janus,
    et sacrifie une planète tombée seulement si la ruche est encore forte."""
    name = "heuristique"

    def __init__(self, research_share: float = 0.35, janus_share: float = 0.3, purge_below: float = 80):
        self.research_share = research_share
        self.janus_share = janus_share
        self.purge_below = purge_below
        self.bank = 0.0

    def decide(self, g: Game) -> Turn:
        t = Turn()
        budget = g.budget
        # 1) dilemmes : tenir si les Janus peuvent libérer le système, sinon détruire si la ruche est forte
        janus_left = g.janus_ready
        for name in g.pending_dilemmas():
            hive = g.hives.get(g.systems[name].pending_hive)
            est = g.estimate(hive) if hive else 0
            mult = 1.5 if g.hybrids else 1.0
            need = int(0.6 * est / (JANUS_POWER * mult)) + 1
            if hive and need <= janus_left:
                t.decisions[name] = "hold"
                t.deploy[name] = need
                janus_left -= need
            else:
                t.decisions[name] = "purge" if est > self.purge_below else "hold"
        # 2) menaces à venir
        threats = {}
        for h in g.in_flight():
            threats[h.target] = threats.get(h.target, 0) + g.estimate(h)
        spend = budget
        research = min(spend * self.research_share, max(0.0, 200 - g.research))
        spend -= research
        self.bank += budget * self.janus_share if g.turn >= 3 else 0
        janus_n = int(self.bank / COST_JANUS)
        self.bank -= janus_n * COST_JANUS
        spend -= janus_n * COST_JANUS
        t.research, t.janus = research, janus_n
        # Janus disponibles : on les poste sur la menace la plus lourde
        if threats and janus_left:
            worst = max(threats, key=threats.get)
            t.deploy[worst] = t.deploy.get(worst, 0) + janus_left
        # 3) vaisseaux : on comble le déficit de chaque système menacé, puis le reste va aux plus peuplés
        need = {}
        for name, power in threats.items():
            s = g.systems[name]
            deploy_bonus = JANUS_POWER * t.deploy.get(name, 0)
            need[name] = max(0, int(power * 1.4 - s.ships - deploy_bonus))
        total_need = sum(need.values())
        for name, n in need.items():
            if total_need > 0:
                t.fortify[name] = int(spend * min(1.0, n / total_need)) if total_need > spend else n
        spare = spend - sum(t.fortify.values())
        if spare > 1:
            alive = sorted((s for s in g.systems.values() if s.status in ("ok", "contaminated")),
                           key=lambda s: -s.pop)[:3]
            for s in alive:
                t.fortify[s.name] = t.fortify.get(s.name, 0) + int(spare / 3)
        return t


BOTS = {"random": RandomBot, "heuristic": HeuristicBot}
