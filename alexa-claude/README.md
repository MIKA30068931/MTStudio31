# Claude sur Alexa

Un skill Alexa personnel : tu parles à ton Echo, la question part vers l'API Claude, et la réponse est lue à voix haute (avec mémoire de la conversation).

> **Alexa, ouvre assistant claude** → « Salut, ici Claude. Pose-moi ta question. »
> **« Demande pourquoi le ciel est bleu »** → Claude répond.
> Autres commandes : « nouvelle conversation », « stop ».

Ça marche sur **n'importe quel Echo**, même ancien : le calcul se fait dans le cloud, l'enceinte ne fait que parler et écouter.

## Ce qu'il te faut
1. Un compte Amazon (celui de ton Echo) + un compte **Alexa Developer Console** (gratuit) : https://developer.amazon.com/alexa/console/ask
2. Une **clé API Anthropic** : https://console.anthropic.com → API keys (l'API est payante à l'usage, quelques centimes par jour en usage normal ; un abonnement Claude.ai ne donne pas de clé API).

## Installation (≈ 10 minutes, sans compte AWS)

1. Console développeur Alexa → **Create Skill**
   - Nom : `Assistant Claude` — Langue : **French (FR)** — Type : **Custom** — Hosting : **Alexa-hosted (Python)** → *Start from scratch*.
2. Onglet **Build** → **JSON Editor** : remplace tout le contenu par `skill-package/interactionModels/custom/fr-FR.json`, puis **Save** et **Build Skill**.
   (Le nom d'invocation est « assistant claude » ; tu peux le changer dans *Invocation*, 2 mots minimum.)
3. Onglet **Code** : remplace `lambda_function.py` par `lambda/lambda_function.py`.
   - Ligne `API_KEY_FALLBACK = ""` : colle ta clé API Anthropic entre les guillemets (elle reste privée dans ton compte, ne la publie nulle part).
   - **Save** puis **Deploy**.
4. Onglet **Test** : passe « Skill testing is enabled in » sur **Development**.
5. Sur ton Echo (même compte Amazon) : « **Alexa, ouvre assistant claude** ». Le skill de développement est automatiquement disponible sur tes appareils.

## Utilisation
- « Alexa, ouvre assistant claude », puis : « demande … », « dis-moi … », « explique-moi … », « c'est quoi … », « pourquoi … ».
- En une phrase : « Alexa, demande à assistant claude pourquoi le ciel est bleu ».
- La conversation reste ouverte : tu peux enchaîner (« et la nuit ? »). « Nouvelle conversation » efface la mémoire.

## Réglages (variables en haut de `lambda_function.py`)
| Réglage | Défaut | Rôle |
|---|---|---|
| `MODEL` | `claude-haiku-5-5` | Modèle rapide, indispensable car Alexa coupe les skills à **8 s** |
| `MAX_TOKENS` | `350` | Longueur max des réponses (courtes = adaptées à la voix) |
| `SYSTEM_PROMPT` | français, concis, sans markdown | La personnalité de Claude sur l'enceinte |

Avec ta propre Lambda AWS (plutôt qu'Alexa-hosted), utilise plutôt les variables d'environnement `ANTHROPIC_API_KEY`, `CLAUDE_MODEL`, `ALEXA_SKILL_ID`.

## Limites à connaître
- Alexa ne laisse que ~8 s pour répondre : si Claude est trop lent, il s'excuse et te laisse répéter.
- Pas de réponses très longues ni de recherche web : c'est de la discussion vocale.
- Les phrases doivent commencer par un mot déclencheur (« demande… », « dis-moi… ») : c'est une contrainte d'Alexa pour capter une question libre.
- Skill en mode développement = usage personnel uniquement (pas de publication sur le store).

## Tester le code sans Alexa
```
python3 test_local.py
```
