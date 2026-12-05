# Vesti

[![CI](https://github.com/DmHoly/Vesti/actions/workflows/ci.yml/badge.svg)](https://github.com/DmHoly/Vesti/actions/workflows/ci.yml)

Un jeu de gestion dans l'univers de Kelora. Les ruches Zhol convergent vers l'espace humain, et tu diriges les Vesti : 200 ans, 12 systèmes, trop peu de vaisseaux et des décisions qui ne sont pas belles.

![Une campagne jouée par le bot heuristique](docs/campagne.gif)

*Une campagne complète jouée par le bot. Le rouge est une ruche, les points blancs sont la défense. Un système vert est intact, un orange est contaminé, un rouge est tombé et une croix grise est détruit.*

## Le principe

Une manche dure 5 ans. À chaque manche, la production (qui dépend de la population encore vivante) se dépense entre :

- **des vaisseaux** de défense, fixes, sur un système ;
- **des Janus**, chers et lents à produire (3 manches), mais mobiles et très puissants. On les envoie en défense, en interception ou pour libérer un système tombé ;
- **la recherche**, qui lève peu à peu le brouillard sur les Zhol : *une civilisation ? un essaim ? un virus ? une intelligence ?* Les estimations de force des ruches deviennent plus fiables, et au dernier palier arrivent les hybrides, puissants mais à l'alignement incertain ;
- **des évacuations** d'un système vers un autre.

Quand le blocus d'un système s'effondre, il reste des survivants et il faut choisir :

- **Tenir** : on tente de libérer le système avec des Janus. Sinon la ruche l'assimile et repart vers un voisin, avec un second front.
- **Détruire** la planète à l'antimatière : plus de second front, mais les survivants meurent. Personne n'en parlera.

Les ruches apprennent au fil de la campagne : celles qui arrivent après des Janus engagés apprennent à les viser, et celles qui ont buté sur un blocus assimilent plus vite.

## Jouer

```bash
./play.sh                         # crée l'environnement au premier lancement, puis ouvre le jeu
./play.sh --seed 7 --port 9000    # même campagne à chaque fois, autre port
./play.sh --no-open               # sans ouvrir le navigateur
./play.sh --stop                  # tue un serveur resté actif (Ctrl+C l'arrête aussi)
```

Sans le script : `pip install -e .` puis `python -m vesti serve --open`.

![L'interface de jeu](docs/interface.png)

La carte montre l'état de chaque système, les ruches en approche (avec une estimation de leur force, d'autant plus fiable que la recherche avance) et les ordres que tu as donnés. À droite : les décisions urgentes, les ordres de la manche, les ruches, le système sélectionné et le journal. Le bouton **Conseil du bot** remplit les ordres avec ce que ferait le bot heuristique, ce qui aide pour apprendre. Le serveur n'écoute que sur `127.0.0.1`.

Pour un défi reproductible, `python -m vesti serve --seed 7` rejoue la même campagne.

## Bots et statistiques

```bash
pip install -e '.[dev]'
python -m vesti run --bot heuristic --seed 7 --gif campagne.gif   # une campagne + GIF
python -m vesti bench --bot heuristic --games 200                 # statistiques
python -m pytest
```

Les bots disponibles sont `random` et `heuristic`. Sur 150 campagnes, le premier sauve en moyenne 2 % de la population, le second 48 %.

## Où en est le projet

C'est un prototype jouable. Le moteur, les bots, l'interface web, les tests et le rendu GIF fonctionnent. L'équilibrage est un premier jet, et l'interface dessine tout en vectoriel : les visuels de `assets/` ne sont pas encore branchés. Les noms viennent de l'univers de Kelora, tous les chiffres sont inventés pour le jeu.

À venir : brancher les vrais visuels, des ruches dont les stratégies évoluent d'une campagne à l'autre, et un bot plus malin.
