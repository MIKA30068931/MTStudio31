---
name: mt-studio-montage-video
description: Montage vidéo vertical 9:16 avec ffmpeg et Python (Pillow) aux couleurs de MT Studio 31 : recadrage, fond flou, textes en surimpression, scènes avant/après, carte de fin. À utiliser pour préparer des clips ou des miniatures.
---

# Montage vertical MT Studio

Lire d'abord `mt-studio-regles-de-travail`. Utiliser `python3 -I` pour tout fichier téléchargé, et le dossier scratchpad pour les fichiers temporaires.

## Charte
Cyan `#00E0FF`, bleu `#1E6BFF`, marine `#060914`, blanc. Polices Inter ExtraBold / Bold. Largeur de texte sûre ≤ 860–900 px sur 1080 px.

## Format
- Sortie 1080×1920, 30 i/s, mp4 H.264.
- Plan horizontal sur fond flou : fond = vidéo agrandie + flou, vidéo nette centrée.
- Recadrage suiveur : `crop=608:1080:'244+321*min(t/9,1)':0` puis `scale=1080:1920`.
- Surimpressions : texte dessiné avec Pillow en PNG transparent (fond arrondi), puis `overlay` ffmpeg avec `enable='between(t,a,b)'`.

## Scènes déjà faites (exemples étiquetés)
Clip Telegram (9 s), devis manuscrit, « MONTREZ VOTRE TRAVAIL » (peintre), « AVANT / APRÈS » (rouleau), ouverture de porte (clip de Michael, 9,5 s, muet), carte de fin « MT Studio 31 — Donnez vie à vos idées — mt-studio31.fr ».

## Miniature YouTube Short
- 1080×1920. Haut : « ARTISANS / FINI LES DEVIS / LE SOIR », icône Telegram et « Dictez votre devis dans Telegram », logo.
- Partir d'une capture plein format ; rogner 10 px de bords pour retirer les coins arrondis sombres ; ne pas recouvrir le visage. Signaler si une image est agrandie (flou).
