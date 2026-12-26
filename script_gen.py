import json
import os
import urllib.request

URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent"
VISUALS = ["escapement", "gears", "turbine", "ai_nodes"]

PROMPT = """Create a new 25-second Instagram reel about ONE surprising, factually correct engineering fact.
Do not repeat this previous topic: {last}
Return JSON with these keys:
title: Hinglish in Roman letters, ending with "| Engi.decoded"
hashtags: 6 hashtags in one string
visual: one of escapement, gears, turbine, ai_nodes (closest to the topic)
speech: Hindi in Devanagari. First line is a shocking question under 10 words. Short punchy sentences. Reveal the answer near the end. Last line asks viewers to comment.
beats: exactly 5 items, each [line1, line2, label], Roman letters only, each line max 22 characters, label max 14 characters, matching the speech in order."""


def generate_episode(fallback):
    try:
        last = ""
        if os.path.exists("latest_caption.txt"):
            with open("latest_caption.txt", encoding="utf-8") as f:
                last = f.readline().strip()

        body = json.dumps({
            "contents": [{"parts": [{"text": PROMPT.format(last=last)}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }).encode()
        req = urllib.request.Request(URL, data=body, headers={
            "Content-Type": "application/json",
            "x-goog-api-key": os.environ["GEMINI_API_KEY"],
        })
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())

        ep = json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
        assert ep["visual"] in VISUALS
        assert len(ep["beats"]) == 5 and all(len(b) == 3 for b in ep["beats"])
        assert ep["title"] and ep["speech"] and ep["hashtags"]
        return ep
    except Exception as e:
        print("Gemini failed, using old episode:", e)
        if hasattr(e, "read"):
            print(e.read().decode(errors="ignore"))        
        return fallback
