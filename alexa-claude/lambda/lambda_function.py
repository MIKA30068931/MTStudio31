"""Skill Alexa "Claude" : relaie les questions vocales vers l'API Claude.

Aucune dépendance externe (uniquement la bibliothèque standard Python),
donc le fichier peut être collé tel quel dans une Lambda AWS ou dans un
skill "Alexa-hosted (Python)".
"""
import json
import os
import re
import urllib.error
import urllib.request
from xml.sax.saxutils import escape

# --- Configuration ----------------------------------------------------------
# Clé API : variable d'environnement ANTHROPIC_API_KEY (Lambda AWS).
# Sur un skill "Alexa-hosted" il n'y a pas de variables d'environnement :
# colle alors ta clé dans API_KEY_FALLBACK (ne commite JAMAIS ce fichier avec la clé).
API_KEY_FALLBACK = ""
API_KEY = os.environ.get("ANTHROPIC_API_KEY") or API_KEY_FALLBACK

MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")  # rapide = indispensable
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "350"))
# Alexa coupe la réponse du skill à 8 s : on garde une marge.
API_TIMEOUT = float(os.environ.get("API_TIMEOUT", "6.5"))
# Optionnel : n'accepter que les requêtes de TON skill (amzn1.ask.skill....).
SKILL_ID = os.environ.get("ALEXA_SKILL_ID", "")

HISTORY_TURNS = 6  # nombre d'échanges gardés en mémoire pendant la conversation

SYSTEM_PROMPT = (
    "Tu es Claude, un assistant IA créé par Anthropic, et tu réponds depuis une "
    "enceinte connectée. Tes réponses sont lues à voix haute : réponds en français, "
    "de façon naturelle et concise (2 à 4 phrases en général). N'utilise jamais de "
    "markdown, de listes à puces, de tableaux, d'émojis ni d'URL. Si la question "
    "demande une réponse longue, donne l'essentiel puis propose d'approfondir."
)

API_URL = "https://api.anthropic.com/v1/messages"


# --- Appel à Claude -----------------------------------------------------------
def ask_claude(history):
    body = json.dumps(
        {
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "system": SYSTEM_PROMPT,
            "messages": history,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "content-type": "application/json",
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=API_TIMEOUT) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    return text.strip()


def clean_for_speech(text):
    """Retire le markdown résiduel et protège le texte pour le SSML."""
    text = re.sub(r"[*_`#>]+", "", text)
    text = re.sub(r"^\s*[-•]\s+", "", text, flags=re.M)
    text = re.sub(r"\s+", " ", text).strip()
    return escape(text)


# --- Réponses Alexa -----------------------------------------------------------
def build_response(speech, reprompt=None, end=False, attrs=None):
    resp = {
        "outputSpeech": {"type": "SSML", "ssml": f"<speak>{speech}</speak>"},
        "shouldEndSession": end,
    }
    if reprompt and not end:
        resp["reprompt"] = {"outputSpeech": {"type": "SSML", "ssml": f"<speak>{reprompt}</speak>"}}
    return {"version": "1.0", "sessionAttributes": attrs or {}, "response": resp}


def handle_question(question, attrs):
    if not API_KEY:
        return build_response(
            "La clé A P I de Claude n'est pas configurée. Consulte le fichier lise-moi.",
            end=True,
            attrs=attrs,
        )

    history = attrs.get("history", [])
    history.append({"role": "user", "content": question})
    history = history[-(HISTORY_TURNS * 2):]
    # L'API exige que le premier message soit celui de l'utilisateur.
    while history and history[0]["role"] != "user":
        history.pop(0)

    try:
        answer = ask_claude(history)
    except urllib.error.HTTPError as e:
        print("Erreur API Claude:", e.code, e.read()[:300])
        msg = "Claude a refusé la requête. Vérifie la clé A P I." if e.code in (401, 403) else \
              "Claude est indisponible pour le moment. Réessaie dans un instant."
        return build_response(msg, "Tu veux réessayer ?", attrs=attrs)
    except Exception as e:  # timeout, réseau...
        print("Erreur:", repr(e))
        return build_response(
            "Claude met trop de temps à répondre. Tu peux répéter ta question ?",
            "Tu peux répéter ta question ?",
            attrs=attrs,
        )

    if not answer:
        answer = "Je n'ai pas de réponse à cela."
    history.append({"role": "assistant", "content": answer})
    attrs["history"] = history[-(HISTORY_TURNS * 2):]
    return build_response(clean_for_speech(answer), "Tu as une autre question ?", attrs=attrs)


# --- Point d'entrée Lambda ------------------------------------------------------
def lambda_handler(event, context=None):
    if SKILL_ID:
        app_id = event.get("session", {}).get("application", {}).get("applicationId")
        if app_id != SKILL_ID:
            raise ValueError("Requête refusée : mauvais skill ID")

    attrs = (event.get("session") or {}).get("attributes") or {}
    request = event["request"]
    rtype = request["type"]

    if rtype == "LaunchRequest":
        return build_response(
            "Salut, ici Claude. Pose-moi ta question.",
            "Pose-moi ta question, par exemple : demande pourquoi le ciel est bleu.",
            attrs=attrs,
        )

    if rtype == "IntentRequest":
        intent = request["intent"]
        name = intent["name"]

        if name == "AskClaudeIntent":
            question = ((intent.get("slots") or {}).get("question") or {}).get("value")
            if not question:
                return build_response("Je n'ai pas compris ta question.", "Peux-tu répéter ?", attrs=attrs)
            return handle_question(question, attrs)

        if name == "NewConversationIntent":
            return build_response("D'accord, on repart de zéro. Je t'écoute.", "Je t'écoute.", attrs={})

        if name == "AMAZON.FallbackIntent":
            return build_response(
                "Dis par exemple : demande pourquoi le ciel est bleu.",
                "Quelle est ta question ?",
                attrs=attrs,
            )

        if name == "AMAZON.HelpIntent":
            return build_response(
                "Tu peux me poser n'importe quelle question en commençant par : demande, dis-moi, "
                "ou explique-moi. Dis nouvelle conversation pour tout oublier, ou stop pour quitter.",
                "Quelle est ta question ?",
                attrs=attrs,
            )

        if name in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
            return build_response("À bientôt !", end=True)

    if rtype == "SessionEndedRequest":
        return {"version": "1.0", "response": {}}

    return build_response("Je n'ai pas compris.", "Quelle est ta question ?", attrs=attrs)
