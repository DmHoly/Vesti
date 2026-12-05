import pytest

from vesti import Game, Turn
from vesti.doctrine import DEFAULT, PRESETS, Doctrine, sanitize
from vesti.mapgen import generate_world
from vesti.model import MAX_SYSTEMS
from vesti.tech import TECHS, points_cost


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
    assert g.cost_ship == pytest.approx(base * TECHS["def_shipyards"].effects["ship_cost"])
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


def test_informed_choices_beat_random_choices():
    """Choisir selon les besoins de chaque âge doit payer, sans que le hasard soit désespéré."""
    from vesti.saga_bots import play
    avg = lambda kind: sum(play(kind, sd).outcome()["saved"] for sd in range(6)) / 6
    informed, rnd = avg("informed"), avg("random")
    assert informed > rnd + 0.05 and informed > 0.4


def test_waves_events_and_bilan():
    from vesti.saga_bots import play
    from vesti.server import bilan
    from vesti.doctrine import Doctrine
    g = play("informed", 3)
    assert g.event_history and g.chronicle and g.stats["repelled"] > 0
    assert any(c["kind"] == "wave" for c in g.chronicle)
    b = bilan(g, Doctrine())
    assert b["lines"] and b["milestones"] and len(b["ages"]) == 4


def test_event_style_ask_pauses_run():
    from vesti.server import Session
    s = Session(5, saga=True)
    s.doctrine.data["event_style"] = "ask"
    s.doctrine.data["research_mode"] = "auto"
    s.doctrine.data["pause_wave"] = False
    reason = None
    for _ in range(30):
        reason, _b = s.run(40)
        if reason == "conseil":
            from vesti.council import apply
            apply(s.game, None, None)
        if reason == "âge":
            s.game.set_posture("cabinet")
        if reason == "événement":
            break
    assert reason == "événement" and s.game.pending_event


def test_council_reveals_path_tech_and_applies_strategy():
    from vesti.council import apply
    from vesti.game import Game
    g = Game(1, saga=True)
    c = g.pending_council
    assert c and len(c["strategies"]) == 4 and len(c["techs"]) == 3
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


def test_map_is_a_bubble_with_three_zones():
    from vesti.game import Game
    from vesti.model import radius_al, zone_of
    for seed in range(5):
        g = Game(seed, saga=True)
        zones = [zone_of(s.pos) for s in g.systems.values()]
        assert zones.count("coeur") == 45 and zones.count("couronne") == 35 and zones.count("confins") == 20
        assert all(radius_al(s.pos) <= 50 for s in g.systems.values())


def test_hives_come_from_all_directions_and_hit_the_edge_first():
    from collections import Counter
    from vesti.game import Game
    from vesti.model import CENTER, zone_of
    import math
    hit, angles, seen = Counter(), set(), set()
    for seed in range(4):
        g = Game(seed, saga=True)
        g.pending_council = None
        for _ in range(25):
            g.step(__import__("vesti.model", fromlist=["Turn"]).Turn())
            if any(x.status != "ok" for x in g.systems.values()):
                break                                              # le front a reculé : on ne compte plus
            for h in g.hives.values():
                if (seed, h.id) in seen:
                    continue
                seen.add((seed, h.id))
                hit[zone_of(g.systems[h.target].pos)] += 1
                angles.add(round(math.atan2(h.spawn_pos[1] - CENTER[1], h.spawn_pos[0] - CENTER[0]) / 0.8))
    assert hit["confins"] >= 3 and hit["confins"] > 2 * hit["coeur"] and len(angles) >= 3


def test_fleets_are_slow_orbitals_fixed_and_janus_instant():
    from vesti.game import Game
    from vesti.model import Turn
    g = Game(3, saga=True)
    yard = g.shipyard()
    far = max((n for n in g.systems if n != yard), key=lambda n: g.distance(yard, n))
    g.step(Turn(mobile=20))
    fid = next(iter(g.fleets))
    assert g.fleets[fid].at == yard and g.fleets[fid].ships > 0
    assert g.travel_turns(yard, far) >= 3                      # 1 AL par an : des décennies de voyage
    assert g.send_fleet(fid, far) and g.fleets[fid].at is None
    ships_before = g.systems[yard].ships
    assert not g.launch_orbital(yard, far, 5)                  # les orbitaux ne bougent pas sans « Voyage commun »
    assert g.systems[yard].ships == ships_before
    g.features.add("common_travel")
    assert g.launch_orbital(yard, far, 5) and g.systems[yard].ships == ships_before - 5
    eta = g.fleets[fid].arrive
    while g.turn < eta - 1:
        g.step(Turn())
    assert g.fleets[fid].at is None                            # toujours en route
    g.step(Turn())
    assert any(f.at == far for f in g.fleets.values())


def test_synergy_rewards_matching_the_age_needs():
    from vesti.game import Game
    from vesti.synergy import POSTURES, age_index
    g = Game(4, saga=True)
    need = g.needs[age_index(g)]
    pure = {p["tags"][0]: k for k, p in POSTURES.items() if len(p["tags"]) == 1}
    g.set_posture(pure[need["primary"]], free=True)
    good = g.align_now
    g.set_posture(pure[next(t for t in pure if t not in (need["primary"], need["secondary"]))], free=True)
    bad = g.align_now
    assert good > bad + 0.3


def test_planet_bonus_is_lost_with_the_planet():
    from vesti.game import Game
    from vesti.planets import TYPES
    g = Game(3, saga=True)
    g._recompute_mods()
    with_all = g.mods["production"] * g.mods["research_mult"] * g.mods["ship_cost"] * g.mods["defense_mult"]
    for s in g.systems.values():
        assert s.kind in TYPES
    for s in g.systems.values():
        s.status = "fallen"
    g._recompute_mods()
    without = g.mods["production"] * g.mods["research_mult"] * g.mods["ship_cost"] * g.mods["defense_mult"]
    assert with_all > without


def test_reinforce_sends_nearest_first_and_transit_is_locked():
    from vesti.game import Game
    from vesti.model import Turn
    g = Game(3, saga=True)
    g.pending_council = None
    names = list(g.systems)
    a, b, dst = names[0], names[1], names[2]
    g._add_fleet(30, a)
    g._add_fleet(30, b)
    plan = g.reinforce_plan(dst, 40)
    assert plan["ships"] == 40 and len(plan["plan"]) == 2
    assert plan["plan"][0]["eta_years"] <= plan["plan"][1]["eta_years"]
    res = g.reinforce(dst, 40)
    assert res["sent"] == 40
    in_transit = [f for f in g.fleets.values() if f.at is None]
    assert in_transit and all(not g.send_fleet(f.id, names[3]) for f in in_transit)   # pas de réaffectation en route
    assert g.reinforce_plan(dst, 10)["ships"] == 0 or all(p["from"] != dst for p in g.reinforce_plan(dst, 10)["plan"])


def test_fallen_world_becomes_a_base_that_launches_raids_until_destroyed():
    from vesti import Game
    from vesti.model import Turn
    from vesti.saga_bots import play
    g = Game(3, saga=True)
    g.pending_council = None
    name = next(iter(g.systems))
    s = g.systems[name]
    from vesti.model import Hive
    h = Hive(900, name, g.turn, g.turn, s.pos, 500.0, {"janus_hunting": 0.0, "assimilation": 0.5}, 0.0)
    g.hives[900] = h
    s.status, s.pending_hive = "fallen", 900
    h.held, h.held_turns = name, 0
    raided = False
    for _ in range(12):
        g.step(Turn())
        raided = raided or any(f"Depuis {name}" in e for e in g.log)
    assert g.systems[name].status == "fallen"                       # les Zhol ne la détruisent pas
    assert raided                                                   # ... ils s'en servent pour lancer des raids
    assert g.purge_system(name) and g.systems[name].status == "destroyed"
    assert not g.purge_system(name)


def test_auto_dilemma_policy_destroys_beyond_the_limit_and_frees_when_strong():
    from vesti.doctrine import Doctrine, DEFAULT
    from vesti import Game
    from vesti.model import Hive
    g = Game(3, saga=True)
    g.pending_council = None
    names = list(g.systems)[:3]
    for i, n in enumerate(names):
        s = g.systems[n]
        h = Hive(800 + i, n, g.turn, g.turn, s.pos, 300.0, {"janus_hunting": 0.0, "assimilation": 0.5}, 0.0)
        g.hives[h.id] = h
        s.status, s.pending_hive = "fallen", h.id
        h.held, h.held_turns = n, 0
    d = Doctrine({**DEFAULT, "dilemma": "auto", "max_bases": 1, "lib_min_ships": 10 ** 6, "auto_else": "hold"})
    t = d.decide(g)
    assert sorted(t.decisions.values()).count("purge") == 2       # au-delà de 1 base, on détruit
    assert sorted(t.decisions.values()).count("hold") == 1        # pas assez de vaisseaux : on tient


def test_research_points_are_spent_by_the_player_in_ask_mode():
    from vesti.server import Session
    s = Session(5, saga=True)
    g = s.game
    g.pending_council = None
    s.doctrine.data["research_mode"] = "ask"
    g.points = 2
    assert s.research_pending()
    first = g.affordable_techs()[0]
    cost = points_cost(TECHS[first])
    assert g.unlock_tech(first) and first in g.techs and g.points == 2 - cost
    assert not g.unlock_tech(first)                                  # déjà acquise
    expensive = next(t for t in g.available_techs() if points_cost(TECHS[t]) > g.points)
    assert not g.unlock_tech(expensive)                              # pas assez de points
    g.research_deferred = True
    assert not s.research_pending()                                  # « plus tard » : plus de pause jusqu'au prochain point
