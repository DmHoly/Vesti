import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from vesti import Game
from vesti.server import Session, make_handler, parse_orders, state


def _serve(session):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(session))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


@pytest.fixture
def url():
    """Serveur en mode classique (40 manches, carte fixe)."""
    httpd = _serve(Session(seed=7, saga=False))
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture
def saga_url():
    httpd = _serve(Session(seed=7, saga=True))
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def get(url, path):
    with urllib.request.urlopen(url + path) as r:
        return json.loads(r.read())


def post(url, path, body):
    req = urllib.request.Request(url + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def test_index_is_served(url):
    with urllib.request.urlopen(url + "/") as r:
        assert b"VESTI" in r.read()


def test_state_hides_true_hive_strength():
    g = Game(7)
    for _ in range(6):
        g.step(__import__("vesti").Turn())
    s = state(g)
    assert s["hives"], "il devrait y avoir une ruche en vol"
    assert all("strength" not in h and "traits" not in h for h in s["hives"])
    assert "estimate" in s["hives"][0]


def test_play_turn_through_api(url):
    s0 = get(url, "/api/state")
    s1 = post(url, "/api/turn", {"fortify": {"Anselm": 10}})
    assert s1["turn"] == s0["turn"] + 1
    assert next(x for x in s1["systems"] if x["name"] == "Anselm")["ships"] >= 36 + 10 - 1


def test_new_game_and_warmup(url):
    s = post(url, "/api/new", {"seed": 3, "warmup": 5})
    assert s["seed"] == 3 and s["turn"] == 5


def test_advice_is_cached_per_turn(url):
    assert get(url, "/api/advice") == get(url, "/api/advice")


def test_bad_requests(url):
    with pytest.raises(urllib.error.HTTPError) as e:
        post(url, "/api/nope", {})
    assert e.value.code == 404
    req = urllib.request.Request(url + "/api/turn", b"pas du json", {"Content-Type": "application/json"})
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req)
    assert e.value.code == 400


def test_static_path_traversal_is_refused(url):
    with pytest.raises(urllib.error.HTTPError) as e:
        get(url, "/../game.py")
    assert e.value.code == 404


def test_parse_orders_sanitizes():
    g = Game(0)
    t = parse_orders(g, {"fortify": {"Anselm": -5, "Inconnu": 9, "Archive": "x"}, "janus": "abc", "research": -3,
                         "evacuate": [{"from": "Anselm", "to": "Anselm", "amount": 5},
                                      {"from": "Anselm", "to": "Archive", "amount": 12}],
                         "decisions": {"Anselm": "n'importe quoi", "Archive": "purge"}})
    assert t.fortify == {"Anselm": 0, "Archive": 0}
    assert t.janus == 0 and t.research == 0
    assert t.evacuate == [("Anselm", "Archive", 12.0)]
    assert t.decisions == {"Archive": "purge"}


def test_full_campaign_via_api(url):
    s = get(url, "/api/state")
    n = 0
    while not s["finished"]:
        s = post(url, "/api/turn", get(url, "/api/advice"))
        n += 1
    assert n == 40 and s["outcome"]["label"]
    assert post(url, "/api/turn", {})["turn"] == 40   # ne bouge plus une fois finie


# ------------------------------------------------------------------ saga
def answer(url, s):
    """Répond au conseil ou au choix de posture en attente. Renvoie True si une réponse a été donnée."""
    if s.get("pause") == "conseil":
        post(url, "/api/council", {})
        return True
    if s.get("pause") == "âge":
        post(url, "/api/posture", {"id": "cabinet"})
        return True
    return False


def calm(url):
    """Doctrine sans interruption sauf le conseil (à résoudre à part)."""
    post(url, "/api/doctrine", {"doctrine": {"research_mode": "auto", "event_style": "safe", "pause_wave": False, "dilemma": "smart"}})


def run_all(url, turns, **kw):
    """Joue `turns` manches en répondant aux conseils par le premier choix."""
    s = None
    for _ in range(80):
        s = post(url, "/api/run", {"turns": turns})
        if answer(url, s):
            continue
        elif s["pause"] in kw.get("stop", ()) or s["finished"]:
            return s
        elif s["pause"] is None:
            return s
        else:
            continue
    return s


def test_saga_state_shape(saga_url):
    s = get(saga_url, "/api/state")
    assert s["saga"] and s["max_turn"] == 200 and len(s["techs"]) >= 20
    assert {t["status"] for t in s["techs"]} <= {"done", "available", "locked"}
    assert "doctrine" in s and "catalog" in s and s["era"]


def test_run_blocks_until_council_is_answered(saga_url):
    s = post(saga_url, "/api/run", {"turns": 10})
    assert s["pause"] == "conseil" and s["turn"] == 0 and len(s["pending_council"]["strategies"]) == 4
    assert len(s["pending_council"]["techs"]) == 3
    tech = s["pending_council"]["techs"][1]["id"]
    s = post(saga_url, "/api/council", {"strategy": s["pending_council"]["strategies"][0]["id"], "tech": tech})
    assert s["pending_council"] is None and s["century"] and any(t["id"] == tech for t in s["techs"])


def test_run_plays_turns_with_doctrine(saga_url):
    calm(saga_url)
    post(saga_url, "/api/council", {})
    post(saga_url, "/api/posture", {"id": "cabinet"})
    s = post(saga_url, "/api/run", {"turns": 10})
    assert s["turn"] == 10 and s["year"] == 50
    assert len(s["series"]) == 11


def test_doctrine_roundtrip_is_sanitized(saga_url):
    s = post(saga_url, "/api/doctrine", {"doctrine": {"research_mode": "auto", "budget": {"ships": 999, "janus": -4, "research": "x"},
                                                     "fortify_mode": "bidon", "research_queue": ["sav_obs", "nope"]}})
    d = s["doctrine"]
    assert d["budget"]["ships"] == 100 and d["budget"]["janus"] == 0
    assert d["fortify_mode"] == "threat" and d["research_queue"] == ["sav_obs"]


def test_preset_changes_doctrine(saga_url):
    s = post(saga_url, "/api/preset", {"id": "defensive"})
    assert s["doctrine"]["budget"]["ships"] == 55


def test_run_stops_on_dilemma_when_asked(saga_url):
    post(saga_url, "/api/doctrine", {"doctrine": {"research_mode": "auto", "dilemma": "ask", "event_style": "safe", "pause_wave": False,
                                                 "budget": {"ships": 10, "janus": 0, "research": 90}}})
    reasons = []
    for _ in range(60):
        s = post(saga_url, "/api/run", {"turns": 40})
        reasons.append(s["pause"])
        if answer(saga_url, s):
            pass
        elif s["pause"] == "dilemme":
            assert s["dilemmas"]
            break
    assert "dilemme" in reasons


def test_wave_pause(saga_url):
    post(saga_url, "/api/council", {})
    post(saga_url, "/api/posture", {"id": "cabinet"})
    s = post(saga_url, "/api/doctrine", {"doctrine": {"research_mode": "auto", "event_style": "safe", "pause_wave": True}})
    for _ in range(10):
        s = post(saga_url, "/api/run", {"turns": 40})
        if s["pause"] == "vague":
            break
        answer(saga_url, s)
    assert s["pause"] == "vague" and s["next_wave"] is not None or s["pause"] == "vague"


def test_saga_full_run_finishes(saga_url):
    s = post(saga_url, "/api/new", {"seed": 2})
    calm(saga_url)
    for _ in range(40):
        s = post(saga_url, "/api/run", {"turns": 40})
        answer(saga_url, s)
        if s["finished"]:
            break
    assert s["finished"] and s["outcome"]["label"] and s["turn"] == 200


def test_assets_are_served_and_confined(url):
    with urllib.request.urlopen(url + "/assets/planets/mini_ocean.png") as r:
        assert r.status == 200 and r.headers["Content-Type"] == "image/png"
    for bad in ("/assets/../README.md", "/assets/manifest.json", "/assets/nope.png"):
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(url + bad)


def test_music_tracks_are_served_as_ogg(url):
    for name in ("menu", "eveil", "convergence", "assaut", "fleau", "victoire", "defaite"):
        with urllib.request.urlopen(url + f"/assets/audio/music_{name}.ogg") as r:
            assert r.status == 200 and r.headers["Content-Type"] == "audio/ogg" and r.read(4) == b"OggS"
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(url + "/assets/audio/../manifest.json")
