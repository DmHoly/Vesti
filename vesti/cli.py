from __future__ import annotations

import argparse
import statistics

from .bots import BOTS
from .game import Game


def play(bot_name: str, seed: int) -> Game:
    g = Game(seed)
    bot = BOTS[bot_name]() if bot_name != "random" else BOTS[bot_name](seed)
    while not g.finished:
        g.step(bot.decide(g))
    return g


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="vesti")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="joue une campagne avec un bot")
    r.add_argument("--bot", choices=list(BOTS), default="heuristic")
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--gif", help="écrit un GIF de la campagne")
    b = sub.add_parser("bench", help="statistiques sur plusieurs campagnes")
    b.add_argument("--bot", choices=list(BOTS), default="heuristic")
    b.add_argument("--games", type=int, default=100)
    a = ap.parse_args(argv)

    if a.cmd == "run":
        g = play(a.bot, a.seed)
        for snap in g.history:
            for e in snap["events"]:
                print(f"An {snap['year']:>3} | {e}")
        o = g.outcome()
        print(f"\nRésultat : {o['label']} - {o['saved']:.0%} de la population sauvée, "
              f"{o['purges']} planète(s) détruite(s) ({o['hidden_survivors']:.0f} M de survivants cachés).")
        if a.gif:
            from .render import save_gif
            save_gif(g, a.gif)
            print(f"GIF écrit : {a.gif}")
    else:
        res = [play(a.bot, s).outcome() for s in range(a.games)]
        saved = [o["saved"] for o in res]
        labels = {}
        for o in res:
            labels[o["label"]] = labels.get(o["label"], 0) + 1
        print(f"{a.bot} sur {a.games} campagnes : population sauvée moyenne {statistics.mean(saved):.0%} "
              f"(médiane {statistics.median(saved):.0%})")
        for k, v in sorted(labels.items(), key=lambda kv: -kv[1]):
            print(f"  {k:<15} {v}")


if __name__ == "__main__":
    main()
