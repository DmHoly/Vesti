"""Conseils de siècle : tous les cent ans, le jeu s'arrête et on choisit une stratégie et une voie de recherche."""
from __future__ import annotations

STRATEGIES = {
    "shield": {"tag": "DEF", "name": "Siècle du bouclier", "desc": "Défense +12 %, mais la recherche ralentit (-20 %).",
               "mods": {"defense_mult": 1.12, "research_mult": 0.8}},
    "lance": {"tag": "LAN", "name": "Siècle de la lance", "desc": "Janus +20 % et -15 % de coût, mais vaisseaux fixes -10 %.",
              "mods": {"janus_power": 1.2, "janus_cost": 0.85, "ship_power": 0.9}},
    "science": {"tag": "SAV", "name": "Siècle des savoirs", "desc": "Recherche +50 %, production -8 %.",
                "mods": {"research_mult": 1.5, "production": 0.92}},
    "war": {"tag": "ECO", "name": "Économie de guerre", "desc": "Production +20 %, mais les ruches s'adaptent 30 % plus vite.",
            "mods": {"production": 1.2, "adapt": 1.3}},
    "watch": {"tag": "VIG", "name": "Siècle de la vigilance", "desc": "Interceptions +40 %, évacuations +50 %, production -5 %.",
              "mods": {"intercept": 1.4, "evac_cap": 1.5, "production": 0.95}},
    "sacred": {"tag": "ECO", "name": "Union sacrée", "desc": "Vaisseaux -20 % de coût, mais les Janus perdent 20 % de pilotes en plus.",
               "mods": {"ship_cost": 0.8, "janus_loss": 1.2}},
    "walls": {"tag": "DEF", "name": "Siècle des murailles", "desc": "Vaisseaux +20 % de puissance, mais production -10 %.",
              "mods": {"ship_power": 1.2, "production": 0.9}},
    "raid": {"tag": "LAN", "name": "Siècle des raids", "desc": "Interceptions +50 % et Janus +10 %, mais évacuations -30 %.",
             "mods": {"intercept": 1.5, "janus_power": 1.1, "evac_cap": 0.7}},
    "patrol": {"tag": "VIG", "name": "Siècle des patrouilles", "desc": "Interceptions +30 %, pertes de Janus -10 %, recherche -5 %.",
               "mods": {"intercept": 1.3, "janus_loss": 0.9, "research_mult": 0.95}},
}
CENTURY_TURNS = 20


def offer(g) -> dict:
    """Quatre stratégies (dont au moins une qui répond au besoin principal et une au secondaire de l'âge
    à mi-chemin du siècle) et, tant qu'il reste des groupes, trois voies de recherche."""
    from .tech import PATH_GROUPS, TECHS
    from .synergy import TECH_TAG, age_index_at
    idx = len(g.council_log) + (1 if g.pending_council else 0)
    need = g.needs[age_index_at(g, g.turn + CENTURY_TURNS // 2)]
    rng = g._event_rng
    ids: list[str] = []
    for tag in (need["primary"], need["secondary"]):
        pool = [i for i, v in STRATEGIES.items() if v["tag"] == tag and i not in ids]
        if pool:
            ids.append(rng.choice(pool))
    rest = [i for i in STRATEGIES if i not in ids]
    rng.shuffle(rest)
    ids = (ids + rest)[:4]
    rng.shuffle(ids)
    techs = []
    if idx < len(PATH_GROUPS):
        techs = [t for t in TECHS.values() if t.group == PATH_GROUPS[idx]]
    return {"n": idx, "year": g.year,
            "strategies": [{"id": i, "tag": STRATEGIES[i]["tag"], "name": STRATEGIES[i]["name"], "desc": STRATEGIES[i]["desc"],
                            "mods": STRATEGIES[i]["mods"]} for i in ids],
            "techs": [{"id": t.id, "name": t.name, "branch": t.branch, "tag": TECH_TAG[t.id], "desc": t.desc, "cost": t.cost, "fx": t.effects} for t in techs]}


def apply(g, strategy: str | None, tech: str | None) -> str:
    c = g.pending_council
    ok_s = [s["id"] for s in c["strategies"]]
    strategy = strategy if strategy in ok_s else ok_s[0]
    ok_t = [t["id"] for t in c["techs"]]
    tech = tech if tech in ok_t else (ok_t[0] if ok_t else None)
    st = STRATEGIES[strategy]
    for k, v in st["mods"].items():
        g.timed.append({"key": k, "mult": v, "until": g.turn + CENTURY_TURNS})
    g.century = {"id": strategy, "name": st["name"], "tag": st["tag"], "until": g.turn + CENTURY_TURNS}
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
