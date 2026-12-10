---
name: mt-studio-prospection-assistant-telegram
description: Assistant Telegram de prospection (Agent D, bot CRM de MT Studio 31) : création de prospects par dictée ou texte (une fiche par personne), mise à jour d'état, suppression avec confirmation. À utiliser pour modifier sa consigne, ses outils Notion ou le tester.
---

# Agent D : assistant de prospection sur Telegram

Workflow `VdPT03GZ6anSC0fo`. Modèle gpt-4o-mini : il suit mal les consignes longues ou contradictoires ; garder la consigne courte. Accès limité à l'identifiant Telegram de Michael. Voix → texte, mémoire de conversation. Jamais d'envoi de mail direct : brouillons Gmail.

## Comportements voulus
- **Une fiche par personne** : « Ajoute Jean Martin 06 11 22 33 44, Sophie Durand 06 55 66 77 88 et Karim Benali 07 12 34 56 78 » → 3 créations. Séparateurs : virgules, « et », « puis », numéros de téléphone. 20 étapes max autorisées pour enchaîner. Un seul message de résumé ; si le nombre de personnes est incertain, une seule question avant de créer.
- **Personne sans entreprise** : Prénom + Nom, Entreprise vide. Majuscules aux noms sans changer l'orthographe. Téléphone au format 06 12 34 56 78, vide s'il manque.
- **État de départ** : `a prospecté`. Ne jamais écrire un statut de devis (automatiques).
- **Suppression** : outil `supprimer_prospect_notion` (corbeille Notion, 30 jours). Retrouver la fiche par le nom, vérifier qu'une seule correspond, demander « Supprimer X (état : …) ? oui/non », ne supprimer qu'après le « oui » de Michael, une fiche par confirmation.
- **Outils de mise à jour** : statut, notes, dates d'envoi (mail et 1re relance), date de 2e relance. Champs inexistants à ne plus utiliser : « date relance j+5 », « Date relance final ».
- Le sous-workflow « Email 1 premier contact » ne crée que des **brouillons** pour les fiches `a prospecté` ayant un e-mail (l'ancienne version envoyait directement : corrigé).

## Test (3 messages à envoyer par Michael)
1. « Ajoute le prospect Test Dupont, entreprise Garage Dupont, 0612345678 » → fiche `a prospecté`.
2. « Passe Dupont en contacté » → l'état change.
3. « Supprime Dupont » → l'agent demande oui/non avant de supprimer.
Puis le test à 3 personnes (écrit et vocal). Si un test échoue, lire l'exécution dans n8n avant de corriger. Publier après modification.
