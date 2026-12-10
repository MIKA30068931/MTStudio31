---
name: mt-studio-video-avatar-heygen
description: Produire une vidéo verticale avec l'avatar HeyGen de Michael (plusieurs plans de caméra, clips insérés, voix française) et suivre les crédits. À utiliser pour une vidéo promo (agents IA, service de montage), un nouveau plan d'avatar ou un rendu en scènes.
---

# Vidéo avatar HeyGen

Lire d'abord `mt-studio-regles-de-travail`. Pas de HeyGen sans accord sur les crédits.

## Identifiants
- Groupe d'avatars `bd9070546835490bb72adb0b5c21b5c5` (« tetart michael »). Même tenue civile, trois cadrages : plan large `98d9a3ef84d735f7b4396ec011b7a438`, gros plan `1535889157812f734264b5d1e039c616`, plan d'ensemble `753d5c8c28b819c3c3b8cd4c0c05e346`.
- Voix par défaut `2e6d50d36d704b94b98121c733cd784f` avec `engine_settings.engine_type: heygen_voice`.
- Ne pas changer de tenue en cours de vidéo (rejeté : « ça fait bizarre »). Alterner uniquement les cadrages.

## Procédure
1. Écrire le script (phrases courtes, « je », promesses vraies uniquement). Annoncer clairement les scènes.
2. Préparer les clips (voir `mt-studio-montage-video`), 9:16, mp4.
3. Les envoyer : `create_asset_upload` → PUT sur l'URL signée avec les en-têtes `content-type` et `x-amz-server-side-encryption: AES256` → `complete_asset_upload` → `bulk_asset_statuses` jusqu'à « completed » (ne pas lancer avant).
4. `create_video_from_studio` : scènes `avatar_video`, `video` (avec `playback`: loop / freeze / fit_to_scene, `mute`) ou `image`. Plan de coupe : alterner gros plan / plan large / plan d'ensemble toutes les 1–2 phrases.
5. `get_video` jusqu'à « completed ». Si les images HeyGen sont bloquées par le proxy (403), le dire et donner le lien ; ne pas contourner.
6. Carte de fin sans la mention « vidéo générée avec IA » seulement si Michael l'a demandé ; garder la case YouTube « contenu modifié ou synthétique » cochée.

## Coûts et cadence
- Environ 0,3 crédit/seconde en rendu studio, environ 1,5 crédit/seconde pour un clip Studio Créatif. Forfait 600 crédits/mois (reset le 9 de chaque mois). Une vidéo d'environ 70–80 s par semaine suffit.
- Nouveau look : `create_look_remix` (image d'identité en URL publique, 1 à 15 min) puis `create_photo_avatar` pour l'ajouter au groupe.

## Dernière version produite
v4 `588cc63278062815260a742dcadc6f41` (78,6 s) : porte → gros plan → plan large → clip Telegram → devis manuscrit → gros plan → peintre → plan d'ensemble → avant/après → gros plan → carte de fin.
