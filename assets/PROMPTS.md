# Prompts pour générer les assets (ChatGPT / image)

Marche à suivre : colle d'abord le **style commun**, joins `screens/title_screen.png` comme image de référence, puis envoie un prompt d'asset à la fois. Demande le format indiqué, puis redimensionne (ou recadre) à la taille exacte de `TODO.md` et enregistre sous le nom indiqué. Garde la même conversation pour rester cohérent.

## Style commun (à coller en premier)

> Direction artistique pour un jeu de stratégie spatiale nommé VESTI. Peinture numérique de science-fiction épique et sobre, dans le style de l'image jointe : palette bleu nuit profond et or luisant, lumière chaude à l'horizon, architecture de cités suspendues dorées, vaisseaux élégants à lignes pures, nuages lumineux. Ton grave et solennel, pas d'arcade, pas de cartoon. Les ennemis, les Zhol, sont des ruches organo-mécaniques anguleuses, rouge sombre et magenta, ni insecte ni robot, inquiétantes. Aucun texte, aucune lettre, aucun logo dans l'image, sauf si je le demande. Composition lisible, un sujet clair, bords nets.

## Bandeaux d'introduction (`story/story_1.png` à `story_5.png`) : format 16:5 panoramique, ~960x300

1. **story_1** (le silence) : « Bandeau panoramique 16:5. Aux marges de l'espace, des ruches Zhol inertes flottent dans le noir, immenses, anguleuses, rouge sombre, éteintes. Une petite sonde humaine dorée passe devant. Silence, échelle écrasante. »
2. **story_2** (l'éveil) : « Bandeau panoramique 16:5. Les ruches Zhol s'allument une à une, lueurs magenta, et se mettent en route vers une lointaine étoile bleue. Sentiment de menace qui s'éveille. »
3. **story_3** (ce qu'on ignore) : « Bandeau panoramique 16:5. Silhouette floue et mystérieuse d'une forme Zhol dans le brouillard stellaire, volontairement indéchiffrable, quelques lueurs rouges. Mystère. »
4. **story_4** (ce qu'on a) : « Bandeau panoramique 16:5. Flotte de vaisseaux de défense dorés en orbite d'un monde, et un vaisseau à saut précieux entouré d'un halo doré-cyan au premier plan. Force fragile. »
5. **story_5** (ton rôle) : « Bandeau panoramique 16:5. Table d'état-major holographique bleue montrant une carte de mondes, vue de dessus, mains posées dessus, lumière dorée. Décision, doctrine. »

## Bandeaux d'événements (`events/event_<id>.png`) : format 32:9, ~1280x360

Même consigne pour tous : « Bandeau panoramique 32:9, scène narrative, sans texte. » puis :

- **artefact** : un fragment Zhol inerte, cristallin, posé dans un laboratoire doré, lumière bleue d'analyse.
- **relats** : pilotes Relats en tenue culturelle sobre devant leur vaisseau, face à un officier Vesti, tension respectueuse.
- **refugees** : un convoi de petits vaisseaux civils arrive vers une cité dorée, lumières dans la nuit.
- **consortium** : un chantier orbital gigantesque en construction, coques en cours d'assemblage, étincelles dorées.
- **sacrifice** : un officier Vesti seul face à une immense ruche qui approche, vaisseau prêt à partir, lumière dorée contre rouge.
- **mutiny** : pilotes de Janus assis, casques sur les genoux, refusant de monter à bord, hangar sombre.
- **code** : une ruche capturée, immobilisée dans des champs d'énergie, flux de données bleus qui la parcourent.
- **energy** : centrale orbitale qui s'éteint par secteurs, villes qui s'assombrissent, panne en cascade.
- **hybrid** : une silhouette d'IA mi-dorée mi-organique, yeux lumineux, hésitante, inquiétante.
- **hero** : un pilote légendaire en combinaison dorée devant son vaisseau, regard fixe, foule floue derrière.

## Fin de partie

- **screens/game_over_total_victory.png** (16:9, 1920x1080) : « Les ruches Zhol se désagrègent, l'humanité regarde un ciel libre, cités dorées intactes, aurore éclatante, triomphe retenu et solennel. »

## Médailles de succès (`ui/achievement_<id>.png`) : carré 1:1, ~96x96, fond transparent

Style commun de la série : « Médaille ronde, cadre doré ciselé avec laurier, fond bleu nuit, un seul symbole au centre, très lisible à petite taille, fond transparent autour de la médaille. » Symbole central par succès :

| id | Symbole |
|---|---|
| first | fusée qui décolle |
| survie | bouclier entier |
| victoire | coupe |
| contre | deux épées croisées |
| totale | couronne à étoile |
| sauveur | globe terrestre intact |
| pacifiste | colombe |
| meres | tête de ruche-mère brisée |
| sacrifice | flamme unique |
| base | ruche rouge sur un monde |
| liber | chaîne brisée |
| savant | cristal ou fiole lumineuse |
| colon | pousse verte sur un monde |
| demi | sablier à moitié plein |
| tuto | livre ouvert |
