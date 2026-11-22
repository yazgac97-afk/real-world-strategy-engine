"""AI Scenario Studio: suggestions from the cast/places, build from a suggestion or Eray's own text, autoplay."""
import copy
import json
import random
import re

import cast as CAST
import db
import engine
import knowledge
import llm
import scenarios as SC
import services
from vocab import MOVES, TACTICS


def _cast_brief():
    return [{"id": c["id"], "name": c["name"], "gender": c["gender"], "age": c["age"], "looks": c["desc"]["en"], "fits": c["roles"]}
            for c in CAST.cast()]


def _places_brief():
    return [{"id": p["id"], "name": p["name"]["en"], "env": p["env"], "desc": p["desc"]["en"]} for p in CAST.places()]


SUGGEST_SYS = """You propose realistic training scenarios for Eray's strategy & human-behaviour simulator.
Eray is an Istanbul-based capital-markets professional (VİOP, BİST, block trades, bank counterparties, his own fintech).
Use ONLY characters and places from the provided catalogue (by id). All characters are fictional adults.
Mix everyday life, work, finance, social and safety situations. Confrontations: verbal only; the training goal is
de-escalation and safety. Persuasion scenarios must be ethical (no coercion/exploitation of real people).
Category I = meeting & attraction between adults (consent-based; she may decline).
JSON: {"suggestions":[{"title":{"tr","en"},"pitch":{"tr","en"},"category":"A-I","environment":env id,"cast_id":id,
"place_id":id|null,"difficulty":1-5,"why":{"tr","en"},"skills":{"tr":"2-3 skills, comma separated","en":"..."},"minutes":5-25}]}
with exactly 6 suggestions."""

KW_CAT = [("C", r"pazarl|fiyat|teklif|ücret|maaş|indirim|negotiat|price|fee|salary|offer"),
          ("G", r"blok|banka|broker|fon|hedge|trader|karşı taraf|counterparty|block|desk|vi̇op|viop|bist"),
          ("E", r"dolandır|şifre|kod|telefon|arayan|sahte|phishing|scam|caller|password|pretext"),
          ("F", r"kavga|tehdit|saldır|sokak|bağır|otopark|threat|fight|street|aggressive|yell"),
          ("D", r"suçluluk|oyun|evet ama|manipül|guilt|game|yes but|kurban"),
          ("B", r"patron|müdür|terfi|kredi|ofis politik|boss|promotion|credit|hierarchy"),
          ("H", r"tanış|networking|ilk izlenim|davet|kafe|flört|date|meet|first impression|party"),
          ("A", r"komşu|aile|arkadaş|ev|neighbo|family|friend|roommate")]


def guess_category(text):
    t = (text or "").lower()
    for cat, rx in KW_CAT:
        if re.search(rx, t):
            return cat
    return "A"


def suggest(lang="tr", cast_id=None, place_id=None, category=None, hint=""):
    if llm.available():
        req = {"language": lang, "cast": _cast_brief(), "places": _places_brief(), "categories": {k: v["en"] for k, v in SC.CATEGORIES.items()},
               "environments": list(SC.ENVIRONMENTS), "must_use_cast_id": cast_id, "must_use_place_id": place_id,
               "category": category, "user_hint": hint}
        try:
            r = llm.complete_json(SUGGEST_SYS, [{"role": "user", "content": json.dumps(req, ensure_ascii=False)}], max_tokens=2500, temperature=0.95)
            out = []
            for s in r.get("suggestions", [])[:6]:
                if not CAST.get_cast(s.get("cast_id")):
                    s["cast_id"] = cast_id or random.choice(CAST.cast())["id"]
                if s.get("environment") not in SC.ENVIRONMENTS:
                    s["environment"] = "meeting"
                if s.get("category") not in SC.CATEGORIES:
                    s["category"] = guess_category(json.dumps(s))
                out.append(s)
            return {"suggestions": out, "mode": "llm"}
        except Exception as e:
            llm.log_error("studio suggest", e)
            warn = f"AI önerisi başarısız, hazır senaryolar gösteriliyor: {str(e)[:200]}"
    else:
        warn = None
    # offline: recast the seed scenarios with the catalogue
    rng = random.Random()
    seeds = [s for s in SC.SEEDS if not category or s["category"] == category] or SC.SEEDS
    out = []
    cast_list = CAST.cast()
    for s in rng.sample(seeds, min(6, len(seeds))):
        c = CAST.get_cast(cast_id) if cast_id else rng.choice([x for x in cast_list if x["gender"] == s["npc"]["gender"]] or cast_list)
        out.append({"title": s["title"], "pitch": s["briefing"], "category": s["category"], "environment": s["environment"],
                    "cast_id": c["id"], "place_id": place_id, "difficulty": s["difficulty"], "seed": s["id"],
                    "why": {"tr": f"{c['name']} ile yeniden kurgulanmış hazır senaryo (çevrimdışı).", "en": f"Seed scenario recast with {c['name']} (offline)."}})
    return {"suggestions": out, "mode": "offline", "warning": locals().get("warn")}


BUILD_EXTRA = """
Build the scenario around this brief. The NPC must be the given cast member (use their name, age, gender, looks).
If a place is given, set environment to the place's env and weave the place into the briefing.
Keep the player's objective concrete and measurable. Include 2-3 hypotheses with hidden truths and realistic fallback lines."""


def build(lang="tr", text=None, suggestion=None, cast_id=None, place_id=None, category=None, difficulty=3, offline=False):
    brief = text or (suggestion and (engine.tr(suggestion.get("pitch"), "en") + " — " + engine.tr(suggestion.get("title"), "en"))) or ""
    cast_id = cast_id or (suggestion or {}).get("cast_id")
    place_id = place_id or (suggestion or {}).get("place_id")
    category = category or (suggestion or {}).get("category") or guess_category(brief)
    difficulty = int((suggestion or {}).get("difficulty") or difficulty)
    c = CAST.get_cast(cast_id) if cast_id else None
    p = CAST.get_place(place_id) if place_id else None
    sc = None
    warning = None
    if not offline:
        if not llm.available():
            kind, msg = llm.classify(Exception("ANTHROPIC_API_KEY not set"))
            return {"failed": True, "kind": kind, "error": msg, "offline_available": True}
        last = None
        for attempt in range(2):     # one more try for transient failures (truncated / bad JSON / overloaded)
            try:
                sc = services.generate(category, p["env"] if p else None, difficulty, lang, brief=brief,
                                       cast_member=c and {"name": c["name"], "gender": c["gender"], "age": c["age"], "looks": c["desc"]["en"]},
                                       place=p and {"name": p["name"]["en"], "env": p["env"], "desc": p["desc"]["en"]})
                break
            except Exception as e:
                last = e
                llm.log_error("studio build", e)
                if llm.classify(e)[0] not in ("truncated", "json", "overloaded"):
                    break
        if sc is None:
            kind, msg = llm.classify(last)
            return {"failed": True, "kind": kind, "error": msg, "detail": str(last)[:500], "offline_available": True}
    if sc is None:   # offline: closest seed, recast, with the user's own brief as the briefing
        seed_id = (suggestion or {}).get("seed")
        seed = SC.get(seed_id) if seed_id else next((copy.deepcopy(s) for s in SC.SEEDS if s["category"] == category), copy.deepcopy(SC.SEEDS[0]))
        sc = SC.variant(seed, random.Random(), difficulty)
        if text:
            sc["briefing"] = {"tr": text, "en": text}
            sc["title"] = {"tr": (text[:48] + "…") if len(text) > 48 else text, "en": (text[:48] + "…") if len(text) > 48 else text}
        sc["generated"] = "offline_studio"
        sc["title"] = {k: "[Çevrimdışı şablon] " + v if k == "tr" else "[Offline template] " + v for k, v in sc["title"].items()}
    if p:
        sc["environment"] = p["env"]
    sc["user_brief"] = brief
    if warning:
        sc["warning"] = warning
    sc = CAST.apply_to_scenario(sc, c and c["id"], p and p["id"])
    g = db.get_setting("generated_scenarios", [])
    g.append(sc)
    db.set_setting("generated_scenarios", g[-60:])
    out = SC.public_view(sc, lang)
    out["warning"] = warning
    out["mode"] = "offline" if offline else "llm"
    return out


PLAN_SYS = """You turn a user's natural-language scene request into a configuration for a social-strategy simulator.
Choose ONLY from the provided ids. Prefer a cast member whose gender, age and look fit the request, and a place whose
setting fits (if none fits, use null). Return ONLY JSON: {"category": "A".."I", "cast_id": "...", "place_id": "..." or null,
"difficulty": 1-5, "reason": "one short sentence in the user's language"}. Category I = meeting/attraction between adults."""


def plan(text, lang="tr", offline=False):
    """Pick category, character and place for a free-text request."""
    if not offline and llm.available():
        req = {"request": text, "cast": _cast_brief(), "places": _places_brief(), "categories": {k: v["en"] for k, v in SC.CATEGORIES.items()}}
        try:
            r = llm.complete_json(PLAN_SYS, [{"role": "user", "content": json.dumps(req, ensure_ascii=False)}], max_tokens=600)
            ok_cast = {c["id"] for c in CAST.cast()}
            ok_place = {p["id"] for p in CAST.places()}
            if r.get("cast_id") in ok_cast and r.get("category") in SC.CATEGORIES:
                if r.get("place_id") not in ok_place:
                    r["place_id"] = None
                r["difficulty"] = max(1, min(5, int(r.get("difficulty") or 3)))
                r["by"] = "ai"
                return r
        except Exception as e:
            llm.log_error("scenario plan", e)
    # deterministic plan: keywords for category, gender/age words for the character, place names
    t = (text or "").lower()
    cat = guess_category(t)
    if re.search(r"kad[ıi]n|woman|she |her |kız|hanım|bayan|date|randevu|buluşma|flört|tanış", t):
        cat = "I" if re.search(r"tanış|flört|date|randevu|buluşma|çekici|ilgi|attract|meet", t) else cat
        gender = "f"
    elif re.search(r"adam|erkek|man|he|bey", t):
        gender = "m"
    else:
        gender = None
    pool = [c for c in CAST.cast() if gender is None or c["gender"] == gender]
    if re.search(r"genç|young|yirmi", t):
        pool = sorted(pool, key=lambda c: c["age"])
    elif re.search(r"orta yaş|middle|kırk|elli|deneyimli|experienced|kıdemli|senior", t):
        pool = sorted(pool, key=lambda c: -c["age"])
    cast = pool[0] if pool else CAST.cast()[0]
    place = None
    for p in CAST.places():
        name = p["name"]["tr"].lower()
        if any(w in t for w in re.findall(r"[a-zçğıöşü]{4,}", name)):
            place = p["id"]
            break
    return {"category": cat, "cast_id": cast["id"], "place_id": place, "difficulty": 3, "by": "rules",
            "reason": "Anahtar kelimelere göre seçildi." if lang == "tr" else "Chosen by keywords."}


# ------------------------------------------------------------------ autoplay (AI plays Eray's side)
PLAYER_SYS = """You play the PLAYER side in a strategy-training simulation, as a model of excellent, ethical practice drawn from
Sun Tzu, Machiavelli (defensively), Berne, Greene (recognition only), Ariely, Thaler & Sunstein, Hadnagy (defence) and Verbal Judo.
Pursue the player's objective; gather evidence before committing; de-escalate threats; protect sensitive information;
never coerce, deceive or humiliate. Choose ONE move from allowed_moves, a tone, and the exact words to say (1-2 sentences,
in the requested language). For negotiations include a numeric value when making an offer.
JSON: {"move": str, "tone": "calm|warm|firm|assertive", "text": str, "value": number|null,
"coach_note": {"tr": str, "en": str} (why this move, citing a concept or book briefly)}"""

LINES = {
    "ask_question": ("Bunu biraz açar mısın, asıl önceliğin ne?", "Could you unpack that — what's your real priority here?"),
    "request_evidence": ("Bunu gösterebilir misin? Somut veri görmek istiyorum.", "Can you show me that? I'd like to see something concrete."),
    "empathize": ("Anlıyorum, bu senin için gerçekten sıkıntılı olmalı.", "I understand — this must be genuinely frustrating for you."),
    "set_boundary": ("Bunu kabul edemem; ama başka bir yol konuşabiliriz.", "I can't accept that, but we can discuss another way."),
    "reframe": ("Şöyle bakalım: ikimiz de aynı sonucu istiyoruz.", "Let's look at it this way: we both want the same outcome."),
    "propose": ("Önerim şu: adım adım ilerleyelim ve yarın tekrar bakalım.", "Here's my proposal: let's go step by step and review tomorrow."),
    "stay_silent": ("", ""),
    "challenge": ("Bu bana tam doğru gelmiyor, neye dayanıyor?", "That doesn't quite add up for me — what is it based on?"),
    "walk_away": ("Şu an bunu sürdürmeyeceğim; sonra konuşalım.", "I'm not going to continue this now; let's talk later."),
    "seek_help": ("Güvenliği arıyorum, mesafemi koruyorum.", "I'm calling security and keeping my distance."),
    "change_topic": ("Biraz geri çekilelim, asıl konuya dönelim.", "Let's step back and return to the core issue."),
}


def _offline_player_move(s):
    sc, lang = s["scenario"], s["lang"]
    recent = [n["chosen"]["move"] for n in s["tree"][-2:]]
    opts = [o for o in engine.decision_options(s) if o["move"] not in ("concede", "accept_offer", "free_speech")]
    if sc["win"]["type"] != "deescalate":
        opts = [o for o in opts if o["move"] not in ("walk_away", "seek_help")] or opts
    fresh = [o for o in opts if o["move"] not in recent] or opts
    best = fresh[0]
    move = best["move"]
    value, text = None, LINES.get(move, ("", ""))[0 if lang == "tr" else 1]
    neg = sc.get("negotiation")
    if neg and (move == "make_offer" or len(s["tree"]) >= 2):
        cur = s["npc"].get("offer", neg["npc_anchor"])
        mine = [n.get("value") for n in s["tree"] if n.get("value") is not None]
        last = mine[-1] if mine else None
        if last is None:
            value = neg["player_target"]
        else:
            value = last - 0.3 * (last - cur)          # concede a shrinking step toward their offer
            lim = neg["player_reservation"]
            value = max(value, lim) if neg["player_wants"] == "high" else min(value, lim)
        pct = "%" in neg["unit"]
        value = round(value, 2) if pct else round(value)
        move = "make_offer"
        shown = (f"%{value}" if pct else f"{value}k") if lang == "tr" else (f"{value}%" if pct else f"{value}k")
        text = (f"{shown} seviyesinde kapatabiliriz; gerekçem iş yükü ve teslim garantisi." if lang == "tr"
                else f"We can close at {shown}; that reflects the workload and the delivery guarantee.")
    note = {"tr": f"Motorun en yüksek fayda skoru: {MOVES[move]['tr']} (U={best['utility']}).",
            "en": f"Highest engine utility: {MOVES[move]['en']} (U={best['utility']})."}
    return {"move": move, "tone": best["tone"] if best["tone"] != "aggressive" else "calm", "text": text, "value": value, "coach_note": note}


def autoplay_step(sid):
    s = engine.load(sid)
    if not s or s["status"] != "active":
        return engine.public_session(s)
    if len(s["tree"]) >= int(s.get("autoplay_max", 24)):
        return engine.finish(sid, "ended_by_player")
    choice = None
    if llm.available():
        sc = s["scenario"]
        ctx = {"language": "Turkish" if s["lang"] == "tr" else "English", "objective": engine.tr(sc["objective"], "en"),
               "briefing": engine.tr(sc["briefing"], "en"), "allowed_moves": [m for m in MOVES if m != "free_speech"],
               "negotiation_public": SC.public_view(sc).get("negotiation"), "their_current_offer": s["npc"].get("offer"),
               "evidence_beliefs": {b["id"]: b["engine"] for b in engine._beliefs_public(s)},
               "transcript": [{"who": t["role"], "text": t["text"]} for t in s["transcript"][-12:]]}
        try:
            choice = llm.complete_json(PLAYER_SYS, [{"role": "user", "content": json.dumps(ctx, ensure_ascii=False)}], max_tokens=600, temperature=0.6)
            if choice.get("move") not in MOVES:
                choice = None
        except llm.LLMError:
            choice = None
    choice = choice or _offline_player_move(s)
    v = choice.get("value")
    res = engine.turn(sid, choice["move"], choice.get("tone", "calm"), choice.get("text", ""), float(v) if isinstance(v, (int, float)) else None)
    # attach the coach note to the player's line
    s2 = engine.load(sid)
    for t in reversed(s2["transcript"]):
        if t["role"] == "player":
            t["coach_note"] = choice.get("coach_note")
            t["auto"] = True
            break
    engine._save(s2)
    res = engine.public_session(engine.load(sid))
    res["autoplay"] = {"coach_note": choice.get("coach_note"), "move": choice["move"]}
    return res
