# Le Sang de Glencairn

Jeu 3D dans le navigateur : le Comte Alasdair parcourt un château écossais, reprend ses cinq sceaux
avant de regagner son cercueil, et ouvre quand il veut le Livre des Défis : seize nuits scénarisées.

## Jouer

Ouvrir `jeu/index.html` dans un navigateur récent (double-clic). Aucun serveur ni connexion requis : garder le dossier `jeu/` entier, la page charge les fichiers placés à côté d'elle.

| Commande | Action |
|---|---|
| ZQSD / flèches, Maj | se déplacer, courir |
| E / Espace | mordre, agir |
| F | chauve-souris (consomme du sang) |
| Espace / C en vol (▲ / ▼ au toucher) | monter, descendre |
| L (bouton livre) | ouvrir le Livre des Défis ; Échap met un défi en pause |
| H / V | hypnotiser celui qu'on regarde ; se dissoudre en brume quelques secondes |
| C (à pied) | bondir, esquiver, franchir un vide |
| E tenu | petites gorgées, volonté, traîner un corps, tourner une vanne, selon le défi |
| K | couper les présentations des pièces, ou les revoir |
| X | garder le pas (indispensable au bal) |
| 1 à 3 | répondre dans un dialogue |
| G / N / B | comparer sans l’étalonnage, sans le relief, sans les reflets |
| R / T, glisser la souris (haut/bas, gauche/droite), molette | caméra à l'épaule |
| M | couper le son |
| Tactile | pouce gauche pour bouger, boutons à droite |

La partie est gardée automatiquement dans le navigateur (toutes les 5 secondes, à chaque sceau et en quittant la page) :
« Continuer » la reprend. Elle ne suit pas d'un appareil à l'autre et s'efface à la victoire ou par « Nouvelle partie ».

## Les cinq sceaux

| Défi | Lieu | But |
|---|---|---|
| La Soif | Cave (nord-ouest) | 8 rats en 45 s |
| Le Grimoire maudit | Bibliothèque (ouest) | répéter l'ordre des flammes, 3 manches |
| La Chasse | Salle des gardes (nord) | mordre 3 chasseurs par derrière |
| Les Rayons de l'aube | Chapelle (est) | atteindre la relique sans toucher la lumière |
| Les Ailes de la nuit | Cour (nord-est) | 7 anneaux en vol au-dessus du gouffre |

## Le Livre des Défis

La partie en cours est mise de côté pendant un défi, puis rendue telle quelle. Les défis réussis restent marqués dans le navigateur.

| Défi | Décor | But |
|---|---|---|
| Le Régime strict | village de Kilbrae, sous la brume | sortir du quartier bouclé sans tuer un humain |
| Sangs nobles uniquement | Grande Salle | mordre l'inquisiteur, le duc et l'alchimiste, personne d'autre |
| Contre-la-montre sanguin | pont en ruine, sous l'orage | courir de proie en proie, puis sauter le pont-levis |
| Résistance à la frénésie | marché nocturne | traverser la foule sans mordre |
| Danse avec l'aube | toits du château | gagner la lucarne, d'ombre en ombre |
| Zéro brûlure | cachots, crypte, cuisines | atteindre l'écluse sans toucher une flamme |
| Sans invitation | château aux portes bénies | voler l'acte de propriété et ressortir par le balcon |
| Vampire « pur jus » | terrasse | vaincre Maître Corvin sans pouvoirs |
| Invisible de bout en bout | camp des chasseurs | vider le camp sans une alerte |
| Le Duel au sol | ruelles de Kilbrae | rattraper le renégat à pied |
| Domination en chaîne | Salle des Gardes | faire s'entretuer la garnison depuis le rideau |
| Le Bal des Masques | Salle du Trône | écouter, flatter, isoler la cible, revenir danser |
| Protéger le bétail | village sous la neige | arrêter les incendiaires sans se trahir |
| Zéro témoin | grande place | tout effacer en trente secondes |
| Le Pieu au cœur | château, un seul point de vie | regagner la Chambre du Comte |
| Sans repos | forêt, village, château | quatre nuits d'affilée, blessures comprises |

## Le château

Rez-de-chaussée : Grande Salle (table du banquet, deux escaliers, balcon), crypte, cuisines, cachots, bibliothèque, chapelle,
salle des gardes, cave, cour. Étage : salle du trône, chambre du Comte, bain de sang, fiancées, laboratoire, portraits,
salon de musique, terrasse. À la première visite, un court plan de cinéma présente chaque pièce avec le Comte (une touche pour passer). Dehors : le village de Kilbrae, le camp des chasseurs, le pont en ruine, le loch, la cathédrale.

## La forêt et le ciel

Deux portes mènent dehors : au sud de la crypte (derrière le cercueil) et à l'ouest de la bibliothèque.
Cerfs, biches et renards y vivent ; ils fuient au bruit de la course. Mordre un animal rend du sang,
que le vol consomme.

- **Loups** : deux meutes (trois et deux loups). Elles encerclent le Comte, puis bondissent un loup après l'autre (8 points).
  L'anneau du loup qui charge devient blanc : c'est le moment de le mordre (+30). Une meute décimée s'enfuit.
- **Chasseurs** : quatre hommes patrouillent sur les sentiers, torche et arbalète en main. Repéré, le Comte essuie un carreau
  (12 points) puis une charge au pieu (13 points), et le cor alerte les voisins. On les sème derrière les arbres, en volant
  haut ou en rentrant au château. Mordus par derrière, ils rendent 40 points de sang.

Sur la carte : animaux en vert, loups en mauve, chasseurs en orange ; tout ce qui vous poursuit passe au rouge.

En chauve-souris, on survole librement les murs, la forêt et la cathédrale.

## Sources des modèles

| Élément | Source | Licence |
|---|---|---|
| Comte, chasseurs, invités du bal et Maître Corvin (visage, vêtements, squelette) | [ara3d](https://www.npmjs.com/package/ara3d), d'après MakeHuman | code MIT, données CC0 |
| Animations (marche, course, coup, chute) | ara3d et CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu, financée par NSF EIA-0196217) | libres d'usage, revente des mouvements seuls interdite |
| Cerf, biche, renard, loup | [Quaternius](https://quaternius.com) (Ultimate Animated Animals), via `@netforge/asset-library-files` | CC0 |
| Mobilier, statues, rats, fougères, rochers, souches | [Poly Haven](https://polyhaven.com) | CC0 |
| Bruitages (pas, vent, feu, loups, chouettes…) | [Kenney](https://kenney.nl), auteurs d'OpenGameArt et de Freesound (FSD50K), via [`game-sound-effects`](https://www.npmjs.com/package/game-sound-effects) | CC0 |
| Cloche (`glas.mp3`) | Fabriquée avec [earshot](https://github.com/Leonxlnx/earshot) (MIT) | Libre d'usage |
| Musique, cor et notes du grimoire | composition originale, `outils/composer_musique.py`, jouée avec les instruments enregistrés [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) | échantillons CC0 |

L'image de l'écran titre (`assets/images/titre.jpg`) a été générée avec Kling AI.

- `personnages/*.json` : apparence du comte et du chasseur (`npm run persos` pour les reconstruire), de la dame, du noble et de Maître Corvin (`outils/refaire_invites.sh`). Masques, tricornes, jabots, plumes et capes sont taillés par `src/figurants.js`.
- `outils/telecharger_polyhaven.py <dossier> <noms…>` puis `outils/optimiser.mjs` : ajouter un meuble.

## Modifier le jeu

- `blender/construire_chateau.py` : tout le château et les personnages sont modélisés par ce script.
- `assets/chateau.blend` : la scène, à ouvrir dans Blender (le script la régénère et écrase les retouches manuelles).
- `blender/grande_salle.py`, `blender/pieces.py` : la Grande Salle, l'étage et les pièces du château.
- `src/defis.js` : moteur des seize défis (regards des gardes, pouvoirs, ouvertures, bilans). `src/epreuves1.js` et `src/epreuves2.js` : une entrée par défi. `src/livre.js` : Livre, jauges, dialogues.
- `src/figurants.js` : villageois, soldats, nobles masqués et leurs costumes. `src/lieux.js` : village, camp, pont.
- `src/presentations.js` : plans de présentation des pièces. Une vidéo `jeu/cinematiques/<pièce>.mp4`, déclarée dans `VIDEOS`, remplace le plan calculé.
- `src/etages.js` : planchers, escaliers, collisions et pièces visibles. `src/decors.js` : portraits d’ancêtres, bain de sang, grand orgue.
- `src/etalonnage.js` : étalonnage par lieu et par défi (`LOOKS`). `src/volumetrie.js` : brume et rayons. `src/relief.js` : normal mapping. `src/miroir.js` : reflets plans des dalles et du loch.
- `src/demarche.js`, `src/habits.js` : démarche du Comte, cape et cheveux. Son visage vient de la photo fournie par MT Studio.
- `outils/essais/` : un robot joue chaque défi. `node outils/essais/jouer.cjs n=3 regime bal`, `node outils/essais/echecs.cjs echecs` et `… menus` (Playwright requis).
- `src/jeu.js` : règles, sceaux, commandes. `src/page.html` : interface.
- `src/foret.js` : relief, arbres, sentiers, cimetière. `src/faune.js` : comportement des animaux.
- `src/toitures.js` : ardoises, plomb, lucarnes, cheminées, faîtage et flèches des tours (tout est dessiné par le code).
- `src/chasseurs.js` : patrouilles, vision, poursuite et tirs des chasseurs en forêt.
- `src/sons.js` : bruitages placés dans l'espace, ambiances et musiques. `src/sauvegarde.js` : partie gardée dans le navigateur.
- `outils/composer_musique.py <échantillons> assets/sons` et `outils/preparer_sons.sh <paquet>/public/sounds assets/sons` : refaire les sons (ffmpeg et numpy requis).
- `src/pelage.js` : poils des animaux, en couches orientées. `blender/affiner_animaux.py` : corps lissé, robe et sens du poil, à partir de `blender/animaux_source/` (`npm run animaux`, avec le `python` où `bpy` est installé).
- `src/flammes.js` : flammes animées des torches, bougies et de la cheminée.
- `src/modeles.js` : chargement des modèles réalistes et animations.
- `src/ambiance.js` : ciel, lune, cathédrale, écran titre, textures et halos.

Textures de pierre, de dalles et de bois : [Poly Haven](https://polyhaven.com) (licence CC0) —
`castle_wall_slates`, `medieval_blocks_03`, `monastery_stone_floor`, `dark_wood`, `leaves_forest_ground`, écorce de `fir_tree_01`.

```sh
pip install bpy==5.3.1          # Python 3.13, ou Blender installé
python blender/construire_chateau.py --rendu
npm install && npm run build    # recrée jeu/ : index.html, jeu.<empreinte>.js, titre.<empreinte>.jpg et paquets/*.js
```

Le dossier `jeu/` contient une page légère, le moteur et six paquets de données (château, objets, personnages, forêt, images, sons). Chaque nom porte l'empreinte de son contenu : un paquet qui n'a pas changé garde son nom et reste dans le cache du navigateur. Limites d'un artifact : 32 Mio par fichier, 64 Mio par envoi.
