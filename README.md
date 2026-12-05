# VESTI

[![CI](https://github.com/DmHoly/Vesti/actions/workflows/ci.yml/badge.svg)](https://github.com/DmHoly/Vesti/actions/workflows/ci.yml)

**Mille ans. Cent mondes. Pas assez de vaisseaux.**

Un jeu de stratégie dans l'univers de Kelora. Les ruches Zhol se sont réveillées et convergent vers l'espace humain. Tu diriges les Vesti : tu n'ordonnes pas chaque manche, tu **écris une doctrine**, tu tranches aux grands moments, puis tu regardes l'histoire se dérouler.

![Une partie, de l'an 0 à l'an 1000](docs/campagne.gif)

## Le jeu en bref

- **Une carte différente à chaque partie** : cent mondes dans une bulle de cent années-lumière, du cœur protégé aux confins en première ligne.
- **Quatre âges de guerre** (l'Éveil, la Convergence, l'Assaut, le Fléau) : chaque âge demande autre chose, et ta posture, ta stratégie et tes recherches doivent y répondre.
- **Une doctrine, pas des ordres** : budget, flottes mobiles, règles « si… alors… », politique face aux mondes tombés. Elle s'applique d'elle-même pendant que le temps file.
- **Des choix qui coûtent** : un monde tombé devient une base zhol. Tu peux le libérer (du temps, des Janus, des vaisseaux perdus) ou le détruire à l'antimatière, et perdre ses survivants.
- **Un arbre technologique** où chaque point se place à la main. On ne peut pas tout débloquer : ce que tu choisis oriente la partie.
- **Un bilan à la fin** : ce qui a tenu, ce qui est tombé, tes règles, tes conseils, tes choix.
- **Un menu vivant** : classement de tes meilleures et pires parties, 15 succès, tutoriel en jeu.

## En images

| | |
|---|---|
| ![La carte, la situation et la frise du temps](docs/interface.png) | ![La fiche d'un monde](docs/monde.png) |
| *La carte, le tableau de bord et la frise des âges* | *Chaque monde apporte un bonus à toute l'humanité* |
| ![L'arbre technologique](docs/technologies.png) | ![Les graphiques de la partie](docs/graphiques.png) |
| *L'arbre : tu places chaque point* | *Population, défense et menace sur mille ans* |

![Le menu principal](docs/menu.png)

## Jouer

Il faut Python 3.10 ou plus.

```sh
./play.sh
```

Le script crée l'environnement au premier lancement et ouvre le jeu dans le navigateur (`127.0.0.1:8000`). Sans le script : `pip install -e .` puis `python -m vesti serve --open`.

Au premier lancement, le tutoriel en jeu t'explique l'essentiel : choisir un monde, lancer le temps, trancher un dilemme.

## Pour les curieux

- Moteur et serveur en Python seul (aucune dépendance), interface en un seul fichier HTML.
- Des joueurs automatiques mesurent l'équilibrage : `python -m vesti saga --bot informed`. Un joueur au hasard sauve environ 62 % de la population, un joueur qui comprend les âges environ 82 %. La victoire totale reste rare.
- Les visuels (`assets/`) sont des prototypes remplaçables ; ce qui manque est listé dans `assets/TODO.md`.
- La musique d'ambiance (une piste par âge, plus menu, victoire et défaite) est générée en local avec ACE-Step 1.5 : `tools/musiclab/gen_music.py`.
- Les images peuvent se produire en local avec un modèle de diffusion : `./assetlab.sh` (voir `tools/assetlab/README.md`).
- Tests : `python -m pytest`.

MIT. Un jeu fait avec l'aide d'une IA.
