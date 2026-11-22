"""Daily training, performance tracking, adaptive difficulty, AI adviser, scenario generation."""
import copy
import datetime as dt
import json
import random
import re

import db
import engine
import knowledge
import llm
import retrieval
import scenarios as SC
import cast as CAST
from vocab import TACTICS

SLOTS = [
    ("ordinary", ["A", "H"], {"tr": "Gündelik sosyal senaryo", "en": "Ordinary social scenario"}),
    ("negotiation", ["C", "G"], {"tr": "Pazarlık senaryosu", "en": "Negotiation scenario"}),
    ("difficult", ["B", "D"], {"tr": "Zor kişilerarası senaryo", "en": "Difficult interpersonal scenario"}),
    ("adversarial", ["E", "D", "G"], {"tr": "Karşıt psikolojik senaryo", "en": "Adversarial psychological scenario"}),
    ("safety", ["F"], {"tr": "Yüksek baskı / güvenlik senaryosu", "en": "High-pressure safety scenario"}),
    ("connection", ["I"], {"tr": "Tanışma ve çekim senaryosu", "en": "Meeting & attraction scenario"}),
]


# ------------------------------------------------------------------ performance & difficulty
def history(limit=200):
    rows = db.q("SELECT id, scenario_id, scenario, scores, outcome, started_at, ended_at, daily_date, slot FROM sessions "
                "WHERE status='ended' ORDER BY ended_at DESC LIMIT ?", (limit,))
    out = []
    for r in rows:
        sc = db.L(r["scenario"], {})
        out.append({"id": r["id"], "scenario_id": r["scenario_id"], "title": sc.get("title"), "category": sc.get("category"),
                    "difficulty": sc.get("difficulty"), "scores": db.L(r["scores"], {}), "outcome": db.L(r["outcome"], {}),
                    "ended_at": r["ended_at"], "daily_date": r["daily_date"], "slot": r["slot"]})
    return out


def level_for(category):
    h = [x for x in history(60) if x["category"] == category][:5]
    lvl = db.get_setting(f"level_{category}", 3)
    if len(h) >= 2:
        avg = sum(x["scores"].get("total", 50) for x in h) / len(h)
        if avg >= 75:
            lvl = min(5, lvl + 1)
        elif avg < 45:
            lvl = max(1, lvl - 1)
        db.set_setting(f"level_{category}", lvl)
    return lvl


def dashboard():
    h = history(500)
    dims = ["objective", "composure", "relationship", "calibration", "information", "manipulation_resistance", "total"]
    by_cat = {}
    for x in h:
        by_cat.setdefault(x["category"], []).append(x["scores"].get("total", 0))
    avg = {d: round(sum(x["scores"].get(d, 0) for x in h) / len(h), 1) if h else None for d in dims}
    weakest = sorted([(d, v) for d, v in avg.items() if d != "total" and v is not None], key=lambda t: t[1])[:2]
    timeline = [{"t": x["ended_at"], "total": x["scores"].get("total"), "category": x["category"], **x["scores"]} for x in reversed(h)]
    days = sorted({x["daily_date"] for x in h if x["daily_date"]})
    streak = 0
    d = dt.date.today()
    while d.isoformat() in days:
        streak += 1
        d -= dt.timedelta(days=1)
    return {"sessions": len(h), "averages": avg, "by_category": {k: round(sum(v) / len(v), 1) for k, v in by_cat.items()},
            "levels": {c: db.get_setting(f"level_{c}", 3) for c in SC.CATEGORIES}, "weakest": weakest,
            "timeline": timeline, "recent": h[:15], "streak": streak}


# ------------------------------------------------------------------ daily training
def daily(date=None, lang="tr"):
    date = date or dt.date.today().isoformat()
    rows = {r["slot"]: r for r in db.q("SELECT * FROM daily WHERE date=?", (date,))}
    out = []
    for i, (slot, cats, label) in enumerate(SLOTS):
        if slot not in rows:
            rng = random.Random(f"{date}-{slot}")
            dash = dashboard()
            # adapt: prefer the category with the lowest average among the slot's categories
            cats_sorted = sorted(cats, key=lambda c: dash["by_category"].get(c, 50) + rng.uniform(-8, 8))
            cat = cats_sorted[0]
            lvl = level_for(cat)
            sc = None
            if sc is None:
                seeds = [s for s in SC.SEEDS if s["category"] == cat] or [s for s in SC.SEEDS if s["category"] in cats]
                sc = SC.variant(rng.choice(seeds), rng, lvl)
            sc = CAST.apply_to_scenario(sc)
            db.x("INSERT OR REPLACE INTO daily(date,slot,scenario,session_id) VALUES(?,?,?,NULL)", (date, slot, db.J(sc)))
            rows[slot] = {"slot": slot, "scenario": db.J(sc), "session_id": None}
        r = rows[slot]
        sc = db.L(r["scenario"]) if isinstance(r["scenario"], str) else r["scenario"]
        sess = engine.load(r["session_id"]) if r.get("session_id") else None
        out.append({"slot": slot, "label": label, "scenario": SC.public_view(sc, lang),
                    "session_id": r.get("session_id"), "status": sess["status"] if sess else "new",
                    "score": (sess.get("scores") or {}).get("total") if sess else None})
    return {"date": date, "slots": out}


def start_daily(date, slot, lang):
    r = db.q("SELECT * FROM daily WHERE date=? AND slot=?", (date, slot), one=True)
    if not r:
        daily(date, lang)
        r = db.q("SELECT * FROM daily WHERE date=? AND slot=?", (date, slot), one=True)
    return engine.start(db.L(r["scenario"]), lang, date, slot)


# ------------------------------------------------------------------ scenario generator (LLM)
GEN_SYS = """You design realistic training scenarios for a strategy, negotiation and human-behaviour simulator.
All characters are fictional adults. Scenarios must be plausible everyday or professional situations (Istanbul / London
finance context is welcome). Confrontations involve verbal hostility at most; the training goal in safety scenarios is
de-escalation, safe withdrawal and help-seeking. Produce ONE scenario as JSON with exactly the keys of the example.
Write every human-readable text field as a PLAIN STRING in the requested language (not a {tr,en} object).
Hypotheses: 2-3, each with a hidden boolean truth and probes chosen from allowed_moves. Cue ids must be each hypothesis id
and "not_"+id. Tactics only from allowed_tactics. Fallback: one or two short lines per mood. Keep it compact."""

COMPACT_EXAMPLE = {
    "title": "…", "briefing": "2-4 sentences of situation", "objective": "measurable goal for the player",
    "environment": "meeting", "win": {"type": "boundary_and_cooperation"},
    "npc": {"key": "role_name", "name": "…", "role": "…", "gender": "m", "age": 40,
            "traits": {"dominance": 60, "agreeableness": 40, "neuroticism": 50, "conscientiousness": 60, "openness": 50},
            "state": {"trust": 45, "respect": 50, "stress": 40, "anger": 10, "confidence": 65, "cooperation": 45},
            "hidden": {"objectives": ["…"], "incentives": ["…"], "risk_tolerance": 50, "status": 60, "leverage": ["…"],
                       "info_gaps": ["…"], "biases": ["anchoring"], "boundaries": ["…"], "deception": 50, "perceived_threats": ["…"]},
            "opening": "first line the NPC says"},
    "hypotheses": [{"id": "deadline_fake", "text": "…", "prior": 0.5, "truth": True, "probes": ["request_evidence", "ask_question"]}],
    "cues": {"deadline_fake": "observable sign if true", "not_deadline_fake": "observable sign if false"},
    "tactics": ["false_deadline"], "concepts": ["aw_know_enemy"],
    "negotiation": "ONLY for negotiation win type: {unit, player_wants: high|low, player_target, player_reservation, npc_anchor, npc_reservation, npc_concession}",
    "fallback": {"warm": ["…"], "neutral": ["…"], "defensive": ["…"], "hostile": ["…"], "yielding": ["…"], "deflect": ["…"]},
}


def generate(category, environment=None, difficulty=3, lang="tr", brief=None, cast_member=None, place=None):
    req = {"language": "Turkish" if lang == "tr" else "English", "category": category,
           "category_name": SC.CATEGORIES[category]["en"], "environment": environment or ("choose one of " + ", ".join(SC.ENVIRONMENTS)),
           "difficulty_1_to_5": difficulty, "allowed_moves": [m for m in engine.MOVES if m != "free_speech"],
           "allowed_tactics": list(TACTICS), "allowed_win_types": list(engine.WIN_BENEFIT), "allowed_biases": list(engine.BIASES),
           "concept_ids_you_may_reference": [c["id"] for c in knowledge.SEED][:80]}
    if brief:
        req["brief_from_user"] = brief
    if cast_member:
        req["npc_must_be"] = cast_member
    if place:
        req["place"] = place
    if category == "I":
        req["category_rules"] = (
            "Meeting & attraction between the player (a man) and an ADULT woman (the NPC). Realistic, respectful, consent-based. "
            "win.type MUST be 'connection'. Success = her voluntary yes to contact or a meet-up, OR a graceful exit when she is not open. "
            "Include a hypothesis with id 'open_to_connect' (truth true or false — vary it) and one realistic alternative "
            "(in a hurry / in a relationship / waiting for a friend). Her hidden profile should give concrete reasons she would or "
            "would not be open, boundaries (canned pick-up lines, pushiness, physical closeness), and cues that show interest or "
            "disinterest through body language (torso and feet orientation, eye contact, questions back, glancing at phone/door). "
            "Write a 'dossier' string: background / what you know / what you don't know / success criterion / pre-reading. "
            "Opening line should be natural to the setting. No manipulation tactics, no negging, no coercion.")
    msg = f"REQUEST:\n{json.dumps(req, ensure_ascii=False)}\n\nEXAMPLE (structure only):\n{json.dumps(COMPACT_EXAMPLE, ensure_ascii=False)}"
    sc = llm.complete_json(GEN_SYS, [{"role": "user", "content": msg}], max_tokens=6000, temperature=0.85)
    sc = validate(sc, category, difficulty)
    if category == "I":
        _connection_rules(sc)
    return sc


def _connection_rules(sc):
    """Generated meeting scenarios always follow the consent-based win rules of category I."""
    from scenarios_connection import INTEREST_CUES
    sc["win"] = {"type": "connection"}
    sc.pop("negotiation", None)
    sc["npc"]["gender"] = "f"
    if isinstance(sc.get("dossier"), str):
        sc["dossier"] = _bi(sc["dossier"])
    hyps = sc.get("hypotheses") or []
    if not any(h.get("id") == "open_to_connect" for h in hyps):
        import random
        hyps.insert(0, SC.H("open_to_connect", "Sohbete ve tanışmaya açık", "She is open to talking and meeting", 0.45,
                            random.random() < 0.55, ["ask_question", "free_speech", "empathize", "reframe"]))
    sc["hypotheses"] = hyps[:3]
    cues = sc.get("cues") or {}
    for k, v in INTEREST_CUES.items():
        cues.setdefault(k, v)
    sc["cues"] = cues
    sc["concepts"] = list(dict.fromkeys((sc.get("concepts") or []) + ["conn_calibration", "conn_rejection", "as_charmer"]))[:6]
    sc["tactics"] = []


def _bi(v):
    """Plain strings from the model become bilingual objects (same text in both slots)."""
    if isinstance(v, dict) and ("tr" in v or "en" in v):
        return {"tr": v.get("tr") or v.get("en") or "", "en": v.get("en") or v.get("tr") or ""}
    if isinstance(v, str):
        return {"tr": v, "en": v}
    return v


def _num(v, default, lo=0, hi=100):
    try:
        return max(lo, min(hi, float(v)))
    except Exception:
        return default


def validate(sc, category, difficulty):
    base = SC.get("D1_yesbut")
    if not isinstance(sc, dict):
        raise ValueError("scenario is not an object")
    sc["id"] = f"GEN_{category}_{random.randint(10000, 99999)}"
    sc["category"] = category
    if sc.get("environment") not in SC.ENVIRONMENTS:
        sc["environment"] = base["environment"]
    sc["difficulty"] = difficulty
    for k in ("title", "briefing", "objective"):
        sc[k] = _bi(sc.get(k)) or base[k]
    if sc.get("win", {}).get("type") not in engine.WIN_BENEFIT:
        sc["win"] = {"type": "negotiation" if isinstance(sc.get("negotiation"), dict) else "boundary_and_cooperation"}
    npc = sc.get("npc") if isinstance(sc.get("npc"), dict) else {}
    sc["npc"] = npc
    for k, v in base["npc"].items():
        npc.setdefault(k, copy.deepcopy(v))
    npc["role"] = _bi(npc.get("role"))
    npc["opening"] = _bi(npc.get("opening"))
    npc["gender"] = "f" if str(npc.get("gender", "m")).lower().startswith(("f", "k", "w")) else "m"
    npc["age"] = int(_num(npc.get("age"), 40, 18, 90))
    npc["key"] = re.sub(r"[^a-z0-9_]", "_", str(npc.get("key") or npc.get("name", "npc")).lower())[:40] or "npc"
    for grp in ("traits", "state"):
        if not isinstance(npc.get(grp), dict):
            npc[grp] = copy.deepcopy(base["npc"][grp])
        for k, v in base["npc"][grp].items():
            npc[grp][k] = int(_num(npc[grp].get(k, v), v))
    hid = npc.get("hidden") if isinstance(npc.get("hidden"), dict) else {}
    npc["hidden"] = hid
    for k, v in base["npc"]["hidden"].items():
        hid.setdefault(k, copy.deepcopy(v))
    for k in ("objectives", "incentives", "leverage", "info_gaps", "boundaries", "perceived_threats"):
        hid[k] = [_bi(x) for x in (hid[k] if isinstance(hid[k], list) else [hid[k]])]
    for k in ("risk_tolerance", "status", "deception"):
        hid[k] = int(_num(hid.get(k), 50))
    hid["biases"] = [b for b in hid.get("biases", []) if b in engine.BIASES]
    hyps = []
    for h in (sc.get("hypotheses") or [])[:3]:
        if isinstance(h, dict) and h.get("id"):
            hid_ = re.sub(r"[^a-z0-9_]", "_", str(h["id"]).lower())
            hyps.append({"id": hid_, "text": _bi(h.get("text", hid_)), "prior": _num(h.get("prior"), 0.5, 0.05, 0.95),
                         "truth": bool(h.get("truth")), "lr": _num(h.get("lr", 3), 3, 1.5, 6),
                         "probes": [p for p in h.get("probes", []) if p in engine.MOVES] or ["ask_question", "request_evidence"]})
    sc["hypotheses"] = hyps or base["hypotheses"]
    cues = sc.get("cues") if isinstance(sc.get("cues"), dict) else {}
    sc["cues"] = {re.sub(r"[^a-z0-9_]", "_", str(k).lower()): _bi(v) for k, v in cues.items()}
    for h in sc["hypotheses"]:
        sc["cues"].setdefault(h["id"], h["text"])
        sc["cues"].setdefault("not_" + h["id"], {"tr": "Aksi yönde işaret", "en": "Contrary sign"})
    sc["tactics"] = [t for t in (sc.get("tactics") or []) if t in TACTICS]
    sc["concepts"] = [c for c in (sc.get("concepts") or []) if knowledge.get(c)] or base["concepts"]
    fb = sc.get("fallback") if isinstance(sc.get("fallback"), dict) else {}
    sc["fallback"] = {m: [_bi(x) for x in (fb.get(m) if isinstance(fb.get(m), list) else ([fb[m]] if fb.get(m) else []))] or base["fallback"][m]
                      for m in base["fallback"]}
    if isinstance(sc.get("negotiation"), dict):
        n = sc["negotiation"]
        for k in ("player_target", "player_reservation", "npc_anchor", "npc_reservation"):
            n[k] = _num(n.get(k), 0, -1e12, 1e12)
        n["npc_concession"] = _num(n.get("npc_concession", 0.3), 0.3, 0.05, 0.8)
        n["unit"] = str(n.get("unit", ""))
        n["player_wants"] = "low" if str(n.get("player_wants", "high")).lower().startswith("l") else "high"
        if sc["win"]["type"] != "negotiation":
            sc["win"] = {"type": "negotiation"}
    else:
        sc.pop("negotiation", None)
        if sc["win"]["type"] == "negotiation":
            sc["win"] = {"type": "agreement"}
    sc["generated"] = True
    return sc


def offline_variant(category, difficulty=3, note=None):
    seeds = [s for s in SC.SEEDS if s["category"] == category] or SC.SEEDS
    sc = SC.variant(random.choice(seeds), random.Random(), difficulty)
    n = sc["npc"]["name"]
    sc["title"] = {"tr": f"{sc['title']['tr']} · {n} varyasyonu", "en": f"{sc['title']['en']} · {n} variant"}
    sc["generated"] = "offline_variant"
    if note:
        sc["warning"] = note
    return sc


# ------------------------------------------------------------------ adviser
ADV_SYS = """You are the in-app Strategic Adviser of "Real World Strategy Engine". The user is Eray, an Istanbul-based capital-markets
professional. Help him interpret social situations, explain theories from his uploaded books, analyse conversations, simulate
alternatives, recognise manipulation, and recommend ethical, effective approaches. Challenge his assumptions; name what is
unknown. Never claim to read minds or guarantee outcomes. Distinguish historical strategy, theoretical frameworks, empirical
findings, practitioner techniques, speculative interpretation and fiction. Do not coach coercion, exploitation or deception of
real people; translate such requests into recognition and defence. Cite passages as [P<chunk_id>] and concepts as [C:<id>] only
from the material provided. Reply in the user's language (Turkish or English). Be concise and concrete."""


def adviser(message, lang="tr", session_id=None):
    db.x("INSERT INTO adviser(role,content,ts) VALUES(?,?,?)", ("user", message, db.now()))
    query = message
    if llm.available() and lang == "tr":
        try:
            query = llm.complete("Translate the user's question into 6-12 English search keywords for a book index. Output keywords only.",
                                 [{"role": "user", "content": message}], max_tokens=60, temperature=0)
        except llm.LLMError:
            pass
    hits = retrieval.index().search(query + " " + message, k=7)
    concepts = _concept_hits(message + " " + query)
    sess_ctx = None
    if session_id:
        s = engine.load(session_id)
        if s:
            sc_ = s["scenario"]
            sess_ctx = {"scenario": engine.tr(sc_["title"], "en"), "status": s["status"], "category": sc_.get("category"),
                        "player_objective": engine.tr(sc_.get("objective", ""), lang), "briefing": engine.tr(sc_.get("briefing", ""), lang),
                        "character": {"name": sc_["npc"]["name"], "role": engine.tr(sc_["npc"].get("role", ""), lang), "age": sc_["npc"].get("age")},
                        "transcript": [{"who": t["role"], "text": t["text"], "body_language": t.get("nonverbal")} for t in s["transcript"][-16:]],
                        "observed_cues": [c for n in s["tree"][-6:] for c in [x["label"] for x in n.get("cues", [])]],
                        "player_moves": [n["chosen"]["move"] for n in s["tree"]],
                        "player_beliefs": s["beliefs"]["player"],
                        "relevant_concepts": sc_.get("concepts", [])}
            if s["status"] != "active":
                sess_ctx["reveal"] = engine.reveal(s)
    if llm.available():
        prev = db.q("SELECT role, content FROM adviser ORDER BY id DESC LIMIT 12")[::-1]
        msgs = [{"role": "user" if r["role"] == "user" else "assistant", "content": r["content"]} for r in prev[:-1]]
        ctx = {"book_passages": [{"chunk_id": h["chunk_id"], "book": h["book"], "chapter": h["chapter"], "evidence_type": h["evidence_type"],
                                  "text": " ".join(h["text"].split()[:200])} for h in hits],
               "concepts": [{"id": c["id"], "name": c["en"]["name"], "summary": c["en"]["summary"], "refs": c["refs"], "evidence": c["evidence"]} for c in concepts],
               "current_session": sess_ctx}
        msgs.append({"role": "user", "content": f"{message}\n\n[CONTEXT]\n{json.dumps(ctx, ensure_ascii=False)}"})
        # merge consecutive roles
        merged = []
        for m in msgs:
            if merged and merged[-1]["role"] == m["role"]:
                merged[-1]["content"] += "\n\n" + m["content"]
            else:
                merged.append(m)
        if merged and merged[0]["role"] != "user":
            merged = merged[1:]
        try:
            answer = llm.complete(ADV_SYS, merged, max_tokens=1400, temperature=0.5)
            mode = "llm"
        except llm.LLMError as e:
            answer, mode = ("AI danışmana ulaşılamadı: " if lang == "tr" else "Could not reach the AI adviser: ") + llm.classify(e)[1] + "\n\n" + _offline_answer(lang, hits, concepts), "offline"
    else:
        answer, mode = _offline_answer(lang, hits, concepts), "offline"
    db.x("INSERT INTO adviser(role,content,ts) VALUES(?,?,?)", ("assistant", answer, db.now()))
    return {"answer": answer, "mode": mode, "passages": [engine._passage(h) for h in hits],
            "concepts": [{"id": c["id"], "name": c[lang]["name"]} for c in concepts]}


def _concept_hits(text, k=5):
    toks = set(retrieval.tokens(text))
    scored = []
    for c in knowledge.SEED:
        bag = set(retrieval.tokens(" ".join([c["en"]["name"], c["tr"]["name"], " ".join(c["keywords"]), c["en"]["summary"]])))
        s = len(toks & bag)
        if s:
            scored.append((s, c))
    scored.sort(key=lambda t: -t[0])
    return [c for _, c in scored[:k]]


def _offline_answer(lang, hits, concepts):
    L = (lambda a, b: a if lang == "tr" else b)
    lines = [L("Çevrimdışı mod (API anahtarı yok): ilgili kavramlar ve kitap pasajları aşağıda.",
               "Offline mode (no API key): related concepts and book passages below.")]
    for c in concepts:
        lines.append(f"• {c[lang]['name']} — {c[lang]['summary']} → {c[lang]['use']}")
    if hits:
        lines.append(L("Pasajlar:", "Passages:"))
        for h in hits[:4]:
            lines.append(f"[P{h['chunk_id']}] {h['book']} — {h['chapter']}")
    return "\n".join(lines)


def adviser_history():
    return db.q("SELECT role, content, ts FROM adviser ORDER BY id DESC LIMIT 60")[::-1]
