# Atelier d'assets

Petite interface locale pour produire les images du jeu : elle liste ce qu'il faut remplacer (le manifeste + intro, événements, médailles, fin), génère plusieurs candidats avec un modèle local, et range celui que tu choisis au bon endroit, à la bonne taille.

```sh
./assetlab.sh --install-gpu   # une seule fois : PyTorch ROCm + diffusers (plusieurs Go)
./assetlab.sh                 # http://127.0.0.1:8800
./assetlab.sh --mock          # test sans GPU (images factices)
./assetlab.sh --stop          # arrête l'atelier
```
Si la roue PyTorch par défaut (`rocm6.4`) ne convient pas : `ROCM_INDEX=rocm7.0 ./assetlab.sh --install-gpu`.

## Utilisation
1. À gauche : la liste. Pastille rouge = manquant, grise = présent (à vérifier), verte = fait ici, bleue = validé. Le filtre « À faire » masque ceux que tu as faits ou validés.
2. Clique un asset : tu vois l'image actuelle, sa taille, sa transparence et un prompt prérempli (à modifier).
3. **Générer** produit 1 à 12 candidats (seed aléatoire ou fixée).
4. **Utiliser** recadre l'image à la taille exacte, détoure si l'asset est transparent, sauvegarde l'ancienne dans `tools/assetlab/out/backup/` et écrit le fichier dans `assets/`. **Rétablir** remet la dernière sauvegarde.
5. **Marquer comme validé** pour sortir un asset existant de la liste « À faire ».

Le style commun (bleu nuit et or) et le négatif se règlent dans « Réglages du modèle ».

## Installation du moteur (AMD, Linux)
Il faut un PyTorch pour ROCm, puis :
```sh
python -m venv .venv-lab && . .venv-lab/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/rocm7.1   # adapte à ta version de ROCm
pip install diffusers transformers accelerate safetensors pillow sentencepiece protobuf
pip install rembg onnxruntime                                           # facultatif : meilleur détourage
```
Sans `rembg`, le détourage est une simple clé de couleur sur le fond uni (suffisant pour des médailles bien isolées). Le premier lancement télécharge le modèle (plusieurs Go). Vérifie que PyTorch voit la carte : `python -c "import torch;print(torch.cuda.is_available())"`.

Modèles proposés : **SDXL** (léger, recommandé pour 16 Go) et **FLUX.1 schnell** (Apache 2.0, plus lourd, déchargé en mémoire système). Tu peux aussi indiquer un dossier de modèle local dans les réglages.

## Limites
- Les bandeaux très larges (32:9) sont générés en 2:1 puis recadrés au centre.
- Pas encore d'image de référence pour imposer ton style : pour la cohérence, soigne le style commun, fixe la seed, ou entraîne un LoRA.
- Les fichiers `out/`, `state.json` et `config.json` restent locaux (ignorés par git).
