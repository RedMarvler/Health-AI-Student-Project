import json
import random
import re


def norm(text):
    words = re.findall(r"\w+", text.lower())

    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words)

class IntentFilter:
    def __init__(self, path):
        data = json.loads(path.read_text(encoding="utf-8"))

        self.fallback = data["fallback"]
        self.intents = [
            {
                "type": i.get("type", "health"),
                "patterns": [norm(p) for p in i["patterns"]],
                "responses": i.get("responses", []),
            }

            for i in data["intents"]
        ]

    def _matches(self, kind, text):
        padded = f" {text} "

        return [
            i for i in self.intents

            if i["type"] == kind and any(f" {p} " in padded for p in i["patterns"])
        ]

    def check(self, message, in_conversation=False):
        """Return a canned reply string, or None if the message should go to Gemini."""
        text = norm(message)

        hit = self._matches("emergency", text)

        if hit:
            return random.choice(hit[0]["responses"])
        
        if self._matches("health", text):
            return None
        
        hit = self._matches("smalltalk", text)

        if hit:
            return random.choice(hit[0]["responses"])

        if in_conversation and len(text.split()) <= 6:
            return None
        
        return self.fallback