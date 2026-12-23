# Le Sang de Glencairn

Jeu 3D dans le navigateur : le Comte Alasdair parcourt un château écossais et relève
cinq défis de vampire avant de regagner son cercueil.

## Jouer

Ouvrir `jeu/index.html` dans un navigateur récent (double-clic). Aucun serveur ni connexion requis.

| Commande | Action |
|---|---|
| ZQSD / flèches, Maj | se déplacer, courir |
| E / Espace | mordre, agir |
| F | chauve-souris (consomme du sang) |
| R / T, glisser la souris (haut/bas, gauche/droite), molette | caméra à l'épaule |
| M | couper le son |
| Tactile | pouce gauche pour bouger, boutons à droite |

## Les défis

| Défi | Lieu | But |
|---|---|---|
| La Soif | Cave (nord-ouest) | 8 rats en 45 s |
| Le Grimoire maudit | Bibliothèque (ouest) | répéter l'ordre des flammes, 3 manches |
| La Chasse | Salle des gardes (nord) | mordre 3 chasseurs par derrière |
| Les Rayons de l'aube | Chapelle (est) | atteindre la relique sans toucher la lumière |
| Les Ailes de la nuit | Cour (nord-est) | 7 anneaux en vol au-dessus du gouffre |

## Modifier le jeu

- `blender/construire_chateau.py` : tout le château et les personnages sont modélisés par ce script.
- `assets/chateau.blend` : la scène, à ouvrir dans Blender (le script la régénère et écrase les retouches manuelles).
- `src/jeu.js` : règles, défis, commandes. `src/page.html` : interface.
- `src/ambiance.js` : ciel, lune, cathédrale, écran titre, textures et halos.

Textures de pierre, de dalles et de bois : [Poly Haven](https://polyhaven.com) (licence CC0) —
`worn_rock_natural_01`, `monastery_stone_floor`, `dark_wood`.

```sh
pip install bpy==5.3.1          # Python 3.13, ou Blender installé
python blender/construire_chateau.py --rendu
npm install && npm run build    # recrée jeu/index.html
```
