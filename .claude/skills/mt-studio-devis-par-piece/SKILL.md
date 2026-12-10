---
name: mt-studio-devis-par-piece
description: Devis d'artisan présenté pièce par pièce (titre, lignes, sous-total) dans le workflow n8n « Remplir un devis » et l'agent Telegram G. À utiliser pour modifier, tester, diagnostiquer ou expliquer un devis (prix qui change, lignes manquantes, limite de 25 lignes, ponçage/rebouchage).
---

# Devis par pièce (n8n)

Lire d'abord `mt-studio-regles-de-travail`.

## Architecture
- **Agent G** (`4tNfo5N8rNl5BsPD`) : bot Telegram « artisan devis ». L'artisan dicte en plusieurs messages puis dit « devis terminé » (ou « devis annulé »). Les parties sont accumulées dans une table de données ; à la fin, appel du webhook `/webhook/remplir-devis-5d1a8c42` avec `{entreprise_id: 'EXEMPLE-ARTISAN', demande}`.
- **Workflow « Remplir un devis »** (`zbWsOFRxL2Qg8p6V`, 31 nœuds) : Extraire le client (IA) → lecture Google Sheets (profils, tarifs, catalogue, prestations, règles) → Construire la demande IA → Compléter la demande IA → Choisir les lignes (IA, gpt-4o JSON) → **Calculer les quantités (code)** → **Chiffrer le devis (code)** → copie du modèle Google Doc (`1gqCc3irv8O0sxQnx2er1zrLg-9CdYsCuLtPD_yhC-pg`) → Remplir le devis (Docs `replaceAllText`, placeholders `{{ligne_i_designation|quantite|unite|pu|total}}`, i = 1..25) → **Relire le devis rempli** → **Repérer les lignes vides** (+ mise en forme) → Supprimer les lignes vides → PDF → brouillon Gmail → message Telegram → fiche chantier Notion.

## Format par pièce
- Chaque ligne a `piece` (nom exact d'UNE pièce) et `pieces_concernees = [piece]`. Sans pièce (déplacement, forfait unique) : section « AUTRES PRESTATIONS » en fin de tableau. Le code déduit `piece` de `pieces_concernees` si l'IA l'oublie.
- Le tableau : titre de pièce en majuscules (gras, fond bleu clair), lignes, « Sous-total … » (gras, fond gris). Le gras demande les index des cellules : la lecture du Doc (nœud « Relire le devis rempli ») doit inclure `startIndex,endIndex` dans le masque `tableCells(...)`.
- **Limite : 25 lignes**, titres et sous-totaux compris (2 lignes par pièce). Les lignes en trop sont signalées « à compléter ».
- Surfaces : murs = 2 × (L + l) × H − 1,6 × portes − 1,5 × fenêtres (hauteur 2,5 m par défaut, à signaler) ; plafond = L × l.

## Règles de choix des produits (artisan peintre)
- **Ponçage** = MO-PEI-03 sur TOUTE la surface des murs (« Ponçage des murs (préparation) »).
- **Rebouchage** = imperfections seulement : PEI-007 avec `ratio_surface = 0.1` (10 % des murs, estimation à signaler dans les hypothèses). Rebouchage sans ponçage : MO-PEI-03 aussi à 10 %.
- Lissage (PEI-006, MO-PEI-04) uniquement si le client dit « lissage ». Sous-couche PEI-004 uniquement si demandée. Aucun travail non dicté.
- Éléments absents de la base (baignoire, papier peint…) : ligne avec `ref null`, « prix à confirmer », rien d'inventé.

## Tester et diagnostiquer
1. Michael dicte sur Telegram (cela crée un Google Doc, un brouillon Gmail, un message Telegram).
2. `search_workflow_executions` puis `get_workflow_execution` avec `nodeNames` ciblés (« Calculer les quantités (code) », « Chiffrer le devis », « Repérer les lignes vides ») pour comparer deux devis ligne par ligne.
3. Un prix qui varie = l'IA a choisi d'autres produits : ajouter une règle fixe dans « Compléter la demande IA », pas dans la base de prix.
4. **Toujours publier** après modification.

Les modifications de code passent par `update_workflow` (`setNodeParameter` sur `/jsCode`) avec le code complet du nœud. Tester la logique en local avec Node (mock de `$` et `$input`) avant d'envoyer.
