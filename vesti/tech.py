"""Arbre technologique du mode saga."""
from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass, field

BRANCHES = {
    "DEF": "Défense",
    "JAN": "Janus et Relats",
    "SAV": "Savoir Zhol",
    "SOC": "Société et logistique",
}

# effets multiplicatifs / additifs appliqués par Game._recompute_mods
MULT = {"production", "ship_cost", "ship_power", "janus_cost", "janus_power", "defense_mult", "evac_cap",
        "intercept", "janus_loss", "liberate", "research_mult", "adapt", "fleet_speed", "ship_loss"}
ADD = {"fog", "janus_delay", "purge_saved"}


@dataclass(frozen=True)
class Tech:
    id: str
    name: str
    branch: str
    tier: int
    cost: int
    requires: tuple = ()
    effects: dict = field(default_factory=dict)
    unlocks: tuple = ()
    desc: str = ""
    hidden: bool = False     # n'apparaît dans l'arbre que si un conseil ou un événement la révèle
    group: str = ""          # groupe de choix exclusif (voies) ou origine (événement)


def _t(*a, **k) -> Tech:
    return Tech(*a, **k)


TECHS: dict[str, Tech] = {t.id: t for t in [
    # ---- Défense
    _t("def_orbital", "Batteries orbitales", "DEF", 1, 30, (), {"ship_power": 1.15},
       desc="Les vaisseaux de défense frappent plus fort depuis l'orbite."),
    _t("def_shipyards", "Chantiers navals", "DEF", 1, 30, (), {"ship_cost": 0.85},
       desc="Un vaisseau coûte 15 % de moins."),
    _t("def_blockade", "Doctrine du blocus", "DEF", 2, 60, ("def_orbital",), {"defense_mult": 1.1},
       desc="Aucune matière Zhol ne doit passer au sol : défense globale +10 %."),
    _t("def_fortress", "Systèmes fortifiés", "DEF", 3, 110, ("def_blockade", "def_shipyards"), {"ship_power": 1.2},
       desc="Fortifications permanentes : vaisseaux +20 %."),
    _t("def_antimatter", "Antimatière tactique", "DEF", 4, 180, ("def_fortress",), {"defense_mult": 1.15},
       desc="Armes à antimatière embarquées : défense globale +15 %."),
    # ---- Janus et Relats
    _t("jan_relats", "Pacte avec les Relats", "JAN", 1, 40, (), {"janus_cost": 0.85},
       desc="Sans la culture Relat, pas de pilotage. Un Janus coûte 15 % de moins."),
    _t("jan_synch", "Maturation accélérée", "JAN", 2, 70, ("jan_relats",), {"janus_delay": -1},
       desc="Les Janus sont opérationnels une manche plus tôt."),
    _t("jan_pilots", "Pilotes aguerris", "JAN", 2, 70, ("jan_relats",), {"janus_power": 1.2},
       desc="Des pilotes éprouvés : Janus +20 %."),
    _t("jan_bastion", "Bastion temporel", "JAN", 3, 120, ("jan_pilots",), {"janus_loss": 0.6},
       desc="Les pilotes sont préservés entre les missions : pertes de Janus -40 %."),
    _t("jan_collective", "Saut PRL collectif", "JAN", 4, 200, ("jan_synch", "jan_pilots"),
       {"janus_power": 1.3, "intercept": 1.5},
       desc="Les pilotes sautent ensemble : Janus +30 % et interceptions +50 %."),
    # ---- Savoir Zhol
    _t("sav_obs", "Observation longue portée", "SAV", 1, 30, (), {"fog": 1}, ("auto_intercept",),
       desc="On voit les ruches plus tôt et plus clairement. Débloque l'interception automatique."),
    _t("sav_hives", "Étude des ruches", "SAV", 2, 70, ("sav_obs",), {"adapt": 0.7},
       desc="On comprend comment elles s'adaptent : elles apprennent 30 % plus lentement."),
    _t("sav_code", "Code viral", "SAV", 3, 120, ("sav_hives",), {"fog": 1},
       desc="Le phénomène mute dans son propre code. Estimations plus fiables."),
    _t("sav_intel", "Intelligence plurielle", "SAV", 4, 190, ("sav_code",), {"fog": 1},
       desc="Les Zhol sont intelligents, mais pas unifiés. Estimations nettes."),
    _t("sav_capture", "Capture et modification", "SAV", 4, 200, ("sav_code",), {"liberate": 0.7},
       desc="Étudier une ruche vivante : libérer un système demande 30 % de Janus en moins."),
    _t("sav_hybrid", "Programme d'hybridation", "SAV", 5, 320, ("sav_intel", "jan_collective"),
       {"hybrids": True},
       desc="IA, Zhol et Janus hybridés. Défense x1,5, mais l'alignement n'est pas garanti."),
    # ---- Société et logistique
    _t("soc_industry1", "Industrie d'urgence", "SOC", 1, 30, (), {"production": 1.15},
       desc="Production +15 %."),
    _t("soc_logistics", "Logistique interstellaire", "SOC", 2, 60, ("soc_industry1",),
       {"evac_cap": 1.5}, ("auto_evacuate",),
       desc="Convois d'évacuation +50 %. Débloque l'évacuation automatique."),
    _t("soc_doctrine", "Doctrine conditionnelle", "SOC", 2, 60, ("soc_industry1",), {}, ("rules",),
       desc="Des états-majors qui savent réagir. Débloque les règles « si… alors… »."),
    _t("soc_industry2", "Automatisation", "SOC", 3, 110, ("soc_industry1",), {"production": 1.2},
       desc="Production +20 %."),
    _t("soc_travel", "Voyage commun", "SOC", 3, 110, ("soc_logistics",), {}, ("common_travel",),
       desc="Les vaisseaux orbitaux peuvent enfin quitter leur monde : on peut tout déplacer, à la vitesse des flottes conventionnelles."),
    _t("soc_wake", "Sillages optimisés", "SOC", 4, 150, ("soc_travel",), {"fleet_speed": 1.5},
       desc="Les flottes conventionnelles voyagent 50 % plus vite."),
    _t("soc_arche", "Arches", "SOC", 3, 120, ("soc_logistics",), {"purge_saved": 0.3},
       desc="Quand on détruit une planète, 30 % des survivants sont évacués en secret."),
    _t("soc_colony1", "Essaimage", "SOC", 3, 100, ("soc_logistics",), {"colonize_every": 12},
       desc="Une nouvelle colonie est fondée toutes les 12 manches (60 ans)."),
    _t("soc_industry3", "Économie de guerre", "SOC", 4, 190, ("soc_industry2",), {"production": 1.25},
       desc="Production +25 %."),
    _t("soc_colony2", "Essaimage de masse", "SOC", 4, 200, ("soc_colony1", "soc_industry2"), {"colonize_every": 6},
       desc="Une colonie toutes les 6 manches (30 ans)."),
]}

FEATURES = {
    "auto_intercept": "Interception automatique",
    "auto_evacuate": "Évacuation automatique",
    "rules": "Règles « si… alors… »",
    "common_travel": "Déplacement des flottes orbitales",
}


def describe(t: Tech) -> str:
    return t.desc


def _h(id, name, branch, tier, cost, effects, desc, group):
    return Tech(id, name, branch, tier, cost, (), effects, (), desc, True, group)


# Technologies cachées. Les « voies » sont proposées par groupes de trois aux conseils : on en choisit une,
# les deux autres ne seront jamais disponibles dans cette partie. Les « fruits » viennent des événements.
HIDDEN = [
    _h("path_bastions", "Cités-bastions", "DEF", 1, 45, {"defense_mult": 1.08, "ship_cost": 0.95}, "Les villes sont pensées comme des forteresses : défense +8 %, vaisseaux -5 %.", "V1"),
    _h("path_aces", "Escadrons d'élite", "JAN", 1, 45, {"janus_power": 1.1, "janus_cost": 0.92}, "Les meilleurs pilotes forment des escadrons : Janus +10 % et -8 % de coût.", "V1"),
    _h("path_archives", "Archives ouvertes", "SAV", 1, 45, {"research_mult": 1.15}, "Tout le savoir circule : recherche +15 %.", "V1"),
    _h("path_chain", "Chaînes de montage", "SOC", 2, 80, {"production": 1.1, "ship_cost": 0.92}, "Production +10 %, vaisseaux -8 %.", "V2"),
    _h("path_net", "Réseau de veille", "SAV", 2, 80, {"fog": 1, "intercept": 1.25}, "Des sentinelles partout : estimations plus fiables, interceptions +25 %.", "V2"),
    _h("path_relay", "Relais PRL", "JAN", 2, 80, {"janus_delay": -1, "janus_loss": 0.85}, "Les Janus sont prêts plus vite et perdent moins de pilotes.", "V2"),
    _h("path_swarm", "Contre-essaim", "DEF", 3, 120, {"ship_power": 1.25}, "Des tactiques taillées contre les essaims : vaisseaux +25 %.", "V3"),
    _h("path_hunt", "Chasseurs de ruches", "JAN", 3, 120, {"janus_power": 1.2, "intercept": 1.2}, "Janus +20 %, interceptions +20 %.", "V3"),
    _h("path_xeno", "Xénobiologie", "SAV", 3, 120, {"adapt": 0.7}, "On comprend comment les ruches apprennent : adaptation -30 %.", "V3"),
    _h("path_rings", "Anneaux orbitaux", "DEF", 4, 170, {"defense_mult": 1.15}, "Défense globale +15 %.", "V4"),
    _h("path_clones", "Cuves de pilotes", "JAN", 4, 170, {"janus_cost": 0.8, "janus_loss": 0.8}, "Janus -20 % de coût, pertes -20 %. Les Relats n'aiment pas ça.", "V4"),
    _h("path_diaspora", "Diaspora", "SOC", 4, 170, {"evac_cap": 1.5, "purge_saved": 0.2}, "Évacuations +50 %, 20 % des survivants sauvés en secret.", "V4"),
    _h("path_ai", "IA de coordination", "SAV", 5, 230, {"research_mult": 1.25, "defense_mult": 1.05}, "Recherche +25 %, défense +5 %.", "V5"),
    _h("path_forge", "Forges stellaires", "SOC", 5, 230, {"production": 1.2}, "Production +20 %.", "V5"),
    _h("path_veil", "Voile antimatière", "DEF", 5, 230, {"ship_power": 1.2, "defense_mult": 1.05}, "Vaisseaux +20 %, défense +5 %.", "V5"),
    _h("path_inverse", "Esprit de ruche inversé", "SAV", 5, 280, {"liberate": 0.6, "adapt": 0.8}, "Libérer un système coûte 40 % de Janus en moins.", "V6"),
    _h("path_titans", "Titans Janus", "JAN", 5, 280, {"janus_power": 1.35}, "Janus +35 %.", "V6"),
    _h("path_citadel", "Citadelle mondiale", "DEF", 5, 280, {"defense_mult": 1.2}, "Défense globale +20 %.", "V6"),
    # ---- fruits d'événements
    _h("ev_xenomap", "Cartographie Zhol", "SAV", 2, 60, {"adapt": 0.75, "fog": 1}, "Né d'un fragment étudié : les ruches s'adaptent moins vite, estimations plus fiables.", "event"),
    _h("ev_counter", "Contre-code", "SAV", 3, 90, {"ship_power": 1.12, "intercept": 1.25}, "Né d'un code capturé : vaisseaux +12 %, interceptions +25 %.", "event"),
    _h("ev_relatarts", "Arts Relats", "JAN", 2, 60, {"janus_power": 1.15, "janus_loss": 0.85}, "Les Relats partagent leurs traditions : Janus +15 %, pertes -15 %.", "event"),
    _h("ev_academy", "Académie du héros", "JAN", 3, 90, {"janus_cost": 0.9, "janus_power": 1.1}, "Un pilote de légende forme la suite : Janus -10 % de coût, +10 % de puissance.", "event"),
    _h("ev_partners", "Chantiers partenaires", "SOC", 2, 60, {"production": 1.12}, "Le consortium s'installe : production +12 %.", "event"),
    _h("ev_exiles", "Savoirs des réfugiés", "SOC", 2, 60, {"research_mult": 1.15, "evac_cap": 1.2}, "Les réfugiés apportent leurs savoirs : recherche +15 %, évacuations +20 %.", "event"),
]
TECHS.update({t.id: t for t in HIDDEN})
PATH_GROUPS = ["V1", "V2", "V3", "V4", "V5", "V6"]

# Chaque technologie coûte autant de points de recherche que son palier : on n'en débloque qu'une partie.
# Pour que ce choix pèse, les bonus sont amplifiés (et les pourcentages des descriptions suivent).
AMPLIFY = 1.7
AMPLIFIED = {"production", "ship_cost", "ship_power", "janus_cost", "janus_power", "defense_mult", "intercept",
             "janus_loss", "liberate", "research_mult", "adapt"}


def _amplify(t: Tech) -> Tech:
    eff, rep = {}, {}
    for k, v in t.effects.items():
        if k in AMPLIFIED and v != 1:
            nv = round(v ** AMPLIFY, 2)
            eff[k] = nv
            rep[str(round(abs(v - 1) * 100))] = str(round(abs(nv - 1) * 100))
        else:
            eff[k] = v
    desc = re.sub(r"(\d+) %", lambda m: (rep.get(m.group(1), m.group(1))) + " %", t.desc) if rep else t.desc
    return dataclasses.replace(t, effects=eff, desc=desc)


for _id, _t_ in list(TECHS.items()):
    TECHS[_id] = _amplify(_t_)


def points_cost(t: Tech) -> int:
    return max(1, t.tier)


_EFFECT_TEXT = {
    "production": lambda v: f"production {v - 1:+.0%}".replace("+", "+").replace("%", " %"),
    "ship_cost": lambda v: f"coût des vaisseaux {v - 1:+.0%}".replace("%", " %"),
    "ship_power": lambda v: f"puissance des vaisseaux {v - 1:+.0%}".replace("%", " %"),
    "janus_cost": lambda v: f"coût des Janus {v - 1:+.0%}".replace("%", " %"),
    "janus_power": lambda v: f"puissance des Janus {v - 1:+.0%}".replace("%", " %"),
    "defense_mult": lambda v: f"défense globale {v - 1:+.0%}".replace("%", " %"),
    "evac_cap": lambda v: f"évacuations {v - 1:+.0%}".replace("%", " %"),
    "intercept": lambda v: f"interceptions {v - 1:+.0%}".replace("%", " %"),
    "janus_loss": lambda v: f"pertes de Janus {v - 1:+.0%}".replace("%", " %"),
    "liberate": lambda v: f"Janus nécessaires pour libérer {v - 1:+.0%}".replace("%", " %"),
    "adapt": lambda v: f"adaptation des ruches {v - 1:+.0%}".replace("%", " %"),
    "fleet_speed": lambda v: f"flottes conventionnelles {v - 1:+.0%} plus rapides".replace("%", " %"),
    "fog": lambda v: "estimations plus fiables",
    "janus_delay": lambda v: f"Janus prêts {int(-v)} manche plus tôt",
    "purge_saved": lambda v: f"{v:.0%} des survivants évacués quand on détruit une planète".replace("%", " %"),
    "colonize_every": lambda v: f"une colonie toutes les {int(v)} manches",
    "hybrids": lambda v: "hybrides opérationnels",
}


def effect_text(t: Tech) -> str:
    return ", ".join(_EFFECT_TEXT[k](v) for k, v in t.effects.items() if k in _EFFECT_TEXT)
