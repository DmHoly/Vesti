"""Serveur local pour jouer à Vesti dans le navigateur (bibliothèque standard uniquement)."""
from __future__ import annotations

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .bots import HeuristicBot
from .game import Game
from .model import (CAMPAIGN_TURNS, COST_EVAC_PER_M, COST_JANUS, COST_SHIP, EDGES, HYBRID_MULT,
                    JANUS_POWER, RESEARCH_LEVELS, RESEARCH_NAMES, TURN_YEARS, Turn)

WEB = Path(__file__).parent / "web"
FOG = ["très flou", "flou", "assez net", "net"]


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
    return t


def turn_to_json(t: Turn) -> dict:
    return {"fortify": t.fortify, "janus": t.janus, "research": round(t.research, 1),
            "deploy": t.deploy, "decisions": t.decisions, "evacuate": [], "intercept": {}}


def state(g: Game) -> dict:
    mult = HYBRID_MULT if g.hybrids else 1.0
    nxt = RESEARCH_LEVELS[g.research_level] if g.research_level < len(RESEARCH_LEVELS) else None
    hives = []
    for h in g.hives.values():
        if h.held == "gone":
            continue
        x, y = g.systems[h.target].pos if h.held else g.hive_position(h, g.turn)
        hives.append({"id": h.id, "target": h.target, "eta": max(0, h.arrival_turn - g.turn),
                      "estimate": round(g.estimate(h)), "held": h.held, "pos": [x, y], "spawn": list(h.spawn_pos)})
    dilemmas = []
    for name in g.pending_dilemmas():
        s = g.systems[name]
        h = g.hives.get(s.pending_hive)
        est = g.estimate(h) if h else 0
        dilemmas.append({"system": name, "pop": round(s.pop), "hive_id": s.pending_hive, "estimate": round(est),
                         "janus_needed": int(0.6 * est / (JANUS_POWER * mult)) + 1})
    return {
        "seed": g.seed, "turn": g.turn, "year": g.year, "finished": g.finished,
        "population": round(g.population), "population0": round(g.population0),
        "budget": round(g.budget, 1), "janus_ready": g.janus_ready,
        "janus_next": g.janus_ready + sum(n for due, n in g.janus_queue if due <= g.turn + 1),
        "janus_queue": [{"in": due - g.turn, "n": n} for due, n in g.janus_queue],
        "research": round(g.research, 1), "research_level": g.research_level,
        "research_names": RESEARCH_NAMES, "research_next": nxt, "fog": FOG[g.research_level],
        "hybrids": g.hybrids,
        "constants": {"cost_ship": COST_SHIP, "cost_janus": COST_JANUS, "cost_evac": COST_EVAC_PER_M,
                      "janus_power": JANUS_POWER, "hybrid_mult": HYBRID_MULT,
                      "turn_years": TURN_YEARS, "campaign_turns": CAMPAIGN_TURNS},
        "systems": [{"name": s.name, "pos": list(s.pos), "pop": round(s.pop), "pop0": round(s.pop0),
                     "ships": s.ships, "status": s.status} for s in g.systems.values()],
        "edges": [list(e) for e in EDGES],
        "hives": hives, "dilemmas": dilemmas, "events": list(g.log),
        "outcome": g.outcome() if g.finished else None,
    }


class Session:
    def __init__(self, seed: int = 0, warmup: int = 0):
        self.lock = threading.Lock()
        self.new(seed, warmup)

    def new(self, seed: int, warmup: int = 0) -> None:
        self.game = Game(seed)
        self.advisor = HeuristicBot()
        self._advice: tuple[int, dict] | None = None
        for _ in range(warmup):   # utile pour les tests et les captures d'écran
            self.game.step(self.advisor.decide(self.game))

    def advice(self) -> dict:
        g = self.game
        if self._advice is None or self._advice[0] != g.turn:
            self._advice = (g.turn, turn_to_json(self.advisor.decide(g)))
        return self._advice[1]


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
                    self._json(state(session.game))
            elif self.path == "/api/advice":
                with session.lock:
                    self._json(session.advice())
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
                if self.path == "/api/turn":
                    if not session.game.finished:
                        session.game.step(parse_orders(session.game, payload))
                    self._json(state(session.game))
                elif self.path == "/api/new":
                    session.new(int(_num(payload.get("seed"), 0, 10**9)), int(_num(payload.get("warmup"), 0, 40)))
                    self._json(state(session.game))
                else:
                    self._json({"error": "introuvable"}, 404)

    return Handler


def serve(port: int = 8000, seed: int = 0, warmup: int = 0, open_browser: bool = False) -> None:
    session = Session(seed, warmup)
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
