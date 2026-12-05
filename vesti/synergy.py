"""Synergies : ce que demande chaque âge, et dans quelle mesure tes choix y répondent.

Aucun choix n'est mauvais en soi. Chaque âge a un profil de menace (un besoin principal et un besoin
secondaire, tirés au sort à chaque partie) ; ta posture, ta stratégie de siècle, tes technologies et tes
événements apportent des « étiquettes ». Plus elles couvrent les besoins de l'âge en cours, plus la
défense est efficace. Le même choix, au mauvais moment, ne sert presque à rien.
"""
from __future__ import annotations

import random

TAGS = {"DEF": "Défense", "LAN": "Lance", "SAV": "Savoir", "ECO": "Industrie", "VIG": "Vigilance"}
TAG_COLORS = {"DEF": "#5aa0e8", "LAN": "#e8c35a", "SAV": "#b07ae8", "ECO": "#f0aa3c", "VIG": "#58c48c"}

# ce que font les ruches quand tel besoin domine
NEED_TEXT = {
    "DEF": "Des essaims massifs viennent s'écraser contre les blocus : il faut des défenses solides partout.",
    "LAN": "Les ruches sont nombreuses et dispersées : seules les frappes mobiles des Janus les atteignent.",
    "SAV": "Les ruches mutent vite : celui qui les comprend garde une longueur d'avance.",
    "ECO": "La guerre d'usure domine : tout dépend de ce que tes chantiers peuvent remplacer.",
    "VIG": "Elles frappent par surprise et par infiltration : il faut voir venir et réagir vite.",
}

# par âge : (besoins principaux possibles, besoins secondaires possibles)
AGE_POOLS = [
    (["SAV", "VIG"], ["ECO", "DEF"]),
    (["DEF", "ECO"], ["VIG", "LAN"]),
    (["LAN", "DEF"], ["SAV", "VIG"]),
    (["LAN", "SAV"], ["DEF", "ECO"]),
]

# vitesse de réorganisation quand on change de posture en cours d'âge (manches sans effet)
POSTURE_DELAY = 2
W_PURE, W_HYBRID, W_STRATEGY, W_PATH, W_BASE, W_BOOST = 1.0, 0.65, 0.75, 0.3, 0.05, 0.25
BASE_CAP = 0.15
SECONDARY = 0.6

POSTURES = {
    "bastion": {"mobile": 10, "name": "Bastion", "tags": ["DEF"], "desc": "Chaque monde se barricade.",
                "budget": (60, 10, 30), "fortify": "frontier", "garrison": 5},
    "lance": {"mobile": 20, "name": "Lance", "tags": ["LAN"], "desc": "Peu de murs, beaucoup de Janus.",
              "budget": (25, 50, 25), "fortify": "threat", "garrison": 2},
    "cabinet": {"mobile": 25, "name": "Cabinet", "tags": ["SAV"], "desc": "On parie sur la compréhension de l'ennemi.",
                "budget": (30, 10, 60), "fortify": "balanced", "garrison": 3},
    "arsenal": {"mobile": 30, "name": "Arsenal", "tags": ["ECO"], "desc": "Les chantiers tournent à plein.",
                "budget": (60, 20, 20), "fortify": "frontier", "garrison": 3},
    "sentinelle": {"mobile": 45, "name": "Sentinelle", "tags": ["VIG"], "desc": "Voir tôt, répondre vite.",
                   "budget": (45, 25, 30), "fortify": "threat", "garrison": 3},
    "citadelle": {"mobile": 35, "name": "Citadelle mobile", "tags": ["DEF", "LAN"], "desc": "Des murs et une réserve de Janus.",
                  "budget": (45, 30, 25), "fortify": "threat", "garrison": 4},
    "veille": {"mobile": 40, "name": "Veille savante", "tags": ["VIG", "SAV"], "desc": "Observer pour comprendre.",
               "budget": (35, 15, 50), "fortify": "threat", "garrison": 3},
    "complexe": {"mobile": 20, "name": "Complexe industriel", "tags": ["DEF", "ECO"], "desc": "Des chantiers qui bâtissent des murs.",
                 "budget": (60, 15, 25), "fortify": "frontier", "garrison": 4},
    "razzia": {"mobile": 45, "name": "Razzia", "tags": ["LAN", "ECO"], "desc": "Des Janus produits en série.",
               "budget": (35, 40, 25), "fortify": "threat", "garrison": 2},
    "observatoire": {"mobile": 30, "name": "Observatoire industriel", "tags": ["SAV", "ECO"], "desc": "La recherche a des moyens.",
                     "budget": (40, 15, 45), "fortify": "balanced", "garrison": 3},
}

BRANCH_TAG = {"DEF": "DEF", "JAN": "LAN", "SAV": "SAV", "SOC": "ECO"}
TECH_TAG = {
    "path_bastions": "DEF", "path_aces": "LAN", "path_archives": "SAV",
    "path_chain": "ECO", "path_net": "VIG", "path_relay": "LAN",
    "path_swarm": "DEF", "path_hunt": "LAN", "path_xeno": "SAV",
    "path_rings": "DEF", "path_clones": "LAN", "path_diaspora": "VIG",
    "path_ai": "SAV", "path_forge": "ECO", "path_veil": "DEF",
    "path_inverse": "SAV", "path_titans": "LAN", "path_citadel": "DEF",
    "ev_xenomap": "SAV", "ev_counter": "VIG", "ev_relatarts": "LAN",
    "ev_academy": "LAN", "ev_partners": "ECO", "ev_exiles": "ECO",
}


def make_needs(seed: int) -> list[dict]:
    rng = random.Random(seed * 131 + 17)
    out = []
    for prim, sec in AGE_POOLS:
        p = rng.choice(prim)
        s = rng.choice([x for x in sec if x != p])
        out.append({"primary": p, "secondary": s})
    return out


def age_index(g) -> int:
    from .model import ERAS
    i = 0
    for k, (start, _n) in enumerate(ERAS):
        if g.year >= start:
            i = k
    return i


def weights(g) -> dict[str, dict[str, float]]:
    """Origine de chaque étiquette : {étiquette: {source: poids}}."""
    from .tech import TECHS
    w: dict[str, dict[str, float]] = {t: {} for t in TAGS}
    pid = g.posture if g.posture and g.turn >= g.posture_at else None
    if pid:
        p = POSTURES[pid]
        wt = W_PURE if len(p["tags"]) == 1 else W_HYBRID
        for t in p["tags"]:
            w[t]["posture"] = wt
    if g.century and g.century["until"] > g.turn and g.century.get("tag"):
        w[g.century["tag"]]["strategy"] = W_STRATEGY
    for tid in g.techs:
        if tid in TECH_TAG:
            t = TECH_TAG[tid]
            w[t]["voies"] = w[t].get("voies", 0) + W_PATH
        elif not TECHS[tid].hidden:
            t = BRANCH_TAG[TECHS[tid].branch]
            w[t]["base"] = min(BASE_CAP, w[t].get("base", 0) + W_BASE)
    for b in g.tag_boosts:
        if b["until"] > g.turn:
            w[b["tag"]]["événement"] = w[b["tag"]].get("événement", 0) + W_BOOST
    return w


def coverage(g) -> dict[str, float]:
    return {t: min(1.0, sum(src.values())) for t, src in weights(g).items()}


def alignment(g) -> float:
    need = g.needs[age_index(g)]
    cov = coverage(g)
    return (cov[need["primary"]] + SECONDARY * cov[need["secondary"]]) / (1 + SECONDARY)


def hint_level(g) -> int:
    """Ce que le joueur sait des ruches : 0 rien, 1 besoin principal de l'âge, 2 + secondaire, 3 + âge suivant."""
    return g.research_level


def age_index_at(g, turn: int) -> int:
    from .model import ERAS, TURN_YEARS
    year = turn * TURN_YEARS
    i = 0
    for k, (start, _n) in enumerate(ERAS):
        if year >= start:
            i = k
    return i
