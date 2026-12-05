"""Données statiques et structures du jeu.

Les noms de systèmes viennent de l'univers de Kelora. Toutes les valeurs
(populations, flottes, forces des ruches) sont des paramètres de jeu, pas du canon.
"""
from __future__ import annotations

from dataclasses import dataclass, field

TURN_YEARS = 5          # une manche = 5 ans
CAMPAIGN_TURNS = 40     # 200 ans
CANVAS = (960, 540)

# La carte est une bulle de 100 années-lumière de diamètre. Une flotte Relat parcourt 1 AL par an.
PX_PER_AL = 5.0
CENTER = (480.0, 270.0)
BUBBLE_R_AL = 50.0
ZONES = (("coeur", 0.0, 17.0), ("couronne", 17.0, 34.0), ("confins", 34.0, 50.0))
ZONE_NAMES = {"coeur": "Cœur", "couronne": "Couronne", "confins": "Confins"}


def radius_al(pos) -> float:
    return ((pos[0] - CENTER[0]) ** 2 + (pos[1] - CENTER[1]) ** 2) ** 0.5 / PX_PER_AL


def zone_of(pos) -> str:
    r = radius_al(pos)
    return "coeur" if r < 17 else "couronne" if r < 34 else "confins"

# nom: (x, y, population en millions, vaisseaux de défense)
SYSTEMS: dict[str, tuple[int, int, int, int]] = {
    "Anselm": (480, 270, 900, 36),
    "Archive": (360, 170, 700, 30),
    "Aevalis": (600, 160, 600, 26),
    "Rivage": (240, 300, 500, 22),
    "Silex": (700, 300, 450, 20),
    "Eridani": (480, 400, 650, 26),
    "Twin Heart": (330, 430, 400, 18),
    "Mycelium": (640, 440, 350, 16),
    "Glacial": (150, 170, 300, 12),
    "Ocean": (810, 190, 400, 14),
    "Fertile": (850, 380, 500, 16),
    "Vegetal": (130, 400, 350, 12),
}

EDGES = [
    ("Anselm", "Archive"), ("Anselm", "Aevalis"), ("Anselm", "Rivage"),
    ("Anselm", "Silex"), ("Anselm", "Eridani"), ("Archive", "Glacial"),
    ("Archive", "Aevalis"), ("Archive", "Rivage"), ("Aevalis", "Ocean"),
    ("Silex", "Ocean"), ("Silex", "Fertile"), ("Silex", "Mycelium"),
    ("Eridani", "Twin Heart"), ("Eridani", "Mycelium"), ("Rivage", "Vegetal"),
    ("Rivage", "Twin Heart"), ("Fertile", "Mycelium"), ("Twin Heart", "Vegetal"),
]

# Coûts (en points de production)
COST_SHIP = 1.0
COST_JANUS = 12.0
COST_EVAC_PER_M = 0.05
JANUS_DELAY = 3            # manches avant qu'un Janus soit opérationnel
JANUS_POWER = 12.0         # un Janus pèse autant que 12 vaisseaux
PRODUCTION_PER_M = 0.004
RESEARCH_LEVELS = (30, 90, 180)  # seuils : civilisation -> essaim -> virus -> intelligence
HYBRID_MULT = 1.5

RESEARCH_NAMES = [
    "Une civilisation extraterrestre ?",
    "Un essaim ?",
    "Un virus technologique",
    "Une intelligence plurielle",
]


@dataclass
class System:
    name: str
    pos: tuple[int, int]
    pop: float
    pop0: float
    ships: int
    status: str = "ok"      # ok | contaminated | fallen | destroyed
    status_age: int = 0
    pending_hive: int | None = None
    kind: str = ""   # ruche qui tient un système tombé


@dataclass
class Hive:
    id: int
    target: str
    spawn_turn: int
    arrival_turn: int
    spawn_pos: tuple[float, float]
    strength: float
    traits: dict[str, float]
    noise: float
    intercepted: float = 1.0   # multiplicateur de force après interceptions
    held: str | None = None    # système qu'elle tient actuellement
    held_turns: int = 0
    kind: str = "essaim"       # éclaireur | essaim | mère
    origin: str | None = None  # monde tombé d'où part ce raid (base zhol)


@dataclass
class Fleet:
    """Flotte conventionnelle (Relats) : lente, mais elle se déplace d'un système à l'autre."""
    id: int
    ships: int
    at: str | None            # système où elle stationne, None en transit
    src: str = ""
    dst: str = ""
    depart: int = 0
    arrive: int = 0


@dataclass
class Turn:
    """Ce que le joueur (ou un bot) décide pour une manche."""
    fortify: dict[str, int] = field(default_factory=dict)
    janus: int = 0
    research: float = 0.0
    evacuate: list[tuple[str, str, float]] = field(default_factory=list)
    deploy: dict[str, int] = field(default_factory=dict)
    intercept: list[tuple[int, int]] = field(default_factory=list)
    decisions: dict[str, str] = field(default_factory=dict)  # système -> "purge" | "hold"
    event_choice: str | None = None                          # choix pour l'événement en attente
    mobile: int = 0                                          # vaisseaux construits en flotte mobile (Relats)
    moves: list[tuple[int, str, int | None]] = field(default_factory=list)  # (flotte, destination, effectif)
    launches: list[tuple[str, str, int]] = field(default_factory=list)  # orbitaux lancés : (origine, destination, n)


# --------------------------------------------------------------- mode saga (1000 ans)
SAGA_TURNS = 200
MAX_SYSTEMS = 140
ERAS = [(0, "L'Éveil"), (150, "La Convergence"), (400, "L'Assaut"), (700, "Le Fléau")]
ERA_TEXT = {
    "L'Éveil": "Les premières ruches se réveillent. L'humanité apprend à les voir.",
    "La Convergence": "Les ruches affluent de partout. Le temps de la préparation est fini.",
    "L'Assaut": "Les assauts s'enchaînent. Chaque génération naît sous le blocus.",
    "Le Fléau": "Ce n'est plus une guerre, c'est le climat de la galaxie.",
}


def era_of(year: int) -> str:
    name = ERAS[0][1]
    for start, n in ERAS:
        if year >= start:
            name = n
    return name
