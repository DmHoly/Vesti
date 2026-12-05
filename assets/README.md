# Assets

Tous les fichiers ici sont des **placeholders** générés par `tools/gen_placeholders.py` : un rectangle coloré avec le nom du fichier et sa taille. Ils servent de liste de commandes pour la génération des vrais visuels.

## Comment remplacer un asset

- Garder **exactement le même nom de fichier** et le même chemin. Le jeu cherchera ces noms.
- Garder **les mêmes dimensions** (ou un multiple exact : x2 pour l'écran Retina, le même ratio).
- Format PNG. **Fond transparent** pour tout ce qui est marqué « transparent », fond opaque pour les autres.
- Le jeu dessine tout en vectoriel par défaut. Le bouton « 🖼 Assets » de l'interface affiche ces fichiers à la place (miniatures de mondes, flottes, fond de la bulle) ; ceux qui manquent restent dessinés en vectoriel.

## Direction artistique (à ajuster)

- Science-fiction sobre, ton grave. Plus proche d'une carte d'état-major que d'un jeu d'arcade.
- Fond sombre bleu nuit (`#0a0c16`). Couleurs d'état utilisées dans le jeu : intact `#58c48c`, contaminé `#f0aa3c`, tombé `#e14646`, détruit `#464650`, ruche `#eb3c5a`.
- Lisibilité d'abord : une icône de carte doit rester claire à 40 px de large.
- Les Zhol ont un aspect organo-mécanique, ni insecte ni robot, avec une altérité marquée.

## Noms et dimensions

### Carte stratégique : les systèmes

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `map/system_ok.png` | 128x128 | oui | Système intact. Monde habité vu de l'espace, vert/bleu, vivant. Se lit à 40 px de large. |
| `map/system_contaminated.png` | 128x128 | oui | Système contaminé : même monde, avec des taches orange et des veines organo-mécaniques en surface. |
| `map/system_fallen.png` | 128x128 | oui | Système tombé : surface largement assimilée, rouge sombre, lueurs de résistance. |
| `map/system_destroyed.png` | 128x128 | oui | Système détruit à l'antimatière : débris, anneau de poussière, noyau éteint. |
| `map/system_selected_ring.png` | 160x160 | oui | Anneau de sélection autour d'un système (clair, fin, légèrement lumineux). |
| `map/system_label_plate.png` | 192x40 | oui | Plaque sous un nom de système : translucide, bord fin, très discrète. |
| `map/edge_route.png` | 256x8 | oui | Route entre deux systèmes, répétable horizontalement (tileable). |
| `map/hive_marker.png` | 64x64 | oui | Ruche Zhol en approche : forme organo-mécanique anguleuse, rouge/magenta, silhouette lisible. |
| `map/hive_trail.png` | 256x16 | oui | Traînée de la ruche, tileable horizontalement, dégradé vers la transparence. |
| `map/defense_ship.png` | 24x24 | oui | Un vaisseau de défense, vu de dessus, blanc/gris. Affiché en dizaines autour des systèmes. |
| `map/janus_marker.png` | 64x64 | oui | Un Janus (vaisseau à saut PRL, précieux). Plus grand et distinctif que les vaisseaux, teinte dorée/cyan. |
| `map/event_base.png` | 40x40 | oui | Ping d'événement : un monde tombe ou est assimilé. Rouge, lisible à 20 px, apparaît 6 s au-dessus du monde. |
| `map/event_loss.png` | 40x40 | oui | Ping d'événement : un monde détruit à l'antimatière. Orange, éclat sombre. |
| `map/event_janus.png` | 40x40 | oui | Ping d'événement : un monde libéré. Vert, soulagement fragile. |
| `map/event_population.png` | 40x40 | oui | Ping d'événement : une colonie est fondée. Turquoise, pousse ou graine. |
| `map/event_wave.png` | 40x40 | oui | Ping d'événement : vague ou ruche-mère annoncée. Doré, alerte. |
| `map/background_starfield.png` | 1920x1080 | non | Fond de la carte : espace profond bleu nuit, étoiles discrètes, aucun élément qui gêne la lecture. |

### Mondes : miniatures de la carte (une par type de monde)

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `planets/mini_capitale.png` | 128x128 | oui | Monde capital vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_archives.png` | 128x128 | oui | Monde d'archives vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_forteresse.png` | 128x128 | oui | Monde forteresse vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_binaire.png` | 128x128 | oui | Monde binaire vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_jardin.png` | 128x128 | oui | Monde jardin vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_agricole.png` | 128x128 | oui | Monde agricole vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_glace.png` | 128x128 | oui | Monde glacé vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_minier.png` | 128x128 | oui | Monde minier vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_ocean.png` | 128x128 | oui | Monde océan vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_littoral.png` | 128x128 | oui | Monde littoral vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_observatoire.png` | 128x128 | oui | Monde observatoire vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |
| `planets/mini_mycelium.png` | 128x128 | oui | Monde mycélien vu de l'espace, disque net sur fond transparent, éclairé par la gauche. Se lit à 36 px de large : peu de détails fins, une silhouette et une couleur dominante reconnaissables. |

### Mondes : portraits de la fiche (un par type de monde)

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `planets/portrait_capitale.png` | 512x512 | non | Monde capital vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_archives.png` | 512x512 | non | Monde d'archives vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_forteresse.png` | 512x512 | non | Monde forteresse vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_binaire.png` | 512x512 | non | Monde binaire vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_jardin.png` | 512x512 | non | Monde jardin vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_agricole.png` | 512x512 | non | Monde agricole vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_glace.png` | 512x512 | non | Monde glacé vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_minier.png` | 512x512 | non | Monde minier vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_ocean.png` | 512x512 | non | Monde océan vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_littoral.png` | 512x512 | non | Monde littoral vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_observatoire.png` | 512x512 | non | Monde observatoire vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |
| `planets/portrait_mycelium.png` | 512x512 | non | Monde mycélien vu depuis l'orbite, cadrage carré. Affiché dans l'onglet « Monde » à côté de la notice. |

### Flottes et carte en bulle

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `map/ship_relat_fleet.png` | 32x32 | oui | Flotte conventionnelle (Relats) stationnée. Plus grande que le vaisseau orbital, teinte turquoise, lisible à 14 px. |
| `map/ship_relat_transit.png` | 32x32 | oui | Flotte conventionnelle en voyage, vue de dessus, pointe vers le haut (le jeu la fait pivoter). Turquoise. |
| `map/bubble_background.png` | 1100x1100 | non | Fond de la bulle de 100 années-lumière : cœur lumineux au centre, trois zones concentriques (cœur, couronne, confins) qui s'assombrissent vers l'extérieur. |
| `ui/badge_attack.png` | 96x24 | oui | Pastille d'alerte au-dessus d'un monde : « attaque dans N ans ». Rouge sombre, texte laissé libre. |
| `ui/badge_reinforce.png` | 96x24 | oui | Pastille de renforts en route : « arrivée dans N ans ». Turquoise sombre, texte laissé libre. |

### Portraits des systèmes (fiche d'un système)

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `portraits/system_anselm.png` | 512x512 | non | Portrait du monde « Anselm » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_archive.png` | 512x512 | non | Portrait du monde « Archive » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_aevalis.png` | 512x512 | non | Portrait du monde « Aevalis » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_rivage.png` | 512x512 | non | Portrait du monde « Rivage » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_silex.png` | 512x512 | non | Portrait du monde « Silex » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_eridani.png` | 512x512 | non | Portrait du monde « Eridani » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_twin_heart.png` | 512x512 | non | Portrait du monde « Twin Heart » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_mycelium.png` | 512x512 | non | Portrait du monde « Mycelium » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_glacial.png` | 512x512 | non | Portrait du monde « Glacial » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_ocean.png` | 512x512 | non | Portrait du monde « Ocean » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_fertile.png` | 512x512 | non | Portrait du monde « Fertile » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |
| `portraits/system_vegetal.png` | 512x512 | non | Portrait du monde « Vegetal » vu depuis l'orbite. Doit refléter son identité dans l'univers de Kelora (voir le wiki), cadrage carré. |

### Factions

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `factions/emblem_vesti.png` | 256x256 | oui | Emblème des Vesti, qui dirigent l'effort de guerre. Sobre, institutionnel, monochrome lisible. |
| `factions/emblem_relats.png` | 256x256 | oui | Emblème des Relats, qui fournissent les pilotes de Janus. Plus organique, culturel. |
| `factions/emblem_zhol.png` | 256x256 | oui | Emblème/glyphe Zhol (un symbole d'interface, pas un logo officiel). Organo-mécanique, inquiétant. |

### Interface : icônes

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `ui/icon_population.png` | 48x48 | oui | Icône population (silhouettes ou foyer). |
| `ui/icon_production.png` | 48x48 | oui | Icône production / budget de la manche (engrenage, lingot ou énergie). |
| `ui/icon_ship.png` | 48x48 | oui | Icône vaisseau de défense. |
| `ui/icon_janus.png` | 48x48 | oui | Icône Janus. |
| `ui/icon_research.png` | 48x48 | oui | Icône recherche. |
| `ui/icon_evacuate.png` | 48x48 | oui | Icône évacuation (flèche, convoi). |
| `ui/icon_year.png` | 48x48 | oui | Icône du temps qui passe (sablier ou horloge). |
| `ui/icon_defense.png` | 48x48 | oui | Icône puissance de défense (bouclier). |
| `ui/icon_threat.png` | 48x48 | oui | Icône menace en approche (ruche ou flèche rouge). |
| `ui/icon_relat.png` | 48x48 | oui | Icône flotte Relats (vaisseau conventionnel, turquoise). |
| `ui/icon_tech.png` | 48x48 | oui | Icône technologie (circuit ou fiole). |
| `ui/icon_cost.png` | 48x48 | oui | Icône coût (pièce ou lingot). |
| `ui/icon_speed.png` | 48x48 | oui | Icône vitesse (chevrons). |
| `ui/icon_adapt.png` | 48x48 | oui | Icône adaptation des ruches (cerveau ou spirale). |
| `ui/icon_loss.png` | 48x48 | oui | Icône pertes (crâne ou débris). |
| `ui/icon_base.png` | 48x48 | oui | Icône base zhol (monde tombé). |
| `ui/icon_wave.png` | 48x48 | oui | Icône vague d'attaque. |
| `ui/icon_research_level_0.png` | 64x64 | oui | Niveau de recherche 0 : « Une civilisation extraterrestre ? ». Silhouette de cité inconnue. |
| `ui/icon_research_level_1.png` | 64x64 | oui | Niveau 1 : « Un essaim ? ». Motif d'essaim, de frelons. |
| `ui/icon_research_level_2.png` | 64x64 | oui | Niveau 2 : « Un virus technologique ». Motif de code, de propagation. |
| `ui/icon_research_level_3.png` | 64x64 | oui | Niveau 3 : « Une intelligence plurielle ». Réseau de nœuds distincts, plus ambigu. |

### Interface : boutons d'action

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `ui/button_fortify.png` | 256x64 | oui | Bouton « Renforcer » (construire des vaisseaux). État normal. |
| `ui/button_build_janus.png` | 256x64 | oui | Bouton « Construire un Janus ». |
| `ui/button_research.png` | 256x64 | oui | Bouton « Recherche ». |
| `ui/button_evacuate.png` | 256x64 | oui | Bouton « Évacuer ». |
| `ui/button_deploy.png` | 256x64 | oui | Bouton « Déployer des Janus ». |
| `ui/button_intercept.png` | 256x64 | oui | Bouton « Intercepter une ruche ». |
| `ui/button_end_turn.png` | 256x64 | oui | Bouton « Manche suivante », le plus visible de tous. |
| `ui/button_hold.png` | 320x80 | oui | Dilemme : « Tenir » (tenter de libérer le système tombé). Ton espoir, risque. |
| `ui/button_purge.png` | 320x80 | oui | Dilemme : « Détruire la planète ». Ton froid, grave, irréversible. |
| `ui/panel_background.png` | 512x512 | oui | Fond de panneau d'interface, 9-slice possible : bords nets, centre uni translucide. |

### Illustrations d'événements (fenêtre de narration)

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `events/hive_detected.png` | 1280x720 | non | Une ruche est détectée. Vue d'une ruche inerte qui se réactive au loin. |
| `events/blockade_holds.png` | 1280x720 | non | Le blocus tient : vaisseaux en orbite, tirs, ruche repoussée. |
| `events/blockade_collapses.png` | 1280x720 | non | Le blocus s'effondre : matière Zhol qui atteint le sol, défense submergée. |
| `events/planet_purged.png` | 1280x720 | non | Une planète détruite à l'antimatière. Beau et terrible. Aucune célébration. |
| `events/system_liberated.png` | 1280x720 | non | Système libéré par les Janus : percée, survivants, soulagement fragile. |
| `events/hybrid_incident.png` | 1280x720 | non | Incident hybride : une IA hybridée dévie, alignement non garanti. |

### Écrans

| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `screens/title_screen.png` | 1672x941 | non | Écran-titre complet : logo, baseline et les 7 boutons du menu dessinés dans l'image (le jeu pose des zones cliquables dessus). |
| `screens/game_over_defeat.png` | 1920x1080 | non | Fin : défaite. Sobre, presque silencieuse. |
| `screens/game_over_bitter_victory.png` | 1920x1080 | non | Fin : victoire amère. L'humanité tient, à quel prix. |
| `screens/game_over_victory.png` | 1920x1080 | non | Fin : victoire. Plus lumineuse, sans triomphalisme. |

Total : 102 assets.
