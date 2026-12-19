"""Test hors-ligne : simule Alexa avec une fausse réponse de Claude."""
import sys
sys.path.insert(0, "lambda")
import lambda_function as lf

lf.API_KEY = "test"
lf.ask_claude = lambda h: f"**Réponse** à « {h[-1]['content']} » & <ok>"

launch = {"session": {"attributes": {}}, "request": {"type": "LaunchRequest"}}
r = lf.lambda_handler(launch)
assert "Claude" in r["response"]["outputSpeech"]["ssml"] and not r["response"]["shouldEndSession"]

def ask(q, attrs):
    ev = {"session": {"attributes": attrs}, "request": {"type": "IntentRequest",
          "intent": {"name": "AskClaudeIntent", "slots": {"question": {"value": q}}}}}
    return lf.lambda_handler(ev)

r1 = ask("pourquoi le ciel est bleu", {})
print(r1["response"]["outputSpeech"]["ssml"])
assert "**" not in r1["response"]["outputSpeech"]["ssml"] and "&amp;" in r1["response"]["outputSpeech"]["ssml"]
r2 = ask("et la nuit ?", r1["sessionAttributes"])
assert len(r2["sessionAttributes"]["history"]) == 4

stop = {"session": {}, "request": {"type": "IntentRequest", "intent": {"name": "AMAZON.StopIntent"}}}
assert lf.lambda_handler(stop)["response"]["shouldEndSession"]

def boom(h): raise TimeoutError()
lf.ask_claude = boom
r3 = ask("test", {})
assert "trop de temps" in r3["response"]["outputSpeech"]["ssml"]
print("OK : tous les tests passent")
