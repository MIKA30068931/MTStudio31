---
name: mt-studio-prospection-recherche
description: Recherche automatique de prospects à Toulouse (Google Places) chaque dimanche à 10 h : agences immobilières, créateurs de contenu, artisans, restaurants. À utiliser pour la lancer, la tester, régler les volumes ou diagnostiquer des fiches ou e-mails incorrects.
---

# Recherche de prospects du dimanche

Workflow n8n `qyQletJWEwLZIMsi` (« Recherche de prospects (dimanche et Telegram) »), aussi appelé par l'assistant Telegram. Lire `mt-studio-prospection-pipeline` d'abord.

## Étapes
1. **Recherche** Google Places, une requête par type : « agence immobilière Toulouse », « créateur de contenu Toulouse », « artisan région toulousaine », « restaurant région toulousaine ». La zone vient des mots de la requête, pas d'un rayon : quelques résultats peuvent être hors zone.
2. **Tri et création Notion** : écarte centres commerciaux et grandes surfaces, écarte les doublons (y compris ceux déjà dans Notion), limite par type (10 par type dans la version testée ; la description n8n actuelle parle de 5 prospects au total : vérifier la valeur réelle dans le workflow avant de l'affirmer). État de départ `a prospecté`.
3. **E-mail** : lit le site web de chaque prospect, cherche une adresse et la place sur la fiche. Instagram et Facebook sont ignorés.

## Correspondance des champs
Nom de l'établissement → **Nom** et **Entreprise** ; téléphone → **Téléphone** (vide si absent : un champ vide ne doit pas faire échouer Notion) ; site → **URL** ; e-mail trouvé → **E-mail** ; catégorie + adresse (« [Restaurant] 3 Rue… ») → **Notes** ; **Prénom** reste vide.

## Défauts rencontrés (et corrections)
- Ancien état « debut » et champ « Téléphone » inexistant : le run du 22 novembre avait échoué.
- E-mail rattaché à la mauvaise fiche (ex. « Les Sales Gosses » avec l'adresse d'un autre restaurant) : code d'association corrigé et re-testé (chaque e-mail correspondait à son établissement).
- E-mails techniques du type `…@sentry.io` : filtre ajouté, **non éprouvé** par un test.

## Tester
Un test crée de VRAIES fiches. Le faire avec une limite réduite (3 par type), annoncer les fiches créées à Michael, ne rien supprimer sans son accord (corbeille Notion, 30 jours). Ne pas lancer sans nécessité.
