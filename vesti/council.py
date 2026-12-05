"""Conseils de siècle : tous les cent ans, le jeu s'arrête et on choisit une stratégie et une voie de recherche."""
from __future__ import annotations

STRATEGIES = {
    "shield": {"name": "Siècle du bouclier", "desc": "Défense +12 %, mais la recherche ralentit (-20 %).",
               "mods": {"defense_mult": 1.12, "research_mult": 0.8}},
    "lance": {"name": "Siècle de la lance", "desc": "Janus +20 % et -15 % de coût, mais vaisseaux fixes -10 %.",
              "mods": {"janus_power": 1.2, "janus_cost": 0.85, "ship_power": 0.9}},
    "science": {"name": "Siècle des savoirs", "desc": "Recherche +50 %, production -8 %.",
                "mods": {"research_mult": 1.5, "production": 0.92}},
    "war": {"name": "Économie de guerre", "desc": "Production +20 %, mais les ruches s'adaptent 30 % plus vite.",
            "mods": {"production": 1.2, "adapt": 1.3}},
    "watch": {"name": "Siècle de la vigilance", "desc": "Interceptions +40 %, évacuations +50 %, production -5 %.",
              "mods": {"intercept": 1.4, "evac_cap": 1.5, "production": 0.95}},
    "sacred": {"name": "Union sacrée", "desc": "Vaisseaux -20 % de coût, mais les Janus perdent 20 % de pilotes en plus.",
               "mods": {"ship_cost": 0.8, "janus_loss": 1.2}},
}
CENTURY_TURNS = 20


def offer(g) -> dict:
    """Prépare un conseil : trois stratégies et, tant qu'il reste des groupes, trois voies de recherche."""
    from .tech import PATH_GROUPS, TECHS
    idx = len(g.council_log) + (1 if g.pending_council else 0)
    ids = g._event_rng.sample(list(STRATEGIES), 3)
    techs = []
    if idx < len(PATH_GROUPS):
        techs = [t for t in TECHS.values() if t.group == PATH_GROUPS[idx]]
    return {"n": idx, "year": g.year,
            "strategies": [{"id": i, **{k: STRATEGIES[i][k] for k in ("name", "desc")}} for i in ids],
            "techs": [{"id": t.id, "name": t.name, "branch": t.branch, "desc": t.desc, "cost": t.cost} for t in techs]}


def apply(g, strategy: str | None, tech: str | None) -> str:
    c = g.pending_council
    ok_s = [s["id"] for s in c["strategies"]]
    strategy = strategy if strategy in ok_s else ok_s[0]
    ok_t = [t["id"] for t in c["techs"]]
    tech = tech if tech in ok_t else (ok_t[0] if ok_t else None)
    st = STRATEGIES[strategy]
    for k, v in st["mods"].items():
        g.timed.append({"key": k, "mult": v, "until": g.turn + CENTURY_TURNS})
    g.century = {"id": strategy, "name": st["name"], "until": g.turn + CENTURY_TURNS}
    g._recompute_mods()
    from .tech import TECHS
    msg = f"Conseil de l'an {g.year} : {st['name']}"
    if tech:
        g.revealed.add(tech)
        msg += f", voie « {TECHS[tech].name} »"
    g.council_log.append({"year": g.year, "strategy": st["name"], "tech": TECHS[tech].name if tech else None})
    g.pending_council = None
    g.log.append(msg + ".")
    g.chron("council", msg + ".")
    return msg
