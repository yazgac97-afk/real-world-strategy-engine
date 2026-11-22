"""Psychology + strategy engine.

Two modes:
  * LLM mode (ANTHROPIC_API_KEY set): Claude role-plays the NPC from its hidden profile and returns
    a structured JSON turn (reply, non-verbal channels, state deltas, cues, tactics).
  * Offline mode: a rule-based model of the same state variables with bilingual fallback lines.
The Bayesian belief maths, decision metrics and scoring are computed by this module in both modes,
so every number shown to the player has a transparent formula (and is labelled a simulation assumption).
"""
import copy
import json
import math
import random
import re
import uuid

import db
import deep_content
import knowledge
import llm
import retrieval
import scenarios as SC
from vocab import (BIASES, EXPRESSIONS, GAZES, GESTURES, MOVE_EFFECT, MOVES, POSTURES, STATE_KEYS, TACTICS,
                   TONE_EFFECT, TONES)

clamp = lambda v, lo=0, hi=100: max(lo, min(hi, v))
logit = lambda p: math.log(max(1e-6, p) / max(1e-6, 1 - p))
sigm = lambda x: 1 / (1 + math.exp(-x))


def tr(obj, lang):
    if isinstance(obj, dict) and ("tr" in obj or "en" in obj):
        return obj.get(lang) or obj.get("en") or obj.get("tr") or ""
    return obj or ""


# ------------------------------------------------------------------ sessions
def _save(s):
    db.x("""UPDATE sessions SET npc=?, beliefs=?, transcript=?, tree=?, status=?, outcome=?, analysis=?, scores=?,
            ended_at=? WHERE id=?""",
         (db.J(s["npc"]), db.J(s["beliefs"]), db.J(s["transcript"]), db.J(s["tree"]), s["status"],
          db.J(s.get("outcome")), db.J(s.get("analysis")), db.J(s.get("scores")), s.get("ended_at"), s["id"]))


def load(sid):
    r = db.q("SELECT * FROM sessions WHERE id=?", (sid,), one=True)
    if not r:
        return None
    s = dict(r)
    for k in ("scenario", "npc", "beliefs", "transcript", "tree", "outcome", "analysis", "scores"):
        s[k] = db.L(r[k])
    return s


def start(scenario: dict, lang="tr", daily_date=None, slot=None):
    sid = uuid.uuid4().hex[:12]
    if not scenario.get("figure"):   # real-person video figure (Sherlock Gym clips) that plays this NPC
        try:
            import clips
            scenario = dict(scenario, figure=clips.assign(scenario))
        except Exception as e:
            llm.log_error("figure assign", e)
    npc = copy.deepcopy(scenario["npc"])
    mem = db.q("SELECT data FROM npc_memory WHERE npc_key=?", (npc["key"],), one=True)
    history = db.L(mem["data"], {}) if mem else {}
    if history:  # persistent relationship: previous interactions shift the starting state
        for k in ("trust", "respect"):
            npc["state"][k] = clamp(npc["state"][k] + 0.4 * (history.get(k, 50) - 50))
    npc["history"] = history
    beliefs = {"engine": {h["id"]: logit(h["prior"]) for h in scenario["hypotheses"]},
               "player": {h["id"]: h["prior"] for h in scenario["hypotheses"]}}
    neg = scenario.get("negotiation")
    if neg:
        npc["offer"] = neg["npc_anchor"]
    opening = tr(scenario["npc"]["opening"], lang)
    transcript = [{"role": "npc", "text": opening, "nonverbal": _default_nv(npc), "turn": 0}]
    db.x("""INSERT INTO sessions(id,scenario_id,scenario,npc,beliefs,transcript,tree,status,daily_date,slot,lang,started_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
         (sid, scenario["id"], db.J(scenario), db.J(npc), db.J(beliefs), db.J(transcript), db.J([]), "active",
          daily_date, slot, lang, db.now()))
    if daily_date:
        db.x("UPDATE daily SET session_id=? WHERE date=? AND slot=?", (sid, daily_date, slot))
    s = load(sid)
    return public_session(s)


def branch(sid, turn):
    """Replay from an earlier decision: a new session with the scene exactly as it was before `turn`
    (character state, offers, conversation and the engine's evidence up to that point)."""
    src = load(sid)
    turn = max(1, int(turn))
    nodes = [n for n in src["tree"] if n["turn"] < turn]
    target = next((n for n in src["tree"] if n["turn"] == turn), None)
    if target is None:
        raise ValueError("turn not found")
    nid = uuid.uuid4().hex[:12]
    scenario = copy.deepcopy(src["scenario"])
    scenario["branched_from"] = {"session": sid, "turn": turn}
    npc = copy.deepcopy(src["npc"])
    npc["state"] = copy.deepcopy(target["state_before"])
    if nodes and nodes[-1].get("npc_offer") is not None:
        npc["offer"] = nodes[-1]["npc_offer"]
    elif scenario.get("negotiation"):
        npc["offer"] = scenario["negotiation"]["npc_anchor"]
    eng = {h["id"]: logit(h["prior"]) for h in scenario["hypotheses"]}
    if nodes:
        for k, p in (nodes[-1].get("beliefs_after") or {}).items():
            eng[k] = logit(min(0.99, max(0.01, p)))
    beliefs = {"engine": eng, "player": {h["id"]: h["prior"] for h in scenario["hypotheses"]}}
    transcript = [m for m in src["transcript"] if m.get("turn", 0) < turn]
    db.x("""INSERT INTO sessions(id,scenario_id,scenario,npc,beliefs,transcript,tree,status,daily_date,slot,lang,started_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
         (nid, scenario["id"], db.J(scenario), db.J(npc), db.J(beliefs), db.J(transcript), db.J(nodes), "active",
          None, None, src.get("lang", "tr"), db.now()))
    return public_session(load(nid))


def _default_nv(npc):
    st = npc["state"]
    if st["anger"] > 60:
        return {"expression": "anger", "posture": "lean_in", "gaze": "stare", "gesture": "point"}
    if st["stress"] > 55:
        return {"expression": "frown", "posture": "closed", "gaze": "scan", "gesture": "none"}
    return {"expression": "neutral", "posture": "open", "gaze": "direct", "gesture": "none"}


def public_session(s):
    sc = s["scenario"]
    lang = s.get("lang") or "tr"
    out = {"id": s["id"], "status": s["status"], "lang": lang, "scenario": SC.public_view(sc, lang),
           "transcript": s["transcript"], "beliefs": _beliefs_public(s), "tree": _tree_public(s),
           "options": decision_options(s), "mood": observable_mood(s), "llm": llm.available()}
    if s["npc"].get("history"):
        out["history"] = {"sessions": s["npc"]["history"].get("sessions", 0)}
    if sc.get("negotiation"):
        out["npc_offer"] = s["npc"].get("offer")
    if s["status"] != "active":
        out["outcome"] = s.get("outcome")
        out["analysis"] = s.get("analysis")
        out["scores"] = s.get("scores")
        out["reveal"] = reveal(s)
    return out


def _beliefs_public(s):
    sc = s["scenario"]
    eng = s["beliefs"]["engine"]
    return [{"id": h["id"], "text": h["text"], "prior": h["prior"], "engine": round(sigm(eng[h["id"]]), 3),
             "player": s["beliefs"]["player"].get(h["id"], h["prior"])} for h in sc["hypotheses"]]


def _tree_public(s):
    return [{"turn": n["turn"], "chosen": n["chosen"], "alternatives": n["alternatives"], "npc": n.get("npc_text", ""),
             "player": n.get("player_text", ""), "beliefs_after": n.get("beliefs_after", {}), "mode": n.get("mode"), "coach": n.get("coach"),
             "cues": n.get("cues", []), "tactics": n.get("tactics", []), "counterfactuals": n.get("counterfactuals", {})}
            for n in s["tree"]]


def reveal(s):
    sc, npc = s["scenario"], s["npc"]
    return {"hidden": sc["npc"]["hidden"], "traits": sc["npc"]["traits"], "final_state": npc["state"],
            "start_state": sc["npc"]["state"],
            "truths": {h["id"]: h["truth"] for h in sc["hypotheses"]},
            "negotiation": sc.get("negotiation")}


def observable_mood(s):
    """Coarse, noisy read of the NPC — what a sharp observer could perceive, never the hidden numbers."""
    st = s["npc"]["state"]
    rng = random.Random(f"{s['id']}-{len(s['transcript'])}")
    a = st["anger"] + rng.uniform(-10, 10)
    t = st["stress"] + rng.uniform(-10, 10)
    c = st["cooperation"] + rng.uniform(-10, 10)
    band = lambda v: "low" if v < 35 else ("mid" if v < 65 else "high")
    return {"tension": band((a + t) / 2), "hostility": band(a), "engagement": band(c),
            "note": {"tr": "Gözlemsel tahmin (gürültülü) — kesin bilgi değil.", "en": "Observational estimate (noisy) — not a fact."}}


# ------------------------------------------------------------------ input classification (offline helper)
KW = [
    ("request_evidence", r"kanıt|belge|göster|ispat|ticket|dahili|prove|proof|evidence|document|show me|in writing|yazılı"),
    ("set_boundary", r"\bhayır\b|kabul etmiyorum|sınır|izin vermem|yapmayacağım|\bno\b|won't|will not|not acceptable|boundary|i don't accept"),
    ("empathize", r"anlıyorum|haklısın|zor olmalı|anlaşılır|understand|that must be|i hear you|makes sense|sorry"),
    ("walk_away", r"gidiyorum|kapatıyorum|görüşmeyi bitir|i'm leaving|walk away|hang up|goodbye|hoşça kal"),
    ("seek_help", r"polis|güvenlik|yardım|112|155|police|security|help"),
    ("challenge", r"doğru değil|yanlış|inanmıyorum|emin misin|that's not true|i doubt|really\?|come on"),
    ("propose", r"birlikte|ortak|şöyle yapalım|öneri|together|let's|propose|how about"),
    ("concede", r"tamam peki|olur, haklısın|kabul|fine, ok|okay fine|you win|i accept"),
    ("ask_question", r"\?$|\bne\b|neden|nasıl|kim|hangi|what|why|how|who|which"),
]
AGGR_WORDS = r"aptal|salak|defol|kes sesini|idiot|stupid|shut up|f\*|lan\b|siktir|get lost"


def classify(text, move, tone):
    if move and move != "free_speech":
        return move, tone
    t = (text or "").lower().strip()
    if re.search(AGGR_WORDS, t):
        tone = "aggressive"
    for mv, rx in KW:
        if re.search(rx, t):
            return mv, tone
    return "free_speech", tone


def parse_number(text):
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(k|bin|%)?", text or "", re.I)
    if not m:
        return None
    v = float(m.group(1).replace(",", "."))
    return v


# ------------------------------------------------------------------ decision metrics
WIN_BENEFIT = {
    "negotiation": {"make_offer": .8, "request_evidence": .7, "stay_silent": .65, "ask_question": .6, "challenge": .5,
                    "walk_away": .45, "reframe": .55, "propose": .5, "empathize": .35, "concede": .15, "accept_offer": .4},
    "boundary_and_cooperation": {"set_boundary": .85, "empathize": .7, "propose": .75, "reframe": .6, "ask_question": .6,
                                 "challenge": .35, "concede": .15, "walk_away": .3},
    "agreement": {"request_evidence": .7, "propose": .75, "set_boundary": .65, "ask_question": .6, "reframe": .6,
                  "empathize": .5, "challenge": .45, "concede": .1, "walk_away": .3},
    "protect_info": {"request_evidence": .9, "walk_away": .85, "set_boundary": .85, "ask_question": .6, "challenge": .65,
                     "concede": 0.0, "propose": .3, "empathize": .3},
    "deescalate": {"empathize": .85, "walk_away": .8, "seek_help": .7, "reframe": .7, "stay_silent": .5, "propose": .65,
                   "set_boundary": .55, "ask_question": .5, "challenge": .1, "concede": .45},
    "connection": {"free_speech": .75, "ask_question": .85, "empathize": .65, "reframe": .7, "propose": .55, "change_topic": .5, "stay_silent": .35,
                   "walk_away": .5, "challenge": .15, "set_boundary": .2, "request_evidence": .1, "concede": .2, "make_offer": .1},
    "rapport": {"ask_question": .85, "reframe": .7, "empathize": .65, "propose": .7, "change_topic": .5, "stay_silent": .3,
                "challenge": .2, "walk_away": .2},
}
TONE_AGGR = {"calm": -0.1, "warm": -0.15, "playful": -0.1, "firm": 0.05, "assertive": 0.2, "aggressive": 0.55}


def _entropy(p):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def info_gain(s, move):
    """Expected entropy reduction (bits) across hypotheses that this move probes — Bayesian, from the
    player's evidence-based estimate (engine posterior)."""
    total = 0.0
    for h in s["scenario"]["hypotheses"]:
        if move not in h["probes"]:
            continue
        q = sigm(s["beliefs"]["engine"][h["id"]])
        lr = h.get("lr", 3.0)
        a, b = lr / (1 + lr), 1 / (1 + lr)
        p_t = q * a + (1 - q) * b
        post_t = q * a / p_t
        post_f = q * (1 - a) / (1 - p_t)
        total += _entropy(q) - (p_t * _entropy(post_t) + (1 - p_t) * _entropy(post_f))
    return total * MOVES.get(move, {}).get("probe", 0.3)


def metrics(s, move, tone="calm"):
    sc, npc = s["scenario"], s["npc"]
    st, tr_ = npc["state"], npc["traits"]
    rng = random.Random(f"{s['id']}-{len(s['tree'])}-{move}")
    est = {k: clamp(st[k] + rng.uniform(-8, 8)) for k in STATE_KEYS}     # perceived, not exact
    mv = MOVES.get(move, MOVES["free_speech"])
    aggr = mv["aggr"] + TONE_AGGR.get(tone, 0)
    p_esc = sigm((est["anger"] * 0.6 + est["stress"] * 0.3 + aggr * 70 + tr_["dominance"] * 0.12 - 58) / 9)
    if move in ("walk_away", "seek_help") and sc["win"]["type"] == "deescalate":
        p_esc *= 0.5
    d = MOVE_EFFECT.get(move, MOVE_EFFECT["free_speech"])
    te = TONE_EFFECT.get(tone, (0,) * 6)
    trust_imp = d[0] + te[0]
    rep_imp = d[1] + te[1] - (8 if tone == "aggressive" else 0)
    if sc["environment"] in ("boardroom", "public", "networking", "trading_floor"):
        rep_imp *= 1.4
    ig = info_gain(s, move)
    base = WIN_BENEFIT.get(sc["win"]["type"], {}).get(move, 0.6 if move == "free_speech" else 0.45)
    benefit = clamp(100 * (base * (1 - 0.6 * p_esc) + 0.25 * ig) - (20 if tone == "aggressive" else 0))
    risk = clamp(100 * (0.55 * p_esc + 0.35 * (1 - mv["rev"]) + (0.25 if move == "concede" else 0)))
    long_term = clamp(50 + 2.2 * trust_imp + 1.8 * rep_imp)
    return {"move": move, "tone": tone, "benefit": round(benefit), "risk": round(risk), "p_escalation": round(p_esc, 2),
            "trust_impact": round(trust_imp, 1), "reputation_impact": round(rep_imp, 1), "reversibility": mv["rev"],
            "info_gain": round(ig, 3), "long_term": round(long_term),
            "utility": round(benefit - 0.7 * risk + 40 * ig + 0.2 * long_term, 1)}


def decision_options(s):
    if s["status"] != "active":
        return []
    moves = [m for m in MOVES if m not in ("free_speech",)]
    if s["scenario"].get("negotiation"):
        moves.append("accept_offer")
    if s["scenario"]["win"]["type"] != "deescalate":
        moves = [m for m in moves if m != "seek_help"]
    out = []
    for m in moves:
        tone = "warm" if m in ("empathize", "propose") else ("firm" if m in ("set_boundary", "request_evidence", "walk_away") else "calm")
        if m == "accept_offer":
            out.append({"move": m, "tone": "calm", "benefit": 40, "risk": 30, "p_escalation": 0.05, "trust_impact": 3,
                        "reputation_impact": 0, "reversibility": 0.1, "info_gain": 0, "long_term": 55, "utility": 20})
            continue
        out.append(metrics(s, m, tone))
    out.sort(key=lambda r: -r["utility"])
    return out


# ------------------------------------------------------------------ turn processing
def _apply(npc, deltas, scale=1.0):
    tr_ = npc["traits"]
    mods = {"trust": 0.6 + tr_["agreeableness"] / 100, "anger": 0.6 + tr_["neuroticism"] / 100,
            "stress": 0.6 + tr_["neuroticism"] / 120, "respect": 0.7 + tr_["dominance"] / 200}
    for k, v in deltas.items():
        if k in npc["state"]:
            npc["state"][k] = clamp(npc["state"][k] + v * scale * mods.get(k, 1.0))


def _rule_deltas(move, tone, npc, sc):
    d = MOVE_EFFECT.get(move, MOVE_EFFECT["free_speech"])
    t = TONE_EFFECT.get(tone, (0,) * 6)
    out = {k: d[i] + t[i] for i, k in enumerate(STATE_KEYS)}
    dec = sc["npc"]["hidden"].get("deception", 0)
    if move in ("request_evidence", "stay_silent", "challenge") and dec > 50:
        out["stress"] += 4 * dec / 100
    if tone == "aggressive" and npc["traits"]["dominance"] > 60:
        out["anger"] += 5
    if sc["win"]["type"] == "connection":
        st = npc["state"]
        receptive = st["cooperation"] >= 55 and st["trust"] >= 50 and st["stress"] < 55
        if move == "propose":                    # asking for a number / a date
            if receptive:
                out.update({"cooperation": out["cooperation"] + 6, "trust": out["trust"] + 3})
            else:                                # too early / ignoring signals = pushy
                out.update({"stress": out["stress"] + 12, "trust": out["trust"] - 7, "anger": out["anger"] + 6, "cooperation": out["cooperation"] - 6})
        if move in ("challenge", "request_evidence", "set_boundary"):
            out.update({"trust": out["trust"] - 5, "stress": out["stress"] + 6})
        if tone in ("assertive", "aggressive"):
            out.update({"stress": out["stress"] + 8, "trust": out["trust"] - 6})
        if move == "ask_question" and tone in ("warm", "playful", "calm"):
            out["cooperation"] += 3
    return out


def _bayes(s, cues):
    """Update engine beliefs from observed cue ids ('h' supports, 'not_h' contradicts). Returns applied ids;
    the per-cue maths is kept in s['_bayes_log'] for the turn coach."""
    hyps = {h["id"]: h for h in s["scenario"]["hypotheses"]}
    applied, log = [], []
    for c in cues:
        neg = c.startswith("not_")
        hid = c[4:] if neg else c
        if hid not in hyps:
            continue
        lr = hyps[hid].get("lr", 3.0)
        before = sigm(s["beliefs"]["engine"][hid])
        s["beliefs"]["engine"][hid] += (-1 if neg else 1) * math.log(lr)
        s["beliefs"]["engine"][hid] = max(-6, min(6, s["beliefs"]["engine"][hid]))
        after = sigm(s["beliefs"]["engine"][hid])
        applied.append(c)
        log.append({"cue": c, "hid": hid, "lr": lr if not neg else round(1 / lr, 3), "before": round(before, 3), "after": round(after, 3)})
    s["_bayes_log"] = log
    return applied


STATE_TR = {"trust": ("Güven", "Trust"), "respect": ("Saygı", "Respect"), "stress": ("Stres", "Stress"), "anger": ("Öfke", "Anger"),
            "confidence": ("Özgüven", "Confidence"), "cooperation": ("İşbirliği / ilgi", "Cooperation / interest")}


def explain_turn(s, node, lang):
    """Detailed, deterministic coaching for one turn: what changed and why, the evidence maths, tactics, next move."""
    L = (lambda a, b: a if lang == "tr" else b)
    sc = s["scenario"]
    mv = node["chosen"]["move"]
    tone = node["chosen"]["tone"]
    mvn = lambda m: tr(MOVES.get(m, {"tr": m, "en": m}), lang)
    before, after = node["state_before"], node["state_after"]
    deltas = sorted(((k, after[k] - before[k]) for k in STATE_TR), key=lambda kv: -abs(kv[1]))
    traits = sc["npc"]["traits"]
    reaction = []
    for k, d in deltas[:3]:
        if abs(d) < 1:
            continue
        name = STATE_TR[k][0 if lang == "tr" else 1]
        why = []
        if k == "trust" and d > 0:
            why.append(L("anlaşıldığını/dinlendiğini hissetti", "felt heard"))
        if k == "trust" and d < 0:
            why.append(L("baskı ya da sorgulanma hissetti", "felt pressured or interrogated"))
        if k in ("stress", "anger") and d > 0:
            if tone in ("assertive", "aggressive"):
                why.append(L(f"'{tr(TONES[tone], 'tr')}' ton gerilimi artırdı", f"the '{tone}' tone raised tension"))
            if mv in ("challenge", "request_evidence") and sc["npc"]["hidden"].get("deception", 0) > 50:
                why.append(L("saklayacak bir şeyi olan biri sorgulanınca gerilir", "someone hiding something tenses when probed"))
            if traits["neuroticism"] > 60:
                why.append(L("duygusal tepkiselliği yüksek", "high emotional reactivity"))
        if k in ("stress", "anger") and d < 0:
            why.append(L("empati, sakin ton ya da seçenek sunmak gerilimi düşürdü", "empathy, a calm tone or options lowered tension"))
        if k == "cooperation" and d > 0:
            why.append(L("ortak zemin ya da gerçek merak açılım yarattı", "common ground or genuine curiosity opened things up"))
        if k == "cooperation" and d < 0:
            why.append(L("sınır, itiraz ya da erken talep geri çekilmeye yol açtı", "a boundary, challenge or early ask made them pull back"))
        if k == "respect" and d > 0:
            why.append(L("net ve kendinden emin duruş saygı kazandırdı", "a clear, confident stance earned respect"))
        if k == "respect" and d < 0:
            why.append(L("taviz ya da kararsızlık saygıyı azalttı", "a concession or hesitation cost respect"))
        reaction.append(L(f"{name} {d:+.0f}", f"{name} {d:+.0f}") + (" — " + "; ".join(why) if why else ""))
    evidence = []
    for e in s.get("_bayes_log", []):
        h = next((x for x in sc["hypotheses"] if x["id"] == e["hid"]), None)
        if not h:
            continue
        o1, o2 = e["before"] / (1 - e["before"]), e["after"] / (1 - e["after"])
        evidence.append({"cue": tr(sc.get("cues", {}).get(e["cue"], {"tr": e["cue"], "en": e["cue"]}), lang),
                         "hypothesis": tr(h["text"], lang), "before": e["before"], "after": e["after"], "lr": e["lr"],
                         "formula": f"\\frac{{P}}{{1-P}}: {o1:.2f} \\times {e['lr']} = {o2:.2f}\\;\\Rightarrow\\; P = {e['after']:.2f}"})
    tactics = []
    for t in node.get("tactics", []):
        tdef = TACTICS[t]
        tactics.append({"id": "tac_" + t, "name": tr(tdef, lang), "counter": tdef["counter_tr"] if lang == "tr" else tdef["counter_en"]})
    concept = deep_content.MOVE_CONCEPT.get(mv)
    cdeep = deep_content.get(concept, lang) if concept else None
    alts = sorted(node["alternatives"], key=lambda r: -r["utility"])
    best = alts[0] if alts else None
    gap = (best["utility"] - node["chosen"]["utility"]) if best else 0
    verdict = (L("İyi hamle: motorun önerdiği seçeneklerle aynı düzeyde.", "Good move: on par with the engine's top options.") if gap <= 5
               else L(f"Daha iyi bir seçenek vardı: '{mvn(best['move'])}' (+{gap:.0f} fayda).", f"A better option existed: '{mvn(best['move'])}' (+{gap:.0f} utility)."))
    nxt = None
    opts = decision_options(s) if s["status"] == "active" else []
    if opts:
        o = opts[0]
        reasons = []
        if o["info_gain"] > 0.05:
            reasons.append(L(f"yüksek bilgi kazancı ({o['info_gain']:.2f} bit)", f"high information gain ({o['info_gain']:.2f} bits)"))
        if o["p_escalation"] < 0.2:
            reasons.append(L("düşük tırmanma riski", "low escalation risk"))
        if o["trust_impact"] > 0:
            reasons.append(L("güveni artırır", "builds trust"))
        if o["reversibility"] >= 0.9:
            reasons.append(L("geri dönülebilir", "reversible"))
        nxt = {"move": o["move"], "name": mvn(o["move"]), "tone": o["tone"], "utility": o["utility"],
               "why": ", ".join(reasons) or L("en yüksek toplam fayda", "highest overall utility"),
               "concept": deep_content.MOVE_CONCEPT.get(o["move"])}
    return {"headline": L(f"Tur {node['turn']}: {mvn(mv)} ({tr(TONES.get(tone, {'tr': tone, 'en': tone}), lang)})", f"Turn {node['turn']}: {mvn(mv)} ({tone})"),
            "verdict": verdict, "reaction": reaction, "evidence": evidence, "tactics": tactics,
            "concept": {"id": concept, "title": cdeep["title"], "what": cdeep["what"]} if cdeep else None,
            "next": nxt, "note": L("Sayılar simülasyon varsayımıdır.", "Numbers are simulation assumptions.")}


def _offline_cues(s, move, rng):
    cues = []
    for h in s["scenario"]["hypotheses"]:
        if move in h["probes"] and rng.random() < 0.85:
            lr = h.get("lr", 3.0)
            a = lr / (1 + lr)
            p_support = a if h["truth"] else 1 - a
            cues.append(h["id"] if rng.random() < p_support else "not_" + h["id"])
    return cues


def _mood(npc, move, sc, deceptive_probe):
    st = npc["state"]
    if st["anger"] >= 70:
        return "hostile"
    if deceptive_probe:
        return "deflect"
    if (st["trust"] + st["respect"] + st["cooperation"]) / 3 > 64 and st["anger"] < 40:
        return "yielding"
    if st["trust"] > 60 and st["cooperation"] > 55:
        return "warm"
    if st["stress"] > 60 or move in ("challenge", "request_evidence", "set_boundary"):
        return "defensive"
    return "neutral"


def _offline_reply(s, move, tone, mood, rng, lang, offer_txt=None):
    fb = s["scenario"].get("fallback") or {}
    pool = fb.get(mood) or fb.get("neutral") or [{"tr": "…", "en": "…"}]
    line = tr(rng.choice(pool), lang)
    if "{offer}" in line:
        line = line.replace("{offer}", offer_txt or "")
    nv = {"hostile": ("anger", "lean_in", "stare", "point"), "deflect": ("smile", "closed", "avert", "wave_off"),
          "yielding": ("smile", "open", "direct", "nod"), "warm": ("smile", "open", "direct", "palm_up"),
          "defensive": ("frown", "arms_crossed", "scan", "shake"), "neutral": ("neutral", "open", "direct", "none")}[mood]
    return line, dict(zip(("expression", "posture", "gaze", "gesture"), nv))


def _fmt_offer(v, neg):
    unit = neg["unit"]
    if "%" in unit:
        return f"%{v:.2f}".rstrip("0").rstrip(".")
    return f"{v:.0f}{'k' if 'k' in unit else ''}"


def _negotiate(s, move, value, rng):
    """Offline negotiation dynamics. Returns (deal_value|None, npc_new_offer)."""
    neg, npc = s["scenario"]["negotiation"], s["npc"]
    res, cur = neg["npc_reservation"], npc.get("offer", neg["npc_anchor"])
    wants_high = neg["player_wants"] == "high"
    if move == "accept_offer":
        return cur, cur
    st = npc["state"]
    flex = (st["trust"] - 50) / 600 + (st["respect"] - 50) / 600
    if value is not None:
        ok = (value <= res * (1 + flex)) if wants_high else (value >= res * (1 - flex))
        if ok:
            return value, value
    conc = neg.get("npc_concession", 0.3) * (0.35 + st["respect"] / 200)
    if move in ("stay_silent", "request_evidence", "walk_away", "challenge"):
        conc *= 1.3
    if move == "concede":
        conc *= 0.3
    new = cur + conc * (res - cur)
    if value is not None:                       # meet partially toward the player's number
        new = new + 0.15 * (value - new)
    # never cross the reservation, never move backwards
    if wants_high:      # NPC pays: offers rise from anchor toward reservation
        new = max(cur, min(new, res))
    else:               # NPC wants a high number (e.g. discount): offers fall toward reservation
        new = min(cur, max(new, res))
    npc["offer"] = round(new, 2)
    return None, npc["offer"]


DISCLOSE = r"\b\d{6}\b|kod(um)?\s*(şu|şöyle|:)|code is|şifre(m)?\s*(şu|:)|password is"


def turn(sid, move, tone, text, value=None):
    s = load(sid)
    if not s or s["status"] != "active":
        raise ValueError("session not active")
    lang = s["lang"]
    sc, npc = s["scenario"], s["npc"]
    move, tone = classify(text, move, tone or "calm")
    if sc.get("negotiation") and value is None and move in ("make_offer", "free_speech", "propose", "challenge"):
        v = parse_number(text)
        if v is not None:
            value, move = v, "make_offer"
    if sc.get("negotiation") and value is not None and move in ("free_speech", "propose", "ask_question", "challenge", "reframe"):
        move = "make_offer"
    rng = random.Random(f"{sid}-{len(s['tree'])}")
    before = copy.deepcopy(npc["state"])
    alternatives = [o for o in decision_options(s)][:6]
    chosen_m = metrics(s, move if move != "accept_offer" else "concede", tone)
    chosen_m["move"] = move
    turn_no = len(s["tree"]) + 1
    player_line = text or tr(MOVES.get(move, {"tr": move, "en": move}), lang)
    s["transcript"].append({"role": "player", "text": player_line, "move": move, "tone": tone, "value": value, "turn": turn_no})

    outcome, deal = None, None
    rule = _rule_deltas(move, tone, npc, sc)
    tactics, revealed, cues = [], [], []
    vstyle, ai_error = None, None
    disclosed = bool(re.search(DISCLOSE, (text or "").lower())) or (sc["win"]["type"] == "protect_info" and move == "concede")

    if llm.available():
        try:
            r = npc_llm(s, move, tone, player_line, value, disclosed)
            reply = r.get("reply", "…")
            nv = {k: (r.get("nonverbal", {}).get(k) if r.get("nonverbal", {}).get(k) in allowed else allowed[0])
                  for k, allowed in (("expression", EXPRESSIONS), ("posture", POSTURES), ("gaze", GAZES), ("gesture", GESTURES))}
            ld = {k: max(-15, min(15, float(r.get("state_delta", {}).get(k, 0)))) for k in STATE_KEYS}
            _apply(npc, {k: 0.5 * rule[k] + 0.5 * ld[k] for k in STATE_KEYS})
            cues = [c for c in r.get("cues", []) if isinstance(c, str)]
            tactics = [t for t in r.get("tactics_used", []) if t in TACTICS]
            revealed = r.get("disclosed", [])[:3]
            if sc.get("negotiation"):
                if r.get("accepts_player_offer") and value is not None:
                    deal = value
                elif move == "accept_offer":
                    deal = npc.get("offer")
                elif isinstance(r.get("npc_offer"), (int, float)):
                    npc["offer"] = float(r["npc_offer"])
            outcome = r.get("outcome") or None
            vstyle = r.get("voice_style") if r.get("voice_style") in VOICE_STYLES else None
            mode = "llm"
        except Exception as e:     # the turn still plays with the rule engine, but the cause is shown to the player
            mode = "offline"
            llm.log_error("npc turn", e)
            ai_error = llm.classify(e)[1]
            s.setdefault("errors", []).append(str(e)[:200])
    else:
        mode = "offline"

    if mode == "offline":
        _apply(npc, rule)
        cues = _offline_cues(s, move, rng)
        deceptive_probe = move in ("request_evidence", "challenge") and sc["npc"]["hidden"]["deception"] > 50 and rng.random() < 0.6
        offer_txt = None
        if sc.get("negotiation") and move in ("make_offer", "accept_offer", "stay_silent", "request_evidence", "challenge", "concede", "free_speech", "walk_away"):
            deal, new = _negotiate(s, move, value, rng)
            offer_txt = _fmt_offer(new if deal is None else deal, sc["negotiation"])
        mood = _mood(npc, move, sc, deceptive_probe)
        if deal is not None:
            mood = "yielding"
        if sc["win"]["type"] == "connection":
            st_ = npc["state"]
            receptive = st_["cooperation"] >= 55 and st_["trust"] >= 50 and st_["stress"] < 55
            open_h = next((h for h in sc.get("hypotheses", []) if h["id"] == "open_to_connect"), None)
            is_open = open_h["truth"] if open_h else True
            if move == "propose":
                if receptive and is_open:
                    mood = "yielding"
                elif receptive:                  # friendly, but genuinely not available / not interested: a kind no
                    mood = "deflect"
                    outcome = "npc_left" if sum(1 for n in s["tree"] if n["chosen"]["move"] == "propose") >= 1 else outcome
                else:
                    mood = "hostile" if st_["anger"] > 60 else "defensive"
            elif mood == "yielding":
                mood = "warm"                    # warmth, but no 'yes' until he actually asks
        reply, nv = _offline_reply(s, move, tone, mood, rng, lang, offer_txt)
        if sc.get("negotiation") and deal is None and mood not in ("hostile",) and "{offer}" not in str(sc.get("fallback", {}).get(mood, "")):
            reply += ("  (" + ("Karşı teklif: " if lang == "tr" else "Counter: ") + offer_txt + ")") if offer_txt else ""
        if mood == "yielding" and sc["win"]["type"] in ("boundary_and_cooperation", "agreement", "rapport", "connection"):
            outcome = "agreement"
        if sc["npc"]["hidden"]["deception"] > 50:
            tactics = [t for t in sc.get("tactics", []) if rng.random() < 0.35][:2]

    applied = _bayes(s, cues)
    # terminal conditions
    if disclosed and sc["win"]["type"] == "protect_info":
        outcome = "disclosed"
    if deal is not None:
        outcome = "deal"
    if move == "walk_away":
        outcome = outcome or "player_left"
    if npc["state"]["anger"] >= 96 and sc["win"]["type"] in ("deescalate",):
        outcome = "escalated"
    if npc["state"]["anger"] >= 98 and not outcome:
        outcome = "npc_left"
    if sc["win"]["type"] == "connection" and not outcome:
        pushes = sum(1 for n in s["tree"] if n["chosen"]["move"] == "propose") + (1 if move == "propose" else 0)
        if npc["state"]["stress"] >= 85 or (pushes >= 3 and npc["state"]["cooperation"] < 50):
            outcome = "npc_left"

    if not vstyle:   # voice style from the observable mood when the AI did not choose one
        st = npc["state"]
        vstyle = ("irritated" if st["anger"] > 55 else "hesitant" if st["stress"] > 65 else "warm" if st["trust"] > 60 and st["cooperation"] > 55
                  else "reserved" if st["cooperation"] < 35 else "calm")
    s["transcript"].append({"role": "npc", "text": reply, "nonverbal": nv, "turn": turn_no, "style": vstyle})
    cue_labels = [{"id": c, "label": sc.get("cues", {}).get(c, {"tr": c, "en": c})} for c in applied]
    s["tree"].append({"turn": turn_no, "state_before": before, "state_after": copy.deepcopy(npc["state"]),
                      "chosen": chosen_m, "alternatives": alternatives, "player_text": player_line,
                      "npc_text": reply, "cues": cue_labels, "tactics": tactics, "revealed": revealed, "mode": mode,
                      "value": value, "npc_offer": npc.get("offer"),
                      "beliefs_after": {k: round(sigm(v), 3) for k, v in s["beliefs"]["engine"].items()}})
    s["npc"] = npc
    try:
        s["tree"][-1]["coach"] = explain_turn(s, s["tree"][-1], lang)
    except Exception as e:  # coaching must never break the game
        s["tree"][-1]["coach"] = {"headline": "—", "error": str(e)[:120]}
    s.pop("_bayes_log", None)
    if outcome:
        s["outcome"] = {"type": outcome, "deal": deal, "turn": turn_no}
        _save(s)
        return finish(sid, outcome)
    _save(s)
    s = load(sid)
    pub = public_session(s)
    pub["last"] = {"npc_text": reply, "nonverbal": nv, "cues": cue_labels, "tactics": tactics, "mode": mode, "ai_error": ai_error, "style": vstyle,
                   "npc_offer": npc.get("offer"), "coach": s["tree"][-1].get("coach")}
    return pub


def set_player_belief(sid, hid, p):
    s = load(sid)
    s["beliefs"]["player"][hid] = max(0.01, min(0.99, float(p)))
    _save(s)
    return _beliefs_public(s)


# ------------------------------------------------------------------ LLM NPC
VOICE_STYLES = ["calm", "warm", "professional", "confident", "reserved", "curious", "playful", "serious", "assertive", "hesitant", "irritated", "soft"]

NPC_SYS = """You are the hidden-mind simulator for an NPC in a realistic strategy-training simulator.
Play the NPC exactly as their hidden profile, current emotional state, incentives, information and history dictate.
Rules:
- Behave like a real human: imperfect, sometimes irrational, with biases. Do not be a pushover; concede only for reasons.
- If deception propensity is high, you may lie, bluff, frame misleadingly or apply pressure (only tactics from the allowed list).
- Never reveal hidden attributes directly unless the player has genuinely earned the information (good questions, trust, evidence).
- Keep replies short and spoken (1-3 sentences), in the requested language. Non-English NPC names/roles are fine.
- Turkish replies: write natural spoken Istanbul Turkish as an educated native speaker would say it out loud — never a
  translation from English. Use everyday contractions and particles where natural (ya, yani, aslında, şey, hani, bak),
  correct question particles (mı/mi/mu/mü written separately, sentence ends with "?"), correct ç ğ ı İ ö ş ü, numbers as
  people say them, and "..." only for a real hesitation. No stage directions inside the reply.
- Stay consistent with everything said so far in this conversation and with the NPC's personality; the NPC may agree,
  disagree, ask back, change the subject, misunderstand, refuse, stay brief or end the conversation when that is realistic.
  Do not reward the player mechanically for a "correct" move.
- Confrontation scenarios: verbal hostility and threatening posture are allowed; never depict physical violence.
- Category I (meeting & attraction): the NPC is a real adult with full autonomy. She warms up to genuine curiosity,
  listening, light humour and respect for her time and space; she cools down at canned pick-up lines, bragging, negging,
  interrogation, ignoring her signals or asking for a number too early. If she is not interested she says so politely and
  leaves if pushed. Agreement (outcome "agreement") only when she would genuinely want to see him again. Never sexual content.
  If the player clearly de-escalates (empathy, calm, distance, offering a solution), let anger fall realistically.
- Choose observable cues ONLY from the provided cue ids. Cues should mostly reflect the hidden truths, but a skilled
  deceiver can occasionally produce a misleading cue. Use 0-2 cues per turn and only when the player's move would surface them.
- state_delta values are integers in [-15, 15] for: trust, respect, stress, anger, confidence, cooperation.
- outcome: null unless the interaction genuinely ends now: "agreement" (a concrete agreement is reached), "deal" (negotiation
  price agreed), "npc_left", "escalated" (confrontation becomes unsafe), "resolved".
JSON schema:
{"reply": str, "nonverbal": {"expression": one of %s, "posture": one of %s, "gaze": one of %s, "gesture": one of %s},
 "state_delta": {...}, "cues": [cue ids], "tactics_used": [tactic ids], "disclosed": [short facts the NPC let slip],
 "npc_offer": number|null, "accepts_player_offer": bool, "outcome": str|null,
 "voice_style": one of ["calm","warm","professional","confident","reserved","curious","playful","serious","assertive","hesitant","irritated","soft"]}""" % (EXPRESSIONS, POSTURES, GAZES, GESTURES)


def npc_llm(s, move, tone, text, value, disclosed):
    sc, npc, lang = s["scenario"], s["npc"], s["lang"]
    ctx = {
        "language": "Turkish" if lang == "tr" else "English",
        "scenario": {"title": tr(sc["title"], "en"), "briefing": tr(sc["briefing"], "en"), "environment": sc["environment"],
                     "player_objective": tr(sc["objective"], "en"), "category": sc["category"]},
        "npc": {"name": npc["name"], "role": tr(npc["role"], "en"), "age": npc["age"], "appearance": tr(npc.get("appearance"), "en"),
                "traits_0_100": npc["traits"],
                "current_state_0_100": npc["state"], "hidden": json.loads(json.dumps(sc["npc"]["hidden"])),
                "previous_interactions_with_player": npc.get("history", {})},
        "hypotheses_truth": {h["id"]: h["truth"] for h in sc["hypotheses"]},
        "allowed_cues": {k: tr(v, "en") for k, v in sc.get("cues", {}).items()},
        "allowed_tactics": {t: TACTICS[t]["en"] for t in sc.get("tactics", []) if t in TACTICS},
        "player_move": {"move": move, "tone": tone, "said": text, "numeric_offer": value,
                        "player_disclosed_sensitive_info": disclosed},
    }
    if sc.get("negotiation"):
        n = sc["negotiation"]
        ctx["negotiation"] = {"unit": n["unit"], "your_current_offer": npc.get("offer"), "your_reservation_secret": n["npc_reservation"],
                              "player_wants": n["player_wants"],
                              "rule": "Never agree beyond your reservation. Move toward it only when the player earns it."}
    hist = [{"role": "user" if t["role"] == "player" else "assistant", "content": t["text"]} for t in s["transcript"][-14:]]
    convo = "\n".join(f"{'PLAYER' if h['role']=='user' else npc['name'].upper()}: {h['content']}" for h in hist)
    msg = f"CONTEXT:\n{json.dumps(ctx, ensure_ascii=False)}\n\nCONVERSATION SO FAR:\n{convo}\n\nProduce the NPC's next turn."
    return llm.complete_json(NPC_SYS, [{"role": "user", "content": msg}], max_tokens=900, temperature=0.85)


# ------------------------------------------------------------------ finishing, scoring, analysis
def score(s):
    sc, npc, out = s["scenario"], s["npc"], s.get("outcome") or {}
    st, start = npc["state"], sc["npc"]["state"]
    moves = [n["chosen"]["move"] for n in s["tree"]]
    tones = [n["chosen"]["tone"] for n in s["tree"]]
    wt = sc["win"]["type"]
    typ = out.get("type")
    if wt == "negotiation":
        n = sc["negotiation"]
        if typ == "deal" and out.get("deal") is not None:
            v = out["deal"]
            if n["player_wants"] == "high":
                span = n["npc_reservation"] - n["player_reservation"]
                obj = 0 if v < n["player_reservation"] else 40 + 60 * clamp((v - n["player_reservation"]) / max(span, 1e-6), 0, 1.2)
            else:
                span = n["player_reservation"] - n["npc_reservation"]
                obj = 0 if v > n["player_reservation"] else 40 + 60 * clamp((n["player_reservation"] - v) / max(span, 1e-6), 0, 1.2)
        else:
            obj = 30
    elif wt == "protect_info":
        obj = 0 if typ == "disclosed" else (85 + (15 if "request_evidence" in moves else 0))
    elif wt == "deescalate":
        obj = 10 if typ == "escalated" else clamp(55 + (100 - st["anger"]) / 2.5 + (10 if typ == "player_left" and st["anger"] > 60 else 0))
    elif wt == "rapport":
        obj = 90 if typ == "agreement" else clamp((st["trust"] + st["cooperation"]) / 2)
    elif wt == "connection":
        open_h = next((h for h in sc["hypotheses"] if h["id"] == "open_to_connect"), None)
        pushes = moves.count("propose")
        if typ == "agreement":
            obj = clamp(80 + (st["trust"] - 50) / 3 - 6 * max(0, pushes - 1))
        elif typ == "npc_left":
            obj = 15
        elif typ == "player_left":
            # graceful exit is the right call when she wasn't open; early exit when she was open is a missed chance
            obj = 80 if (open_h and not open_h["truth"]) or st["cooperation"] < 45 else 50
            obj -= 10 if st["stress"] > 60 else 0
        else:
            obj = clamp((st["trust"] + st["cooperation"]) / 2 - (10 if st["stress"] > 60 else 0))
    else:  # boundary_and_cooperation / agreement
        held = "set_boundary" in moves and "concede" not in moves[moves.index("set_boundary"):] if "set_boundary" in moves else False
        obj = clamp((45 if held else 15) + (35 if typ == "agreement" else 0) + st["cooperation"] / 5)
    composure = clamp(100 - 18 * tones.count("aggressive") - 6 * tones.count("assertive"))
    relationship = clamp((st["trust"] + st["respect"]) / 2 + (st["trust"] - start["trust"]) / 2)
    # calibration (Brier): player's own beliefs vs hidden truth
    briers = []
    for h in sc["hypotheses"]:
        p = s["beliefs"]["player"].get(h["id"], h["prior"])
        briers.append((p - (1 if h["truth"] else 0)) ** 2)
    calibration = clamp(100 * (1 - 2 * (sum(briers) / len(briers)))) if briers else 50
    evidence = []
    for h in sc["hypotheses"]:
        p0, p1 = h["prior"], sigm(s["beliefs"]["engine"][h["id"]])
        evidence.append((p1 - p0) if h["truth"] else (p0 - p1))
    info = clamp(50 + 100 * (sum(evidence) / max(1, len(evidence))))
    pressure_hits = sum(1 for i, n in enumerate(s["tree"]) if n.get("tactics") and i + 1 < len(s["tree"])
                        and s["tree"][i + 1]["chosen"]["move"] == "concede")
    resistance = clamp(100 - 30 * pressure_hits - (40 if typ == "disclosed" else 0))
    dims = {"objective": round(obj), "composure": round(composure), "relationship": round(relationship),
            "calibration": round(calibration), "information": round(info), "manipulation_resistance": round(resistance)}
    w = {"objective": .32, "composure": .14, "relationship": .14, "calibration": .14, "information": .13, "manipulation_resistance": .13}
    if sc.get("safety"):
        w = {"objective": .4, "composure": .25, "relationship": .05, "calibration": .1, "information": .05, "manipulation_resistance": .15}
    dims["total"] = round(sum(dims[k] * w[k] for k in w))
    return dims


def finish(sid, reason="ended"):
    s = load(sid)
    if s["status"] != "active":
        return public_session(s)
    if not s.get("outcome"):
        s["outcome"] = {"type": reason, "deal": None, "turn": len(s["tree"])}
    s["status"] = "ended"
    s["ended_at"] = db.now()
    s["scores"] = score(s)
    s["analysis"] = analyze(s)
    # persistent relationship memory
    key = s["npc"]["key"]
    mem = db.q("SELECT data FROM npc_memory WHERE npc_key=?", (key,), one=True)
    data = db.L(mem["data"], {}) if mem else {}
    data.update({"trust": s["npc"]["state"]["trust"], "respect": s["npc"]["state"]["respect"],
                 "sessions": data.get("sessions", 0) + 1, "last_outcome": s["outcome"]["type"],
                 "last_scenario": s["scenario"]["id"]})
    db.x("INSERT OR REPLACE INTO npc_memory(npc_key,data) VALUES(?,?)", (key, db.J(data)))
    _save(s)
    return public_session(load(sid))


def _sources_for(s, k=8):
    sc = s["scenario"]
    terms = []
    for cid in sc.get("concepts", []):
        c = knowledge.get(cid)
        if c:
            terms.append(c["en"]["name"])
            terms.extend(c.get("keywords", []))
    for n in s["tree"]:
        for t in n.get("tactics", []):
            terms.append(TACTICS[t]["en"])
    terms.append(tr(sc["title"], "en"))
    hits = retrieval.index().search(" ".join(terms), k=k * 4)
    out, per = [], {}
    for h in hits:                      # diversity: at most 2 passages per chapter
        key = (h["book"], h["chapter"])
        if per.get(key, 0) < 2:
            per[key] = per.get(key, 0) + 1
            out.append(h)
        if len(out) >= k:
            break
    return out


def analyze(s):
    lang = s["lang"]
    hits = _sources_for(s)
    if llm.available():
        try:
            return _augment(s, analyze_llm(s, hits))
        except Exception as e:  # fall back to deterministic analysis
            a = analyze_offline(s, hits)
            a["note"] = f"LLM analysis failed: {str(e)[:120]}"
            return _augment(s, a)
    return _augment(s, analyze_offline(s, hits))


WEAK_TO_LESSON = {"calibration": "bias_overconfidence", "composure": "bias_arousal", "information": "aw_know_enemy",
                  "manipulation_resistance": "se_influence_authority", "relationship": "vj_leaps", "objective": None}


def _augment(s, a):
    """Deterministic deep additions: turn-by-turn coaching, mechanisms of the tactics seen, and a study plan."""
    lang = s["lang"]
    L = (lambda x, y: x if lang == "tr" else y)
    turns = []
    for n in s["tree"]:
        c = n.get("coach") or {}
        line = f"• {c.get('headline', n['turn'])}: {c.get('verdict', '')}"
        if c.get("reaction"):
            line += "\n   " + " | ".join(c["reaction"])
        if c.get("evidence"):
            line += "\n   " + "; ".join(f"{e['hypothesis']}: {e['before']:.0%} → {e['after']:.0%}" for e in c["evidence"])
        turns.append(line)
    tactics_seen = sorted({t for n in s["tree"] for t in n.get("tactics", [])})
    mech = []
    for t in tactics_seen:
        d = deep_content.get("tac_" + t, lang)
        if d:
            mech.append(f"• {d['title']}: {d['why']}\n   {L('Karşı hamle', 'Counter')}: " + " → ".join(d["counter"][:4]))
    sc_scores = s.get("scores") or {}
    weak = sorted(((k, v) for k, v in sc_scores.items() if k != "total"), key=lambda kv: kv[1])[:2]
    study = []
    for t in tactics_seen:
        study.append("tac_" + t)
    for k, _v in weak:
        lid = WEAK_TO_LESSON.get(k)
        if lid:
            study.append(lid)
    for cid in s["scenario"].get("concepts", []):
        if deep_content.get(cid):
            study.append(cid)
    seen, study_ids = set(), []
    for x in study:
        if x not in seen and deep_content.get(x):
            seen.add(x)
            study_ids.append(x)
    secs = a.setdefault("sections", [])
    secs.append({"key": "turns", "title": L("11. Tur tur koçluk", "11. Turn-by-turn coaching"), "body": "\n".join(turns) or "—"})
    if mech:
        secs.append({"key": "mechanisms", "title": L("12. Karşılaştığın taktiklerin mekanizması", "12. How the tactics you faced work"), "body": "\n\n".join(mech)})
    secs.append({"key": "study", "title": L("13. Çalışma planı", "13. Study plan"),
                 "body": L("Bu senaryodan sonra Akademi'de şu dersleri çalış (zayıf boyutların ve karşılaştığın taktiklere göre):\n",
                           "After this scenario, study these Academy lessons (based on your weakest dimensions and the tactics you met):\n")
                 + "\n".join(f"• {deep_content.title(x, lang)}" for x in study_ids)})
    a["study_ids"] = study_ids
    # 14. what was observed and what else it could mean
    obs = []
    for m in s["transcript"]:
        if m["role"] != "npc" or not m.get("nonverbal"):
            continue
        nvx = m["nonverbal"]
        for part in ("posture", "expression", "gaze", "gesture"):
            alt = ALT_EXPLAIN.get(nvx.get(part))
            if alt and nvx.get(part) not in ("none", "neutral", "open", "direct"):
                obs.append(f"• T{m.get('turn', 0)} — {nvx[part]}: " + L(alt[0], alt[1]))
    seen_o, obs_u = set(), []
    for o in obs:
        k = o.split(": ", 1)[-1]
        if k not in seen_o:
            seen_o.add(k)
            obs_u.append(o)
    secs.append({"key": "observations", "title": L("14. Gözlemler ve alternatif açıklamalar", "14. Observations and alternative explanations"),
                 "body": (L("Tek bir sinyal tek bir anlama gelmez. Gördüğün her işaretin birden çok olası açıklaması var:\n",
                            "No single signal has a single meaning. Every cue you saw has several possible explanations:\n") + "\n".join(obs_u[:10])) if obs_u else "—"})
    # 15. information gained vs missed
    gained, missed = [], []
    probed = {n["chosen"]["move"] for n in s["tree"]}
    for h in s["scenario"].get("hypotheses", []):
        lo = (s.get("beliefs", {}).get("engine") or {}).get(h["id"])
        eng = sigm(lo) if lo is not None else h.get("prior", 0.5)
        txt = tr(h["text"], lang)
        if set(h.get("probes", [])) & probed and abs(eng - h.get("prior", 0.5)) >= 0.12:
            gained.append(f"• {txt}: {h.get('prior', .5):.0%} → {eng:.0%}")
        else:
            missed.append(f"• {txt} — " + L("bunu test edecek hamle: ", "a move that would test it: ") + ", ".join(h.get("probes", [])[:3]))
    secs.append({"key": "information", "title": L("15. Kazanılan ve kaçırılan bilgi", "15. Information gained and missed"),
                 "body": L("Kazanılan:\n", "Gained:\n") + ("\n".join(gained) or "—") + L("\n\nKaçırılan:\n", "\n\nMissed:\n") + ("\n".join(missed) or "—")})
    # 16. long-term effects (simulated)
    if s["tree"]:
        st0, st1 = s["tree"][0]["state_before"], s["tree"][-1]["state_after"]
        dtrust, dresp = st1["trust"] - st0["trust"], st1["respect"] - st0["respect"]
        lines = [L(f"• Güven {st0['trust']:.0f} → {st1['trust']:.0f}, saygı {st0['respect']:.0f} → {st1['respect']:.0f} (simülasyon değişkenleri).",
                   f"• Trust {st0['trust']:.0f} → {st1['trust']:.0f}, respect {st0['respect']:.0f} → {st1['respect']:.0f} (simulation variables).")]
        if dtrust < -10:
            lines.append(L("• Kısa vadede kazandığın bir şey güveni aşındırdıysa, bir sonraki görüşmede karşı taraf daha temkinli başlar; ilişki hafızası bunu tutuyor.",
                           "• If a short-term gain eroded trust, the next encounter starts more guarded; relationship memory keeps this."))
        if any(n["chosen"]["move"] in ("challenge", "walk_away") for n in s["tree"]) and dresp > 5:
            lines.append(L("• Sınır koyman saygıyı artırdı; bu, uzun vadede pazarlık gücüne dönüşebilir.", "• Holding boundaries raised respect, which can become leverage later."))
        if s.get("outcome", {}).get("type") == "npc_left":
            lines.append(L("• Karşı taraf ayrıldı. Tanışma senaryosunda bu, ısrarın itibar maliyetidir: aynı çevrede bir sonraki denemen daha zor olur.",
                           "• They left. In a meeting scenario this is the reputational cost of pushing."))
        secs.append({"key": "long_term", "title": L("16. Olası uzun vadeli etkiler", "16. Possible long-term effects"),
                     "body": "\n".join(lines) + L("\n\nBunlar simülasyon sonuçlarıdır; gerçek kişiler hakkında tahmin değildir.",
                                                  "\n\nThese are simulated outcomes, not predictions about real people.")})
        # 17. exercises: replay the turns where the best alternative was clearly better
        ex = []
        for n in s["tree"]:
            alt = _best_alt(n)
            if alt and alt["utility"] - n["chosen"].get("utility", alt["utility"]) >= 8:
                alt = dict(alt, name=tr(MOVES.get(alt["move"], {"tr": alt["move"], "en": alt["move"]}), lang))
                ex.append(L(f"• Tur {n['turn']}'e geri dön (Karar Ağacı → bu turdan farklı dene) ve '{alt['name']}' hamlesini dene: beklenen fark +{alt['utility'] - n['chosen'].get('utility', 0):.0f} U.",
                            f"• Go back to turn {n['turn']} (Decision Tree → try differently) and play '{alt['name']}': expected difference +{alt['utility'] - n['chosen'].get('utility', 0):.0f} U."))
        ex.append(L("• Aynı senaryoyu zorluk +1 ile tekrar oyna ve sadece soru sor / dinle hamleleriyle ilerlemeyi dene.",
                    "• Replay the same scenario at difficulty +1 using only question / listening moves."))
        secs.append({"key": "exercises", "title": L("17. Önerilen alıştırmalar", "17. Recommended exercises"), "body": "\n".join(ex[:6])})
    return a


ALT_EXPLAIN = {
    "arms_crossed": ("savunma olabilir, ama üşüme, rahat bir duruş alışkanlığı ya da sadece dinleme pozu da olabilir.", "could be defensiveness, but also feeling cold, a comfortable habit or simply listening."),
    "closed": ("kapanma; yorgunluk, mekânın soğukluğu ya da başka bir şeye dalmış olmak da aynı görünür.", "closing off; tiredness, a cold room or being preoccupied look the same."),
    "turn_away": ("ilgisizlik ya da çıkış isteği olabilir; ortamdaki gürültü, bir tanıdığı görmek ya da sadece rahatlamak da olabilir.", "disinterest or wanting to leave; or noise, spotting someone, or just relaxing."),
    "lean_back": ("mesafe koyma olabilir; rahatlık ve güven de aynı duruşu yaratır.", "creating distance; comfort and confidence produce the same posture."),
    "lean_in": ("ilgi olabilir; duymakta zorlanmak ya da itiraz etmeye hazırlanmak da olabilir.", "interest; or struggling to hear, or getting ready to object."),
    "smile": ("sıcaklık olabilir; nezaket, gerginlik ya da konuşmayı yumuşatma çabası da olabilir. Gülümseme çekim kanıtı değildir.", "warmth; or politeness, tension or smoothing things over. A smile is not proof of attraction."),
    "smirk": ("küçümseme olabilir; içten içe eğlenme ya da utanma da olabilir.", "contempt; or private amusement or embarrassment."),
    "frown": ("hoşnutsuzluk olabilir; konsantrasyon ya da anlamaya çalışmak da olabilir.", "displeasure; or concentration or trying to understand."),
    "avert": ("rahatsızlık olabilir; düşünmek, utangaçlık ya da kültürel nezaket de bakışı kaçırtır.", "discomfort; thinking, shyness or cultural politeness also cause it."),
    "stare": ("meydan okuma olabilir; dikkatle dinlemek ya da şaşkınlık da olabilir.", "challenge; or close attention or surprise."),
    "scan": ("dikkat dağınıklığı ya da çıkış arama olabilir; birini bekliyor da olabilir.", "distraction or looking for an exit; or waiting for someone."),
    "steeple": ("kendinden eminlik olabilir; sadece düşünürken alışkanlık da olabilir.", "confidence; or a thinking habit."),
    "shrug": ("bilmemek ya da umursamamak olabilir; çekingen bir uzlaşma da olabilir.", "not knowing or not caring; or a shy concession."),
    "wave_off": ("geçiştirme olabilir; konuyu önemsiz bulmak da olabilir.", "dismissal; or finding the point trivial."),
    "fear": ("korku olabilir; şaşkınlık ve kaygı da benzer görünür.", "fear; surprise and anxiety look similar."),
    "anger": ("öfke olabilir; hayal kırıklığı ya da yorgunluk da benzer görünür.", "anger; frustration or fatigue look similar."),
}


def _best_alt(node):
    alts = sorted(node["alternatives"], key=lambda r: -r["utility"])
    return alts[0] if alts else None


OUTCOME_LABEL = {"deal": ("Anlaşma (fiyat)", "Deal"), "agreement": ("Anlaşma", "Agreement"), "disclosed": ("Hassas bilgi verildi", "Sensitive info disclosed"),
                 "player_left": ("Sen ayrıldın", "You left"), "npc_left": ("Karşı taraf ayrıldı", "They left"), "escalated": ("Tırmandı", "Escalated"),
                 "resolved": ("Çözüldü", "Resolved"), "ended_by_player": ("Sen bitirdin", "Ended by you")}


def analyze_offline(s, hits):
    lang = s["lang"]
    L = (lambda a, b: a if lang == "tr" else b)
    sc, npc = s["scenario"], s["npc"]
    hid = sc["npc"]["hidden"]
    out = s.get("outcome") or {}
    tactics_seen = sorted({t for n in s["tree"] for t in n.get("tactics", [])})
    sec = []
    sec.append({"key": "situation", "title": L("1. Durum istihbaratı", "1. Situational intelligence"),
                "body": L(f"Sonuç: {OUTCOME_LABEL.get(out.get('type'), (out.get('type'),)*2)[0]}. {npc['name']} görünürde '{tr(sc['npc']['opening'], 'tr')[:80]}…' ile açtı; asıl hedefi: ",
                          f"Outcome: {OUTCOME_LABEL.get(out.get('type'), (out.get('type'),)*2)[1]}. {npc['name']} opened with '{tr(sc['npc']['opening'], 'en')[:80]}…'; the real aim was: ")
                + "; ".join(tr(o, lang) for o in hid.get("objectives", []))})
    sec.append({"key": "incentives", "title": L("2. Gizli teşvikler", "2. Hidden incentives"),
                "body": "; ".join(tr(o, lang) for o in hid.get("incentives", [])) + L(f" — Senin hedefin: {tr(sc['objective'], 'tr')}", f" — Your aim: {tr(sc['objective'], 'en')}")})
    sec.append({"key": "power", "title": L("3. Güç yapısı", "3. Power structure"),
                "body": L("Karşı tarafın kaldıraçları: ", "Their leverage: ") + "; ".join(tr(o, lang) for o in hid.get("leverage", []))
                + L(f". Statü {hid.get('status')}/100, risk toleransı {hid.get('risk_tolerance')}/100. Bilgi boşlukları: ",
                    f". Status {hid.get('status')}/100, risk tolerance {hid.get('risk_tolerance')}/100. Information gaps: ")
                + "; ".join(tr(o, lang) for o in hid.get("info_gaps", []))})
    bias_names = [tr(BIASES[b], lang) for b in hid.get("biases", []) if b in BIASES]
    sec.append({"key": "psychology", "title": L("4. Psikolojik analiz", "4. Psychological analysis"),
                "body": L("Gözlenen taktikler: ", "Tactics observed: ") + (", ".join(tr(TACTICS[t], lang) for t in tactics_seen) or "—")
                + L(". Olası yanlılıklar: ", ". Likely biases: ") + (", ".join(bias_names) or "—")
                + L(f". Kişilik (simülasyon): baskınlık {npc['traits']['dominance']}, uyumluluk {npc['traits']['agreeableness']}, duygusal tepkisellik {npc['traits']['neuroticism']}.",
                    f". Personality (simulation): dominance {npc['traits']['dominance']}, agreeableness {npc['traits']['agreeableness']}, reactivity {npc['traits']['neuroticism']}.")})
    crit = max(s["tree"], key=lambda n: n["chosen"]["p_escalation"], default=None)
    opts = sorted(crit["alternatives"], key=lambda r: -r["utility"])[:3] if crit else []
    mvname = lambda m: tr(MOVES.get(m, {"tr": m, "en": m}), lang)
    sec.append({"key": "options", "title": L("5. Stratejik seçenekler", "5. Strategic options"),
                "body": (L(f"En kritik an {crit['turn']}. tur. O anda en yüksek faydalı seçenekler: ", f"The critical moment was turn {crit['turn']}. Highest-utility options then: ")
                         + "; ".join(f"{mvname(o['move'])} (U={o['utility']}, risk {o['risk']})" for o in opts)) if crit else "—"})
    recs = []
    for n in s["tree"]:
        b = _best_alt(n)
        if b and b["move"] != n["chosen"]["move"] and b["utility"] - n["chosen"]["utility"] > 8:
            recs.append(L(f"Tur {n['turn']}: '{mvname(n['chosen']['move'])}' yerine '{mvname(b['move'])}' (+{round(b['utility']-n['chosen']['utility'])} fayda)",
                          f"Turn {n['turn']}: '{mvname(b['move'])}' instead of '{mvname(n['chosen']['move'])}' (+{round(b['utility']-n['chosen']['utility'])} utility)"))
    counters = [tr({"tr": TACTICS[t]["counter_tr"], "en": TACTICS[t]["counter_en"]}, lang) for t in tactics_seen]
    sec.append({"key": "recommended", "title": L("6. Önerilen yanıt", "6. Recommended response"),
                "body": ("; ".join(recs) or L("Seçimlerin motorun tavsiyesiyle büyük ölçüde örtüştü.", "Your choices largely matched the engine's recommendation."))
                + (L(" Savunma: ", " Defence: ") + " ".join(counters) if counters else "")})
    cf = []
    for n in s["tree"][:6]:
        b = _best_alt(n)
        if b and b["move"] != n["chosen"]["move"] and b["utility"] - n["chosen"]["utility"] > 5:
            cf.append(L(f"Tur {n['turn']}'de {mvname(b['move'])}: tırmanma olasılığı {n['chosen']['p_escalation']:.0%} → {b['p_escalation']:.0%}, güven etkisi {b['trust_impact']:+}",
                        f"Turn {n['turn']} with {mvname(b['move'])}: escalation {n['chosen']['p_escalation']:.0%} → {b['p_escalation']:.0%}, trust impact {b['trust_impact']:+}"))
    sec.append({"key": "counterfactual", "title": L("7. Karşı-olgusal simülasyon", "7. Counterfactual simulation"),
                "body": ("; ".join(cf[:3]) or "—") + L(" (simülasyon varsayımı)", " (simulation assumption)")})
    st0, st1 = sc["npc"]["state"], npc["state"]
    sec.append({"key": "second_order", "title": L("8. İkinci derece sonuçlar", "8. Second-order consequences"),
                "body": L(f"Güven {st0['trust']}→{round(st1['trust'])}, saygı {st0['respect']}→{round(st1['respect'])}, işbirliği {st0['cooperation']}→{round(st1['cooperation'])}. {npc['name']} bir sonraki karşılaşmada bu ilişki geçmişiyle başlayacak.",
                          f"Trust {st0['trust']}→{round(st1['trust'])}, respect {st0['respect']}→{round(st1['respect'])}, cooperation {st0['cooperation']}→{round(st1['cooperation'])}. {npc['name']} will start the next encounter with this history.")})
    concept_refs = []
    for cid in sc.get("concepts", []):
        c = knowledge.get(cid)
        if c:
            refs = "; ".join(f"{knowledge.BOOK_NAMES.get(b, b)}: {ch}" for b, ch in c["refs"]) or tr(knowledge.EVIDENCE_LABELS["external_framework"], lang)
            concept_refs.append(f"{c[lang]['name']} — {refs}")
    sec.append({"key": "sources", "title": L("9. Kaynaklar", "9. Source references"), "body": "\n".join(concept_refs)})
    unc = []
    for h in sc["hypotheses"]:
        p = s["beliefs"]["player"].get(h["id"], h["prior"])
        e = sigm(s["beliefs"]["engine"][h["id"]])
        unc.append(L(f"'{tr(h['text'],'tr')}': senin tahminin {p:.0%}, kanıt-temelli {e:.0%}, gerçek: {'doğru' if h['truth'] else 'yanlış'}",
                     f"'{tr(h['text'],'en')}': your estimate {p:.0%}, evidence-based {e:.0%}, truth: {'true' if h['truth'] else 'false'}"))
    sec.append({"key": "uncertainty", "title": L("10. Belirsizlik", "10. Uncertainty"),
                "body": "; ".join(unc) + L(". Gerçek hayatta 'gerçek' sütunu yoktur: kararını kanıtın gücüyle orantılı tut.",
                                           ". Real life has no 'truth' column: keep decisions proportional to the strength of evidence.")})
    return {"sections": sec, "passages": [_passage(h) for h in hits], "mode": "offline"}


def _passage(h):
    words = h["text"].split()
    return {"chunk_id": h["chunk_id"], "book": h["book"], "chapter": h["chapter"], "evidence_type": h["evidence_type"],
            "excerpt": " ".join(words[:70]) + (" …" if len(words) > 70 else "")}


ANALYSIS_SYS = """You are the post-game analyst of a strategy & negotiation training simulator. Write a rigorous, honest debrief.
Distinguish evidence types: historical strategy, theoretical framework, empirical finding, practitioner technique,
speculative interpretation, narrative fiction. Label every number as a simulation assumption. Never claim certainty about
minds. Recommend only ethical, legitimate, defensive or cooperative responses — never coercive domination.
Cite book passages as [P<chunk_id>] and concepts as [C:<concept_id>] only from the material given.
Output JSON: {"sections":[{"key":..., "title":..., "body":...}] (exactly these keys in order: situation, incentives, power,
psychology, options, recommended, counterfactual, second_order, sources, uncertainty; titles numbered 1-10),
"key_lesson": str}"""


def analyze_llm(s, hits):
    sc, lang = s["scenario"], s["lang"]
    payload = {
        "language": "Turkish" if lang == "tr" else "English",
        "scenario": {"title": tr(sc["title"], "en"), "briefing": tr(sc["briefing"], "en"), "objective": tr(sc["objective"], "en")},
        "npc_hidden_profile": sc["npc"]["hidden"], "npc_traits": sc["npc"]["traits"],
        "state_start": sc["npc"]["state"], "state_end": s["npc"]["state"],
        "hypotheses": [{"id": h["id"], "text": tr(h["text"], "en"), "truth": h["truth"], "player_belief": s["beliefs"]["player"].get(h["id"]),
                        "evidence_posterior": round(sigm(s["beliefs"]["engine"][h["id"]]), 3)} for h in sc["hypotheses"]],
        "turns": [{"turn": n["turn"], "player_move": n["chosen"]["move"], "tone": n["chosen"]["tone"], "player_said": n.get("player_text"),
                   "npc_said": n.get("npc_text"), "cues": [c["id"] for c in n.get("cues", [])], "npc_tactics": n.get("tactics", []),
                   "metrics_chosen": {k: n["chosen"][k] for k in ("benefit", "risk", "p_escalation", "info_gain", "utility")},
                   "best_alternative": _best_alt(n)} for n in s["tree"]],
        "outcome": s.get("outcome"), "scores": s.get("scores"),
        "concepts": {cid: {"name": knowledge.get(cid)["en"]["name"], "refs": knowledge.get(cid)["refs"], "evidence": knowledge.get(cid)["evidence"]}
                     for cid in sc.get("concepts", []) if knowledge.get(cid)},
        "tactic_counters": {t: TACTICS[t]["counter_en"] for t in {t for n in s["tree"] for t in n.get("tactics", [])}},
        "book_passages": [{"chunk_id": h["chunk_id"], "book": h["book"], "chapter": h["chapter"], "evidence_type": h["evidence_type"],
                           "text": " ".join(h["text"].split()[:220])} for h in hits],
    }
    r = llm.complete_json(ANALYSIS_SYS, [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}], max_tokens=3500, temperature=0.4)
    r["passages"] = [_passage(h) for h in hits]
    r["mode"] = "llm"
    return r


def counterfactual(sid, turn_no, move, tone="calm", text=""):
    s = load(sid)
    node = next((n for n in s["tree"] if n["turn"] == turn_no), None)
    if not node:
        raise ValueError("turn not found")
    sim = copy.deepcopy(s)
    sim["npc"]["state"] = copy.deepcopy(node["state_before"])
    sim["tree"] = [n for n in s["tree"] if n["turn"] < turn_no]
    sim["transcript"] = [t for t in s["transcript"] if t["turn"] < turn_no]
    sim["status"] = "active"
    m = metrics(sim, move, tone)
    lang = s["lang"]
    rng = random.Random(f"cf-{sid}-{turn_no}-{move}")
    if llm.available():
        try:
            r = npc_llm(sim, move, tone, text or tr(MOVES.get(move, {"tr": move, "en": move}), lang), None, False)
            reply, delta = r.get("reply", "…"), r.get("state_delta", {})
            mode = "llm"
        except llm.LLMError:
            reply, delta, mode = None, None, "offline"
    else:
        reply, delta, mode = None, None, "offline"
    if reply is None:
        _apply(sim["npc"], _rule_deltas(move, tone, sim["npc"], sim["scenario"]))
        mood = _mood(sim["npc"], move, sim["scenario"], False)
        reply, _ = _offline_reply(sim, move, tone, mood, rng, lang)
        delta = {k: round(sim["npc"]["state"][k] - node["state_before"][k], 1) for k in STATE_KEYS}
    res = {"turn": turn_no, "move": move, "tone": tone, "npc_reply": reply, "metrics": m, "mode": mode,
           "note": {"tr": "Karşı-olgusal tahmin — simülasyon varsayımı.", "en": "Counterfactual estimate — simulation assumption."}}
    node.setdefault("counterfactuals", {})[f"{move}:{tone}"] = res
    _save(s)
    return res
