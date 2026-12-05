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

## Lancer

```bash
pip install -e '.[dev]'
python -m vesti run --bot heuristic --seed 7 --gif campagne.gif   # une campagne + GIF
python -m vesti bench --bot heuristic --games 200                 # statistiques
python -m pytest
```

Les bots disponibles sont `random` et `heuristic`. Sur 150 campagnes, le premier sauve en moyenne 2 % de la population, le second 48 %.

## Où en est le projet

C'est un prototype. Le moteur, les bots, les tests et le rendu GIF fonctionnent, mais il n'y a pas encore d'interface pour jouer soi-même. L'équilibrage est un premier jet. Les noms viennent de l'univers de Kelora, tous les chiffres sont inventés pour le jeu.

À venir : une interface web pour jouer, des ruches dont les stratégies évoluent d'une campagne à l'autre, et un bot plus malin.
