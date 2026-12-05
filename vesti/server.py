"""Serveur local pour jouer à Vesti dans le navigateur (bibliothèque standard uniquement)."""
from __future__ import annotations

import copy
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .bots import HeuristicBot
from .doctrine import (ACTIONS, CONDITIONS, DEFAULT, DILEMMA_POLICIES, EVENT_STYLES, FORTIFY_MODES, MOBILE_MODES,
                       PRESETS, Doctrine, apply_posture, describe_rule, sanitize)
from .model import BUBBLE_R_AL, CENTER, PX_PER_AL, ZONE_NAMES, ZONES, zone_of
from .planets import BONUS_SCALE_MAX, TYPES, bonus_scale
from .synergy import NEED_TEXT, POSTURES, TAG_COLORS, TAGS, age_index
from .game import POINT_COST, Game
from .model import (COST_EVAC_PER_M, ERAS, ERA_TEXT, HYBRID_MULT, JANUS_POWER, RESEARCH_LEVELS, RESEARCH_NAMES,
                    TURN_YEARS, Turn)
from .tech import BRANCHES, FEATURES, TECHS, effect_text

WEB = Path(__file__).parent / "web"
FOG = ["très flou", "flou", "assez net", "net"]
MAX_RUN = 40


def _num(v, lo=0.0, hi=1e9, default=0.0) -> float:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return default if v != v else min(hi, max(lo, v))


def parse_orders(g: Game, p: dict) -> Turn:
    """Transforme le JSON du navigateur en Turn, en écartant tout ce qui est invalide."""
    t = Turn()
    names = set(g.systems)
    for k, v in (p.get("fortify") or {}).items():
        if k in names:
            t.fortify[k] = int(_num(v, 0, 10_000))
    t.janus = int(_num(p.get("janus"), 0, 1000))
    t.research = _num(p.get("research"), 0, 10_000)
    for e in p.get("evacuate") or []:
        if isinstance(e, dict) and e.get("from") in names and e.get("to") in names and e["from"] != e["to"]:
            t.evacuate.append((e["from"], e["to"], _num(e.get("amount"), 0, 100_000)))
    for k, v in (p.get("deploy") or {}).items():
        if k in names:
            t.deploy[k] = int(_num(v, 0, 1000))
    for k, v in (p.get("intercept") or {}).items():
        try:
            hid = int(k)
        except (TypeError, ValueError):
            continue
        if hid in g.hives:
            t.intercept.append((hid, int(_num(v, 0, 1000))))
    for k, v in (p.get("decisions") or {}).items():
        if k in names and v in ("hold", "purge"):
            t.decisions[k] = v
    ev = p.get("event_choice")
    if g.pending_event and any(c["id"] == ev for c in g.pending_event["choices"]):
        t.event_choice = ev
    return t


def merge_turns(auto: Turn, manual: Turn) -> Turn:
    """Les ordres manuels s'ajoutent à la doctrine ; pour les décisions, le manuel l'emporte."""
    t = Turn()
    for src in (auto.fortify, manual.fortify):
        for k, v in src.items():
            t.fortify[k] = t.fortify.get(k, 0) + v
    t.janus = auto.janus + manual.janus
    t.research = auto.research + manual.research
    t.evacuate = auto.evacuate + manual.evacuate
    for src in (auto.deploy, manual.deploy):
        for k, v in src.items():
            t.deploy[k] = t.deploy.get(k, 0) + v
    t.intercept = auto.intercept + manual.intercept
    t.decisions = {**auto.decisions, **manual.decisions}
    t.event_choice = manual.event_choice or auto.event_choice
    return t


def turn_to_json(t: Turn) -> dict:
    return {"fortify": t.fortify, "janus": t.janus, "research": round(t.research, 1),
            "deploy": t.deploy, "decisions": t.decisions, "evacuate": [], "intercept": {}}


def _tech_state(g: Game) -> list[dict]:
    from .tech import points_cost
    active = g.current_research()
    avail = set(g.available_techs())
    out = []
    for t in TECHS.values():
        if t.hidden and t.id not in g.revealed and t.id not in g.techs:
            continue
        status = "done" if t.id in g.techs else "available" if t.id in avail else "locked"
        out.append({"id": t.id, "name": t.name, "branch": t.branch, "tier": t.tier, "cost": t.cost,
                    "pts": points_cost(t), "effect": effect_text(t), "fx": t.effects, "requires": [r for r in t.requires], "desc": t.desc, "unlocks": [FEATURES[u] for u in t.unlocks],
                    "status": status, "progress": round(g.tech_progress.get(t.id, 0.0), 1),
                    "active": t.id == active, "path": t.hidden, "origin": t.group})
    return out


def bilan(g: Game, doctrine: Doctrine | None) -> dict:
    """Ce que la partie a donné : de quoi raconter ce qui s'est passé et pourquoi."""
    st = g.stats
    pops = [round(100 * h["pop"] / h["pop0"]) for h in g.history]
    worst = {"drop": 0, "from_year": 0, "to_year": 0}
    for i in range(len(pops)):
        j = min(len(pops) - 1, i + 8)
        if pops[i] - pops[j] > worst["drop"]:
            worst = {"drop": pops[i] - pops[j], "from_year": g.history[i]["year"], "to_year": g.history[j]["year"]}
    falls = [c for c in g.chronicle if c["kind"] in ("fall", "assimilated", "purge")]
    rules = []
    if doctrine:
        names = {t.id: t.name for t in TECHS.values()}
        for i, r in enumerate(doctrine.data["rules"]):
            rules.append({"text": describe_rule(r, names), "turns": doctrine.fired.get(i, 0)})
    lines = []
    total = st["repelled"] + st["close"] + st["breach"] + st["fallen"]
    if total:
        lines.append(f"{total} assauts contre les systèmes humains : {st['repelled']} repoussés nettement, {st['close']} de justesse, "
                     f"{st['breach']} brèches et {st['fallen']} blocus effondrés.")
    if st["mothers_total"]:
        lines.append(f"Ruches-mères : {st['mothers_repelled']} repoussées sur {st['mothers_total']}.")
    if st["best_streak"] >= 5:
        lines.append(f"Plus longue série de blocus tenus : {st['best_streak']}.")
    if worst["drop"] >= 10:
        lines.append(f"Le pire moment : {worst['drop']} points de population perdus entre l'an {worst['from_year']} et l'an {worst['to_year']}.")
    lines.append(f"{st['ships_built']} vaisseaux construits ({st['ships_lost']} perdus) et {st['janus_built']} Janus ({st['janus_lost']} perdus).")
    if g.purges:
        lines.append(f"{g.purges} planète(s) détruite(s) ; {g.hidden_survivors:.0f} M de survivants dont personne ne parlera"
                     + (f" ({g.saved_by_arches:.0f} M évacués en secret)." if g.saved_by_arches else "."))
    return {"lines": lines, "worst": worst, "falls": falls[-12:], "rules": rules, "events": g.event_history[-12:],
            "stats": dict(st), "techs": len(g.techs), "colonies": g.colonies,
            "councils": g.council_log, "postures": g.posture_log, "ages": g.age_report(),
            "milestones": [c["text"] for c in g.chronicle if c["kind"] == "milestone"]}


def _system_json(g: Game, s) -> dict:
    d = {"name": s.name, "pos": list(s.pos), "pop": round(s.pop), "pop0": round(s.pop0), "ships": s.ships,
         "status": s.status, "zone": zone_of(s.pos)}
    if g.saga and s.kind:
        t = TYPES[s.kind]
        d.update({"kind": s.kind, "kind_name": t["name"], "desc": t["desc"], "bonus_text": t["bonus_text"],
                  "colors": t["colors"], "bonus_active": round(g.planet_factor(s), 2),
                  "bonus_weight": round(bonus_scale(s.pop0) / BONUS_SCALE_MAX, 2),
                  "stationed": g.stationed(s.name), "attack_in": g.attack_in(s.name)})
        inc = [max(0, (f.arrive - g.turn) * TURN_YEARS) for f in g.fleets.values() if f.at is None and f.dst == s.name]
        d["incoming"] = sorted(inc)
        d["seed"] = sum(map(ord, s.name))
    return d


def _fleets_json(g: Game) -> list[dict]:
    out = []
    for f in g.fleets.values():
        x, y = g.fleet_position(f, g.turn)
        out.append({"id": f.id, "ships": f.ships, "at": f.at, "src": f.src, "dst": f.dst, "pos": [round(x, 1), round(y, 1)],
                    "eta_years": 0 if f.at else max(0, (f.arrive - g.turn) * TURN_YEARS),
                    "depart": f.depart, "arrive": f.arrive})
    return out


def _synergy_json(g: Game) -> dict:
    """Ce que le joueur sait des besoins de chaque âge (selon son niveau de savoir sur les Zhols) et où il en est."""
    from .synergy import coverage, weights
    lvl, cur = g.research_level, age_index(g)
    known = []
    for i, n in enumerate(g.needs):
        k = {"primary": None, "secondary": None}
        if i == cur and lvl >= 1 or i == cur + 1 and lvl >= 3 or i < cur:
            k["primary"] = n["primary"]
        if i == cur and lvl >= 2 or i == cur + 1 and lvl >= 3 or i < cur:
            k["secondary"] = n["secondary"]
        known.append(k)
    cov = coverage(g)
    return {"age": cur, "needs": known, "need_text": NEED_TEXT, "align": round(g.align_now, 3), "coverage": {t: round(v, 2) for t, v in cov.items()},
            "sources": {t: {k: round(v, 2) for k, v in src.items()} for t, src in weights(g).items()},
            "posture": g.posture, "posture_pending_in": max(0, g.posture_at - g.turn) if g.posture else 0,
            "age_scores": g.age_report(), "level": lvl}


def state(g: Game, doctrine: Doctrine | None = None, pause: str | None = None, batch: list | None = None) -> dict:
    g._recompute_mods()            # les effets d'un choix se voient tout de suite, pas à la manche suivante
    mult = HYBRID_MULT if g.hybrids else 1.0
    nxt = RESEARCH_LEVELS[g.research_level] if (not g.saga and g.research_level < len(RESEARCH_LEVELS)) else None
    hives = []
    for h in g.hives.values():
        if h.held == "gone":
            continue
        x, y = g.systems[h.target].pos if h.held else g.hive_position(h, g.turn)
        hives.append({"id": h.id, "target": h.target, "eta": max(0, h.arrival_turn - g.turn), "kind": h.kind,
                      "estimate": round(g.estimate(h)), "held": h.held, "pos": [x, y], "spawn": list(h.spawn_pos)})
    dilemmas = []
    for name in g.pending_dilemmas():
        s = g.systems[name]
        h = g.hives.get(s.pending_hive)
        est = g.estimate(h) if h else 0
        dilemmas.append({"system": name, "new": name not in g.asked, "pop": round(s.pop), "purge_cost": round(g.purge_cost()[0]), "purge_ships": g.purge_cost()[1], "lib_ships": g.liberate_ship_cost(h), "hive_id": s.pending_hive, "estimate": round(est),
                         "janus_needed": g.janus_needed(est)})
    out = {
        "seed": g.seed, "saga": g.saga, "turn": g.turn, "year": g.year, "finished": g.finished,
        "era": g.era, "era_text": ERA_TEXT[g.era], "max_turn": g.turns,
        "population": round(g.population), "population0": round(g.population0),
        "budget": round(g.budget, 1), "janus_ready": g.janus_ready,
        "janus_next": g.janus_ready + sum(n for due, n in g.janus_queue if due <= g.turn + 1),
        "janus_queue": [{"in": due - g.turn, "n": n} for due, n in g.janus_queue],
        "research": round(g.research, 1), "research_level": g.research_level,
        "research_names": RESEARCH_NAMES, "research_next": nxt, "fog": FOG[g.research_level],
        "hybrids": g.hybrids,
        "constants": {"cost_ship": round(g.cost_ship, 3), "cost_janus": round(g.cost_janus, 2),
                      "cost_evac": COST_EVAC_PER_M, "janus_power": round(JANUS_POWER * g.mods["janus_power"], 2),
                      "hybrid_mult": HYBRID_MULT, "turn_years": TURN_YEARS, "campaign_turns": g.turns,
                      "evac_frac": round(0.15 * g.mods["evac_cap"], 3)},
        "systems": [_system_json(g, s) for s in g.systems.values()],
        "edges": [list(e) for e in g.edges],
        "hives": hives, "dilemmas": dilemmas, "events": list(g.log),
        "outcome": g.outcome() if g.finished else None,
        "series": [round(100 * h["pop"] / h["pop0"]) for h in g.history],
        "mods_all": {k: round(v, 3) for k, v in g.mods.items() if isinstance(v, (int, float))}, "points": g.points, "point_progress": round(g.points_acc / POINT_COST, 2), "research_ask": bool(doctrine and doctrine.data["research_mode"] == "ask" and g.points >= 1 and not g.research_deferred and g.affordable_techs()),
        "stats": {"techs": len(g.techs), "colonies": g.colonies, "purges": g.purges,
                  "mothers_repelled": g.stats["mothers_repelled"], "mothers_total": g.stats["mothers_total"], "liberated": g.stats["liberated"],
                  "bases": sum(1 for s in g.systems.values() if s.status == "fallen"),
                  "ships": sum(s.ships for s in g.systems.values()), "systems": len(g.systems)},
        "pause": pause, "batch": batch or [], "eras": [[y * 1, n] for y, n in ERAS],
        "pending_event": g.pending_event, "pending_council": g.pending_council, "pending_age": g.pending_age,
        "bubble": {"center": CENTER, "px_per_al": PX_PER_AL, "radius_al": BUBBLE_R_AL,
                   "zones": [{"id": z, "name": ZONE_NAMES[z], "from": a, "to": b} for z, a, b in ZONES]},
        "fleets": _fleets_json(g), "fleet_speed_al": round(g.fleet_speed() / PX_PER_AL / 5, 2),
        "synergy": _synergy_json(g),
        "century": ({**g.century, "left": max(0, g.century["until"] - g.turn)} if g.century else None),
        "council_log": g.council_log,
        "janus_total": g.janus_ready, "next_wave": g.next_wave() if g.saga else None,
        "power": {"defense": round(g.total_defense()), "defense0": round(g.power0) or 1,
                  "threat": round(sum(g.estimate(h) for h in g.in_flight())),
                  "production": round(g.budget, 1), "ships": sum(s.ships for s in g.systems.values()),
                  "mods": {k: round(v, 3) for k, v in g.mods.items() if k in ("production", "ship_power", "janus_power", "defense_mult")}},
        "power_series": [round(x) for x in g.power_series], "threat_series": [round(x) for x in g.threat_series],
        "chronicle": g.chronicle[-80:], "metrics": g.metrics,
    }
    if g.finished:
        out["bilan"] = bilan(g, doctrine)
    if g.saga:
        out["techs"] = _tech_state(g)
        out["branches"] = BRANCHES
        out["features"] = sorted(g.features)
        out["doctrine"] = doctrine.data if doctrine else copy.deepcopy(DEFAULT)
        out["rule_fired"] = {str(k): v for k, v in (doctrine.fired.items() if doctrine else [])}
        out["catalog"] = {"mobile_modes": MOBILE_MODES, "postures": {k: {"name": v["name"], "tags": v["tags"], "desc": v["desc"],
                                                                         "budget": v["budget"], "mobile": v["mobile"]} for k, v in POSTURES.items()},
                          "tags": TAGS, "tag_colors": TAG_COLORS, "conditions": CONDITIONS, "actions": ACTIONS, "fortify_modes": FORTIFY_MODES,
                          "event_styles": EVENT_STYLES,
                          "policies": DILEMMA_POLICIES, "feature_names": FEATURES,
                          "presets": {k: v["name"] for k, v in PRESETS.items()},
                          "tech_names": {t.id: t.name for t in TECHS.values()}}
    return out


class Session:
    def __init__(self, seed: int = 0, warmup: int = 0, saga: bool = True):
        self.lock = threading.Lock()
        self.new(seed, warmup, saga)

    def new(self, seed: int, warmup: int = 0, saga: bool = True) -> None:
        self.game = Game(seed, saga=saga)
        self.doctrine = Doctrine(PRESETS["equilibree"]["doctrine"] if saga else DEFAULT)
        self.advisor = HeuristicBot()
        self._advice: tuple[int, dict] | None = None
        self.last_pause: str | None = None
        for _ in range(warmup):   # utile pour les tests et les captures d'écran
            self.auto_step()

    def auto_step(self, manual: Turn | None = None) -> None:
        """Une manche : doctrine (saga) ou bot (classique, sans ordres manuels) + ordres manuels éventuels."""
        g = self.game
        if g.saga:
            auto = self.doctrine.decide(g)
            self.last_pause = self.doctrine.pause_reason
        else:
            auto = Turn() if manual else self.advisor.decide(g)
            self.last_pause = None
        g.auto_research = self.doctrine.data["research_mode"] == "auto"
        g.step(merge_turns(auto, manual) if manual else auto)

    def research_pending(self) -> bool:
        g = self.game
        return (self.doctrine.data["research_mode"] == "ask" and g.points >= 1 and not g.research_deferred
                and bool(g.affordable_techs()))

    def run(self, n: int) -> tuple[str | None, list]:
        """Joue jusqu'à n manches avec la doctrine. Renvoie (raison de l'arrêt, événements par manche)."""
        g = self.game
        batch: list[dict] = []
        for _ in range(max(1, min(n, MAX_RUN))):
            if g.finished:
                return "fin", batch
            if g.saga and g.pending_council:
                return "conseil", batch
            if g.saga and g.pending_age:
                return "âge", batch
            if g.saga and g.new_dilemmas() and self.doctrine._apply_rules(g)["dilemma"] == "ask":
                return "dilemme", batch
            if g.saga and self.research_pending():
                return "recherche", batch
            if g.saga and g.pending_event and self.doctrine.data["event_style"] == "ask":
                return "événement", batch
            self.auto_step()
            batch.append({"year": g.year, "events": list(g.log), "battles": list(g.battles)})
            if self.last_pause:
                return self.last_pause, batch
            if g.saga and self.doctrine.data["pause_wave"] and any(e.startswith("Vague") for e in g.log):
                return "vague", batch
        return None, batch

    def advice(self) -> dict:
        g = self.game
        if self._advice is None or self._advice[0] != g.turn:
            if g.saga:
                preview = copy.deepcopy(self.doctrine).decide(g)
            else:
                preview = self.advisor.decide(g)
            self._advice = (g.turn, turn_to_json(preview))
        return self._advice[1]

    def view(self, pause: str | None = None, batch: list | None = None) -> dict:
        return state(self.game, self.doctrine, pause, batch)


def make_handler(session: Session):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # silence
            pass

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code: int = 200) -> None:
            self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/state":
                with session.lock:
                    self._json(session.view())
            elif self.path == "/api/advice":
                with session.lock:
                    self._json(session.advice())
            elif self.path.split("?")[0] == "/api/encyclopedie":
                f = WEB.parent.parent / "docs" / "ENCYCLOPEDIE.md"
                self._send(200, f.read_bytes() if f.is_file() else "# Encyclopédie\n\nFichier introuvable.".encode(), "text/markdown; charset=utf-8")
            elif self.path.startswith("/assets/"):
                root = (WEB.parent.parent / "assets").resolve()
                f = (root / self.path[len("/assets/"):].split("?")[0]).resolve()
                ctype = {".png": "image/png", ".ogg": "audio/ogg"}.get(f.suffix)
                if ctype and f.is_file() and root in f.parents:
                    self._send(200, f.read_bytes(), ctype)
                else:
                    self._json({"error": "introuvable"}, 404)
            else:
                f = (WEB / self.path.lstrip("/").split("?")[0]).resolve()
                if f.parent == WEB.resolve() and f.suffix in (".html", ".js", ".css", ".svg", ".png") and f.is_file():
                    ctype = {".html": "text/html", ".js": "text/javascript", ".css": "text/css",
                             ".svg": "image/svg+xml", ".png": "image/png"}[f.suffix]
                    self._send(200, f.read_bytes(), ctype)
                else:
                    self._json({"error": "introuvable"}, 404)

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(payload, dict):
                    raise ValueError
            except (ValueError, json.JSONDecodeError):
                return self._json({"error": "JSON invalide"}, 400)
            with session.lock:
                g = session.game
                if self.path == "/api/unlock":
                    if payload.get("defer"):
                        g.research_deferred = True
                        return self._json(session.view())
                    ok = g.saga and g.unlock_tech(str(payload.get("tech")))
                    return self._json(session.view() if ok else {"error": "recherche impossible"}, 200 if ok else 400)
                if self.path == "/api/purge":
                    ok = g.saga and g.purge_system(str(payload.get("system")))
                    return self._json(session.view() if ok else {"error": "monde non tombé"}, 200 if ok else 400)
                if self.path == "/api/reinforce":
                    dst, n = payload.get("system"), int(_num(payload.get("ships"), 0, 100000, 0))
                    if g.saga and dst in g.systems:
                        orb = bool(payload.get("orbital"))
                        res = g.reinforce_plan(dst, n, orb) if payload.get("preview") else g.reinforce(dst, n, orb)
                        out = session.view()
                        out["reinforce"] = res
                        return self._json(out)
                    self._json(session.view())
                elif self.path == "/api/posture":
                    pid = payload.get("id")
                    if pid in POSTURES and g.saga:
                        g.set_posture(pid)
                        apply_posture(session.doctrine.data, pid)
                    self._json(session.view())
                elif self.path == "/api/council":
                    if g.pending_council:
                        from .council import apply as apply_council
                        apply_council(g, payload.get("strategy"), payload.get("tech"))
                    self._json(session.view())
                elif self.path == "/api/turn":
                    batch = []
                    if not g.finished and not g.pending_council and not g.pending_age:
                        session.auto_step(parse_orders(g, payload))
                        batch = [{"year": g.year, "events": list(g.log), "battles": list(g.battles)}]
                    self._json(session.view(session.last_pause, batch))
                elif self.path == "/api/run":
                    reason, batch = session.run(int(_num(payload.get("turns"), 1, MAX_RUN, 1)))
                    self._json(session.view(reason, batch))
                elif self.path == "/api/doctrine":
                    session.doctrine.set(payload.get("doctrine") if "doctrine" in payload else payload)
                    self._json(session.view())
                elif self.path == "/api/preset":
                    pid = payload.get("id")
                    if pid in PRESETS:
                        session.doctrine.set(PRESETS[pid]["doctrine"])
                    self._json(session.view())
                elif self.path == "/api/new":
                    session.new(int(_num(payload.get("seed"), 0, 10**9)), int(_num(payload.get("warmup"), 0, 200)),
                                bool(payload.get("saga", True)))
                    self._json(session.view())
                else:
                    self._json({"error": "introuvable"}, 404)

    return Handler


def serve(port: int = 8000, seed: int = 0, warmup: int = 0, open_browser: bool = False, saga: bool = True) -> None:
    session = Session(seed, warmup, saga)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(session))
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    print(f"Vesti : {url}  (Ctrl+C pour arrêter)")
    if open_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
