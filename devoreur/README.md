# Gloup, le dévoreur d'univers

Jeu 3D dans le navigateur (Three.js). Ouvrir `index.html` suffit.

7 niveaux : la crypte, le château, la ville, les villes et pays, les planètes, les étoiles, l'univers.

Image : étalonnage par niveau, halo, reflets planaires, rayons volumétriques et brume. Le bouton « Image » change la qualité.

Commandes : flèches ou ZQSD, ou glisser avec la souris / le doigt.

- `npm install` puis `npm run build` : reconstruit `index.html` depuis `src/`.
- `node tests/visuel.mjs` : captures des 7 niveaux et contrôle des erreurs graphiques.
- `npm test` : tests Playwright (clavier, téléphone, et un robot qui finit les 7 niveaux).
