import pytest

from vesti import Game, Turn
from vesti.doctrine import DEFAULT, PRESETS, Doctrine, sanitize
from vesti.mapgen import generate_world
from vesti.model import MAX_SYSTEMS
from vesti.tech import TECHS


def run(g, doctrine):
    while not g.finished:
        g.step(doctrine.decide(g))
    return g


def test_world_is_connected_and_in_bounds():
    import random
    for seed in range(15):
        systems, edges = generate_world(random.Random(seed))
        assert len(systems) == 12
        seen, todo = set(), [next(iter(systems))]
        adj = {n: [] for n in systems}
        for a, b in edges:
            adj[a].append(b)
            adj[b].append(a)
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                todo += adj[n]
        assert seen == set(systems)
        assert all(0 < x < 960 and 0 < y < 540 for x, y, *_ in systems.values())


def test_different_seeds_give_different_maps():
    a, b = Game(1, saga=True), Game(2, saga=True)
    assert [s.pos for s in a.systems.values()] != [s.pos for s in b.systems.values()]


def test_saga_is_deterministic():
    d = PRESETS["equilibree"]["doctrine"]
    a, b = run(Game(4, saga=True), Doctrine(d)), run(Game(4, saga=True), Doctrine(d))
    assert a.outcome() == b.outcome() and a.techs == b.techs


def test_saga_length_and_escalation():
    g = Game(0, saga=True)
    assert g.turns == 200
    s = g._schedule
    assert len(s) > 50
    early = [x["strength"] for x in s if x["arrival"] < 40 and x["kind"] == "essaim"]
    late = [x["strength"] for x in s if x["arrival"] > 160 and x["kind"] == "essaim"]
    assert sum(late) / len(late) > 3 * sum(early) / len(early)
    assert sum(x["kind"] == "mère" for x in s) == 5
    gaps = [b["arrival"] - a["arrival"] for a, b in zip(s, s[1:])]
    assert sum(gaps[:10]) > sum(gaps[-10:])   # elles arrivent de plus en plus vite


@pytest.mark.parametrize("seed", range(4))
def test_invariants_over_1000_years(seed):
    g = Game(seed, saga=True)
    d = Doctrine(PRESETS["science"]["doctrine"])
    while not g.finished:
        g.step(d.decide(g))
        assert len(g.systems) <= MAX_SYSTEMS
        for s in g.systems.values():
            assert -1e-9 <= s.pop <= s.pop0 * 1.0001 and s.ships >= 0
    assert g.turn == 200 and len(g.history) == 201


def test_research_unlocks_techs_and_mods():
    g = Game(0, saga=True)
    g.research_queue = ["def_shipyards"]
    base = g.cost_ship
    while "def_shipyards" not in g.techs:
        g.step(Turn(research=g.budget))
        assert g.turn < 20
    assert g.cost_ship == pytest.approx(base * 0.85)
    assert any("Chantiers navals" in e for h in g.history for e in h["events"])


def test_prerequisites_are_respected():
    g = Game(0, saga=True)
    g.research_queue = ["def_fortress"]          # inaccessible au départ
    assert "def_fortress" not in g.available_techs()
    g.step(Turn(research=g.budget))
    assert "def_fortress" not in g.techs
    assert g.current_research() in g.available_techs()


def test_every_tech_is_reachable():
    done, changed = set(), True
    while changed:
        changed = False
        for t in TECHS.values():
            if t.id not in done and all(r in done for r in t.requires):
                done.add(t.id)
                changed = True
    assert done == set(TECHS)


def test_colonies_are_founded():
    g = Game(0, saga=True)
    g.techs.update({"soc_industry1", "soc_logistics", "soc_colony1"})
    g._recompute_mods()
    n0 = len(g.systems)
    for _ in range(30):
        g.step(Turn())
    assert len(g.systems) > n0 and g.colonies >= 1
    new = [s for s in g.systems.values() if s.name not in Game(0, saga=True).systems][0]
    assert g.neighbors[new.name]


def test_arches_save_some_survivors_when_purging():
    for seed in range(40):
        g = Game(seed, saga=True)
        g.techs.update({"soc_industry1", "soc_logistics", "soc_arche"})
        g._recompute_mods()
        while not g.finished and not g.pending_dilemmas():
            g.step(Turn())
        if g.pending_dilemmas():
            name = g.pending_dilemmas()[0]
            before = g.population
            pop = g.systems[name].pop
            g.step(Turn(decisions={name: "purge"}))
            assert g.saved_by_arches == pytest.approx(pop * 0.3, rel=0.05) or g.saved_by_arches > 0
            return
    pytest.skip("aucun dilemme rencontré")


def test_features_gate_rules_and_automation():
    g = Game(0, saga=True)
    rules = [{"if": {"type": "year_gte", "value": 0}, "then": {"type": "pause", "value": "stop"}}]
    d = Doctrine({**DEFAULT, "rules": rules})
    d.decide(g)
    assert d.pause_reason is None                 # règles pas encore débloquées
    g.techs.update({"soc_industry1", "soc_doctrine"})
    g._recompute_mods()
    d.decide(g)
    assert d.pause_reason == "stop"


def test_rule_can_change_budget():
    g = Game(0, saga=True)
    g.techs.update({"soc_industry1", "soc_doctrine"})
    g._recompute_mods()
    d = Doctrine({**DEFAULT, "budget": {"ships": 100, "janus": 0, "research": 0},
                  "rules": [{"if": {"type": "year_gte", "value": 0},
                             "then": {"type": "set_budget", "ships": 0, "janus": 0, "research": 100}}]})
    t = d.decide(g)
    assert t.research == pytest.approx(g.budget) and not t.fortify


def test_sanitize_rejects_garbage():
    d = sanitize({"rules": [{"if": {"type": "x"}, "then": {"type": "pause"}}, "n'importe quoi",
                            {"if": {"type": "tech_known", "value": "pas_une_tech"}, "then": {"type": "pause"}}],
                  "budget": {"ships": 0, "janus": 0, "research": 0}})
    assert d["rules"] == []
    assert sum(d["budget"].values()) > 0


def test_doctrine_strategies_differ_and_science_wins():
    def avg(preset):
        return sum(run(Game(s, saga=True), Doctrine(PRESETS[preset]["doctrine"])).outcome()["saved"]
                   for s in range(6)) / 6
    assert avg("science") > avg("defensive")


def test_waves_events_and_bilan():
    from vesti.doctrine import PRESETS, Doctrine
    from vesti.game import Game
    from vesti.server import bilan
    g = Game(3, saga=True)
    d = Doctrine(PRESETS["equilibree"]["doctrine"])
    seen_wave = seen_event = False
    while not g.finished:
        if g.pending_event:
            seen_event = True
        if any("Vague" in e for e in g.log):
            seen_wave = True
        g.step(d.decide(g))
    assert seen_wave and seen_event
    assert g.event_history and g.chronicle and g.stats["repelled"] > 0
    b = bilan(g, d)
    assert b["lines"] and b["milestones"]


def test_event_style_ask_pauses_run():
    from vesti.server import Session
    s = Session(5, saga=True)
    s.doctrine.data["event_style"] = "ask"
    s.doctrine.data["pause_wave"] = False
    reason = None
    for _ in range(30):
        reason, _b = s.run(40)
        if reason == "conseil":
            from vesti.council import apply
            apply(s.game, None, None)
        if reason == "événement":
            break
    assert reason == "événement" and s.game.pending_event


def test_council_reveals_path_tech_and_applies_strategy():
    from vesti.council import apply
    from vesti.game import Game
    g = Game(1, saga=True)
    c = g.pending_council
    assert c and len(c["strategies"]) == 3 and len(c["techs"]) == 3
    pick = c["techs"][2]["id"]
    assert pick not in g.available_techs()
    apply(g, c["strategies"][0]["id"], pick)
    assert pick in g.available_techs() and g.century and g.timed
    others = [t["id"] for t in c["techs"] if t["id"] != pick]
    assert not any(o in g.available_techs() for o in others)


def test_event_reveals_new_tech():
    from vesti.game import Game
    g = Game(1, saga=True)
    assert "ev_academy" not in g.available_techs()
    g.reveal("ev_academy")
    assert "ev_academy" in g.available_techs()


def test_metrics_cover_every_turn():
    from vesti.doctrine import PRESETS, Doctrine
    from vesti.game import Game
    g = Game(2, saga=True)
    d = Doctrine(PRESETS["science"]["doctrine"])
    for _ in range(40):
        g.step(d.decide(g))
    assert len(g.metrics) == 40
    m = g.metrics[-1]
    assert {"pop", "ships", "janus", "ships_built", "janus_built", "production", "research", "defense", "threat"} <= set(m)
    assert sum(x["ships_built"] for x in g.metrics) == g.stats["ships_built"]
