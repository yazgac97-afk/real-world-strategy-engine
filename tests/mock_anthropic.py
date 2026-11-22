"""Mock of the Anthropic Messages API used by the regression tests. Rejects temperature (like Sonnet 5.5) and the key sk-bad (401)."""
import json, re
from http.server import BaseHTTPRequestHandler, HTTPServer


TURN = {"n": 0}


def reply_for(system, user):
    if "natural-language scene request" in system:
        return json.dumps({"category": "I", "cast_id": "hf_e4495554", "place_id": "pl_e4495554", "difficulty": 3, "reason": "Kitap ve kafe isteğine uyuyor."})
    if "plays the PLAYER" in system or "You play the player" in system or "PLAYER" in system[:200]:
        return json.dumps({"move": "ask_question", "tone": "warm", "text": "Ne okuyorsun?", "coach_note": {"tr": "merak", "en": "curiosity"}})
    if "hidden-mind simulator" in system:
        TURN["n"] += 1
        return json.dumps({"reply": f"Hmm, bilmiyorum... Sen ne düşünüyorsun? ({TURN['n']})",
                           "nonverbal": {"expression": "smirk", "posture": "lean_back", "gaze": "avert", "gesture": "steeple"},
                           "state_delta": {"trust": 3, "respect": 5, "stress": 6, "anger": -2, "confidence": -4, "cooperation": 4},
                           "cues": ["deadline_fake", "not_other_sellers"], "tactics_used": ["false_deadline"],
                           "disclosed": [], "npc_offer": None, "accepts_player_offer": False, "outcome": None, "voice_style": "reserved"})
    if "post-game analyst" in system:
        keys = ["situation", "incentives", "power", "psychology", "options", "recommended", "counterfactual", "second_order", "sources", "uncertainty"]
        return json.dumps({"sections": [{"key": k, "title": f"{i+1}. {k}", "body": f"Mock body for {k} [P12]"} for i, k in enumerate(keys)],
                           "key_lesson": "Test the clock before you trade against it."})
    if "design realistic training scenarios" in system:
        ex = json.loads(user.split("EXAMPLE (structure only):\n", 1)[1])
        ex.pop("negotiation", None)
        ex["title"] = "Mock senaryo"; ex["briefing"] = "Kısa durum."; ex["objective"] = "Hedef."; ex["npc"]["name"] = "Mock"; ex["npc"]["role"] = "rol"; ex["npc"]["opening"] = "Merhaba."
        ex["hypotheses"][0]["text"] = "hipotez"; ex["cues"] = {"deadline_fake": "işaret", "not_deadline_fake": "işaret yok"}
        ex["fallback"] = {k: ["satır"] for k in ex["fallback"]}
        return json.dumps(ex, ensure_ascii=False)
        ex["title"] = {"tr": "Mock üretilmiş senaryo", "en": "Mock generated scenario"}
        return json.dumps(ex, ensure_ascii=False)
    if "index a book chapter" in system:
        return json.dumps({"items": [{"name_en": "Mock principle", "name_tr": "Sahte ilke", "kind": "principle", "evidence_type": "historical_strategy",
                                      "summary_en": "s", "summary_tr": "s", "use_en": "u", "use_tr": "u", "keywords": ["k"]}]})
    if "Translate the user's question" in system:
        return "deadline urgency scarcity offer"
    if "single word OK" in system:
        return "OK"
    return "Mock adviser answer citing [P5] and [C:pi_anchoring]."


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.headers.get("x-api-key") == "sk-bad":
            out = json.dumps({"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}).encode()
            self.send_response(401); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(out))); self.end_headers()
            self.wfile.write(out); return
        if any(k in body for k in ("temperature", "top_p", "top_k")):   # Claude Sonnet 5.5 behaviour
            out = json.dumps({"type": "error", "error": {"type": "invalid_request_error", "message": "`temperature` is deprecated for this model."}}).encode()
            self.send_response(400); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(out))); self.end_headers()
            self.wfile.write(out); return
        user = body["messages"][-1]["content"]
        text = reply_for(body.get("system", ""), user if isinstance(user, str) else json.dumps(user))
        out = json.dumps({"content": [{"type": "text", "text": text}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(out))); self.end_headers()
        self.wfile.write(out)


import os
HTTPServer(("127.0.0.1", int(os.environ.get("MOCK_PORT", "8799"))), H).serve_forever()
