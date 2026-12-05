"""Moteur de la campagne : déterministe pour une graine donnée, sans dépendance.

Deux modes : le mode classique (40 manches, carte fixe, sans technologies) et le mode saga
(200 manches = 1000 ans, carte procédurale, arbre technologique, colonies, types de ruches).
"""
from __future__ import annotations

import math
import random

from .mapgen import colony_name, generate_world, place_colony
from .model import (CAMPAIGN_TURNS, CANVAS, COST_EVAC_PER_M, COST_JANUS, COST_SHIP, EDGES, ERA_TEXT,
                    HYBRID_MULT, JANUS_DELAY, JANUS_POWER, MAX_SYSTEMS, PRODUCTION_PER_M, RESEARCH_LEVELS,
                    SAGA_TURNS, SYSTEMS, TURN_YEARS, Hive, System, Turn, era_of)
from .tech import ADD, FEATURES, MULT, TECHS

N_HIVES = 12
APPROACH_TURNS = 3
STRENGTH_BASE = 44.0
STRENGTH_STEP = 22.0
# saga : force d'une ruche arrivant à la manche t = SAGA_A + SAGA_B * t ** SAGA_P
SAGA_A, SAGA_B, SAGA_P = 40.0, 0.4, 1.15


def default_mods() -> dict:
    m = {k: 1.0 for k in MULT}
    m.update({k: 0.0 for k in ADD})
    m.update({"colonize_every": 0, "hybrids": False})
    return m


class Game:
    def __init__(self, seed: int = 0, n_hives: int = N_HIVES, saga: bool = False, turns: int | None = None):
        self.seed = seed
        self.saga = saga
        self.turns = turns or (SAGA_TURNS if saga else CAMPAIGN_TURNS)
        self.rng = random.Random(seed)
        self.turn = 0
        if saga:
            world, edges = generate_world(self.rng)
        else:
            world, edges = SYSTEMS, EDGES
        self.edges: list[tuple[str, str]] = [tuple(e) for e in edges]
        self.systems: dict[str, System] = {
            n: System(n, (x, y), float(p), float(p), s) for n, (x, y, p, s) in world.items()
        }
        self.neighbors: dict[str, list[str]] = {n: [] for n in self.systems}
        for a, b in self.edges:
            self.neighbors[a].append(b)
            self.neighbors[b].append(a)
        self.janus_ready = 0
        self.janus_queue: list[tuple[int, int]] = []   # (manche d'arrivée, nombre)
        self.research = 0.0
        self.techs: set[str] = set()
        self.tech_progress: dict[str, float] = {}
        self.research_queue: list[str] = []
        self.features: set[str] = set()
        self.mods = default_mods()
        self.memory = {"janus_hunting": 0.1, "assimilation": 0.2, "adaptation": 0.2}
        self.purges = 0
        self.hidden_survivors = 0.0
        self.saved_by_arches = 0.0
        self.colonies = 0
        self.hives: dict[int, Hive] = {}
        self.history: list[dict] = []
        self.log: list[str] = []
        self.finished = False
        self._deployed: dict[str, int] = {}
        self._schedule = self._make_saga_schedule() if saga else self._make_schedule(n_hives)
        self._next_id = 0
        self._snapshot([])

    # ------------------------------------------------------------ préparation
    def _make_schedule(self, n: int) -> list[dict]:
        t, out = 4.0, []
        for k in range(n):
            out.append({"arrival": int(t), "strength": STRENGTH_BASE + STRENGTH_STEP * k + self.rng.uniform(-4, 4),
                        "kind": "essaim", "approach": APPROACH_TURNS})
            t += max(1.0, 5 - 0.35 * k)
        return out

    def _make_saga_schedule(self) -> list[dict]:
        out, t = [], 4.0
        mothers = [int(self.turns * f) for f in (0.2, 0.4, 0.6, 0.8, 0.95)]
        done = set()
        while t < self.turns - 2:
            age = t / self.turns
            strength = (SAGA_A + SAGA_B * t ** SAGA_P) * self.rng.uniform(0.9, 1.1)
            mother = next((m for m in mothers if m not in done and t >= m), None)
            if mother is not None:
                done.add(mother)
                out.append({"arrival": int(t) + 2, "strength": strength * 2.5, "kind": "mère", "approach": 5})
            else:
                r = self.rng.random()
                if r < 0.22 - 0.12 * age:
                    out.append({"arrival": int(t), "strength": strength * 0.45, "kind": "éclaireur", "approach": 2})
                else:
                    out.append({"arrival": int(t), "strength": strength, "kind": "essaim", "approach": 3})
            t += max(0.8, 6 - 5.2 * age ** 0.8)
        return out

    # ------------------------------------------------------------ propriétés
    @property
    def year(self) -> int:
        return self.turn * TURN_YEARS

    @property
    def era(self) -> str:
        return era_of(self.year)

    @property
    def population(self) -> float:
        return sum(s.pop for s in self.systems.values())

    @property
    def population0(self) -> float:
        return sum(s.pop0 for s in self.systems.values())

    @property
    def budget(self) -> float:
        alive = sum(s.pop for s in self.systems.values() if s.status in ("ok", "contaminated"))
        return alive * PRODUCTION_PER_M * self.mods["production"]

    @property
    def research_level(self) -> int:
        if self.saga:
            return min(3, int(self.mods["fog"]))
        return sum(self.research >= t for t in RESEARCH_LEVELS)

    @property
    def hybrids(self) -> bool:
        return bool(self.mods["hybrids"]) if self.saga else self.research_level >= 3

    @property
    def cost_ship(self) -> float:
        return COST_SHIP * self.mods["ship_cost"]

    @property
    def cost_janus(self) -> float:
        return COST_JANUS * self.mods["janus_cost"]

    @property
    def janus_delay(self) -> int:
        return max(1, int(JANUS_DELAY + self.mods["janus_delay"]))

    def defense_power(self, name: str, janus: int = 0, extra_ships: int = 0) -> float:
        s = self.systems[name]
        mult = (HYBRID_MULT if self.hybrids else 1.0) * self.mods["defense_mult"]
        return ((s.ships + extra_ships) * self.mods["ship_power"] +
                JANUS_POWER * self.mods["janus_power"] * janus) * mult

    def janus_needed(self, estimate: float) -> int:
        mult = HYBRID_MULT if self.hybrids else 1.0
        return int(0.6 * estimate * self.mods["liberate"] / (JANUS_POWER * self.mods["janus_power"] * mult)) + 1

    def estimate(self, hive: Hive) -> float:
        """Force estimée d'une ruche : le brouillard se dissipe avec la recherche."""
        return hive.strength * hive.intercepted * (1 + hive.noise / (1 + self.research_level))

    def in_flight(self) -> list[Hive]:
        return [h for h in self.hives.values()
                if h.held is None and h.spawn_turn <= self.turn < h.arrival_turn]

    def incoming(self, system: str) -> list[Hive]:
        return [h for h in self.hives.values()
                if h.held is None and h.target == system and h.arrival_turn > self.turn]

    def pending_dilemmas(self) -> list[str]:
        return [n for n, s in self.systems.items() if s.status == "fallen" and s.pending_hive is not None]

    # ------------------------------------------------------------ technologies
    def available_techs(self) -> list[str]:
        return [t.id for t in TECHS.values() if t.id not in self.techs and all(r in self.techs for r in t.requires)]

    def _recompute_mods(self) -> None:
        m = default_mods()
        feats = set()
        for tid in self.techs:
            t = TECHS[tid]
            feats.update(t.unlocks)
            for k, v in t.effects.items():
                if k in MULT:
                    m[k] *= v
                elif k in ADD:
                    m[k] += v
                elif k == "colonize_every":
                    m[k] = v if not m[k] else min(m[k], v)
                elif k == "hybrids":
                    m[k] = bool(v)
        self.mods, self.features = m, feats

    def current_research(self) -> str | None:
        """Technologie qui reçoit les points de recherche : la première de la file, sinon la moins chère."""
        avail = self.available_techs()
        if not avail:
            return None
        queued = [t for t in self.research_queue if t in avail]
        return queued[0] if queued else min(avail, key=lambda i: TECHS[i].cost - self.tech_progress.get(i, 0))

    def _invest_research(self, points: float) -> None:
        points *= self.mods["research_mult"]
        while points > 1e-9:
            tid = self.current_research()
            if tid is None:
                return
            need = TECHS[tid].cost - self.tech_progress.get(tid, 0.0)
            put = min(points, need)
            self.tech_progress[tid] = self.tech_progress.get(tid, 0.0) + put
            points -= put
            if self.tech_progress[tid] >= TECHS[tid].cost - 1e-9:
                self.techs.add(tid)
                self.tech_progress.pop(tid, None)
                self._recompute_mods()
                unlocks = ", ".join(FEATURES[u] for u in TECHS[tid].unlocks)
                self.log.append(f"Technologie acquise : {TECHS[tid].name}." + (f" Débloque : {unlocks}." if unlocks else ""))

    # ------------------------------------------------------------ manche
    def step(self, turn: Turn) -> None:
        if self.finished:
            return
        self.turn += 1
        self.log = []
        prev_era = era_of((self.turn - 1) * TURN_YEARS)
        if self.saga and self.era != prev_era:
            self.log.append(f"{self.era}. {ERA_TEXT[self.era]}")
        self._spawn_hives()
        self._apply_dilemmas(turn.decisions)
        self._apply_actions(turn)
        self._advance_hives()
        self._end_of_turn()
        if self.turn >= self.turns:
            self.finished = True
        self._snapshot(self.log)

    def _spawn_hives(self) -> None:
        for spec in self._schedule:
            if spec["arrival"] - spec["approach"] == self.turn:
                targets = [s for s in self.systems.values() if s.status in ("ok", "contaminated")]
                if not targets:
                    continue
                target = self.rng.choices(targets, weights=[s.pop for s in targets])[0]
                w, h = CANVAS
                edge = self.rng.choice("lrtb")
                sp = {"l": (-20, self.rng.uniform(40, h - 40)), "r": (w + 20, self.rng.uniform(40, h - 40)),
                      "t": (self.rng.uniform(40, w - 40), -20), "b": (self.rng.uniform(40, w - 40), h + 20)}[edge]
                traits = {k: min(1.0, max(0.0, v + self.rng.gauss(0, 0.1))) for k, v in self.memory.items()}
                if spec["kind"] == "mère":
                    traits["assimilation"] = min(1.0, traits["assimilation"] + 0.3)
                hive = Hive(self._next_id, target.name, self.turn, spec["arrival"], sp, spec["strength"], traits,
                            self.rng.gauss(0, 0.35), kind=spec["kind"])
                self.hives[hive.id] = hive
                self._next_id += 1
                if spec["kind"] == "mère":
                    self.log.append(f"Une ruche-mère est détectée en route vers {target.name}.")
                else:
                    self.log.append(f"Une ruche est détectée en route vers {target.name}.")

    def _apply_dilemmas(self, decisions: dict[str, str]) -> None:
        for name in self.pending_dilemmas():
            s = self.systems[name]
            choice = decisions.get(name, "hold")
            hive = self.hives.get(s.pending_hive)
            if choice == "purge":
                saved = s.pop * self.mods["purge_saved"]
                self.hidden_survivors += s.pop - saved
                self.purges += 1
                dest = [n for n in self.neighbors[name] if self.systems[n].status in ("ok", "contaminated")]
                if saved > 0 and dest:
                    self.systems[max(dest, key=lambda n: self.systems[n].pop)].pop += saved
                    self.saved_by_arches += saved
                    self.log.append(f"{name} est détruite à l'antimatière. {saved:.0f} M de survivants sont évacués en secret.")
                else:
                    self.log.append(f"{name} est détruite à l'antimatière. Les survivants ne seront pas mentionnés.")
                s.pop, s.status, s.pending_hive = 0.0, "destroyed", None
                if hive:
                    hive.held = "gone"
                    self.hives.pop(hive.id, None)

    def _apply_actions(self, t: Turn) -> None:
        budget = self.budget

        def pay(cost: float) -> bool:
            nonlocal budget
            if cost <= budget + 1e-9:
                budget -= cost
                return True
            return False

        for name, n in t.fortify.items():
            s = self.systems.get(name)
            if s and s.status in ("ok", "contaminated") and n > 0:
                n = min(n, int(budget / self.cost_ship))
                if n > 0 and pay(n * self.cost_ship):
                    s.ships += n
        n = min(t.janus, int(budget / self.cost_janus))
        if n > 0 and pay(n * self.cost_janus):
            self.janus_queue.append((self.turn + self.janus_delay, n))
        if t.research > 0:
            r = min(t.research, budget)
            if pay(r):
                self.research += r
                if self.saga:
                    self._invest_research(r)
        for src, dst, amount in t.evacuate:
            a, b = self.systems.get(src), self.systems.get(dst)
            if not a or not b or b.status not in ("ok", "contaminated") or a.status == "destroyed":
                continue
            amount = min(amount, a.pop * 0.15 * self.mods["evac_cap"], budget / COST_EVAC_PER_M)
            if amount > 0 and pay(amount * COST_EVAC_PER_M):
                a.pop -= amount
                b.pop += amount
        self.janus_ready += sum(n for due, n in self.janus_queue if due <= self.turn)
        self.janus_queue = [(d, n) for d, n in self.janus_queue if d > self.turn]
        self._deployed = {}
        left = self.janus_ready
        for name, n in t.deploy.items():
            n = max(0, min(n, left))
            if n and name in self.systems:
                self._deployed[name] = n
                left -= n
        for hid, n in t.intercept:
            hive, n = self.hives.get(hid), max(0, min(n, left))
            if hive and n and hive.held is None:
                left -= n
                hive.intercepted *= 1 - min(0.5, 0.04 * n * self.mods["intercept"])
                lost = math.ceil(n / 3 * self.mods["janus_loss"])
                self.janus_ready -= lost
                self.memory["janus_hunting"] = min(1.0, self.memory["janus_hunting"] + 0.06 * self.mods["adapt"])
                self.log.append(f"Interception : {n} Janus engagés, {lost} perdus.")

    def _advance_hives(self) -> None:
        for hive in sorted(self.hives.values(), key=lambda h: h.id):
            if hive.held is None and hive.arrival_turn == self.turn:
                self._battle(hive)
            elif hive.held not in (None, "gone"):
                hive.held_turns += 1
                if not self._try_liberate(hive) and hive.held_turns >= 2:
                    self._spread(hive)

    def _battle(self, hive: Hive) -> None:
        s = self.systems[hive.target]
        if s.status in ("destroyed", "fallen"):
            others = [x for x in self.systems.values() if x.status in ("ok", "contaminated")]
            if others:
                hive.target = self.rng.choice(others).name
                hive.arrival_turn += 1
            else:
                self.hives.pop(hive.id, None)
            return
        janus = self._deployed.get(s.name, 0)
        defense = self.defense_power(s.name, janus)
        power = hive.strength * hive.intercepted * (1 + 0.4 * hive.traits["janus_hunting"] * (janus > 0))
        ratio = defense / max(power, 1e-9) * self.rng.uniform(0.85, 1.15)
        jl = self.mods["janus_loss"]
        if ratio >= 1.25:
            s.ships -= min(s.ships, int(0.3 * power))
            lost_j = 0
            self.log.append(f"{s.name} : la ruche est repoussée.")
            self.hives.pop(hive.id, None)
        elif ratio >= 1.0:
            s.ships -= min(s.ships, int(0.6 * power))
            lost_j = math.ceil(0.1 * janus * jl)
            self.log.append(f"{s.name} : la ruche est repoussée au prix de lourdes pertes.")
            self.hives.pop(hive.id, None)
        elif ratio >= 0.7:
            s.ships = int(s.ships * 0.2)
            s.pop *= 1 - 0.25 * (0.5 + hive.traits["assimilation"])
            s.status, s.status_age = "contaminated", 0
            lost_j = math.ceil(0.25 * janus * jl)
            self.log.append(f"{s.name} : brèche. De la matière Zhol atteint le sol.")
            self.hives.pop(hive.id, None)
        else:
            s.ships = 0
            s.pop *= 0.3 * (1 - 0.5 * hive.traits["assimilation"])
            s.status, s.status_age, s.pending_hive = "fallen", 0, hive.id
            hive.held, hive.held_turns = s.name, 0
            lost_j = math.ceil(0.4 * janus * jl)
            self.log.append(f"{s.name} : le blocus s'effondre. Il reste des survivants. Que décidez-vous ?")
        self.janus_ready = max(0, self.janus_ready - lost_j)
        # la ruche suivante apprend de ce qui l'a battue ou fait reculer
        if janus:
            self.memory["janus_hunting"] = min(1.0, self.memory["janus_hunting"] + 0.04 * self.mods["adapt"])
        if ratio >= 1.0:
            self.memory["assimilation"] = min(1.0, self.memory["assimilation"] + 0.05 * self.mods["adapt"])

    def _try_liberate(self, hive: Hive) -> bool:
        """Des Janus engagés sur un système tombé peuvent détruire la ruche qui le tient."""
        s = self.systems[hive.held]
        n = self._deployed.get(s.name, 0)
        if not n:
            return False
        mult = HYBRID_MULT if self.hybrids else 1.0
        if JANUS_POWER * self.mods["janus_power"] * n * mult >= 0.6 * hive.strength * hive.intercepted * self.mods["liberate"]:
            self.log.append(f"{s.name} est libérée : les Janus détruisent la ruche. Les survivants vivent.")
            s.status, s.status_age, s.pending_hive = "contaminated", 0, None
            self.hives.pop(hive.id, None)
            self.janus_ready = max(0, self.janus_ready - math.ceil(0.3 * n * self.mods["janus_loss"]))
            return True
        lost = math.ceil(0.4 * n * self.mods["janus_loss"])
        self.janus_ready = max(0, self.janus_ready - lost)
        self.log.append(f"Tentative de libération de {s.name} : {lost} Janus perdus, la ruche tient.")
        return False

    def _spread(self, hive: Hive) -> None:
        """Une ruche laissée en place prend le système et ouvre un second front."""
        s = self.systems[hive.held]
        s.pop, s.status, s.pending_hive = 0.0, "destroyed", None
        self.log.append(f"{s.name} est assimilée. La ruche repart vers un système voisin.")
        options = [n for n in self.neighbors[s.name] if self.systems[n].status in ("ok", "contaminated")]
        self.hives.pop(hive.id, None)
        if options:
            target = self.rng.choice(options)
            nh = Hive(self._next_id, target, self.turn, self.turn + 2, s.pos,
                      hive.strength * 0.7, dict(hive.traits), hive.noise, kind=hive.kind)
            self.hives[nh.id] = nh
            self._next_id += 1

    def _end_of_turn(self) -> None:
        for s in self.systems.values():
            s.status_age += 1
            if s.status == "contaminated" and s.status_age >= 3:
                s.status = "ok"
            if s.status == "ok":
                rate = 1.05 if (self.saga and s.pop < 0.6 * s.pop0) else 1.01
                s.pop = min(s.pop0, s.pop * rate)
        if self.hybrids and self.rng.random() < 0.05:
            ok = [s for s in self.systems.values() if s.status == "ok"]
            if ok:
                s = self.rng.choice(ok)
                s.pop *= 0.7
                self.log.append(f"Incident hybride sur {s.name} : l'alignement n'était pas garanti.")
        ce = int(self.mods["colonize_every"])
        if self.saga and ce and self.turn % ce == 0 and len(self.systems) < MAX_SYSTEMS:
            self._colonize()

    def _colonize(self) -> None:
        alive = [s for s in self.systems.values() if s.status in ("ok", "contaminated")]
        if not alive:
            return
        anchor = self.rng.choice(alive).name
        name = colony_name(self.rng, set(self.systems))
        pos, links = place_colony(self.rng, {n: s.pos for n, s in self.systems.items()}, anchor)
        self.systems[name] = System(name, pos, 40.0, 320.0, 4)
        self.neighbors[name] = []
        for other in links:
            self.edges.append((name, other))
            self.neighbors[name].append(other)
            self.neighbors[other].append(name)
        self.colonies += 1
        self.log.append(f"Une colonie est fondée près de {anchor} : {name}.")

    # ------------------------------------------------------------ résultat et rendu
    def outcome(self) -> dict:
        saved = self.population / self.population0
        label = ("victoire" if saved >= 0.7 and self.purges <= 2 else "victoire amère" if saved >= 0.4
                 else "survie" if saved >= 0.15 else "défaite")
        return {"label": label, "saved": saved, "purges": self.purges,
                "hidden_survivors": self.hidden_survivors, "research_level": self.research_level,
                "techs": len(self.techs), "colonies": self.colonies}

    def hive_position(self, hive: Hive, turn_float: float) -> tuple[float, float]:
        span = max(1, hive.arrival_turn - hive.spawn_turn)
        p = min(1.0, max(0.0, (turn_float - hive.spawn_turn) / span))
        tx, ty = self.systems[hive.target].pos
        return (hive.spawn_pos[0] + (tx - hive.spawn_pos[0]) * p, hive.spawn_pos[1] + (ty - hive.spawn_pos[1]) * p)

    def _snapshot(self, events: list[str]) -> None:
        self.history.append({
            "turn": self.turn, "year": self.year, "events": list(events),
            "pop": self.population, "pop0": self.population0,
            "janus": self.janus_ready, "level": self.research_level,
            "systems": {n: {"pop": s.pop, "ships": s.ships, "status": s.status, "pos": s.pos}
                        for n, s in self.systems.items()},
            "hives": [{"id": h.id, "target": h.target, "spawn": h.spawn_pos, "spawn_turn": h.spawn_turn,
                       "arrival": h.arrival_turn, "held": h.held} for h in self.hives.values()],
        })
