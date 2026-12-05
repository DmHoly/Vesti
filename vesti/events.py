"""Événements procéduraux du mode saga : des crises et des choix qui arrivent pendant le temps qui passe."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .game import Game


@dataclass(frozen=True)
class Choice:
    id: str
    label: str
    desc: str
    style: str                       # "safe" ou "bold"
    apply: Callable[[Game], str]


@dataclass(frozen=True)
class EventDef:
    id: str
    title: str
    text: Callable[[Game], str]
    cond: Callable[[Game], bool]
    choices: tuple[Choice, ...]
    weight: float = 1.0


def _scale(g: Game) -> float:
    return 1 + g.turn / 60


def _alive(g: Game):
    return [s for s in g.systems.values() if s.status in ("ok", "contaminated")]


# ------------------------------------------------------------------ effets
def _artefact_study(g):
    if g._event_rng.random() < 0.7:
        pts = round(40 * _scale(g))
        g.add_research_points(pts)
        return f"L'étude livre ses secrets : +{pts} points de recherche." + g.reveal("ev_xenomap")
    s = g._event_rng.choice(_alive(g))
    s.status, s.status_age = "contaminated", 0
    s.pop *= 0.85
    return f"Le fragment se réveille. {s.name} est contaminé, la recherche n'avance pas."


def _artefact_isolate(g):
    pts = round(15 * _scale(g))
    g.add_research_points(pts)
    return f"Étudié sous confinement : +{pts} points de recherche, sans risque."


def _nothing(g):
    return "Rien ne change."


def _relats_grant(g):
    g.janus_ready += 4
    g.add_timed("production", 0.93, 10)
    return "Quatre pilotes rejoignent les Janus. La production baisse de 7 % pendant 10 manches." + g.reveal("ev_relatarts")


def _relats_refuse(g):
    g.add_timed("janus_power", 0.9, 8)
    if g._event_rng.random() < 0.4:
        lost = max(1, g.janus_ready // 4)
        g.janus_ready -= lost
        return f"Les Relats se retirent : {lost} Janus immobilisés, puissance des Janus -10 % pendant 8 manches."
    return "Les Relats grondent mais restent. Puissance des Janus -10 % pendant 8 manches."


def _refugees_welcome(g):
    s = min(_alive(g), key=lambda x: x.pop / max(x.pop0, 1))
    n = min(60.0, max(0.0, s.pop0 - s.pop))
    s.pop += n
    g.add_timed("production", 0.95, 5)
    return f"{n:.0f} M de réfugiés s'installent à {s.name}. Production -5 % pendant 5 manches." + g.reveal("ev_exiles")


def _refugees_refuse(g):
    g.hidden_survivors += 60
    return "Les convois sont refoulés. Personne n'en parlera."


def _consortium_accept(g):
    ships = int(g.budget * 3 / g.cost_ship)
    top = max(_alive(g), key=lambda x: x.pop)
    top.ships += ships
    g.add_timed("production", 0.85, 6)
    return f"{ships} vaisseaux sortent des chantiers à {top.name}. Production -15 % pendant 6 manches." + g.reveal("ev_partners")


def _consortium_decline(g):
    g.add_timed("production", 1.05, 4)
    return "Le consortium revoit sa copie : production +5 % pendant 4 manches."


def _sacrifice_accept(g):
    hives = sorted(g.in_flight(), key=lambda h: -g.estimate(h))
    if not hives:
        return "Plus rien à retarder : le volontaire reste en poste."
    h = hives[0]
    h.intercepted *= 0.4
    lost = min(g.janus_ready, 3)
    g.janus_ready -= lost
    return f"Un Vesti se sacrifie : la ruche en route vers {h.target} perd 60 % de sa force. {lost} Janus perdus."


def _mutiny_force(g):
    if g._event_rng.random() < 0.5:
        lost = max(1, int(g.janus_ready * 0.3))
        g.janus_ready -= lost
        return f"Les pilotes refusent : {lost} Janus mis hors service."
    return "Les pilotes obéissent, à contrecœur."


def _mutiny_rest(g):
    g.add_timed("janus_power", 0.85, 5)
    return "Les pilotes se reposent. Puissance des Janus -15 % pendant 5 manches."


def _code_exploit(g):
    pts = round(70 * _scale(g))
    g.add_research_points(pts)
    g.memory["adaptation"] = min(1.0, g.memory["adaptation"] + 0.1)
    return f"Le code est exploité : +{pts} points de recherche, mais les ruches s'adaptent un peu plus vite." + g.reveal("ev_counter")


def _code_archive(g):
    pts = round(30 * _scale(g))
    g.add_research_points(pts)
    return f"Le code est archivé : +{pts} points de recherche."


def _energy_ration(g):
    g.add_timed("production", 0.85, 3)
    return "Rationnement : production -15 % pendant 3 manches."


def _energy_force(g):
    if g._event_rng.random() < 0.4:
        s = g._event_rng.choice(_alive(g))
        s.pop *= 0.8
        return f"Le réseau lâche à {s.name} : 20 % de la population perdue."
    return "Les réacteurs tiennent. Rien à signaler."


def _hybrid_grant(g):
    g.add_timed("defense_mult", 1.1, 10)
    return "L'IA hybride gagne en autonomie : défense +10 % pendant 10 manches. L'alignement est moins sûr."


def _hero_accept(g):
    hives = sorted(g.in_flight(), key=lambda h: -g.estimate(h))
    if not hives:
        g.add_timed("janus_power", 1.1, 10)
        return "Le pilote forme les autres : puissance des Janus +10 % pendant 10 manches."
    h = hives[0]
    h.intercepted *= 0.5
    g.janus_ready = max(0, g.janus_ready - 2)
    return f"Le pilote saute seul vers la ruche de {h.target} et en brise la moitié. Deux Janus perdus."


def _hero_train(g):
    g.add_timed("janus_power", 1.1, 10)
    return "Le pilote forme les autres : puissance des Janus +10 % pendant 10 manches." + g.reveal("ev_academy")


EVENTS: tuple[EventDef, ...] = (
    EventDef("artefact", "Un fragment Zhol inerte", lambda g: "Une équipe a retrouvé un fragment Zhol dormant à la dérive. L'étudier pourrait coûter cher, ou rapporter gros.",
             lambda g: g.turn >= 6,
             (Choice("study", "L'étudier de près", "70 % : gros bonus de recherche. 30 % : un système est contaminé.", "bold", _artefact_study),
              Choice("isolate", "L'étudier sous confinement", "Petit bonus de recherche, sans risque.", "safe", _artefact_isolate),
              Choice("destroy", "Le détruire", "Rien ne se passe.", "safe", _nothing))),
    EventDef("relats", "Les Relats réclament plus d'autonomie", lambda g: "Sans leur culture, les Janus ne volent pas. Leurs représentants posent leurs conditions.",
             lambda g: g.turn >= 10,
             (Choice("grant", "Accorder", "+4 Janus tout de suite, production -7 % pendant 10 manches.", "safe", _relats_grant),
              Choice("refuse", "Refuser", "Puissance des Janus -10 % pendant 8 manches, et 40 % de risque d'en perdre un quart.", "bold", _relats_refuse))),
    EventDef("refugees", "Des convois demandent asile", lambda g: "Des civils fuient un système assimilé et frappent à la porte du vôtre.",
             lambda g: g.stats["fallen"] + g.purges > 0 or g.turn >= 60,
             (Choice("welcome", "Les accueillir", "Environ 60 M de population de plus, production -5 % pendant 5 manches.", "safe", _refugees_welcome),
              Choice("refuse", "Refuser", "Aucun effet immédiat. Mais 60 M de survivants de plus que personne ne verra.", "bold", _refugees_refuse))),
    EventDef("consortium", "Un consortium industriel propose un chantier géant", lambda g: "Il livrerait tout de suite l'équivalent de trois manches de production en vaisseaux, contre une part de votre économie.",
             lambda g: g.turn >= 8,
             (Choice("accept", "Accepter", "Environ 3 manches de production en vaisseaux maintenant, production -15 % pendant 6 manches.", "bold", _consortium_accept),
              Choice("decline", "Décliner", "Production +5 % pendant 4 manches.", "safe", _consortium_decline))),
    EventDef("sacrifice", "Un Vesti propose de se sacrifier", lambda g: "Une ruche très forte approche. Un volontaire pense pouvoir la ralentir, au prix de sa vie et de quelques Janus.",
             lambda g: any(g.estimate(h) >= 150 for h in g.in_flight()),
             (Choice("accept", "Accepter", "La ruche la plus forte perd 60 % de sa force. 3 Janus perdus.", "bold", _sacrifice_accept),
              Choice("refuse", "Refuser", "Personne ne meurt.", "safe", _nothing)), 1.6),
    EventDef("mutiny", "Des pilotes refusent de sauter", lambda g: "Les dernières missions ont laissé des traces. Une partie des pilotes demande à ne plus voler.",
             lambda g: g.janus_ready >= 8,
             (Choice("force", "Exiger l'obéissance", "50 % : 30 % des Janus mis hors service. Sinon rien.", "bold", _mutiny_force),
              Choice("rest", "Accorder du repos", "Puissance des Janus -15 % pendant 5 manches.", "safe", _mutiny_rest)), 1.2),
    EventDef("code", "Une ruche capturée livre son code", lambda g: "Une ruche immobilisée se laisse lire. Il y a beaucoup à apprendre, et les Zhol apprendront peut-être aussi.",
             lambda g: g.turn >= 40,
             (Choice("exploit", "L'exploiter à fond", "Gros bonus de recherche, mais les ruches s'adaptent plus vite.", "bold", _code_exploit),
              Choice("archive", "L'archiver prudemment", "Bonus de recherche modéré.", "safe", _code_archive))),
    EventDef("energy", "Crise énergétique", lambda g: "Une série de pannes menace l'approvisionnement des chantiers.",
             lambda g: g.turn >= 12,
             (Choice("ration", "Rationner", "Production -15 % pendant 3 manches.", "safe", _energy_ration),
              Choice("force", "Forcer les réacteurs", "40 % : un système perd 20 % de sa population. Sinon rien.", "bold", _energy_force))),
    EventDef("hybrid", "Une IA hybride demande plus d'autonomie", lambda g: "Les hybrides sont efficaces, mais ils demandent à décider seuls.",
             lambda g: g.hybrids,
             (Choice("grant", "Accorder", "Défense +10 % pendant 10 manches. L'alignement est moins sûr.", "bold", _hybrid_grant),
              Choice("refuse", "Refuser", "Rien ne change.", "safe", _nothing)), 1.5),
    EventDef("hero", "Un pilote légendaire se porte volontaire", lambda g: "Le meilleur pilote de sa génération propose une mission que personne d'autre n'oserait.",
             lambda g: g.turn >= 30 and g.janus_ready >= 3,
             (Choice("mission", "Le laisser partir", "Brise la moitié de la ruche la plus forte (si une approche), 2 Janus perdus.", "bold", _hero_accept),
              Choice("train", "Lui faire former les autres", "Puissance des Janus +10 % pendant 10 manches.", "safe", _hero_train))),
)
BY_ID = {e.id: e for e in EVENTS}


def pick_event(g: Game) -> EventDef | None:
    if not _alive(g):
        return None
    ok = [e for e in EVENTS if e.cond(g) and e.id not in g.recent_events]
    if not ok:
        return None
    return g._event_rng.choices(ok, weights=[e.weight for e in ok])[0]


# étiquette de synergie apportée (pour dix manches) par certains choix
EV_TAGS = {("artefact", "study"): "SAV", ("artefact", "isolate"): "VIG", ("relats", "grant"): "LAN",
           ("refugees", "welcome"): "ECO", ("consortium", "accept"): "ECO", ("sacrifice", "accept"): "LAN",
           ("code", "exploit"): "SAV", ("code", "archive"): "VIG", ("energy", "force"): "ECO",
           ("hybrid", "grant"): "DEF", ("hero", "mission"): "LAN", ("hero", "train"): "DEF",
           ("mutiny", "rest"): "VIG", ("energy", "ration"): "DEF"}
