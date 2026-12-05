import pytest

from vesti import Game, Turn
from vesti.bots import HeuristicBot, RandomBot
from vesti.cli import play
from vesti.model import CAMPAIGN_TURNS


def test_deterministic():
    a, b = play("heuristic", 5), play("heuristic", 5)
    assert a.outcome() == b.outcome()
    assert [s["pop"] for s in a.history] == [s["pop"] for s in b.history]


def test_campaign_length_and_finish():
    g = play("heuristic", 1)
    assert g.finished and g.turn == CAMPAIGN_TURNS and len(g.history) == CAMPAIGN_TURNS + 1
    before = g.turn
    g.step(Turn())
    assert g.turn == before


@pytest.mark.parametrize("seed", range(8))
def test_invariants(seed):
    g = Game(seed)
    bot = RandomBot(seed)
    while not g.finished:
        g.step(bot.decide(g))
        for s in g.systems.values():
            assert s.pop >= 0 and s.ships >= 0
            assert s.pop <= s.pop0 * 1.0001
        assert g.janus_ready >= 0
        assert g.budget >= 0


def test_no_action_loses_population():
    g = Game(2)
    while not g.finished:
        g.step(Turn())
    assert g.outcome()["saved"] < 0.5


def test_purge_hides_survivors_and_removes_hive():
    for seed in range(40):
        g = Game(seed)
        while not g.finished and not g.pending_dilemmas():
            g.step(Turn())
        if g.pending_dilemmas():
            name = g.pending_dilemmas()[0]
            pop = g.systems[name].pop
            hid = g.systems[name].pending_hive
            g.step(Turn(decisions={name: "purge"}))
            assert g.systems[name].status == "destroyed" and g.systems[name].pop == 0
            assert g.purges == 1 and g.hidden_survivors == pytest.approx(pop)
            assert hid not in g.hives
            return
    pytest.fail("aucun dilemme rencontré")


def test_hold_without_janus_spreads_the_hive():
    for seed in range(40):
        g = Game(seed)
        while not g.finished and not g.pending_dilemmas():
            g.step(Turn())
        if g.pending_dilemmas():
            name = g.pending_dilemmas()[0]
            g.step(Turn())
            g.step(Turn())
            assert g.systems[name].status == "destroyed"
            return
    pytest.fail("aucun dilemme rencontré")


def test_heuristic_beats_random():
    h = sum(play("heuristic", s).outcome()["saved"] for s in range(20))
    r = sum(play("random", s).outcome()["saved"] for s in range(20))
    assert h > r * 5


def test_evacuation_moves_population_and_costs_budget():
    g = Game(0)
    g.step(Turn())
    a, b = g.systems["Anselm"], g.systems["Archive"]
    pa, pb = a.pop, b.pop
    g.step(Turn(evacuate=[("Anselm", "Archive", 50)]))
    assert a.pop < pa and b.pop > pb - 1e-6


def test_research_levels():
    g = Game(0)
    for _ in range(12):
        g.step(Turn(research=g.budget))
    assert g.research_level >= 2


def test_gif(tmp_path):
    pytest.importorskip("PIL")
    from vesti.render import save_gif
    g = Game(0)
    for _ in range(3):
        g.step(HeuristicBot().decide(g))
    out = tmp_path / "x.gif"
    save_gif(g, str(out))
    assert out.stat().st_size > 1000
