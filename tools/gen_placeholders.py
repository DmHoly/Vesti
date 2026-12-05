"""Génère les assets placeholder, assets/manifest.json et assets/README.md à partir d'une seule liste.

Pour remplacer un placeholder par un vrai visuel : garder exactement le même nom de fichier
et les mêmes dimensions (ou un multiple entier de ratio identique).
Relancer ce script ne doit se faire que pour régénérer les placeholders : il écrase les fichiers.
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent / "assets"

PLANET_KINDS = {"capitale": "Monde capital", "archives": "Monde d'archives", "forteresse": "Monde forteresse",
                "binaire": "Monde binaire", "jardin": "Monde jardin", "agricole": "Monde agricole", "glace": "Monde glacé",
                "minier": "Monde minier", "ocean": "Monde océan", "littoral": "Monde littoral",
                "observatoire": "Monde observatoire", "mycelium": "Monde mycélien"}
SYSTEMS = ["anselm", "archive", "aevalis", "rivage", "silex", "eridani",
           "twin_heart", "mycelium", "glacial", "ocean", "fertile", "vegetal"]

# (chemin relatif, (largeur, hauteur), transparent, description)
SPEC: dict[str, list[tuple[str, tuple[int, int], bool, str]]] = {
    "Carte stratégique : les systèmes": [
        ("map/system_ok.png", (128, 128), True, "Système intact. Monde habité vu de l'espace, vert/bleu, vivant. Se lit à 40 px de large."),
        ("map/system_contaminated.png", (128, 128), True, "Système contaminé : même monde, avec des taches orange et des veines organo-mécaniques en surface."),
        ("map/system_fallen.png", (128, 128), True, "Système tombé : surface largement assimilée, rouge sombre, lueurs de résistance."),
        ("map/system_destroyed.png", (128, 128), True, "Système détruit à l'antimatière : débris, anneau de poussière, noyau éteint."),
        ("map/system_selected_ring.png", (160, 160), True, "Anneau de sélection autour d'un système (clair, fin, légèrement lumineux)."),
        ("map/system_label_plate.png", (192, 40), True, "Plaque sous un nom de système : translucide, bord fin, très discrète."),
        ("map/edge_route.png", (256, 8), True, "Route entre deux systèmes, répétable horizontalement (tileable)."),
        ("map/hive_marker.png", (64, 64), True, "Ruche Zhol en approche : forme organo-mécanique anguleuse, rouge/magenta, silhouette lisible."),
        ("map/hive_trail.png", (256, 16), True, "Traînée de la ruche, tileable horizontalement, dégradé vers la transparence."),
        ("map/defense_ship.png", (24, 24), True, "Un vaisseau de défense, vu de dessus, blanc/gris. Affiché en dizaines autour des systèmes."),
        ("map/janus_marker.png", (64, 64), True, "Un Janus (vaisseau à saut PRL, précieux). Plus grand et distinctif que les vaisseaux, teinte dorée/cyan."),
        ("map/event_base.png", (40, 40), True, "Ping d'événement : un monde tombe ou est assimilé. Rouge, lisible à 20 px, apparaît 6 s au-dessus du monde."),
        ("map/event_loss.png", (40, 40), True, "Ping d'événement : un monde détruit à l'antimatière. Orange, éclat sombre."),
        ("map/event_janus.png", (40, 40), True, "Ping d'événement : un monde libéré. Vert, soulagement fragile."),
        ("map/event_population.png", (40, 40), True, "Ping d'événement : une colonie est fondée. Turquoise, pousse ou graine."),
        ("map/event_wave.png", (40, 40), True, "Ping d'événement : vague ou ruche-mère annoncée. Doré, alerte."),
        ("map/background_starfield.png", (1920, 1080), False, "Fond de la carte : espace profond bleu nuit, étoiles discrètes, aucun élément qui gêne la lecture."),
    ],
    "Mondes : miniatures de la carte (une par type de monde)": [
        (f"planets/mini_{k}.png", (128, 128), True,
         f"{n} vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables.")
        for k, n in PLANET_KINDS.items()
    ],
    "Mondes : portraits de la fiche (un par type de monde)": [
        (f"planets/portrait_{k}.png", (512, 512), False,
         f"{n} vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice.")
        for k, n in PLANET_KINDS.items()
    ],
    "Flottes et carte en bulle": [
        ("map/ship_relat_fleet.png", (32, 32), True, "Flotte conventionnelle (Relats) stationnée. Plus grande que le vaisseau orbital, teinte turquoise, lisible à 14 px."),
        ("map/ship_relat_transit.png", (32, 32), True, "Flotte conventionnelle en voyage, vue de dessus, pointe vers le haut (le jeu la fait pivoter). Turquoise."),
        ("map/bubble_background.png", (1100, 1100), False, "Fond de la bulle de 100 années-lumière : cœur lumineux au centre, trois zones concentriques (cœur, couronne, confins) qui s'assombrissent vers l'extérieur."),
        ("ui/badge_attack.png", (96, 24), True, "Pastille d'alerte au-dessus d'un monde : « attaque dans N ans ». Rouge sombre, texte laissé libre."),
        ("ui/badge_reinforce.png", (96, 24), True, "Pastille de renforts en route : « arrivée dans N ans ». Turquoise sombre, texte laissé libre."),
    ],
    "Portraits des systèmes (fiche d'un système)": [
        (f"portraits/system_{n}.png", (512, 512), False,
         f"Portrait du monde « {n.replace('_', ' ').title()} » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré.")
        for n in SYSTEMS
    ],
    "Factions": [
        ("factions/emblem_vesti.png", (256, 256), True, "Emblème des Vesti, qui dirigent l'effort de guerre. Sobre, institutionnel, monochrome lisible."),
        ("factions/emblem_relats.png", (256, 256), True, "Emblème des Relats, qui fournissent les pilotes de Janus. Plus organique, culturel."),
        ("factions/emblem_zhol.png", (256, 256), True, "Emblème/glyphe Zhol (un symbole d'interface, pas un logo officiel). Organo-mécanique, inquiétant."),
    ],
    "Interface : icônes": [
        ("ui/icon_population.png", (48, 48), True, "Icône population (silhouettes ou foyer)."),
        ("ui/icon_production.png", (48, 48), True, "Icône production / budget de la manche (engrenage, lingot ou énergie)."),
        ("ui/icon_ship.png", (48, 48), True, "Icône vaisseau de défense."),
        ("ui/icon_janus.png", (48, 48), True, "Icône Janus."),
        ("ui/icon_research.png", (48, 48), True, "Icône recherche."),
        ("ui/icon_evacuate.png", (48, 48), True, "Icône évacuation (flèche, convoi)."),
        ("ui/icon_year.png", (48, 48), True, "Icône du temps qui passe (sablier ou horloge)."),
        ("ui/icon_defense.png", (48, 48), True, "Icône puissance de défense (bouclier)."),
        ("ui/icon_threat.png", (48, 48), True, "Icône menace en approche (ruche ou flèche rouge)."),
        ("ui/icon_relat.png", (48, 48), True, "Icône flotte Relats (vaisseau conventionnel, turquoise)."),
        ("ui/icon_tech.png", (48, 48), True, "Icône technologie (circuit ou fiole)."),
        ("ui/icon_cost.png", (48, 48), True, "Icône coût (pièce ou lingot)."),
        ("ui/icon_speed.png", (48, 48), True, "Icône vitesse (chevrons)."),
        ("ui/icon_adapt.png", (48, 48), True, "Icône adaptation des ruches (cerveau ou spirale)."),
        ("ui/icon_loss.png", (48, 48), True, "Icône pertes (crâne ou débris)."),
        ("ui/icon_base.png", (48, 48), True, "Icône base zhol (monde tombé)."),
        ("ui/icon_wave.png", (48, 48), True, "Icône vague d'attaque."),
        ("ui/icon_research_level_0.png", (64, 64), True, "Niveau de recherche 0 : « Une civilisation extraterrestre ? ». Silhouette de cité inconnue."),
        ("ui/icon_research_level_1.png", (64, 64), True, "Niveau 1 : « Un essaim ? ». Motif d'essaim, de frelons."),
        ("ui/icon_research_level_2.png", (64, 64), True, "Niveau 2 : « Un virus technologique ». Motif de code, de propagation."),
        ("ui/icon_research_level_3.png", (64, 64), True, "Niveau 3 : « Une intelligence plurielle ». Réseau de nœuds distincts, plus ambigu."),
    ],
    "Interface : boutons d'action": [
        ("ui/button_fortify.png", (256, 64), True, "Bouton « Renforcer » (construire des vaisseaux). État normal."),
        ("ui/button_build_janus.png", (256, 64), True, "Bouton « Construire un Janus »."),
        ("ui/button_research.png", (256, 64), True, "Bouton « Recherche »."),
        ("ui/button_evacuate.png", (256, 64), True, "Bouton « Évacuer »."),
        ("ui/button_deploy.png", (256, 64), True, "Bouton « Déployer des Janus »."),
        ("ui/button_intercept.png", (256, 64), True, "Bouton « Intercepter une ruche »."),
        ("ui/button_end_turn.png", (256, 64), True, "Bouton « Manche suivante », le plus visible de tous."),
        ("ui/button_hold.png", (320, 80), True, "Dilemme : « Tenir » (tenter de libérer le système tombé). Ton espoir, risque."),
        ("ui/button_purge.png", (320, 80), True, "Dilemme : « Détruire la planète ». Ton froid, grave, irréversible."),
        ("ui/panel_background.png", (512, 512), True, "Fond de panneau d'interface, 9-slice possible : bords nets, centre uni translucide."),
    ],
    "Illustrations d'événements (fenêtre de narration)": [
        ("events/hive_detected.png", (1280, 720), False, "Une ruche est détectée. Vue d'une ruche inerte qui se réactive au loin."),
        ("events/blockade_holds.png", (1280, 720), False, "Le blocus tient : vaisseaux en orbite, tirs, ruche repoussée."),
        ("events/blockade_collapses.png", (1280, 720), False, "Le blocus s'effondre : matière Zhol qui atteint le sol, défense submergée."),
        ("events/planet_purged.png", (1280, 720), False, "Une planète détruite à l'antimatière. Beau et terrible. Aucune célébration."),
        ("events/system_liberated.png", (1280, 720), False, "Système libéré par les Janus : percée, survivants, soulagement fragile."),
        ("events/hybrid_incident.png", (1280, 720), False, "Incident hybride : une IA hybridée dévie, alignement non garanti."),
    ],
    "Écrans": [
        ("screens/title_screen.png", (1672, 941), False, "Écran-titre complet : logo, baseline et les 7 boutons du menu dessinés dans l'image (le jeu pose des zones cliquables dessus)."),
        ("screens/game_over_defeat.png", (1920, 1080), False, "Fin : défaite. Sobre, presque silencieuse."),
        ("screens/game_over_bitter_victory.png", (1920, 1080), False, "Fin : victoire amère. L'humanité tient, à quel prix."),
        ("screens/game_over_victory.png", (1920, 1080), False, "Fin : victoire. Plus lumineuse, sans triomphalisme."),
    ],
}

COLORS = {
    "map": (40, 120, 90), "portraits": (60, 80, 140), "factions": (140, 110, 40),
    "ui": (90, 90, 120), "planets": (60, 110, 160), "events": (130, 50, 70), "screens": (50, 50, 90),
}


def _font(size: int):
    for p in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def make_placeholder(rel: str, size: tuple[int, int], transparent: bool) -> Image.Image:
    cat = rel.split("/")[0]
    w, h = size
    col = COLORS[cat]
    img = Image.new("RGBA", size, (0, 0, 0, 0) if transparent else col + (255,))
    d = ImageDraw.Draw(img)
    if transparent:
        d.rounded_rectangle([1, 1, w - 2, h - 2], radius=min(w, h) // 8, fill=col + (170,), outline=(255, 255, 255, 220), width=max(1, min(w, h) // 64))
    else:
        d.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 255, 255), width=max(2, min(w, h) // 200))
        d.line([0, 0, w, h], fill=(255, 255, 255, 80), width=2)
        d.line([0, h, w, 0], fill=(255, 255, 255, 80), width=2)
    name = Path(rel).stem
    fs = max(8, min(w // max(8, len(name) // 2 + 2), h // 4, 40))
    f = _font(fs)
    d.text((w / 2, h / 2 - fs * 0.6), name, fill=(255, 255, 255, 255), font=f, anchor="mm")
    d.text((w / 2, h / 2 + fs * 0.7), f"{w}x{h}", fill=(255, 255, 255, 200), font=_font(max(7, fs - 3)), anchor="mm")
    return img


def main() -> None:
    manifest, lines = [], []
    lines += [
        "# Assets",
        "",
        "Tous les fichiers ici sont des **placeholders** générés par `tools/gen_placeholders.py` : un rectangle coloré avec le nom du fichier et sa taille. "
        "Ils servent de liste de commandes pour la génération des vrais visuels.",
        "",
        "## Comment remplacer un asset",
        "",
        "- Garder **exactement le même nom de fichier** et le même chemin. Le jeu cherchera ces noms.",
        "- Garder **les mêmes dimensions** (ou un multiple exact : x2 pour l'écran Retina, le même ratio).",
        "- Format PNG. **Fond transparent** pour tout ce qui est marqué « transparent », fond opaque pour les autres.",
        "- Le jeu dessine tout en vectoriel par défaut. Le bouton « 🖼 Assets » de l'interface affiche ces fichiers à la place (miniatures de mondes, flottes, fond de la bulle) ; ceux qui manquent restent dessinés en vectoriel.",
        "",
        "## Direction artistique (à ajuster)",
        "",
        "- Science-fiction sobre, ton grave. Plus proche d'une carte d'état-major que d'un jeu d'arcade.",
        "- Fond sombre bleu nuit (`#0a0c16`). Couleurs d'état utilisées dans le jeu : "
        "intact `#58c48c`, contaminé `#f0aa3c`, tombé `#e14646`, détruit `#464650`, ruche `#eb3c5a`.",
        "- Lisibilité d'abord : une icône de carte doit rester claire à 40 px de large.",
        "- Les Zhol ont un aspect organo-mécanique, ni insecte ni robot, avec une altérité marquée.",
        "",
        "## Noms et dimensions",
    ]
    total = 0
    for section, items in SPEC.items():
        lines += ["", f"### {section}", "", "| Fichier | Taille | Transparent | Description |", "|---|---|---|---|"]
        for rel, size, transp, desc in items:
            path = ROOT / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or "--force" in __import__("sys").argv:   # ne jamais écraser un vrai visuel
                make_placeholder(rel, size, transp).save(path, optimize=True)
            lines.append(f"| `{rel}` | {size[0]}x{size[1]} | {'oui' if transp else 'non'} | {desc} |")
            manifest.append({"file": rel, "width": size[0], "height": size[1], "transparent": transp,
                             "section": section, "description": desc})
            total += 1
    lines += ["", f"Total : {total} assets."]
    (ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{total} placeholders écrits dans {ROOT}")


if __name__ == "__main__":
    main()
