# Vesti

[![CI](https://github.com/DmHoly/Vesti/actions/workflows/ci.yml/badge.svg)](https://github.com/DmHoly/Vesti/actions/workflows/ci.yml)

Un jeu de gestion dans l'univers de Kelora. Les ruches Zhol convergent vers l'espace humain et tu diriges les Vesti. Mille ans de guerre, une carte différente à chaque partie, trop peu de vaisseaux et des décisions qui ne sont pas belles.

On ne joue pas chaque manche : **on programme une doctrine, on lance le temps et on regarde l'histoire se dérouler**, en corrigeant en route.

![L'interface : carte, situation et frise du temps](docs/interface.png)

## Premiers pas

Le menu d'accueil affiche une planète qui tourne, une phrase tirée au hasard, le **classement** de tes meilleures et pires parties et des **succès** (badges), enregistrés dans ton navigateur.

Au premier lancement, l'histoire de la menace Zhol arrive en cinq petits panneaux au-dessus de la carte (on peut les passer). Le menu (**☰ Menu**) propose un **tutoriel en jeu** : une vraie partie guidée par des cadres dorés qui désignent l'élément à regarder ou à cliquer (conseil, posture, fiche d'un monde, onglets Situation et Doctrine, lancement du temps, points de recherche, mondes tombés, graphiques). Il se quitte à tout moment avec « Passer le tutoriel ».

## Le principe

Une manche dure 5 ans, une partie 200 manches. La production dépend de la population encore vivante, et ta doctrine la répartit entre trois postes :

- **Vaisseaux de défense**, fixes, sur un système.
- **Janus**, chers et lents à produire mais mobiles et très puissants. Ils défendent, interceptent ou libèrent un système tombé.
- **Recherche**, qui alimente l'arbre technologique.

Les ruches arrivent en **vagues annoncées** : un panneau prévient de la prochaine (nombre, force, ruche-mère ou non), avec une marge d'erreur qui se réduit quand on en sait plus sur les Zhol. Entre deux vagues, des accalmies pour reconstruire. Chaque monde a sa barre de population et sa barre de flotte, avec les vaisseaux matérialisés en flottes autour de la planète. Chaque assaut se joue à l'écran (tirs, onde de choc, pertes) et le monde passe par quatre âges : *L'Éveil*, *La Convergence*, *L'Assaut*, *Le Fléau*. Il y a des éclaireurs, des essaims et, cinq fois dans la partie, une ruche-mère. Elles s'adaptent : celles qui arrivent après des Janus engagés apprennent à les viser, et celles qui ont buté sur un blocus assimilent plus vite.

Quand le blocus d'un système s'effondre, il reste des survivants. Les Zhol ne détruisent pas le monde : ils s'en servent comme **base** et un raid en part toutes les quelques manches vers ses voisins. Tu choisis :

- **Libérer** : des Janus préparent l'assaut (2 manches au moins) puis détruisent la ruche. Ça coûte du **temps**, des **Janus** et des **vaisseaux** perdus. En attendant, la base continue ses raids.
- **Détruire** à l'antimatière : **aucun vaisseau**, mais une part de ta **production** est immobilisée (environ 0,8 manche de production, soit autant de vaisseaux non construits), et le monde est perdu avec ses survivants et son bonus. Tu peux le décider à tout moment depuis la fiche du monde.

Le dilemme : dépenser des vaisseaux pour sauver un monde, ou de l'industrie pour le sacrifier.

Pour ne pas être interrompu à chaque chute, la doctrine propose une politique **automatique** : détruire s'il y a plus de N mondes tombés, sinon libérer si tu as au moins N vaisseaux disponibles et assez de Janus, sinon détruire (ou tenir). Un bouton « Automatiser » dans la fenêtre de choix l'active.

## La bulle

Les mondes humains forment une bulle de 100 années-lumière de diamètre : un **cœur**, une **couronne** et des **confins**. Les ruches viennent de toutes les directions et frappent d'abord les confins ; au fil des âges le front se rapproche du cœur : 95 % des attaques visent les confins au début de la partie, 50 % à la fin (le reste se déplace vers la couronne puis le cœur). S'il n'y a plus de monde aux confins, le front recule vers l'intérieur.

Trois sortes de forces, trois rythmes :

- les **vaisseaux orbitaux** ne bougent pas, jusqu'à la technologie *Voyage commun* ;
- les **flottes conventionnelles** (Relats) traversent la bulle à **1 AL par an**, soit des décennies pour aller d'un bord à l'autre : elles partent avant l'attaque ou elles arrivent trop tard, et celles en route ne défendent personne ;
- les **Janus** sautent instantanément, mais ils sont chers et peu nombreux.

La doctrine règle la part de production en flottes Relats et leur comportement (rester au chantier, répondre aux menaces, se répartir en temps calme).

## Les mondes

La bulle compte 100 mondes au départ, répartis de façon inégale : 45 au cœur, 35 en couronne, 20 aux confins, avec des amas et des vides. La molette zoome, le glisser déplace la carte, le double clic recentre ; les noms n'apparaissent qu'en zoomant ou sur le monde sélectionné. Cliquer sur un monde ouvre sa fiche : une image, une courte notice, ce qu'il apporte à toute l'humanité, les attaques connues et l'envoi de renforts.

Chaque monde a un type (monde d'archives, minier, océan, glacé, observatoire, forteresse…) et donne un **bonus** à tant qu'il tient : production, recherche, coût des vaisseaux ou des Janus, évacuations, interceptions. Perdre un monde fait donc perdre sa population **et** son bonus. Un indicateur au-dessus de chaque monde annonce la prochaine attaque connue en années (« ⚠ 15 ans »), ou « assiégé », et l'arrivée des renforts (« 🛡 20 ans »).

**Envoyer des renforts** : on choisit un nombre de vaisseaux et les flottes Relats les plus proches partent d'abord (le plan et les délais s'affichent avant de valider). Une flotte déjà en route ne peut pas être réaffectée.

## Ce que demande chaque âge

À chaque âge, les ruches ont un comportement dominant : un **besoin principal** et un **besoin secondaire** parmi Défense, Lance, Savoir, Industrie et Vigilance, tirés au sort à chaque partie. Au début d'un âge tu choisis une **posture** (dix possibles, pures ou hybrides) ; ta stratégie de siècle, tes voies de recherche et tes événements apportent aussi des étiquettes. Plus elles couvrent ce que demande l'âge en cours, plus ta défense est efficace, et plus tes pertes diminuent.

Aucun choix n'est mauvais en soi : la même posture qui sauve un âge est presque inutile à l'âge suivant. Changer de posture en cours d'âge coûte deux manches de réorganisation. Ce que les ruches demandent ne se révèle qu'avec la recherche sur les Zhol.

Les fins possibles : défaite, survie, victoire amère, victoire, **contre-offensive** (trois âges sur quatre bien servis) et **victoire totale** (les quatre âges répondus avec précision, les cinq ruches-mères repoussées, trois planètes détruites au plus).

## Tout passe par la doctrine

Dans le mode saga il n'y a aucun ordre manuel : vaisseaux, Janus, recherche, interceptions et évacuations sont décidés par ta doctrine (budget, mode de répartition, garnison, automatismes, règles) et par tes choix (conseils, événements, systèmes tombés). L'onglet **Graphiques** trace, manche après manche, la population, la défense contre la menace, la production de vaisseaux et de pilotes Janus, la flotte disponible, les pertes, l'économie et les technologies. Les ordres manuels n'existent plus que dans le mode classique (`--classic`).

## Les conseils de siècle

Tous les cent ans (et au tout début), le temps s'arrête. Tu choisis :

- une **stratégie du siècle** parmi trois tirées au sort (bouclier, lance, savoirs, économie de guerre, vigilance, union sacrée). Chacune a un bonus et un prix, pour vingt manches ;
- une **voie de recherche** parmi trois : celle que tu prends ouvre de nouvelles technologies dans l'arbre (marquées ★), les deux autres n'existeront pas dans cette partie. Les événements ouvrent aussi des pistes (un fragment Zhol étudié, un code capturé, un pilote de légende…).

Deux parties ne donnent donc pas le même arbre. Le temps s'arrête aussi à chaque événement, et à chaque vague annoncée si tu coches l'option dans la doctrine.

## Ce qui se passe pendant que le temps file

- Des **événements** surviennent toutes les dix manches environ : un fragment Zhol dormant, des Relats qui réclament de l'autonomie, un Vesti qui se propose pour un sacrifice, une crise énergétique… Chacun a un choix prudent et un choix audacieux. Ta doctrine peut trancher à ta place (prudent, audacieux) ou arrêter le temps pour te demander.
- Des **jalons** (première ruche-mère repoussée, 25 blocus tenus d'affilée, une branche complète…) et un journal de faits marquants.
- Un panneau de **puissance** : défense contre menace, effet cumulé des technologies, prochaine vague.
- À la fin, un **bilan** : ce qui s'est passé, le pire moment, quelles règles de ta doctrine ont réellement joué, tes choix et les systèmes perdus.

## La doctrine

C'est la stratégie que tu écris avant de lancer le temps, et que tu peux modifier à tout moment :

- la **part du budget** de chaque poste ;
- la **répartition des vaisseaux** (selon la menace, la population, ou équilibrée) ;
- la **politique face à un système tombé** (libérer si possible, toujours tenir, toujours détruire, ou t'arrêter pour demander) ;
- une **garnison minimale** par système et le **style face aux événements** ;
- une **file de recherche** ordonnée ;
- des **automatismes** (interception, évacuation) et des **règles « si… alors… »** (par exemple : *si l'année dépasse 300, passer 60 % du budget en vaisseaux*, ou *s'arrêter si la menace dépasse 800*).

Les automatismes et les règles ne sont pas disponibles au départ : ce sont des technologies qui les débloquent.

## L'arbre technologique

La part de production que tu donnes à la recherche fait gagner des **points de recherche**. Chaque point, **tu le places toi-même** dans l'arbre : le temps s'arrête et une fenêtre propose les technologies disponibles, avec leur effet et leur coût (autant de points que leur palier). Tu ne pourras pas tout débloquer, donc ce que tu choisis oriente la partie : défense, Janus et Relats, savoir sur les Zhol, société et logistique. Les bonus sont forts (jusqu'à +50 % de puissance, -25 % de coût…), alors un mauvais ordre se paie. « Plus tard » garde tes points, et « Automatiser » laisse ta doctrine les dépenser selon ta file de recherche.

Les technologies ouvrent aussi des capacités : interception et évacuation automatiques, règles « si… alors… », voyage commun des flottes orbitales, colonies, évacuation en secret quand on détruit une planète, programme d'hybridation (très puissant mais à l'alignement incertain). Les voies de siècle et les événements ajoutent des technologies ★ propres à ta partie. Les colonies se fondent toutes seules une fois les bonnes technologies acquises.

![L'arbre technologique](docs/technologies.png)

![Les graphiques de la partie](docs/graphiques.png)

![La fiche d'un monde](docs/monde.png)

On ne peut pas tout débloquer : les choix de recherche et de budget décident de la partie. Un joueur automatique qui choisit au hasard sauve en moyenne environ 62 % de la population ; un joueur qui connaît les besoins de chaque âge en sauve environ 82 % (mesuré sur 16 parties, les victoires totales restent rares) (mesuré sur 12 parties) (`python -m vesti saga --bot informed`).

## Lancer

```bash
./play.sh                         # crée l'environnement au premier lancement, puis ouvre le jeu
./play.sh --seed 7 --port 9000    # même carte et mêmes ruches à chaque fois, autre port
./play.sh --classic               # campagne classique de 200 ans, sans technologies, manche par manche
./play.sh --no-open               # sans ouvrir le navigateur
./play.sh --stop                  # tue un serveur resté actif (Ctrl+C l'arrête aussi)
./servers.sh                      # liste les serveurs Vesti qui tournent et propose de les arrêter
./servers.sh kill 2               # arrête le n° 2 de la liste (ou un PID) ; « kill all » les arrête tous
```

Sans le script : `pip install -e .` puis `python -m vesti serve --open`. Le serveur n'écoute que sur `127.0.0.1`.

Dans le jeu, **▶ Lancer** fait tourner le temps. Après chaque choix (conseil, posture, événement, système tombé) le temps repart tout seul ; l'onglet **Situation** montre la flotte humaine par zone, les prochaines attaques avec leur délai et la défense sur place, et les flottes en route (×1, ×3, ×10 ou ×40). La partie s'arrête toute seule si une de tes règles le demande, ou si un système tombe et que tu as choisi d'être consulté. L'onglet **Ordres manuels** permet d'ajouter des ordres par-dessus la doctrine pour une manche.

## Bots et statistiques

```bash
pip install -e '.[dev]'
python -m vesti saga --preset science --games 30                  # doctrine type sur 1000 ans
python -m vesti run --bot heuristic --seed 7 --gif campagne.gif   # campagne classique + GIF
python -m vesti bench --bot heuristic --games 200                 # statistiques du mode classique
python -m pytest
```

## Où en est le projet

C'est un prototype jouable : moteur, carte procédurale, arbre technologique, doctrine programmable, interface web, bots, tests et CI. L'équilibrage est un premier jet, réglé par simulation sur les doctrines types, et je n'ai pas encore vu beaucoup de vraies parties humaines. Les sons sont doux et désactivés par défaut (bouton 🔇). L'interface dessine tout en vectoriel (miniatures de mondes générées par type) ; le bouton « 🖼 Assets » affiche à la place les images de `assets/` (placeholders pour l'instant, à remplacer par de vrais visuels sous le même nom). Les noms viennent de l'univers de Kelora, tous les chiffres sont inventés pour le jeu.

À venir : brancher les vrais visuels, des ruches dont les stratégies évoluent d'une partie à l'autre, un bot plus malin et des objectifs de fin différents.

## Assets graphiques

Les visuels (`assets/`) sont actifs par défaut ; le bouton 🖼 revient au rendu vectoriel. Ce sont des prototypes issus de deux planches conceptuelles (`tools/assets_src/`, reconstruisables avec `python tools/assets_src/build_assets.py`). Pour remplacer un visuel, garde le même nom et les mêmes dimensions (voir `assets/README.md`). `tools/gen_placeholders.py` ne remplace plus un fichier existant sans `--force`.
