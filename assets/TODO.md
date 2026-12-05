# Assets à fournir

Le jeu les charge déjà ; tant qu'un fichier manque, l'interface se rabat sur le rendu vectoriel ou sur un asset existant. Même règle que le reste : PNG, ces dimensions exactes (ou multiple), fond transparent si indiqué.

## Menu principal
| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `ui/logo_vesti.png` | 1040x260 | oui | Logo « VESTI » du menu, lettres espacées, sobre, lisible sur fond sombre. |
| `screens/title_screen.png` | 1920x1080 | non | (existe) Fond du menu : à remplacer par une vraie image, centre sombre pour le texte. |

## Introduction (5 panneaux au lancement)
`story/story_1.png` … `story/story_5.png` : 960x300, non transparent, bandeau illustrant chaque page : le silence (ruches inertes), l'éveil, ce qu'on ignore (silhouette Zhol), ce qu'on a (flotte, Janus), ton rôle (table d'état-major).

## Événements (fenêtre de choix)
`events/event_<id>.png`, 1280x360 (bandeau), non transparent. Ids : `artefact`, `relats`, `refugees`, `consortium`, `sacrifice`, `mutiny`, `code`, `energy`, `hybrid`, `hero`. En attendant, certains réutilisent `hybrid_incident`, `hive_detected`, `blockade_*`, `system_liberated`.

## Fins de partie
`screens/game_over_*.png` existent (1920x1080) ; ajouter `screens/game_over_total_victory.png` (1920x1080) pour la victoire totale (aujourd'hui elle réutilise `game_over_victory`).

## Interface
| Fichier | Taille | Description |
|---|---|---|
| `ui/icon_research_level_0..3.png` | 64x64 | (existent) à brancher quand les niveaux de savoir seront affichés. |
| `ui/achievement_<id>.png` | 96x96 | Médailles des 15 succès du menu (`first`, `survie`, `victoire`, `contre`, `totale`, `sauveur`, `pacifiste`…). Aujourd'hui des emblèmes emoji. |
| `ui/panel_background.png` | 512x512 | (existe) fond 9-slice des panneaux, pas encore branché. |
