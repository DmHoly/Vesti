"""La doctrine : la stratégie que le joueur programme à l'avance et que le jeu exécute chaque manche."""
from __future__ import annotations

import copy

from .game import Game
from .model import COST_EVAC_PER_M, Turn
from .tech import TECHS

FORTIFY_MODES = {"threat": "Selon la menace", "population": "Selon la population", "balanced": "Équilibré"}
DILEMMA_POLICIES = {
    "smart": "Libérer si possible, sinon détruire si la ruche est forte, sinon tenir",
    "hold": "Toujours tenir",
    "purge": "Toujours détruire",
    "ask": "Me demander (la partie s'arrête)",
}
CONDITIONS = {
    "year_gte": "l'année est au moins",
    "pop_below": "la population sauvée est sous (%)",
    "janus_ready_gte": "les Janus prêts sont au moins",
    "threat_above": "la menace totale estimée dépasse",
    "ships_below": "le total de vaisseaux est sous",
    "tech_known": "la technologie est acquise",
}
ACTIONS = {
    "set_budget": "régler le budget",
    "set_fortify_mode": "changer le mode de défense",
    "set_dilemma": "changer la politique face aux dilemmes",
    "add_research": "prioriser une technologie",
    "pause": "arrêter la partie (alerte)",
}
EVENT_STYLES = {"safe": "Prudent (choix sans risque)", "bold": "Audacieux (choix risqués, gros gains)",
                "ask": "Me demander (la partie s'arrête)"}
MAX_RULES = 20

DEFAULT = {
    "budget": {"ships": 50, "janus": 20, "research": 30},
    "fortify_mode": "threat",
    "dilemma": "smart",
    "purge_threshold": 80,
    "garrison": 3,
    "event_style": "ask",
    "pause_wave": True,
    "research_queue": [],
    "auto_intercept": {"enabled": False, "min_estimate": 150, "janus": 3},
    "auto_evacuate": {"enabled": False, "ratio": 1.3},
    "rules": [],
}

REFERENCE_QUEUE = ["soc_industry1", "def_shipyards", "sav_obs", "jan_relats", "soc_doctrine", "soc_logistics",
                   "def_orbital", "soc_industry2", "jan_pilots", "def_blockade", "soc_arche", "soc_colony1",
                   "sav_hives", "jan_synch", "sav_code", "def_fortress", "soc_industry3", "jan_bastion",
                   "soc_colony2", "sav_intel", "def_antimatter", "jan_collective", "sav_capture", "sav_hybrid"]

PRESETS = {
    "equilibree": {"name": "Équilibrée", "doctrine": {**DEFAULT, "research_queue": REFERENCE_QUEUE}},
    "defensive": {"name": "Défensive", "doctrine": {**DEFAULT, "budget": {"ships": 55, "janus": 20, "research": 25},
                                                    "research_queue": ["def_shipyards", "def_orbital", "soc_industry1",
                                                                       "def_blockade", "jan_relats", "def_fortress",
                                                                       "soc_industry2", "jan_pilots", "def_antimatter"]}},
    "science": {"name": "Science d'abord", "doctrine": {**DEFAULT, "budget": {"ships": 35, "janus": 15, "research": 50},
                                                         "research_queue": REFERENCE_QUEUE}},
}


def describe_rule(r: dict, tech_names: dict | None = None) -> str:
    c, a = r["if"], r["then"]
    v = c["value"]
    if c["type"] == "tech_known":
        v = (tech_names or {}).get(v, v)
    elif isinstance(v, float) and v == int(v):
        v = int(v)
    cond = f"{CONDITIONS[c['type']]} {v}"
    if a["type"] == "set_budget":
        act = f"budget {a['ships']:.0f}/{a['janus']:.0f}/{a['research']:.0f}"
    elif a["type"] == "set_fortify_mode":
        act = f"défense : {FORTIFY_MODES[a['value']].lower()}"
    elif a["type"] == "set_dilemma":
        act = "politique : " + DILEMMA_POLICIES[a["value"]].lower()
    elif a["type"] == "add_research":
        act = f"recherche de {(tech_names or {}).get(a['value'], a['value'])} en priorité"
    else:
        act = f"arrêt : {a.get('value', 'alerte')}"
    return f"{cond} → {act}"


def _num(v, lo, hi, default):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return default if v != v else min(hi, max(lo, v))


def sanitize(raw: dict | None) -> dict:
    """Nettoie un JSON venant du navigateur : types, bornes, valeurs connues."""
    raw = raw if isinstance(raw, dict) else {}
    d = copy.deepcopy(DEFAULT)
    b = raw.get("budget") if isinstance(raw.get("budget"), dict) else {}
    for k in ("ships", "janus", "research"):
        d["budget"][k] = _num(b.get(k), 0, 100, DEFAULT["budget"][k])
    if sum(d["budget"].values()) <= 0:
        d["budget"] = dict(DEFAULT["budget"])
    if raw.get("fortify_mode") in FORTIFY_MODES:
        d["fortify_mode"] = raw["fortify_mode"]
    if raw.get("dilemma") in DILEMMA_POLICIES:
        d["dilemma"] = raw["dilemma"]
    d["purge_threshold"] = _num(raw.get("purge_threshold"), 0, 5000, 80)
    d["garrison"] = _num(raw.get("garrison"), 0, 30, 3)
    d["event_style"] = raw["event_style"] if raw.get("event_style") in EVENT_STYLES else "ask"
    d["pause_wave"] = bool(raw.get("pause_wave", True))
    q = raw.get("research_queue")
    d["research_queue"] = [t for t in q if t in TECHS][:40] if isinstance(q, list) else []
    ai = raw.get("auto_intercept") if isinstance(raw.get("auto_intercept"), dict) else {}
    d["auto_intercept"] = {"enabled": bool(ai.get("enabled")), "min_estimate": _num(ai.get("min_estimate"), 0, 5000, 150),
                           "janus": int(_num(ai.get("janus"), 1, 50, 3))}
    ae = raw.get("auto_evacuate") if isinstance(raw.get("auto_evacuate"), dict) else {}
    d["auto_evacuate"] = {"enabled": bool(ae.get("enabled")), "ratio": _num(ae.get("ratio"), 0.5, 5, 1.3)}
    rules = []
    for r in (raw.get("rules") if isinstance(raw.get("rules"), list) else [])[:MAX_RULES]:
        if not isinstance(r, dict) or not isinstance(r.get("if"), dict) or not isinstance(r.get("then"), dict):
            continue
        c, a = r["if"], r["then"]
        if c.get("type") not in CONDITIONS or a.get("type") not in ACTIONS:
            continue
        cond = {"type": c["type"], "value": c.get("value") if c["type"] == "tech_known" else _num(c.get("value"), 0, 1e6, 0)}
        if cond["type"] == "tech_known" and cond["value"] not in TECHS:
            continue
        act = {"type": a["type"]}
        if a["type"] == "set_budget":
            for k in ("ships", "janus", "research"):
                act[k] = _num(a.get(k), 0, 100, DEFAULT["budget"][k])
        elif a["type"] == "set_fortify_mode":
            act["value"] = a.get("value") if a.get("value") in FORTIFY_MODES else "threat"
        elif a["type"] == "set_dilemma":
            act["value"] = a.get("value") if a.get("value") in DILEMMA_POLICIES else "smart"
        elif a["type"] == "add_research":
            if a.get("value") not in TECHS:
                continue
            act["value"] = a["value"]
        elif a["type"] == "pause":
            act["value"] = str(a.get("value") or "Alerte")[:80]
        rules.append({"if": cond, "then": act})
    d["rules"] = rules
    return d


class Doctrine:
    def __init__(self, data: dict | None = None):
        self.data = sanitize(data or DEFAULT)
        self.bank = 0.0                 # points Janus mis de côté d'une manche à l'autre
        self.pause_reason: str | None = None
        self.effective: dict = copy.deepcopy(self.data)
        self.active: set[int] = set()   # règles actuellement vraies
        self.fired: dict[int, int] = {}  # règle -> nombre de manches où elle a joué

    def set(self, data: dict) -> None:
        self.data = sanitize(data)
        self.active, self.fired = set(), {}

    # ------------------------------------------------------------ règles
    def _holds(self, g: Game, c: dict) -> bool:
        v, t = c["value"], c["type"]
        threat = sum(g.estimate(h) for h in g.in_flight())
        if t == "year_gte":
            return g.year >= v
        if t == "pop_below":
            return 100 * g.population / g.population0 < v
        if t == "janus_ready_gte":
            return g.janus_ready >= v
        if t == "threat_above":
            return threat > v
        if t == "ships_below":
            return sum(s.ships for s in g.systems.values()) < v
        if t == "tech_known":
            return v in g.techs
        return False

    def _apply_rules(self, g: Game, record: bool = False) -> dict:
        eff = copy.deepcopy(self.data)
        self.pause_reason = None
        if "rules" not in g.features:
            return eff
        now: set[int] = set()
        for i, r in enumerate(self.data["rules"]):
            if not self._holds(g, r["if"]):
                continue
            now.add(i)
            a = r["then"]
            if a["type"] == "set_budget":
                eff["budget"] = {k: a[k] for k in ("ships", "janus", "research")}
            elif a["type"] == "set_fortify_mode":
                eff["fortify_mode"] = a["value"]
            elif a["type"] == "set_dilemma":
                eff["dilemma"] = a["value"]
            elif a["type"] == "add_research" and a["value"] not in eff["research_queue"]:
                eff["research_queue"].insert(0, a["value"])
            elif a["type"] == "pause":
                self.pause_reason = a["value"]
        if record:
            names = {t.id: t.name for t in TECHS.values()}
            for i in sorted(now - self.active):
                g.notes.append(f"Doctrine : règle {i + 1} activée ({describe_rule(self.data['rules'][i], names)}).")
            for i in sorted(self.active - now):
                if i < len(self.data["rules"]):
                    g.notes.append(f"Doctrine : règle {i + 1} terminée.")
            for i in now:
                self.fired[i] = self.fired.get(i, 0) + 1
            self.active = now
        return eff

    # ------------------------------------------------------------ décision
    def decide(self, g: Game) -> Turn:
        eff = self.effective = self._apply_rules(g, record=True)
        g.research_queue = eff["research_queue"]
        t = Turn()
        budget = g.budget
        sh = eff["budget"]
        total = sum(sh.values()) or 1
        research = budget * sh["research"] / total
        if not g.available_techs():
            research = 0.0
        janus_pts = budget * sh["janus"] / total
        ship_pts = budget - research - janus_pts
        t.research = research

        if g.pending_event:
            style = eff["event_style"]
            if style != "ask":
                pick = next((c for c in g.pending_event["choices"] if c["style"] == style), g.pending_event["choices"][0])
                t.event_choice = pick["id"]

        # 1) dilemmes
        janus_left = g.janus_ready
        mult_pol = eff["dilemma"]
        for name in g.pending_dilemmas():
            hive = g.hives.get(g.systems[name].pending_hive)
            est = g.estimate(hive) if hive else 0
            need = g.janus_needed(est)
            if mult_pol == "purge":
                t.decisions[name] = "purge"
            elif mult_pol in ("hold", "smart") and hive and need <= janus_left:
                t.decisions[name] = "hold"
                t.deploy[name] = need
                janus_left -= need
            elif mult_pol == "smart":
                t.decisions[name] = "purge" if est > eff["purge_threshold"] else "hold"
            else:
                t.decisions[name] = "hold"

        # 2) Janus : construction avec mise de côté
        self.bank += janus_pts
        n = int(self.bank / g.cost_janus)
        self.bank -= n * g.cost_janus
        t.janus = n

        # 3) interception automatique
        if "auto_intercept" in g.features and eff["auto_intercept"]["enabled"]:
            for h in sorted(g.in_flight(), key=lambda x: -g.estimate(x)):
                k = min(eff["auto_intercept"]["janus"], janus_left)
                if k > 0 and g.estimate(h) >= eff["auto_intercept"]["min_estimate"]:
                    t.intercept.append((h.id, k))
                    janus_left -= k

        # 4) menaces par système
        threats: dict[str, float] = {}
        for h in g.in_flight():
            threats[h.target] = threats.get(h.target, 0) + g.estimate(h)
        if threats and janus_left:
            worst = max(threats, key=threats.get)
            t.deploy[worst] = t.deploy.get(worst, 0) + janus_left

        # 5) évacuation automatique
        if "auto_evacuate" in g.features and eff["auto_evacuate"]["enabled"]:
            for name, threat in sorted(threats.items(), key=lambda kv: -kv[1]):
                s = g.systems[name]
                if s.status not in ("ok", "contaminated") or s.pop < 40:
                    continue
                if threat > g.defense_power(name, t.deploy.get(name, 0)) * eff["auto_evacuate"]["ratio"]:
                    dests = [d for d in g.neighbors[name] if g.systems[d].status in ("ok", "contaminated")
                             and d not in threats]
                    if dests:
                        amount = s.pop * 0.15 * g.mods["evac_cap"]
                        cost = amount * COST_EVAC_PER_M
                        if cost < ship_pts * 0.4:
                            t.evacuate.append((name, max(dests, key=lambda d: g.systems[d].ships), amount))
                            ship_pts -= cost

        # 6) vaisseaux
        alive = [s for s in g.systems.values() if s.status in ("ok", "contaminated")]
        n_ships = int(max(0.0, ship_pts) / g.cost_ship)
        if alive and n_ships > 0:
            alloc: dict[str, float] = {}
            mode = eff["fortify_mode"]
            need = {name: max(0.0, power * 1.4 - g.defense_power(name, t.deploy.get(name, 0)) / g.mods["ship_power"]
                              / max(1e-9, g.mods["defense_mult"]))
                    for name, power in threats.items() if g.systems[name].status in ("ok", "contaminated")}
            tot_need = sum(need.values())
            n_total, n_left = n_ships, n_ships
            if eff["garrison"] > 0:
                deficit = {s.name: max(0.0, eff["garrison"] * s.pop / 100 - s.ships) for s in alive}
                tot_def = sum(deficit.values())
                if tot_def > 0:
                    pool = min(tot_def, n_ships * 0.5)
                    for name, v in deficit.items():
                        if v > 0:
                            alloc[name] = alloc.get(name, 0) + pool * v / tot_def
                    n_left = n_ships - pool
            share_need = n_left if mode == "threat" else n_left // 2 if mode == "balanced" else 0
            if tot_need > 0 and share_need:
                for name, v in need.items():
                    alloc[name] = alloc.get(name, 0) + (v if tot_need <= share_need else share_need * v / tot_need)
            spare = n_total - sum(alloc.values())
            if spare > 0:
                if mode == "threat":
                    targets = sorted(alive, key=lambda s: -s.pop)[:3]
                    for s in targets:
                        alloc[s.name] = alloc.get(s.name, 0) + spare / len(targets)
                else:
                    tp = sum(s.pop for s in alive)
                    for s in alive:
                        alloc[s.name] = alloc.get(s.name, 0) + spare * s.pop / tp
            t.fortify = {k: int(v) for k, v in alloc.items() if int(v) > 0}
        return t
