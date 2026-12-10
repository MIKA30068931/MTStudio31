---
name: mt-studio-prospection-pipeline
description: Vue d'ensemble de la prospection de MT Studio 31 : base Notion « Suivi Prospectés », états du pipeline, champs, workflows n8n qui l'alimentent et statuts de devis automatiques. À lire avant toute modification, vérification ou question sur la prospection.
---

# Pipeline de prospection (Notion + n8n)

Lire d'abord `mt-studio-regles-de-travail` (brouillons seulement, suppression sur confirmation).

## Base Notion « Suivi Prospectés - MT Studio »
- Source de données : `collection://ac8ae929-53b9-4cda-8faf-f19642fc8eda` (à reconfirmer dans Notion si une erreur apparaît). Vue Kanban « Pipeline prospection » rangée par État ; cartes affichant Nom, Prénom, E-mail, Entreprise, Téléphone, URL (taille standard, pas compacte).
- Champs : Nom (titre), Prénom, E-mail, Entreprise (texte), Téléphone (téléphone), URL, Notes, État, « Date d'envoi 1ere relance », « Date d'envoi 2eme relance ». Champs qui n'existent PAS : « Nouveau », « debut », « Accord signé », « date relance j+5 », « Date relance final ».
- **États réels** : `a prospecté` → `contacté` → `premiere relance` → `deuxieme relance` → `perdu` ; devis : `Devis a envoyé` → `Devis Envoyé` → `Devis signé` ; `client` copie le prospect dans « Suivi Clients ». N'écrire que ces valeurs : une valeur inconnue crée un nouvel état dans Notion.
- Les statuts de devis sont **automatiques** : l'agent Telegram ne doit jamais les modifier. Un devis signé ne revient jamais à un état antérieur.

## Workflows n8n (instance https://n8n-nrog.srv1999096.hstgr.cloud)
| Rôle | Workflow | ID |
|---|---|---|
| Recherche (dimanche + Telegram) | Prospection · Recherche de prospects | `qyQletJWEwLZIMsi` |
| Assistant Telegram CRM | Agent D · Prospection commerciale (CRM & mails) | `VdPT03GZ6anSC0fo` |
| Créer un prospect sans doublon | Prospection · Créer un prospect | `9ViMTqVy4Lb4oxpj` |
| Premier mail (brouillons) | Prospection · Email 1 premier contact | `jBFgcAwf6cJLPlmq` |
| Mail envoyé → contacté | Prospection · Mail envoyé → contacté | `gNd81kYYItX5Lblk` |
| Relances J+5 / J+10 (brouillons) | Prospection · Relances | `eRpeXuyqBgub0ySC` |
| Réponses des prospects | Prospection · Réponses (alerte + brouillon) | `6My0ayVhkVT3wMb8` |
| Prospect → client | Suivi · Prospect → Client | `GI501OGMSI5qdy5w` |
| Statuts de devis | Devis · Statut automatique | `Gd36AYUxHMQ0MTHq` |

Statuts de devis : devis généré par l'agent Admin Pro → `Devis a envoyé` (prospect retrouvé par e-mail) ; mail « Votre devis MT Studio… » envoyé depuis Gmail → `Devis Envoyé` ; fichier « Devis - Prénom Nom - DEVIS-… » déposé dans le dossier Drive « devis signé » → `Devis signé` (retrouvé par nom de famille). Si le prospect n'a pas d'e-mail ou si le nom diffère, rien ne bouge, sans erreur visible. Le devis signé crée un **brouillon** Gmail de bienvenue (jamais d'envoi direct).

## Points ouverts connus
- Clé Google Places en clair dans le workflow : la régénérer et créer un credential « Header Auth » (en-tête `X-Goog-Api-Key`) saisi par Michael lui-même dans n8n, puis le brancher dans les nœuds de recherche.
- Fiches de test (24) à corriger ou mettre à la corbeille seulement sur confirmation de Michael.
- Heure du dimanche réglée en UTC (11 h ou 12 h en France).
- Après toute modification d'un workflow : le publier, sinon la version active reste l'ancienne.
