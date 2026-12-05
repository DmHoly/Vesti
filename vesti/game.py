"""Moteur de la campagne : déterministe pour une graine donnée, sans dépendance.

Deux modes : le mode classique (40 manches, carte fixe, sans technologies) et le mode saga
(200 manches = 1000 ans, carte procédurale, arbre technologique, colonies, types de ruches).
"""
from __future__ import annotations

import math
from collections import Counter
import random

from .mapgen import colony_name, generate_world, place_colony
from .model import (CAMPAIGN_TURNS, CANVAS, COST_EVAC_PER_M, COST_JANUS, COST_SHIP, EDGES, ERA_TEXT,
                    HYBRID_MULT, JANUS_DELAY, JANUS_POWER, MAX_SYSTEMS, PRODUCTION_PER_M, RESEARCH_LEVELS,
                    SAGA_TURNS, SYSTEMS, TURN_YEARS, ERAS, Fleet, Hive, CENTER, PX_PER_AL, zone_of, System, Turn, era_of)
from .council import CENTURY_TURNS
from .planets import TYPES, bonus_scale, kind_for
from .synergy import coverage, TAGS, POSTURE_DELAY, POSTURES, age_index, alignment, make_needs
from .tech import points_cost, ADD, BRANCHES, FEATURES, MULT, TECHS, effect_text

N_HIVES = 12
APPROACH_TURNS = 3
STRENGTH_BASE = 44.0
STRENGTH_STEP = 22.0
# saga : force d'une ruche arrivant à la manche t = SAGA_A + SAGA_B * t ** SAGA_P
FLEET_SPEED = 5 * PX_PER_AL   # 1 AL par an, soit 5 AL par manche : traverser la bulle prend un siècle
SPAWN_R_AL = 68.0
# où les ruches frappent selon l'âge : d'abord les confins, puis de plus en plus près du cœur
ZONE_WEIGHTS = [{"confins": 1.0, "couronne": 0.08, "coeur": 0.0}, {"confins": 0.7, "couronne": 1.0, "coeur": 0.08},
                {"confins": 0.35, "couronne": 1.0, "coeur": 0.6}, {"confins": 0.2, "couronne": 0.6, "coeur": 1.0}]
CONFINS_START, CONFINS_END = 0.95, 0.50   # part des attaques qui visent les confins, au début puis à la fin
FLEET_POWER = 1.3      # les flottes mobiles frappent plus fort que les vaisseaux orbitaux
SYN_DEF = 2.2
PURGE_COST = 0.8        # fraction d'une manche de production immobilisée par l'arme antimatière
LIBERATE_TURNS = 2     # manches de préparation avant qu'une libération puisse aboutir
LIBERATE_SHIPS = 0.12  # vaisseaux perdus (proportion de la force de la ruche) pour libérer un monde
POINT_COST = 120.0       # recherche accumulée pour gagner un point à dépenser dans l'arbre
BASE_RAID_EVERY = 5
BASE_RAID_POWER = 0.25
SYN_EXP = 2.0
SYN_SHIELD = 0.9
HIVE_BOOST = 2.5
SAGA_A, SAGA_B, SAGA_P = 40.0, 60.0, 1.15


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
            world, edges = generate_world(self.rng, big=saga)
        else:
            world, edges = SYSTEMS, EDGES
        self.edges: list[tuple[str, str]] = [tuple(e) for e in edges]
        self.systems: dict[str, System] = {
            n: System(n, (x, y), float(p), float(p), s) for n, (x, y, p, s) in world.items()
        }
        if saga:
            for sy in self.systems.values():
                sy.kind = kind_for(sy.name, seed)
        self.neighbors: dict[str, list[str]] = {n: [] for n in self.systems}
        for a, b in self.edges:
            self.neighbors[a].append(b)
            self.neighbors[b].append(a)
        self.janus_ready = 0
        self.janus_queue: list[tuple[int, int]] = []   # (manche d'arrivée, nombre)
        self.research = 0.0
        self.points = 0                  # points de recherche à dépenser
        self.points_acc = 0.0
        self.auto_research = True        # le serveur le met à False quand le joueur choisit lui-même
        self.research_deferred = False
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
        self.notes: list[str] = []            # messages poussés par la doctrine, ajoutés au journal de la manche
        self.finished = False
        self._deployed: dict[str, int] = {}
        # --- suivi pour raconter la partie
        self.battles: list[dict] = []
        self.industry_debt = 0.0           # production immobilisée (arme antimatière)
        self.asked: set[str] = set()      # mondes tombés déjà soumis au joueur
        self.stats = {k: 0 for k in ("repelled", "close", "breach", "fallen", "liberated", "mothers_repelled",
                                     "mothers_total", "ships_built", "ships_lost", "janus_built", "janus_lost",
                                     "intercepts", "best_streak")}
        self.streak = 0
        self.chronicle: list[dict] = []
        self.milestones_done: set[str] = set()
        self.timed: list[dict] = []           # effets temporaires {key, mult, until}
        self.pending_event: dict | None = None
        self.fleets: dict[int, Fleet] = {}
        self._next_fleet = 1
        self.pending_council: dict | None = None
        self.needs = make_needs(seed)
        self.posture: str | None = None
        self.posture_at = 0
        self.pending_age = False           # choix de posture à faire en début d'âge
        self._last_age = -1
        self.tag_boosts: list[dict] = []
        self.align_now = 0.0
        self.align_series: list[float] = []
        self.age_scores: dict[int, list[float]] = {0: [], 1: [], 2: [], 3: []}
        self.posture_log: list[dict] = []
        self.council_log: list[dict] = []
        self.century: dict | None = None
        self.revealed: set[str] = set()
        self.recent_events: list[str] = []
        self.event_history: list[dict] = []
        self._event_rng = random.Random(seed * 7919 + 13)
        self._event_turns: list[int] = []
        self.waves: list[dict] = []
        self._wave_seen: set[int] = set()
        self._wave_focus: dict[int, str] = {}
        self.metrics: list[dict] = []
        self.power_series: list[float] = []
        self.threat_series: list[float] = []
        self._schedule = self._make_saga_schedule() if saga else self._make_schedule(n_hives)
        if saga:
            t = 6
            while t < self.turns - 3:
                self._event_turns.append(t)
                t += self._event_rng.randint(5, 9)
        self._next_id = 0
        self.power0 = self.total_defense() if saga else 0.0
        if saga:
            self._new_council()
            self.pending_age, self._last_age = True, 0
            self._recompute_mods()
        self._snapshot([])

    # ------------------------------------------------------------ préparation
    def _make_schedule(self, n: int) -> list[dict]:
        t, out = 4.0, []
        for k in range(n):
            out.append({"arrival": int(t), "strength": STRENGTH_BASE + STRENGTH_STEP * k + self.rng.uniform(-4, 4),
                        "kind": "essaim", "approach": APPROACH_TURNS})
            t += max(1.0, 5 - 0.35 * k)
        return out

    def _strength_at(self, t: float) -> float:
        return SAGA_A + SAGA_B * max(t, 1) ** SAGA_P

    def _make_saga_schedule(self) -> list[dict]:
        """Des vagues annoncées, séparées par des accalmies ; des ruches-mères aux sommets."""
        T = self.turns
        k = T / 200
        wave_turns = [12, 22, 34, 46, 60, 74, 90, 106, 122, 140, 158, 176, 190]
        counts = [1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 6]   # moins de ruches, mais plus fortes : on suit chaque assaut
        mother_turns = [int(T * f) for f in (0.2, 0.4, 0.6, 0.8, 0.95)]
        specs: list[dict] = []
        used = set()
        for i, (wt, n) in enumerate(zip(wave_turns, counts)):
            wt = max(8, int(wt * k))
            base = self._strength_at(wt)
            members = []
            for _ in range(n):
                scout = self.rng.random() < 0.2
                members.append({"arrival": wt + self.rng.randint(0, 2),
                                "strength": base * HIVE_BOOST * self.rng.uniform(0.9, 1.1) * (0.45 if scout else 1.0),
                                "kind": "éclaireur" if scout else "essaim", "approach": 3 if scout else 5, "wave": i})
            for m in mother_turns:
                if m not in used and abs(m - wt) <= 8:
                    used.add(m)
                    members.append({"arrival": wt + 2, "strength": base * 2.5, "kind": "mère", "approach": 7, "wave": i})
            specs += members
            self.waves.append({"i": i, "turn": wt, "count": len(members),
                               "total": sum(x["strength"] for x in members),
                               "mother": any(x["kind"] == "mère" for x in members),
                               "noise": self.rng.gauss(0, 0.3)})
        for m in mother_turns:
            if m not in used:
                specs.append({"arrival": m, "strength": self._strength_at(m) * 2.5, "kind": "mère", "approach": 7})
        # ruches isolées dans les accalmies, plus rares et plus faibles que celles des vagues
        wave_zones = [(w["turn"] - 4, w["turn"] + 4) for w in self.waves]
        t = 4.0
        while t < T - 2:
            age = t / T
            if not any(a <= t <= b for a, b in wave_zones):
                scout = self.rng.random() < 0.3
                specs.append({"arrival": int(t), "strength": self._strength_at(t) * 0.7 * HIVE_BOOST * (0.45 if scout else 1) * self.rng.uniform(0.9, 1.1),
                              "kind": "éclaireur" if scout else "essaim", "approach": 3 if scout else 5})
            t += max(4.5, 11 - 6 * age)
        return sorted(specs, key=lambda x: x["arrival"])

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
        return ((s.ships + extra_ships) * self.mods["ship_power"] + self.stationed(name) * self.mods["ship_power"] * FLEET_POWER +
                JANUS_POWER * self.mods["janus_power"] * janus) * mult

    # ------------------------------------------------------------ flottes conventionnelles
    def stationed(self, name: str) -> int:
        return sum(f.ships for f in self.fleets.values() if f.at == name)

    def fleet_speed(self) -> float:
        return FLEET_SPEED * self.mods["fleet_speed"]

    def distance(self, a: str, b: str) -> float:
        (x1, y1), (x2, y2) = self.systems[a].pos, self.systems[b].pos
        return math.hypot(x2 - x1, y2 - y1)

    def travel_turns(self, a: str, b: str) -> int:
        return max(1, math.ceil(self.distance(a, b) / self.fleet_speed()))

    def shipyard(self) -> str | None:
        alive = [s for s in self.systems.values() if s.status in ("ok", "contaminated")]
        return max(alive, key=lambda s: s.pop).name if alive else None

    def _add_fleet(self, ships: int, at: str) -> None:
        for f in self.fleets.values():
            if f.at == at:
                f.ships += ships
                return
        self.fleets[self._next_fleet] = Fleet(self._next_fleet, ships, at)
        self._next_fleet += 1

    def send_fleet(self, fid: int, dst: str, n: int | None = None) -> bool:
        """Envoie tout ou partie d'une flotte stationnée. Elle met des années à arriver."""
        f = self.fleets.get(fid)
        d = self.systems.get(dst)
        if not f or f.at is None or not d or d.status not in ("ok", "contaminated") or f.at == dst:
            return False
        n = f.ships if n is None else min(n, f.ships)
        if n <= 0:
            return False
        src = f.at
        if n < f.ships:
            f.ships -= n
            f = Fleet(self._next_fleet, n, None)
            self._next_fleet += 1
            self.fleets[f.id] = f
        f.src, f.dst, f.depart = src, dst, self.turn
        f.arrive = self.turn + self.travel_turns(src, dst)
        f.at = None
        return True

    def launch_orbital(self, src: str, dst: str, n: int) -> bool:
        s, d = self.systems.get(src), self.systems.get(dst)
        if "common_travel" not in self.features or not s or not d or src == dst or d.status not in ("ok", "contaminated"):
            return False
        n = min(n, s.ships)
        if n <= 0:
            return False
        s.ships -= n
        fid = self._next_fleet
        self._next_fleet += 1
        self.fleets[fid] = Fleet(fid, n, None, src, dst, self.turn, self.turn + self.travel_turns(src, dst))
        return True

    def _advance_fleets(self) -> None:
        for f in list(self.fleets.values()):
            if f.at is None and f.arrive <= self.turn:
                d = self.systems.get(f.dst)
                if d and d.status in ("ok", "contaminated"):
                    del self.fleets[f.id]
                    self._add_fleet(f.ships, f.dst)
                    self.log.append(f"Une flotte de {f.ships} vaisseaux arrive à {f.dst}.")
                else:
                    del self.fleets[f.id]
                    self.log.append(f"Une flotte de {f.ships} vaisseaux a perdu sa destination et se disperse.")
            elif f.at and self.systems[f.at].status not in ("ok", "contaminated"):
                del self.fleets[f.id]

    def fleet_position(self, f: Fleet, turn_float: float) -> tuple[float, float]:
        if f.at:
            return self.systems[f.at].pos
        span = max(1, f.arrive - f.depart)
        p = min(1.0, max(0.0, (turn_float - f.depart) / span))
        (x1, y1), (x2, y2) = self.systems[f.src].pos, self.systems[f.dst].pos
        return (x1 + (x2 - x1) * p, y1 + (y2 - y1) * p)

    def janus_needed(self, estimate: float) -> int:
        mult = HYBRID_MULT if self.hybrids else 1.0
        return int(0.6 * estimate * self.mods["liberate"] / (JANUS_POWER * self.mods["janus_power"] * mult)) + 1

    def estimate(self, hive: Hive) -> float:
        """Force estimée d'une ruche : le brouillard se dissipe avec la recherche."""
        return hive.strength * hive.intercepted * (1 + hive.noise / (1 + self.research_level))

    def total_defense(self) -> float:
        """Puissance de défense totale : tous les vaisseaux plus les Janus prêts."""
        mult = (HYBRID_MULT if self.hybrids else 1.0) * self.mods["defense_mult"]
        ships = sum(s.ships for s in self.systems.values() if s.status in ("ok", "contaminated"))
        ships += FLEET_POWER * sum(f.ships for f in self.fleets.values() if f.at)
        return (ships * self.mods["ship_power"] + self.janus_ready * JANUS_POWER * self.mods["janus_power"]) * mult

    def threat_now(self) -> float:
        """Force réelle de toutes les ruches en route ou en place (utilisée pour la courbe de tension)."""
        return sum(h.strength * h.intercepted for h in self.hives.values() if h.held != "gone")

    def next_wave(self) -> dict | None:
        """Prochaine vague, avec une incertitude qui diminue avec le savoir sur les Zhol."""
        lvl = self.research_level
        for w in self.waves:
            if w["turn"] >= self.turn + 1:
                if w["turn"] - self.turn > 6 + 3 * lvl:
                    return None
                f = 1 + w["noise"] / (1 + lvl)
                return {"in": w["turn"] - self.turn, "count": max(1, round(w["count"] * f)),
                        "power": round(w["total"] * f), "mother": w["mother"]}
        return None

    def chron(self, kind: str, text: str) -> None:
        self.chronicle.append({"year": self.year, "kind": kind, "text": text})

    def add_timed(self, key: str, mult: float, turns: int) -> None:
        self.timed.append({"key": key, "mult": mult, "until": self.turn + turns})
        self._recompute_mods()

    def add_research_points(self, pts: float) -> None:
        self.research += pts
        if self.saga:
            self._invest_research(pts / max(self.mods["research_mult"], 1e-9))

    def in_flight(self) -> list[Hive]:
        return [h for h in self.hives.values()
                if h.held is None and h.spawn_turn <= self.turn < h.arrival_turn]

    def incoming(self, system: str) -> list[Hive]:
        return [h for h in self.hives.values()
                if h.held is None and h.target == system and h.arrival_turn > self.turn]

    def purge_cost(self) -> tuple[float, int]:
        """Coût d'une destruction : de la production, pas de vaisseaux. Renvoie (points, équivalent en vaisseaux)."""
        pts = PURGE_COST * self.budget
        return pts, int(pts / self.cost_ship)

    def liberate_ship_cost(self, hive: Hive | None) -> int:
        return max(5, int(LIBERATE_SHIPS * (self.estimate(hive) if hive else 0)))

    def new_dilemmas(self) -> list[str]:
        return [n for n in self.pending_dilemmas() if n not in self.asked]

    def pending_dilemmas(self) -> list[str]:
        return [n for n, s in self.systems.items() if s.status == "fallen" and s.pending_hive is not None]

    # ------------------------------------------------------------ technologies
    def available_techs(self) -> list[str]:
        return [t.id for t in TECHS.values() if t.id not in self.techs and (not t.hidden or t.id in self.revealed)
                and all(r in self.techs for r in t.requires)]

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
        self.timed = [x for x in self.timed if x["until"] > self.turn]
        for x in self.timed:
            m[x["key"]] *= x["mult"]
        if self.saga:
            for sy in self.systems.values():          # chaque monde apporte son bonus à toute l'humanité
                f = self.planet_factor(sy)
                if f > 0 and sy.kind:
                    for k, v in TYPES[sy.kind]["bonus"].items():
                        m[k] *= 1 + (v - 1) * f * bonus_scale(sy.pop0)
            self.align_now = alignment(self)
            m["defense_mult"] *= 1 + SYN_DEF * self.align_now ** SYN_EXP
            m["janus_power"] *= 1 + 0.5 * SYN_DEF * self.align_now ** SYN_EXP
            m["production"] *= 1 + 0.3 * self.align_now ** 2
            m["ship_loss"] *= 1 - 0.5 * self.align_now ** 2
            cov = coverage(self)      # chaque étiquette a aussi son avantage propre, besoin ou pas
            m["ship_power"] *= 1 + 0.12 * cov["DEF"]
            m["janus_power"] *= 1 + 0.15 * cov["LAN"]
            m["research_mult"] *= 1 + 0.25 * cov["SAV"]
            m["production"] *= 1 + 0.12 * cov["ECO"]
            m["intercept"] *= 1 + 0.3 * cov["VIG"]
            m["ship_cost"] *= 1 - 0.08 * cov["VIG"]
        self.mods, self.features = m, feats

    def current_research(self) -> str | None:
        """Technologie visée par la file de la doctrine (utilisée en mode automatique)."""
        avail = self.available_techs()
        queued = [t for t in self.research_queue if t in avail]
        return queued[0] if queued else (min(avail, key=lambda i: points_cost(TECHS[i])) if avail else None)

    def affordable_techs(self) -> list[str]:
        return [t for t in self.available_techs() if points_cost(TECHS[t]) <= self.points]

    def unlock_tech(self, tid: str) -> bool:
        """Dépenser des points de recherche dans une technologie disponible."""
        if tid not in self.available_techs() or points_cost(TECHS[tid]) > self.points:
            return False
        self.points -= points_cost(TECHS[tid])
        self.techs.add(tid)
        self._recompute_mods()
        eff = effect_text(TECHS[tid])
        unlocks = ", ".join(FEATURES[u] for u in TECHS[tid].unlocks)
        msg = f"Technologie acquise : {TECHS[tid].name}" + (f" ({eff})" if eff else "") + "."
        self.log.append(msg + (f" Débloque : {unlocks}." if unlocks else ""))
        self.chron("tech", f"{TECHS[tid].name}" + (f" : {eff}" if eff else ""))
        return True

    def _auto_spend(self) -> None:
        """Mode automatique : on suit la file de la doctrine (en économisant pour les techs chères), sinon la moins chère."""
        while True:
            avail = self.available_techs()
            if not avail:
                return
            queued = [t for t in self.research_queue if t in avail]
            tid = queued[0] if queued else min(avail, key=lambda i: points_cost(TECHS[i]))
            if points_cost(TECHS[tid]) > self.points or not self.unlock_tech(tid):
                return

    def _invest_research(self, points: float) -> None:
        self.points_acc += points * self.mods["research_mult"]
        while self.points_acc >= POINT_COST:
            self.points_acc -= POINT_COST
            self.points += 1
            self.research_deferred = False
            self.log.append("Un point de recherche est disponible.")
        if self.auto_research:
            self._auto_spend()

    # ------------------------------------------------------------ manche
    def step(self, turn: Turn) -> None:
        if self.finished:
            return
        if self.pending_age:
            self.pending_age = False
        if self.pending_council:        # bots, CLI : le premier choix proposé est pris
            from .council import apply as _apply_council
            _apply_council(self, None, None)
        self.turn += 1
        self.log = list(self.notes)
        self.notes = []
        st0, r0 = dict(self.stats), self.research
        self.battles = []
        self._recompute_mods()
        prev_era = era_of((self.turn - 1) * TURN_YEARS)
        if self.saga and self.era != prev_era:
            self.log.append(f"{self.era}. {ERA_TEXT[self.era]}")
            self.chron("era", f"{self.era}. {ERA_TEXT[self.era]}")
        if self.saga:
            ai = age_index(self)
            if ai != self._last_age:
                self._last_age = ai
                self.pending_age = True
            self._resolve_event(turn.event_choice)
        self._spawn_hives()
        self._apply_dilemmas(turn.decisions)
        self._apply_actions(turn)
        self._advance_fleets()
        self._advance_hives()
        self._end_of_turn()
        if self.saga:
            self._milestones()
            self.align_series.append(round(self.align_now, 3))
            self.age_scores[age_index(self)].append(self.align_now)
            self.power_series.append(self.total_defense())
            self.threat_series.append(self.threat_now())
            st = self.stats
            ships = sum(x.ships for x in self.systems.values() if x.status in ("ok", "contaminated"))
            self.metrics.append({
                "year": self.year, "pop": round(100 * self.population / max(self.population0, 1), 1),
                "ships": ships, "janus": self.janus_ready,
                "ships_built": st["ships_built"] - st0["ships_built"], "janus_built": st["janus_built"] - st0["janus_built"],
                "ships_lost": st["ships_lost"] - st0["ships_lost"], "janus_lost": st["janus_lost"] - st0["janus_lost"],
                "production": round(self.budget, 1), "research": round(self.research - r0, 1),
                "defense": round(self.power_series[-1]), "threat": round(self.threat_series[-1]),
                "align": round(100 * self.align_now), "fleet_ships": sum(f.ships for f in self.fleets.values()),
                "in_transit": sum(f.ships for f in self.fleets.values() if f.at is None),
                "techs": len(self.techs), "systems": sum(1 for x in self.systems.values() if x.status in ("ok", "contaminated")),
                "battles": len([b for b in self.battles if b["type"] == "battle"])})
        if self.turn >= self.turns:
            self.finished = True
        self._snapshot(self.log)

    def _spawn_hives(self) -> None:
        for spec in self._schedule:
            if spec["arrival"] - spec["approach"] == self.turn:
                targets = [s for s in self.systems.values() if s.status in ("ok", "contaminated")]
                if not targets:
                    continue
                wave = spec.get("wave")
                focus = self._wave_focus.get(wave) if wave is not None else None
                if focus and focus in {t.name for t in targets} and self.rng.random() < 0.6:
                    target = self.systems[focus]
                    fx, fy = target.pos
                    ang = math.atan2(fy - CENTER[1], fx - CENTER[0]) + self.rng.uniform(-0.45, 0.45)
                else:
                    ang = self.rng.uniform(0, 2 * math.pi)       # les ruches viennent de toutes les directions
                    sp0 = (CENTER[0] + SPAWN_R_AL * PX_PER_AL * math.cos(ang), CENTER[1] + SPAWN_R_AL * PX_PER_AL * math.sin(ang))
                    f = min(1.0, self.turn / max(1, self.turns))
                    p_conf = CONFINS_START + (CONFINS_END - CONFINS_START) * f     # part des attaques sur les confins : 95 % -> 50 %
                    zw = {"confins": p_conf, "couronne": (1 - p_conf) * (1 - 0.45 * f), "coeur": (1 - p_conf) * 0.45 * f}
                    present = {zone_of(t.pos) for t in targets}
                    zw = {z: w for z, w in zw.items() if z in present} or {z: 1.0 for z in present}   # plus de confins : le front recule
                    zone = self.rng.choices(list(zw), weights=list(zw.values()))[0]
                    targets_z = [t for t in targets if zone_of(t.pos) == zone]
                    ws = [math.exp(-math.hypot(t.pos[0] - sp0[0], t.pos[1] - sp0[1]) / (60 * PX_PER_AL)) + 1e-9 for t in targets_z]
                    target = self.rng.choices(targets_z, weights=ws)[0]
                    if wave is not None and wave not in self._wave_focus:
                        self._wave_focus[wave] = target.name
                if wave is not None and wave not in self._wave_seen:
                    self._wave_seen.add(wave)
                    w = self.waves[wave]
                    msg = f"Vague {wave + 1} : {w['count']} ruches convergent vers l'espace humain." + (" Une ruche-mère les accompagne." if w["mother"] else "")
                    self.log.append(msg)
                    self.chron("wave", msg)
                sp = (CENTER[0] + SPAWN_R_AL * PX_PER_AL * math.cos(ang), CENTER[1] + SPAWN_R_AL * PX_PER_AL * math.sin(ang))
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

    def purge_system(self, name: str) -> bool:
        """Le joueur détruit un monde tombé (même longtemps après sa chute)."""
        if name in self.systems and self.systems[name].status == "fallen":
            self._purge(name)
            return True
        return False

    def _apply_dilemmas(self, decisions: dict[str, str]) -> None:
        for name in self.pending_dilemmas():
            self.asked.add(name)
            if decisions.get(name, "hold") == "purge":
                self._purge(name)

    def _purge(self, name: str) -> None:
        s = self.systems[name]
        hive = self.hives.get(s.pending_hive)
        if self.saga:
            self.industry_debt += self.purge_cost()[0]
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
        self.chron("purge", f"{name} détruite à l'antimatière.")
        self.battles.append({"type": "purge", "system": name, "outcome": "détruite", "mother": False})
        if hive:
            hive.held = "gone"
            self.hives.pop(hive.id, None)

    def _apply_actions(self, t: Turn) -> None:
        budget = max(0.0, self.budget - self.industry_debt)
        self.industry_debt = max(0.0, self.industry_debt - self.budget)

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
                    self.stats["ships_built"] += n
        if t.mobile > 0:
            yard = self.shipyard()
            n = min(t.mobile, int(budget / self.cost_ship))
            if yard and n > 0 and pay(n * self.cost_ship):
                self._add_fleet(n, yard)
                self.stats["ships_built"] += n
        for fid, dst, n in t.moves:
            self.send_fleet(fid, dst, n)
        for src, dst, n in t.launches:
            self.launch_orbital(src, dst, n)
        n = min(t.janus, int(budget / self.cost_janus))
        if n > 0 and pay(n * self.cost_janus):
            self.janus_queue.append((self.turn + self.janus_delay, n))
            self.stats["janus_built"] += n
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
                self.stats["intercepts"] += 1
                self.stats["janus_lost"] += lost
                self.log.append(f"Interception : {n} Janus engagés, {lost} perdus.")

    def _advance_hives(self) -> None:
        for hive in sorted(self.hives.values(), key=lambda h: h.id):
            if hive.held is None and hive.arrival_turn == self.turn:
                self._battle(hive)
            elif hive.held not in (None, "gone"):
                hive.held_turns += 1
                if not self._try_liberate(hive):
                    if self.saga:
                        self._base_raid(hive)
                    elif hive.held_turns >= 2:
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
        power *= 1 - SYN_SHIELD * self.align_now ** 4          # une doctrine qui répond à l'âge désoriente la ruche
        ratio = defense / max(power, 1e-9) * self.rng.uniform(0.85, 1.15)
        jl = self.mods["janus_loss"]
        ships0, pop0 = s.ships + self.stationed(s.name), s.pop
        if ratio >= 1.25:
            outcome = "repoussée"
            self._lose_ships(s, int(0.3 * power))
            lost_j = 0
            self.log.append(f"{s.name} : la ruche est repoussée.")
            self.hives.pop(hive.id, None)
        elif ratio >= 1.0:
            outcome = "justesse"
            self._lose_ships(s, int(0.6 * power))
            lost_j = math.ceil(0.1 * janus * jl)
            self.log.append(f"{s.name} : la ruche est repoussée au prix de lourdes pertes.")
            self.hives.pop(hive.id, None)
        elif ratio >= 0.7:
            outcome = "brèche"
            self._lose_ships(s, int(0.8 * ships0))
            s.pop *= 1 - 0.25 * (0.5 + hive.traits["assimilation"])
            s.status, s.status_age = "contaminated", 0
            lost_j = math.ceil(0.25 * janus * jl)
            self.log.append(f"{s.name} : brèche. De la matière Zhol atteint le sol.")
            self.hives.pop(hive.id, None)
        else:
            outcome = "tombé"
            self._lose_ships(s, ships0)
            s.pop *= 0.3 * (1 - 0.5 * hive.traits["assimilation"])
            s.status, s.status_age, s.pending_hive = "fallen", 0, hive.id
            hive.held, hive.held_turns = s.name, 0
            lost_j = math.ceil(0.4 * janus * jl)
            self.log.append(f"{s.name} : le blocus s'effondre. Il reste des survivants. Que décidez-vous ?")
            if s.kind:
                self.log.append(f"Perte pour l'humanité : {TYPES[s.kind]['bonus_text']}.")
        self.janus_ready = max(0, self.janus_ready - lost_j)
        # --- ce qu'on racontera
        st = self.stats
        st["ships_lost"] += ships0 - (s.ships + self.stationed(s.name))
        st["janus_lost"] += lost_j
        mother = hive.kind == "mère"
        st["mothers_total"] += mother
        if outcome in ("repoussée", "justesse"):
            st["repelled" if outcome == "repoussée" else "close"] += 1
            st["mothers_repelled"] += mother
            self.streak += 1
            st["best_streak"] = max(st["best_streak"], self.streak)
        else:
            st["breach" if outcome == "brèche" else "fallen"] += 1
            self.streak = 0
        self.battles.append({"type": "battle", "system": s.name, "outcome": outcome, "kind": hive.kind,
                             "defense": round(defense), "power": round(power), "ships_lost": ships0 - (s.ships + self.stationed(s.name)),
                             "janus": janus, "janus_lost": lost_j, "pop_lost": round(pop0 - s.pop), "mother": mother})
        if mother:
            verb = "repoussée" if outcome in ("repoussée", "justesse") else "a percé le blocus"
            self.chron("mother", f"Ruche-mère {verb} à {s.name}.")
        elif outcome in ("brèche", "tombé"):
            self.chron("fall" if outcome == "tombé" else "breach", f"{s.name} : " + ("blocus effondré." if outcome == "tombé" else "brèche, matière Zhol au sol."))
        # la ruche suivante apprend de ce qui l'a battue ou fait reculer
        if janus:
            self.memory["janus_hunting"] = min(1.0, self.memory["janus_hunting"] + 0.04 * self.mods["adapt"])
        if ratio >= 1.0:
            self.memory["assimilation"] = min(1.0, self.memory["assimilation"] + 0.05 * self.mods["adapt"])

    def planet_factor(self, s: System) -> float:
        """Part du bonus du monde encore active : 0 s'il est tombé, réduite s'il est contaminé ou saigné."""
        if s.status not in ("ok", "contaminated") or s.pop0 <= 0:
            return 0.0
        return min(1.0, s.pop / s.pop0) * (0.7 if s.status == "contaminated" else 1.0)

    def attack_in(self, name: str) -> int | None:
        """Années avant la prochaine attaque connue sur ce monde, 0 s'il est déjà assiégé."""
        best = None
        for h in self.hives.values():
            if h.target == name and h.held != "gone":
                y = 0 if h.held else max(0, h.arrival_turn - self.turn) * TURN_YEARS
                best = y if best is None else min(best, y)
        return best

    def reinforce_plan(self, dst: str, n: int, orbital: bool = False) -> dict:
        """Plan d'envoi de renforts : les forces les plus proches partent d'abord. Une flotte en route ne peut pas être réaffectée."""
        d = self.systems.get(dst)
        if not d or d.status not in ("ok", "contaminated") or n <= 0:
            return {"plan": [], "missing": max(0, n), "ships": 0}
        src = []
        for f in self.fleets.values():
            if f.at and f.at != dst:
                src.append((self.travel_turns(f.at, dst), "fleet", f.id, f.at, f.ships))
        if orbital and "common_travel" in self.features:
            for s in self.systems.values():
                if s.name != dst and s.status in ("ok", "contaminated") and s.ships > 0:
                    src.append((self.travel_turns(s.name, dst), "orbital", None, s.name, int(s.ships * 0.7)))
        src.sort(key=lambda x: (x[0], -x[4]))
        plan, need = [], n
        for turns, kind, fid, at, avail in src:
            if need <= 0:
                break
            take = min(avail, need)
            if take > 0:
                plan.append({"kind": kind, "fleet": fid, "from": at, "ships": take, "eta_years": turns * TURN_YEARS})
                need -= take
        return {"plan": plan, "missing": max(0, need), "ships": n - max(0, need)}

    def reinforce(self, dst: str, n: int, orbital: bool = False) -> dict:
        res = self.reinforce_plan(dst, n, orbital)
        sent = 0
        for p in res["plan"]:
            ok = self.send_fleet(p["fleet"], dst, p["ships"]) if p["kind"] == "fleet" else self.launch_orbital(p["from"], dst, p["ships"])
            sent += p["ships"] if ok else 0
        if sent:
            self.log.append(f"Renforts : {sent} vaisseaux envoyés vers {dst}.")
        res["sent"] = sent
        return res

    def _drain_ships(self, origin: System, n: int) -> None:
        """Le prix d'une libération : des vaisseaux perdus, pris autour du monde libéré en commençant par les plus proches."""
        for name in sorted((x for x, v in self.systems.items() if v.status in ("ok", "contaminated")),
                           key=lambda x: self.distance(origin.name, x)):
            if n <= 0:
                break
            v = self.systems[name]
            have = v.ships + self.stationed(name)
            take = min(n, have)
            if take:
                self._lose_ships(v, math.ceil(take / max(self.mods["ship_loss"], 0.05)))
                n -= take

    def _lose_ships(self, s: System, n: int) -> None:
        """Pertes réparties entre les vaisseaux orbitaux et les flottes stationnées."""
        fl = [f for f in self.fleets.values() if f.at == s.name]
        total = s.ships + sum(f.ships for f in fl)
        n = min(int(n * self.mods["ship_loss"]), total)
        if total <= 0 or n <= 0:
            return
        frac = n / total
        s.ships -= min(s.ships, round(s.ships * frac))
        for f in fl:
            f.ships -= min(f.ships, round(f.ships * frac))
            if f.ships <= 0:
                del self.fleets[f.id]

    def _try_liberate(self, hive: Hive) -> bool:
        """Des Janus engagés sur un système tombé peuvent détruire la ruche qui le tient."""
        s = self.systems[hive.held]
        n = self._deployed.get(s.name, 0)
        if not n:
            return False
        mult = HYBRID_MULT if self.hybrids else 1.0
        if self.saga and hive.held_turns < LIBERATE_TURNS:
            return False                                           # les Janus se préparent : ça prend du temps
        if JANUS_POWER * self.mods["janus_power"] * n * mult >= 0.6 * hive.strength * hive.intercepted * self.mods["liberate"]:
            self.log.append(f"{s.name} est libérée : les Janus détruisent la ruche. Les survivants vivent.")
            s.status, s.status_age, s.pending_hive = "contaminated", 0, None
            self.hives.pop(hive.id, None)
            lost_l = math.ceil(0.3 * n * self.mods["janus_loss"])
            self.janus_ready = max(0, self.janus_ready - lost_l)
            self.stats["janus_lost"] += lost_l
            self.stats["liberated"] += 1
            if self.saga:
                self._drain_ships(s, self.liberate_ship_cost(hive))
            self.battles.append({"type": "liberation", "system": s.name, "outcome": "libérée", "janus": n,
                                 "janus_lost": lost_l, "mother": False})
            self.chron("liberation", f"{s.name} libérée par les Janus.")
            return True
        lost = math.ceil(0.4 * n * self.mods["janus_loss"])
        self.stats["janus_lost"] += lost
        self.janus_ready = max(0, self.janus_ready - lost)
        self.log.append(f"Tentative de libération de {s.name} : {lost} Janus perdus, la ruche tient.")
        return False

    def _base_raid(self, hive: Hive) -> None:
        """Un monde tombé reste une base zhol : les survivants s'éteignent peu à peu et, de temps en temps,
        un nouveau raid en part vers un monde voisin. Seuls les Janus ou une destruction y mettent fin."""
        s = self.systems[hive.held]
        s.pop *= 0.97
        if hive.held_turns % BASE_RAID_EVERY or any(h.origin == s.name and h.held is None for h in self.hives.values()):
            return
        near = sorted((n for n, x in self.systems.items() if x.status in ("ok", "contaminated")),
                      key=lambda n: self.distance(s.name, n))[:4]
        if not near:
            return
        target = self.rng.choice(near)
        nh = Hive(self._next_id, target, self.turn, self.turn + 3, s.pos, hive.strength * BASE_RAID_POWER,
                  dict(hive.traits), hive.noise, kind="essaim", origin=s.name)
        self.hives[nh.id] = nh
        self._next_id += 1
        self.log.append(f"Depuis {s.name}, devenue base zhol, un nouveau raid part vers {target}.")
        self.chron("raid_base", f"{s.name} (base zhol) lance un raid vers {target}.")

    def _spread(self, hive: Hive) -> None:
        """Une ruche laissée en place prend le système et ouvre un second front."""
        s = self.systems[hive.held]
        s.pop, s.status, s.pending_hive = 0.0, "destroyed", None
        self.log.append(f"{s.name} est assimilée. La ruche repart vers un système voisin.")
        self.chron("assimilated", f"{s.name} assimilée par une ruche.")
        self.battles.append({"type": "assimilation", "system": s.name, "outcome": "assimilée", "mother": False})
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
        if self.saga and self.pending_event is None and self.turn in self._event_turns:
            self._new_event()
        if self.saga and self.turn % CENTURY_TURNS == 0 and self.turn < self.turns - 2:
            self._new_council()

    def _colonize(self) -> None:
        alive = [s for s in self.systems.values() if s.status in ("ok", "contaminated")]
        if not alive:
            return
        anchor = self.rng.choice(alive).name
        name = colony_name(self.rng, set(self.systems))
        pos, links = place_colony(self.rng, {n: s.pos for n, s in self.systems.items()}, anchor)
        self.systems[name] = System(name, pos, 40.0, 320.0, 4)
        self.systems[name].kind = kind_for(name, self.seed)
        self.neighbors[name] = []
        for other in links:
            self.edges.append((name, other))
            self.neighbors[name].append(other)
            self.neighbors[other].append(name)
        self.colonies += 1
        self.log.append(f"Une colonie est fondée près de {anchor} : {name}.")
        self.chron("colony", f"Colonie fondée : {name}.")
        self.battles.append({"type": "colony", "system": name, "outcome": "fondée", "mother": False})

    # ------------------------------------------------------------ événements et jalons
    def set_posture(self, pid: str, free: bool = False) -> str:
        """Change de posture. Au début d'un âge c'est immédiat ; sinon la réorganisation coûte quelques manches."""
        if pid not in POSTURES:
            return ""
        free = free or self.pending_age or self.posture is None
        if pid == self.posture and not self.pending_age:
            self.pending_age = False
            return ""
        self.posture = pid
        self.posture_at = self.turn if free else self.turn + POSTURE_DELAY
        self.pending_age = False
        name = POSTURES[pid]["name"]
        self.posture_log.append({"year": self.year, "age": self.era, "posture": name, "free": free})
        msg = f"Posture : {name}" + ("." if free else f" (réorganisation, effective dans {POSTURE_DELAY} manches).")
        self.chron("posture", msg)
        self.log.append(msg)
        self._recompute_mods()
        return msg

    def _new_council(self) -> None:
        from .council import offer
        self.pending_council = offer(self)

    def reveal(self, tid: str) -> str:
        if tid in self.revealed or tid in self.techs:
            return ""
        self.revealed.add(tid)
        self.chron("tech", f"Piste ouverte : {TECHS[tid].name}.")
        return f" Nouvelle piste de recherche : {TECHS[tid].name}."

    def _new_event(self) -> None:
        from .events import pick_event
        ev = pick_event(self)
        if ev is None:
            return
        self.pending_event = {"id": ev.id, "title": ev.title, "text": ev.text(self),
                              "choices": [{"id": c.id, "label": c.label, "desc": c.desc, "style": c.style}
                                          for c in ev.choices]}
        self.recent_events = (self.recent_events + [ev.id])[-4:]
        self.log.append(f"Événement : {ev.title}.")

    def _resolve_event(self, choice: str | None) -> None:
        if not self.pending_event:
            return
        from .events import BY_ID
        ev = BY_ID[self.pending_event["id"]]
        c = next((x for x in ev.choices if x.id == choice), None) or next(x for x in ev.choices if x.style == "safe")
        if any(x.status in ("ok", "contaminated") for x in self.systems.values()):
            result = c.apply(self)
            from .events import EV_TAGS
            tg = EV_TAGS.get((ev.id, c.id))
            if tg:
                self.tag_boosts.append({"tag": tg, "until": self.turn + 10})
                result += f" (+ {TAGS[tg]} pendant 10 manches)"
        else:
            result = "Plus personne pour décider."
        self.log.append(f"{ev.title} : {c.label.lower()}. {result}")
        self.chron("event", f"{ev.title} : {c.label.lower()}.")
        self.event_history.append({"year": self.year, "title": ev.title, "choice": c.label, "result": result})
        self.pending_event = None

    def _milestones(self) -> None:
        st = self.stats
        checks = [
            ("first_block", "Premier blocus tenu", st["repelled"] + st["close"] >= 1),
            ("streak10", "10 ruches repoussées d'affilée", st["best_streak"] >= 10),
            ("streak25", "25 ruches repoussées d'affilée", st["best_streak"] >= 25),
            ("streak50", "50 ruches repoussées d'affilée", st["best_streak"] >= 50),
            ("mother1", "Première ruche-mère repoussée", st["mothers_repelled"] >= 1),
            ("mother5", "Toutes les ruches-mères repoussées", st["mothers_total"] >= 5 and st["mothers_repelled"] >= 5),
            ("lib1", "Première libération d'un système tombé", st["liberated"] >= 1),
            ("ships500", "500 vaisseaux construits", st["ships_built"] >= 500),
            ("ships2000", "2 000 vaisseaux construits", st["ships_built"] >= 2000),
            ("col5", "Cinq colonies fondées", self.colonies >= 5),
            ("col10", "Dix colonies fondées", self.colonies >= 10),
            ("y500", "Cinq siècles tenus", self.year >= 500 and self.population / self.population0 > 0.25),
        ]
        for tid, t in TECHS.items():
            pass
        for br in ("DEF", "JAN", "SAV", "SOC"):
            ids = [t.id for t in TECHS.values() if t.branch == br and not t.hidden]
            checks.append((f"branch_{br}", f"Branche « {BRANCHES[br]} » complète", all(i in self.techs for i in ids)))
        for key, text, ok in checks:
            if ok and key not in self.milestones_done:
                self.milestones_done.add(key)
                self.log.append(f"★ Jalon : {text}.")
                self.chron("milestone", text)

    # ------------------------------------------------------------ résultat et rendu
    def age_report(self) -> list[dict]:
        out = []
        for i, name in enumerate(a for _, a in ERAS):
            v = self.age_scores.get(i, [])
            out.append({"age": name, "score": round(sum(v) / len(v), 3) if v else None,
                        "primary": self.needs[i]["primary"], "secondary": self.needs[i]["secondary"]})
        return out

    def outcome(self) -> dict:
        saved = self.population / self.population0
        rep_ = self.age_report()
        scores = [r["score"] for r in rep_ if r["score"] is not None]
        perfect = len(scores) == 4 and all(x >= 0.85 for x in scores)
        good = sum(x >= 0.75 for x in scores)
        mothers = self.stats["mothers_total"] and self.stats["mothers_repelled"] == self.stats["mothers_total"]
        if self.saga and perfect and saved >= 0.75 and mothers and self.purges <= 3:
            label = "victoire totale"
        elif self.saga and good >= 3 and saved >= 0.6:
            label = "contre-offensive"
        elif self.saga:
            label = ("victoire" if saved >= 0.65 and self.purges <= 3 else "victoire amère" if saved >= 0.35
                     else "survie" if saved >= 0.12 else "défaite")
        else:
            label = ("victoire" if saved >= 0.7 and self.purges <= 2 else "victoire amère" if saved >= 0.4
                     else "survie" if saved >= 0.15 else "défaite")
        return {"label": label, "saved": saved, "purges": self.purges, "ages": rep_,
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
            "janus": self.janus_ready, "level": self.research_level, "battles": list(self.battles),
            "systems": {n: {"pop": s.pop, "ships": s.ships, "status": s.status, "pos": s.pos}
                        for n, s in self.systems.items()},
            "hives": [{"id": h.id, "target": h.target, "spawn": h.spawn_pos, "spawn_turn": h.spawn_turn,
                       "arrival": h.arrival_turn, "held": h.held} for h in self.hives.values()],
        })
