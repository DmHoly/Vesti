# Assets à fournir

Liste complète de ce qu'il manque. Le jeu charge déjà tout ce qui est marqué « branché » : tant qu'un fichier est absent, l'interface se rabat sur le rendu vectoriel ou sur un asset existant, donc rien ne casse. Règles : PNG, dimensions exactes (ou multiple entier de même ratio), fond transparent si indiqué. Les autres assets (planètes, carte, icônes, portraits, factions, écrans) existent déjà en version prototype : voir `README.md` et `manifest.json` pour leur liste et leurs tailles.

## 1. Menu principal (branché)
| Fichier | Taille | Transparent | Description |
|---|---|---|---|
| `ui/logo_vesti.png` | 1040x260 | oui | Logo « VESTI », lettres espacées, sobre, lisible sur fond sombre. Remplace le titre texte. |
| `screens/title_screen.png` | 1920x1080 | non | Fond du menu (existe en prototype). Affiché assombri et flouté : prévoir un centre calme, le texte passe dessus. |
| `ui/menu_planet.png` | 512x512 | oui | Planète qui tourne au centre du menu (optionnel : aujourd'hui dessinée en vectoriel). |

## 2. Introduction : 5 panneaux au lancement (branché)
`story/story_1.png` à `story/story_5.png` : 960x300, non transparent. Un bandeau par page :
1. Le silence : ruches inertes aux marges de l'espace humain.
2. L'éveil : les ruches se mettent en route.
3. Ce qu'on ignore : silhouette Zhol, mystérieuse.
4. Ce qu'on a : vaisseaux de défense, flottes Relats, Janus.
5. Ton rôle : table d'état-major, doctrine.

## 3. Événements (branché)
Bandeau 1280x360, non transparent, `events/event_<id>.png`. En attendant, certains réutilisent `hybrid_incident`, `hive_detected`, `blockade_*`, `system_liberated`.

| Id | Événement |
|---|---|
| `artefact` | Un fragment Zhol inerte |
| `relats` | Les Relats réclament plus d'autonomie |
| `refugees` | Des convois demandent asile |
| `consortium` | Un consortium propose un chantier géant |
| `sacrifice` | Un Vesti propose de se sacrifier |
| `mutiny` | Des pilotes refusent de sauter |
| `code` | Une ruche capturée livre son code |
| `energy` | Crise énergétique |
| `hybrid` | Une IA hybride demande plus d'autonomie |
| `hero` | Un pilote légendaire se porte volontaire |

## 4. Fins de partie (branché)
`screens/game_over_defeat.png`, `game_over_bitter_victory.png`, `game_over_victory.png` existent (1920x1080). À ajouter : `screens/game_over_total_victory.png` (1920x1080), pour la victoire totale (elle réutilise aujourd'hui la victoire).

## 5. Succès : 15 médailles (pas encore branché)
`ui/achievement_<id>.png`, 96x96, transparent. Aujourd'hui des emoji.

| Id | Nom | Id | Nom |
|---|---|---|---|
| `first` | Premier contact | `base` | Base ennemie |
| `survie` | On tient | `liber` | Libérateur |
| `victoire` | Victoire | `savant` | Savant |
| `contre` | Contre-offensive | `colon` | Colonisateur |
| `totale` | Victoire totale | `demi` | Mi-parcours |
| `sauveur` | Sauveur | `tuto` | Bien formé |
| `pacifiste` | Mains propres | `meres` | Chasseur de mères |
| `sacrifice` | Le prix | | |

## 6. Interface (existe en prototype, pas encore branché)
| Fichier | Taille | Description |
|---|---|---|
| `ui/icon_research_level_0..3.png` | 64x64 | Niveaux de savoir sur les Zhol (affichage à créer). |
| `ui/panel_background.png` | 512x512 | Fond 9-slice des panneaux. |
| `ui/button_*.png` | 256x64 | Boutons illustrés (le jeu garde des boutons texte, plus lisibles). |
| `ui/badge_attack.png`, `badge_reinforce.png` | 96x24 | Pastilles au-dessus des mondes. |
| `map/hive_trail.png`, `map/janus_marker.png`, `map/defense_ship.png`, `map/edge_route.png`, `map/system_label_plate.png` | voir manifeste | Détails de carte, non branchés. |
