"""Types de mondes : chacun apporte un bonus à toute l'humanité tant qu'il tient."""
from __future__ import annotations

import random

# id: nom, description, bonus {clé de mod: facteur à 100 %}, texte du bonus, palette de l'image
TYPES = {
    "capitale": {"name": "Monde capital", "bonus": {"production": 1.06},
                 "bonus_text": "Administration centrale : production +6 %",
                 "desc": "Siège des institutions communes. Les décisions de tout l'espace humain transitent par ses salles de conseil, et c'est là que sont tenus les registres de production.",
                 "colors": ["#6fa8dc", "#3d6a9c", "#e8e1c8"]},
    "archives": {"name": "Monde d'archives", "bonus": {"research_mult": 1.08},
                 "bonus_text": "Bibliothèques planétaires : recherche +8 %",
                 "desc": "Chaque siècle y a laissé ses savoirs, conservés dans des cavernes climatisées. Les chercheurs de toute la bulle y viennent consulter ce que les autres ont oublié.",
                 "colors": ["#b9a47c", "#7a6a48", "#e8e1c8"]},
    "forteresse": {"name": "Monde forteresse", "bonus": {"defense_mult": 1.04},
                   "bonus_text": "Doctrine de défense : défense globale +4 %",
                   "desc": "Ses chantiers et ses académies militaires forment les officiers des blocus. Ses habitants parlent de défense comme d'autres parlent de météo.",
                   "colors": ["#8a6f6f", "#4f3d3d", "#d8c9c9"]},
    "binaire": {"name": "Monde binaire", "bonus": {"production": 1.05},
                "bonus_text": "Énergie des deux soleils : production +5 %",
                "desc": "Deux étoiles éclairent son ciel et alimentent des centrales orbitales d'une capacité hors norme. Il n'y fait jamais tout à fait nuit.",
                "colors": ["#f0c070", "#c27a2c", "#fff1c0"]},
    "jardin": {"name": "Monde jardin", "bonus": {"evac_cap": 1.12, "production": 1.02},
               "bonus_text": "Biosphère généreuse : évacuations +12 %, production +2 %",
               "desc": "Une végétation dense couvre presque toute la surface. Ses cités-serres accueillent volontiers les réfugiés des mondes voisins.",
               "colors": ["#58c48c", "#2f7a55", "#c9ecd6"]},
    "agricole": {"name": "Monde agricole", "bonus": {"production": 1.04},
                 "bonus_text": "Greniers de la bulle : production +4 %",
                 "desc": "De vastes plaines cultivées nourrissent plusieurs mondes. Quand ses récoltes sont bonnes, personne ne parle d'économie ; quand elles sont mauvaises, tout le monde en parle.",
                 "colors": ["#cdbb5a", "#8a7a2c", "#eadf9a"]},
    "glace": {"name": "Monde glacé", "bonus": {"janus_cost": 0.95},
              "bonus_text": "Réserves cryogéniques : Janus -5 % de coût",
              "desc": "Un océan gelé sur des kilomètres, sous lequel dorment de vastes réserves de matériaux et de carburant. Les pilotes y font leurs premiers entraînements au froid.",
              "colors": ["#cfe6f5", "#7fa8c4", "#ffffff"]},
    "minier": {"name": "Monde minier", "bonus": {"ship_cost": 0.95},
               "bonus_text": "Métaux abondants : vaisseaux -5 % de coût",
               "desc": "Un sol sombre percé de puits. La majeure partie des coques de la bulle commencent leur vie sous ses montagnes.",
               "colors": ["#9a6a4a", "#4a3226", "#d8a67a"]},
    "ocean": {"name": "Monde océan", "bonus": {"ship_cost": 0.97, "production": 1.02},
              "bonus_text": "Chantiers flottants : vaisseaux -3 % de coût, production +2 %",
              "desc": "Une seule mer recouvre la planète. Ses habitants vivent sur des plateformes et lancent leurs vaisseaux depuis des chantiers flottants.",
              "colors": ["#3d8fd1", "#1c4f84", "#bfe0f5"]},
    "littoral": {"name": "Monde littoral", "bonus": {"evac_cap": 1.15},
                 "bonus_text": "Ports d'embarquement : évacuations +15 %",
                 "desc": "Des continents étroits, des ports partout. Quand il faut évacuer, ses flottes marchandes se transforment en convois en quelques jours.",
                 "colors": ["#4fb3c4", "#276f7c", "#e8e1c8"]},
    "observatoire": {"name": "Monde observatoire", "bonus": {"intercept": 1.12},
                     "bonus_text": "Veille profonde : interceptions +12 %",
                     "desc": "Une atmosphère très claire et des réseaux de capteurs répartis sur ses plateaux. Rien n'approche de la bulle sans qu'on le remarque ici d'abord.",
                     "colors": ["#8a7ad1", "#4a3d8a", "#d8d0f5"]},
    "mycelium": {"name": "Monde mycélien", "bonus": {"adapt": 0.95, "research_mult": 1.03},
                 "bonus_text": "Biotechnologies : adaptation des ruches -5 %, recherche +3 %",
                 "desc": "Un réseau fongique couvre le sol et les villes. Il intrigue les chercheurs parce qu'il ressemble, de loin, à ce que font les ruches.",
                 "colors": ["#b07ae8", "#6a3d9c", "#e8d4f5"]},
}
CANON = {"Anselm": "capitale", "Archive": "archives", "Aevalis": "forteresse", "Twin Heart": "binaire",
         "Vegetal": "jardin", "Fertile": "agricole", "Glacial": "glace", "Silex": "minier", "Ocean": "ocean",
         "Rivage": "littoral", "Eridani": "observatoire", "Mycelium": "mycelium"}
GENERIC = ["agricole", "minier", "ocean", "glace", "observatoire", "littoral", "jardin", "forteresse"]


def kind_for(name: str, seed: int) -> str:
    if name in CANON:
        return CANON[name]
    return random.Random(f"{seed}:{name}").choice(GENERIC)


def bonus_scale(pop0: float) -> float:
    """Les petits mondes pèsent moins dans l'économie commune."""
    return 0.1 + 0.45 * min(1.0, pop0 / 600)


BONUS_SCALE_MAX = 0.55
