"""Real World Strategy Engine — local HTTP server (stdlib only). Binds to 127.0.0.1; with RWSE_LAN=1 also to the
home network for the phone app, guarded by a pairing cookie (see phone.py)."""
import json
import mimetypes
import os
import re
import sys
import tempfile
import threading
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import db  # noqa: E402
import engine  # noqa: E402
import knowledge  # noqa: E402
import llm  # noqa: E402
import phone  # noqa: E402
import clips  # noqa: E402
import tts  # noqa: E402
import turkish  # noqa: E402
import retrieval  # noqa: E402
import scenarios as SC  # noqa: E402
import services  # noqa: E402
import cast as CAST  # noqa: E402
import studio  # noqa: E402
import lessons  # noqa: E402
import hashlib  # noqa: E402
import urllib.request  # noqa: E402
import time  # noqa: E402
from vocab import BIASES, MOVES, TACTICS, TONES  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "6.2.0"
PORT_IN_USE = [None]
SERVER = [None]          # the running ThreadingHTTPServer (the desktop launcher stops it on exit)
STATIC = os.path.join(HERE, "static")
MEDIA = os.path.join(db.DATA_DIR, "media")
os.makedirs(MEDIA, exist_ok=True)
ROUTES = []


def route(method, pattern):
    def deco(fn):
        ROUTES.append((method, re.compile("^" + pattern + "$"), fn))
        return fn
    return deco


def generated():
    return db.get_setting("generated_scenarios", [])


def find_scenario(sid):
    s = SC.get(sid)
    if s:
        return s
    return next((g for g in generated() if g["id"] == sid), None)


# ------------------------------------------------------------------ API
HEARTBEAT = [0.0]


@route("POST", r"/api/heartbeat")
def heartbeat(h, q, b):
    """The page pings this while it is open; the desktop launcher uses it to know when the app window was closed."""
    HEARTBEAT[0] = time.time()
    return {"ok": True}


@route("GET", r"/api/status")
def status(h, q, b):
    n = db.q("SELECT COUNT(*) AS n, COALESCE(SUM(words),0) AS w FROM books", one=True)
    ki = llm.key_info()
    return {"llm": llm.available() and ki["auth_ok"] is not False, "model": llm.model(), "books": n["n"], "words": n["w"],
            "chunks": retrieval.index().N, "version": VERSION, "key": ki, "port": PORT_IN_USE[0]}


# ------------------------------------------------------------------ voice
@route("POST", r"/api/tts")
def tts_route(h, q, b):
    try:
        audio, meta = tts.synth(b.get("text", ""), b.get("provider"), b.get("gender", "f"), b.get("lang", "tr"),
                                b.get("style", "calm"), b.get("rate"), b.get("voice"))
    except Exception as e:
        llm.log_error(f"tts {b.get('provider') or tts.settings()['provider']}", e)
        raise ValueError(f"Ses üretilemedi: {e}")
    return ("__raw__", audio, "audio/mpeg", {"X-TTS-Meta": json.dumps(meta, ensure_ascii=True)})


@route("POST", r"/api/tts/prepare")
def tts_prepare(h, q, b):
    return turkish.prepare(b.get("text", ""), b.get("lang", "tr"), db.get_setting("tts_lexicon", {}) or {})


@route("GET", r"/api/tts/config")
def tts_config(h, q, b):
    return {"settings": tts.settings(), "configured": tts.configured(), "defaults": tts.DEFAULT_VOICES, "styles": list(tts.STYLE_PROSODY),
            "test_script": tts.TEST_SCRIPT_TR, "lexicon": {**turkish.LEXICON, **(db.get_setting("tts_lexicon", {}) or {})}, "state": tts.STATE}


@route("POST", r"/api/tts/config")
def tts_config_save(h, q, b):
    tts.save_settings(b)
    if isinstance(b.get("lexicon"), dict):
        db.set_setting("tts_lexicon", {k: v for k, v in b["lexicon"].items() if k and v and turkish.LEXICON.get(k) != v})
    return tts_config(h, q, b)


@route("GET", r"/api/diagnostics")
def diagnostics(h, q, b):
    import platform
    cat = clips.catalog()
    figs = clips.figures()
    lang = q.get("lang", "tr")
    T = (lambda a, b: a if lang == "tr" else b)
    missing = []
    if not llm.available():
        missing.append(T("Anthropic API anahtarı (Ayarlar)", "Anthropic API key (Settings)"))
    if not cat["clips"]:
        missing.append(T("Sherlock Gym klip kataloğu bulunamadı (Atölye → Gerçek figürler)", "Sherlock Gym clip catalogue not found (Assets → Real figures)"))
    if not any(v for k, v in tts.configured().items() if k != "browser"):
        missing.append(T("Sunucu tarafı TTS anahtarı yok — tarayıcı sesi kullanılıyor (Edge'de 'Online (Natural)' sesler önerilir)",
                         "No server-side TTS key — using the browser voice ('Online (Natural)' voices in Edge are recommended)"))
    n = db.q("SELECT COUNT(*) AS n FROM books", one=True)["n"]
    return {
        "version": VERSION, "pid": os.getpid(), "port": PORT_IN_USE[0], "python": platform.python_version(), "os": platform.platform(),
        "data_dir": os.path.abspath(db.DATA_DIR),
        "ai": {**llm.key_info(), "model": llm.model(), "base_url": os.environ.get("ANTHROPIC_BASE_URL") or "https://api.anthropic.com",
               "last_ok": llm.STATE["last_ok"], "last_err": llm.STATE["last_err"], "last_err_kind": llm.STATE["last_err_kind"],
               "last_err_at": llm.STATE["last_err_at"], "last_latency_ms": llm.STATE["last_latency_ms"], "calls": llm.STATE["calls"], "fails": llm.STATE["fails"]},
        "tts": {"configured": tts.configured(), "provider": tts.settings()["provider"], **tts.STATE},
        "stt": T("Tarayıcının Web Speech API'si (Chrome/Edge). Durum tarayıcı tarafında ölçülür.", "The browser's Web Speech API (Chrome/Edge). Status is measured in the browser."),
        "clips": {"total": len(cat["clips"]), "usable": sum(1 for c in cat["clips"] if c["usable"]), "figures": len(figs),
                  "files": cat["hits"], "dirs": cat["dirs"], "at": cat.get("at")},
        "characters": len(CAST.cast()), "places": [p["name"].get(lang) or p["name"]["tr"] for p in CAST.places()],
        "books": n, "chunks": retrieval.index().N, "scenarios": len(SC.SEEDS), "generated": len(generated()),
        "missing": missing, "errors_tail": llm.recent_errors(5),
    }


# ------------------------------------------------------------------ v6: generation jobs with real stages
GEN_JOBS = {}
GEN_STAGES = ["validating", "planning", "writing", "validating_output", "casting", "media", "ready"]


def _gen_worker(jid, b):
    job = GEN_JOBS[jid]

    def stage(name, note=None):
        job["stage"] = name
        job["log"].append({"stage": name, "t": round(time.time() - job["t0"], 1), "note": note})

    try:
        lang = b.get("lang", "tr")
        offline = bool(b.get("offline"))
        stage("validating")
        text = (b.get("text") or "").strip()
        if b.get("mode") == "compose" and len(text) < 8:
            raise ValueError("Sahneyi biraz daha anlat (en az bir cümle)." if lang == "tr" else "Describe the scene in at least one sentence.")
        if not offline and not llm.available():
            kind, msg = llm.classify(Exception("ANTHROPIC_API_KEY not set"))
            job.update(done=True, fail={"failed": True, "kind": kind, "error": msg, "offline_available": True})
            return
        plan = None
        if b.get("mode") == "compose":
            stage("planning", "AI isteği yorumluyor, karakter ve mekân seçiyor" if not offline else "anahtar kelimelerle seçim")
            plan = studio.plan(text, lang, offline)
            if b.get("cast_id"):
                plan["cast_id"] = b["cast_id"]
            if b.get("place_id"):
                plan["place_id"] = b["place_id"]
        stage("writing", None if offline else f"Claude ({llm.model()}) senaryoyu yazıyor")
        if b.get("mode") == "compose":
            brief = text + (f"\nObjective: {b['objective']}" if b.get("objective") else "") + (f"\nAtmosphere: {b['atmosphere']}" if b.get("atmosphere") else "")
            out = studio.build(lang, brief, None, plan["cast_id"], plan.get("place_id"), b.get("category") or plan["category"],
                               int(b.get("difficulty") or plan.get("difficulty") or 3), offline)
        elif b.get("mode") == "suggestion":
            out = studio.build(lang, None, b.get("suggestion"), b.get("cast_id"), b.get("place_id"), b.get("category"), int(b.get("difficulty") or 3), offline)
        else:
            out = gen_scenario(None, {}, {k: v for k, v in b.items() if k != "mode"})
        if out.get("failed"):
            job.update(done=True, fail=out)
            return
        stage("validating_output")
        missing = [k for k in ("id", "title", "npc", "objective") if not out.get(k)]
        if missing:
            raise ValueError(f"Senaryo eksik alanlarla geldi: {missing}")
        stage("casting")
        sc = SC.get(out["id"]) or next((g for g in generated() if g["id"] == out["id"]), None)
        fig = clips.assign(sc) if sc else None
        out["figure_preview"] = fig
        stage("media")
        nclips = len(clips.clips_for(fig)) if fig else 0
        out["media_check"] = {"figure": fig, "clips": nclips, "portrait": bool((out.get("media") or {}).get("portrait")),
                              "place_image": bool((out.get("media") or {}).get("place_image"))}
        if plan:
            out["plan"] = plan
        stage("ready")
        job.update(done=True, result=out)
    except Exception as e:
        traceback.print_exc()
        llm.log_error("generation job", e)
        kind, msg = llm.classify(e)
        job.update(done=True, fail={"failed": True, "kind": kind, "error": msg if kind != "other" else str(e)[:300], "offline_available": True})


@route("POST", r"/api/gen/start")
def gen_start(h, q, b):
    import uuid as _u
    jid = _u.uuid4().hex[:10]
    GEN_JOBS[jid] = {"id": jid, "stage": "queued", "log": [], "done": False, "t0": time.time(), "mode": b.get("mode", "generate")}
    threading.Thread(target=_gen_worker, args=(jid, b), daemon=True).start()
    return {"id": jid, "stages": GEN_STAGES}


@route("GET", r"/api/gen/job/(?P<jid>[0-9a-f]+)")
def gen_job(h, q, b, jid):
    j = GEN_JOBS.get(jid)
    if not j:
        raise ValueError("job not found")
    return {k: v for k, v in j.items() if k != "t0"} | {"elapsed": round(time.time() - j["t0"], 1), "stages": GEN_STAGES}


@route("POST", r"/api/session/(?P<sid>[0-9a-f]+)/branch")
def session_branch(h, q, b, sid):
    return engine.branch(sid, int(b.get("turn", 1)))


@route("GET", r"/api/session/(?P<sid>[0-9a-f]+)/dossier")
def session_dossier(h, q, b, sid):
    """Character dossier: what was observed (facts from this conversation) kept apart from simulated inferences."""
    s = engine.load(sid)
    lang = s.get("lang") or "tr"
    sc = s["scenario"]
    npc = sc["npc"]
    T = lambda x: x.get(lang) if isinstance(x, dict) else x  # noqa: E731
    observed = []
    for m in s["transcript"]:
        if m["role"] == "npc" and m.get("nonverbal"):
            nv = m["nonverbal"]
            observed.append({"turn": m.get("turn", 0), "said": m["text"], "body": {k: nv.get(k) for k in ("expression", "posture", "gaze", "gesture")}})
    mem = db.q("SELECT data FROM npc_memory WHERE npc_key=?", (npc.get("key", ""),), one=True)
    hist = db.L(mem["data"], {}) if mem else {}
    hyps = []
    for hy in sc.get("hypotheses", []):
        lo = (s.get("beliefs", {}).get("engine") or {}).get(hy["id"])
        hyps.append({"id": hy["id"], "text": T(hy["text"]), "estimate": round(engine.sigm(lo), 2) if lo is not None else hy.get("prior"),
                     "probes": hy.get("probes", [])})
    return {
        "identity": {"name": npc["name"], "role": T(npc.get("role")), "age": npc.get("age"), "gender": npc.get("gender"), "figure": sc.get("figure")},
        "background": T(sc.get("dossier")) if sc.get("dossier") else T(sc.get("briefing")),
        "context": {"briefing": T(sc.get("briefing")), "objective": T(sc.get("objective")), "location": sc.get("environment")},
        "observed": observed[-12:],
        "conversation": [{"role": m["role"], "text": m["text"], "turn": m.get("turn", 0)} for m in s["transcript"]][-30:],
        "relationship": hist,
        "motivations": hyps,
        "note": "Gözlenenler bu konuşmada görülen ve duyulanlardır. 'Olası motivasyonlar' simülasyonun belirsiz tahminleridir; gerçek bir kişinin zihni hakkında bilgi değildir." if lang == "tr"
                else "Observed = what was seen and heard in this conversation. 'Possible motivations' are the simulation's uncertain estimates, not knowledge of a real mind.",
    }


@route("GET", r"/api/practice/(?P<cid>[A-Za-z0-9_]+)")
def practice(h, q, b, cid):
    """'Practise this concept': a built-in scenario that trains it, or a brief for generating one."""
    import deep_content
    lang = q.get("lang", "tr")
    hits = [sc for sc in SC.SEEDS if cid in (sc.get("concepts") or [])]
    if not hits:
        stem = cid.split("_")[0]
        hits = [sc for sc in SC.SEEDS if any(c.startswith(stem + "_") for c in (sc.get("concepts") or []))]
    lesson = deep_content.get(cid, lang)
    title = (lesson or {}).get("title") if lesson else cid
    if isinstance(title, dict):
        title = title.get(lang)
    if hits:
        import random as _r
        sc = _r.choice(hits)
        return {"scenario_id": sc["id"], "title": sc["title"].get(lang) if isinstance(sc["title"], dict) else sc["title"], "concept": title}
    cat = "I" if cid.startswith("conn_") or cid.startswith("as_") else ("C" if "nego" in cid or "anchor" in cid else "D")
    return {"scenario_id": None, "category": cat, "concept": title,
            "brief": (f"Bu kavramı pratikte çalıştıracak gerçekçi bir sahne: {title}." if lang == "tr" else f"A realistic scene that trains this concept: {title}.")}


@route("GET", r"/api/scene-videos")
def scene_videos_all(h, q, b):
    return {"beats": CAST.SCENE_BEATS, "videos": CAST._scene_video_table()}


@route("POST", r"/api/scene-videos")
def scene_videos_set(h, q, b):
    return {"videos": CAST.set_scene_video(b["scenario_id"], b["beat"], b.get("url", ""))}


@route("GET", r"/api/characters")
def characters(h, q, b):
    """Character library: Higgsfield stills (Soul characters) and animated clip figures, with voice assignment."""
    voices = db.get_setting("voice_assign", {}) or {}
    figs = clips.figures()
    out = []
    for c in CAST.cast():
        out.append({"kind": "still", "id": c["id"], "name": c["name"], "gender": c["gender"], "age": c.get("age"), "portrait": c.get("image"),
                    "desc": c.get("desc"), "roles": c.get("roles"), "clips": 0, "voice": voices.get(c["id"]),
                    "scenes": [sc["id"] for sc in SC.SEEDS if sc.get("cast_id") == c["id"] or CAST.SEED_CAST.get(sc["id"]) == c["id"]]})
    for f in figs:
        out.append({"kind": "figure", "id": f"fig{f['id']}", "fig": f["id"], "name": f["name"] or f"#{f['id']}", "label": f["label"], "gender": f["gender"],
                    "thumb": f["thumb"], "clips": f["usable"], "total": f["count"], "tags": f["tags"], "coverage": f["coverage"], "enabled": f["enabled"],
                    "voice": voices.get(f"fig{f['id']}"), "scenes": [k for k, v in (db.get_setting("figure_pins", {}) or {}).items() if v == f["id"]]})
    return {"characters": out}


@route("POST", r"/api/characters/voice")
def characters_voice(h, q, b):
    v = db.get_setting("voice_assign", {}) or {}
    v[b["id"]] = {"provider": b.get("provider", "browser"), "voice": b.get("voice", ""), "style": b.get("style", "calm")}
    db.set_setting("voice_assign", v)
    return {"ok": True, "voice_assign": v}


@route("GET", r"/api/phone")
def phone_info(h, q, b):
    return phone.info(PORT_IN_USE[0])


@route("POST", r"/api/phone/reset")
def phone_reset(h, q, b):
    if not phone.ENABLED:
        raise ValueError("Telefon erişimi kapalı (Baslat_Telefon.bat ile başlat).")
    phone.reset()
    return phone.info(PORT_IN_USE[0])


@route("POST", r"/api/shutdown")
def shutdown(h, q, b):
    """Lets a newer version that is starting up replace this one on the same port (localhost only)."""
    threading.Thread(target=lambda: (time.sleep(0.3), os._exit(0)), daemon=True).start()
    return {"ok": True, "version": VERSION}


@route("GET", r"/api/vocab")
def vocab(h, q, b):
    return {"moves": MOVES, "tones": TONES, "tactics": TACTICS, "biases": BIASES,
            "categories": SC.CATEGORIES, "environments": SC.ENVIRONMENTS,
            "evidence_labels": knowledge.EVIDENCE_LABELS}


@route("GET", r"/api/scenarios")
def list_scenarios(h, q, b):
    lang = q.get("lang", "tr")
    return {"seeds": [SC.public_view(CAST.apply_to_scenario(s), lang) for s in SC.SEEDS],
            "generated": [SC.public_view(s, lang) for s in generated()][::-1]}


@route("POST", r"/api/scenarios/generate")
def gen_scenario(h, q, b):
    cat = b.get("category", "A") if b.get("category") in SC.CATEGORIES else "A"
    diff = int(b.get("difficulty", 3))
    warning = None
    sc = None
    import random as _r
    pool = CAST.cast()
    if cat == "I":     # meeting & attraction: the other person is a woman (adult, under ~50)
        pool = [c for c in pool if c["gender"] == "f" and c["age"] <= 50] or pool
    member = _r.choice(pool)
    brief = (b.get("brief") or "").strip() or None
    offline = bool(b.get("offline"))
    if not offline:
        if not llm.available():
            kind, msg = llm.classify(Exception("ANTHROPIC_API_KEY not set"))
            return {"failed": True, "kind": kind, "error": msg, "offline_available": True}
        last = None
        for attempt in range(2):
            try:
                sc = services.generate(cat, b.get("environment") or None, diff, b.get("lang", "tr"), brief=brief,
                                       cast_member={"name": member["name"], "gender": member["gender"], "age": member["age"], "looks": member["desc"]["en"]})
                break
            except Exception as e:
                last = e
                traceback.print_exc()
                llm.log_error("scenario generate", e)
                if llm.classify(e)[0] not in ("truncated", "json", "overloaded"):
                    break
        if sc is None:
            kind, msg = llm.classify(last)
            return {"failed": True, "kind": kind, "error": msg, "detail": str(last)[:500], "offline_available": True}
    if sc is None:
        sc = services.offline_variant(cat, diff, warning)
        pool2 = [c for c in CAST.cast() if c["gender"] == sc["npc"].get("gender")] or CAST.cast()
        if cat == "I":
            pool2 = [c for c in pool2 if c["age"] <= 50] or pool2
        member = _r.choice(pool2)
    sc = CAST.apply_to_scenario(sc, member["id"])
    if sc.get("generated") == "offline_variant":
        base_t = SC.get(sc["id"].split("~")[0])["title"]
        sc["title"] = {"tr": f"[Çevrimdışı şablon] {base_t['tr']} · {sc['npc']['name']}", "en": f"[Offline template] {base_t['en']} · {sc['npc']['name']}"}
    g = generated()
    g.append(sc)
    db.set_setting("generated_scenarios", g[-60:])
    out = SC.public_view(sc, b.get("lang", "tr"))
    out["warning"] = warning
    out["mode"] = "offline" if offline else "llm"
    return out


@route("POST", r"/api/session/start")
def start_session(h, q, b):
    sc = find_scenario(b["scenario_id"])
    if not sc:
        raise KeyError("scenario not found")
    if not sc.get("media"):
        sc = CAST.apply_to_scenario(sc, b.get("cast_id"), b.get("place_id"))
    elif b.get("cast_id") or b.get("place_id"):
        sc = CAST.apply_to_scenario(sc, b.get("cast_id"), b.get("place_id"))
    return engine.start(sc, b.get("lang", "tr"))


# ------------------------------------------------------------------ real-person clips (Sherlock Gym catalogue)
@route("GET", r"/api/clips")
def clips_overview(h, q, b):
    cat = clips.catalog()
    return {"figures": clips.figures(), "total": len(cat["clips"]), "usable": sum(1 for c in cat["clips"] if c["usable"]),
            "hits": cat["hits"], "dirs": cat["dirs"], "scanned_files": cat["scanned_files"], "at": cat.get("at"),
            "pins": db.get_setting("figure_pins", {}) or {}, "chosen_dirs": db.get_setting("clip_dirs", []) or []}


@route("POST", r"/api/clips/scan")
def clips_scan(h, q, b):
    d = (b.get("dir") or "").strip().strip('"')
    if d:
        if not os.path.isdir(os.path.expanduser(d)):
            raise ValueError(f"Klasör bulunamadı / folder not found: {d}")
        cur = db.get_setting("clip_dirs", []) or []
        if d not in cur:
            db.set_setting("clip_dirs", cur + [d])
    clips.scan()
    return clips_overview(h, q, b)


@route("GET", r"/api/clips/figure/(?P<fid>\d+)")
def clips_figure(h, q, b, fid):
    return {"id": int(fid), "clips": clips.clips_for(int(fid))}


@route("POST", r"/api/clips/figure/(?P<fid>\d+)")
def clips_figure_edit(h, q, b, fid):
    clips.edit_figure(int(fid), b)
    return clips_overview(h, q, b)


@route("GET", r"/api/clips/all")
def clips_all(h, q, b):
    fig = int(q["fig"]) if q.get("fig") else None
    items = clips.all_clips(q.get("q", ""), fig, q.get("cls") or None)
    return {"clips": items[:int(q.get("limit", 600))], "total": len(items), "classes": clips.CLASS_TR}


@route("POST", r"/api/clips/clip/(?P<cid>[0-9a-f]+)")
def clips_edit(h, q, b, cid):
    clips.edit_clip(cid, b)
    return {"ok": True}


@route("POST", r"/api/clips/pin")
def clips_pin(h, q, b):
    clips.pin(b["key"], b.get("figure"))
    return clips_overview(h, q, b)


@route("POST", r"/api/clips/manual")
def clips_manual(h, q, b):
    clips.add_manual(b.get("items", []))
    return clips_overview(h, q, b)


@route("POST", r"/api/session/(?P<sid>[0-9a-f]+)/figure")
def session_figure(h, q, b, sid):
    s = engine.load(sid)
    s["scenario"]["figure"] = int(b["figure"]) if b.get("figure") else None
    engine._save(s)
    return engine.public_session(s)


@route("GET", r"/api/cast")
def cast_list(h, q, b):
    return {"cast": CAST.cast(), "places": CAST.places()}


@route("POST", r"/api/cast/add")
def cast_add(h, q, b):
    return CAST.add_asset(b.pop("kind", "cast"), b)


@route("POST", r"/api/cast/(?P<cid>[\w-]+)")
def cast_edit(h, q, b, cid):
    return CAST.edit_cast(cid, b)


@route("POST", r"/api/studio/suggest")
def studio_suggest(h, q, b):
    return studio.suggest(b.get("lang", "tr"), b.get("cast_id"), b.get("place_id"), b.get("category"), b.get("hint", ""))


@route("POST", r"/api/studio/build")
def studio_build(h, q, b):
    return studio.build(b.get("lang", "tr"), b.get("text"), b.get("suggestion"), b.get("cast_id"), b.get("place_id"),
                        b.get("category"), int(b.get("difficulty", 3)), bool(b.get("offline")))


@route("POST", r"/api/scenarios/compose")
def scenarios_compose(h, q, b):
    """Natural-language scene request -> plan (category, character, place) -> generated scenario."""
    text = (b.get("text") or "").strip()
    if not text:
        raise ValueError("Bir sahne tarif et / describe a scene")
    lang = b.get("lang", "tr")
    offline = bool(b.get("offline"))
    pl = studio.plan(text, lang, offline)
    out = studio.build(lang, text, None, b.get("cast_id") or pl["cast_id"], b.get("place_id") or pl.get("place_id"),
                       b.get("category") or pl["category"], int(b.get("difficulty") or pl.get("difficulty") or 3), offline)
    out["plan"] = pl
    return out


@route("POST", r"/api/session/(?P<sid>\w+)/autoplay")
def session_autoplay(h, q, b, sid):
    return studio.autoplay_step(sid)


@route("GET", r"/api/session/(?P<sid>\w+)")
def get_session(h, q, b, sid):
    s = engine.load(sid)
    if not s:
        raise KeyError("session not found")
    return engine.public_session(s)


@route("POST", r"/api/session/(?P<sid>\w+)/turn")
def session_turn(h, q, b, sid):
    v = b.get("value")
    return engine.turn(sid, b.get("move") or "free_speech", b.get("tone") or "calm", b.get("text", ""),
                       float(v) if v not in (None, "") else None)


@route("POST", r"/api/session/(?P<sid>\w+)/belief")
def session_belief(h, q, b, sid):
    return engine.set_player_belief(sid, b["hid"], b["p"])


@route("POST", r"/api/session/(?P<sid>\w+)/end")
def session_end(h, q, b, sid):
    return engine.finish(sid, b.get("reason", "ended_by_player"))


@route("POST", r"/api/session/(?P<sid>\w+)/counterfactual")
def session_cf(h, q, b, sid):
    return engine.counterfactual(sid, int(b["turn"]), b["move"], b.get("tone", "calm"), b.get("text", ""))


@route("GET", r"/api/sessions")
def sessions(h, q, b):
    return services.history(200)


@route("GET", r"/api/dashboard")
def dashboard(h, q, b):
    return services.dashboard()


@route("GET", r"/api/daily")
def daily(h, q, b):
    return services.daily(q.get("date"), q.get("lang", "tr"))


@route("POST", r"/api/daily/start")
def daily_start(h, q, b):
    return services.start_daily(b["date"], b["slot"], b.get("lang", "tr"))


@route("POST", r"/api/adviser")
def adviser(h, q, b):
    return services.adviser(b["message"], b.get("lang", "tr"), b.get("session_id"))


@route("GET", r"/api/adviser")
def adviser_hist(h, q, b):
    return services.adviser_history()


@route("GET", r"/api/books")
def books(h, q, b):
    rows = db.q("SELECT b.*, (SELECT COUNT(*) FROM chapters c WHERE c.book_id=b.id) AS chapters, "
                "(SELECT COUNT(*) FROM chapters c WHERE c.book_id=b.id AND c.extracted=1) AS extracted FROM books b ORDER BY b.id")
    for r in rows:
        key = knowledge._book_key(r["title"])
        r["note"] = knowledge.EVIDENCE_NOTES.get(key)
        r["key"] = key
    return rows


@route("POST", r"/api/books/upload")
def upload_book(h, q, b):
    raw, name = b["__raw__"], urllib.parse.unquote(h.headers.get("X-Filename", "book.epub"))
    with tempfile.NamedTemporaryFile(suffix=".epub", delete=False) as f:
        f.write(raw)
        path = f.name
    try:
        return retrieval.add_book(path, name)
    finally:
        os.unlink(path)


@route("DELETE", r"/api/books/(?P<bid>\d+)")
def delete_book(h, q, b, bid):
    retrieval.remove_book(int(bid))
    return {"ok": True}


@route("GET", r"/api/books/(?P<bid>\d+)/chapters")
def book_chapters(h, q, b, bid):
    return db.q("SELECT id, idx, title, words, extracted FROM chapters WHERE book_id=? ORDER BY idx", (int(bid),))


@route("GET", r"/api/chapters/(?P<cid>\d+)")
def chapter(h, q, b, cid):
    r = db.q("SELECT ch.*, b.title AS book FROM chapters ch JOIN books b ON b.id=ch.book_id WHERE ch.id=?", (int(cid),), one=True)
    chunks = db.q("SELECT id, text FROM chunks WHERE chapter_id=? ORDER BY idx", (int(cid),))
    concepts = [db.L(x["data"]) for x in db.q("SELECT data FROM concepts WHERE source='extracted'")]
    concepts = [c for c in concepts if c.get("refs_resolved") and c["refs_resolved"][0].get("chapter_id") == int(cid)]
    return {"chapter": r, "chunks": chunks, "concepts": concepts}


@route("GET", r"/api/chunk/(?P<cid>\d+)")
def chunk(h, q, b, cid):
    return db.q("SELECT c.id, c.text, c.chapter_id, ch.title AS chapter, b.title AS book FROM chunks c JOIN chapters ch "
                "ON ch.id=c.chapter_id JOIN books b ON b.id=c.book_id WHERE c.id=?", (int(cid),), one=True)


@route("GET", r"/api/search")
def search(h, q, b):
    return [engine._passage(x) for x in retrieval.index().search(q.get("q", ""), k=int(q.get("k", 10)))]


@route("GET", r"/api/knowledge")
def kgraph(h, q, b):
    return knowledge.graph(q.get("lang", "tr"))


@route("POST", r"/api/knowledge/extract")
def kextract(h, q, b):
    return knowledge.extract_all(b.get("book_id"))


@route("GET", r"/api/knowledge/status")
def kstatus(h, q, b):
    return knowledge.job_status()


@route("GET", r"/api/academy")
def academy(h, q, b):
    return lessons.academy(q.get("lang", "tr"))


@route("GET", r"/api/academy/core/(?P<cid>[\w]+)")
def academy_core(h, q, b, cid):
    return lessons.core(cid, q.get("lang", "tr"))


@route("GET", r"/api/academy/lesson/(?P<cid>\d+)")
def academy_lesson(h, q, b, cid):
    l = lessons.get_lesson(int(cid), q.get("lang", "tr"))
    if not l:
        raise KeyError("lesson not generated yet")
    return l


@route("POST", r"/api/academy/generate")
def academy_generate(h, q, b):
    return lessons.generate_for(b.get("chapter_id"), b.get("book_id"), b.get("all"), b.get("lang", "tr"))


@route("GET", r"/api/academy/job")
def academy_job(h, q, b):
    return lessons.job_status()


@route("POST", r"/api/academy/progress")
def academy_progress(h, q, b):
    return lessons.record(b["item_id"], b.get("kind", "quiz"), bool(b.get("correct")))


@route("GET", r"/api/academy/review")
def academy_review(h, q, b):
    return lessons.review(q.get("lang", "tr"))


@route("GET", r"/api/media")
def media_list(h, q, b):
    files = []
    for root, _, fs in os.walk(MEDIA):
        for f in fs:
            if f == "manifest.json":
                continue
            p = os.path.relpath(os.path.join(root, f), MEDIA).replace("\\", "/")
            files.append({"path": p, "url": "/media/" + urllib.parse.quote(p), "size": os.path.getsize(os.path.join(root, f))})
    man = os.path.join(MEDIA, "manifest.json")
    manifest = json.load(open(man, encoding="utf-8")) if os.path.exists(man) else {}
    return {"files": files, "manifest": manifest}


@route("POST", r"/api/media/upload")
def media_upload(h, q, b):
    name = os.path.basename(urllib.parse.unquote(h.headers.get("X-Filename", "file.bin")))
    name = re.sub(r"[^\w.\- ]", "_", name)
    if not re.search(r"\.(glb|gltf|mp4|webm|png|jpg|jpeg|webp|hdr)$", name, re.I):
        raise ValueError("Unsupported media type")
    with open(os.path.join(MEDIA, name), "wb") as f:
        f.write(b["__raw__"])
    return {"path": name, "url": "/media/" + urllib.parse.quote(name)}


@route("POST", r"/api/media/manifest")
def media_manifest(h, q, b):
    with open(os.path.join(MEDIA, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(b, f, ensure_ascii=False, indent=1)
    return {"ok": True}


@route("POST", r"/api/config")
def config(h, q, b):
    p = os.path.join(llm.ROOT, ".env")
    lines = open(p, encoding="utf-8").read().splitlines() if os.path.exists(p) else []
    kv = dict(l.split("=", 1) for l in lines if "=" in l and not l.startswith("#"))
    if b.get("api_key"):
        kv["ANTHROPIC_API_KEY"] = llm.set_key(b["api_key"])
    for fld, env in (("azure_key", "AZURE_SPEECH_KEY"), ("azure_region", "AZURE_SPEECH_REGION"), ("elevenlabs_key", "ELEVENLABS_API_KEY"),
                     ("openai_key", "OPENAI_API_KEY"), ("google_key", "GOOGLE_TTS_API_KEY")):
        if b.get(fld):
            kv[env] = llm.clean_key(b[fld]) if fld != "azure_region" else b[fld].strip()
            os.environ[env] = kv[env]
    if b.get("model"):
        kv["ANTHROPIC_MODEL"] = b["model"].strip()
        os.environ["ANTHROPIC_MODEL"] = kv["ANTHROPIC_MODEL"]
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(f"{k}={v}" for k, v in kv.items()) + "\n")
    out = {"llm": llm.available(), "model": llm.model()}
    if b.get("api_key"):     # check the new key right away so the user sees at once whether it works
        try:
            llm.complete("Reply with the single word OK.", [{"role": "user", "content": "ping"}], max_tokens=16)
            out["test"] = {"ok": True}
        except llm.LLMError as e:
            out["test"] = {"ok": False, "error": str(e)}
    out["key"] = llm.key_info()
    return out


@route("GET", r"/api/logs")
def logs(h, q, b):
    return {"text": llm.recent_errors(int(q.get("n", 30))), "path": os.path.join(llm.LOG_DIR, "errors.log")}


@route("POST", r"/api/logs/clear")
def logs_clear(h, q, b):
    p = os.path.join(llm.LOG_DIR, "errors.log")
    if os.path.exists(p):
        os.remove(p)
    return {"ok": True}


@route("POST", r"/api/config/test")
def config_test(h, q, b):
    try:
        t = llm.complete("Reply with the single word OK.", [{"role": "user", "content": "ping"}], max_tokens=16)
        return {"ok": True, "reply": t, "model": llm.model(), "key": llm.key_info()}
    except llm.LLMError as e:
        return {"ok": False, "error": str(e), "key": llm.key_info()}


# ------------------------------------------------------------------ HTTP plumbing
class Handler(BaseHTTPRequestHandler):
    server_version = "RWSE/1.0"

    def log_message(self, fmt, *args):
        if os.environ.get("RWSE_DEBUG"):
            super().log_message(fmt, *args)

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store" if ctype.startswith("application/json") else "max-age=3600")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _remote_gate(self, method, u):
        """Requests from other devices (phone app over Wi-Fi). Returns True if the request was answered here."""
        if phone.is_local(self.client_address[0]):
            return False
        if not phone.ENABLED:                       # should not happen (bound to 127.0.0.1), but never serve remotely
            self._send(403, {"error": "remote access disabled"}); return True
        if u.path == "/pair":
            code = urllib.parse.parse_qs(u.query).get("code", [""])[0]
            try:
                tok = phone.try_pair(code) if code else None
            except PermissionError as e:
                self._send(429, phone.PAIR_PAGE.format(msg=str(e)).encode(), "text/html; charset=utf-8"); return True
            if tok:
                self.send_response(302)
                self.send_header("Location", "/")
                self.send_header("Set-Cookie", f"{phone.COOKIE}={tok}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax")
                self.send_header("Content-Length", "0")
                self.end_headers(); return True
            msg = "Kod hatalı. Bilgisayardaki 6 haneli kodu gir." if code else "Bu cihazı eşleştirmek için 6 haneli kodu gir."
            self._send(401 if code else 200, phone.PAIR_PAGE.format(msg=msg).encode(), "text/html; charset=utf-8"); return True
        if not phone.cookie_ok(self.headers.get("Cookie")):
            if u.path.startswith("/api/"):
                self._send(401, {"error": "Telefon eşleştirilmemiş. Uygulamada bağlantı ekranından kodu gir.", "kind": "pairing"})
            else:
                self._send(200, phone.PAIR_PAGE.format(msg="Bu cihaz henüz eşleşmedi. 6 haneli kodu gir.").encode(), "text/html; charset=utf-8")
            return True
        if (method, u.path) in phone.REMOTE_BLOCKED:
            self._send(403, {"error": "Bu işlem yalnızca bilgisayardan yapılabilir."}); return True
        return False

    def _dispatch(self, method):
        u = urllib.parse.urlparse(self.path)
        if self._remote_gate(method, u):
            return
        if u.path == "/api/hf" and method == "GET":
            return self._hf(u)
        if not u.path.startswith("/api/"):
            return self._static(u.path) if method == "GET" else self._send(404, {"error": "not found"})
        q = {k: v[-1] for k, v in urllib.parse.parse_qs(u.query).items()}
        body = {}
        if method in ("POST", "DELETE"):
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b""
            if (self.headers.get("Content-Type") or "").startswith("application/json"):
                body = json.loads(raw or b"{}")
            else:
                body = {"__raw__": raw}
            if not phone.is_local(self.client_address[0]) and isinstance(body, dict) and any(body.get(k) for k in phone.KEY_FIELDS):
                return self._send(403, {"error": "API anahtarları yalnızca bilgisayardan girilebilir; telefona/ağa gönderilmez."})
        for m, rx, fn in ROUTES:
            if m == method:
                mt = rx.match(u.path)
                if mt:
                    try:
                        res = fn(self, q, body, **mt.groupdict())
                        if isinstance(res, tuple) and res and res[0] == "__raw__":
                            return self._send(200, res[1], res[2], res[3] if len(res) > 3 else None)
                        return self._send(200, res)
                    except KeyError as e:
                        return self._send(404, {"error": str(e)})
                    except (ValueError, RuntimeError) as e:
                        return self._send(400, {"error": str(e)})
                    except Exception as e:
                        traceback.print_exc()
                        llm.log_error(f"{method} {u.path}", e)
                        return self._send(500, {"error": f"{type(e).__name__}: {e}"})
        return self._send(404, {"error": "no route"})

    def _hf(self, u):
        url = urllib.parse.parse_qs(u.query).get("u", [""])[0]
        host = urllib.parse.urlparse(url).hostname or ""
        if not url.startswith("https://") or host not in CAST.ALLOWED_HOSTS:
            return self._send(400, {"error": "host not allowed"})
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1][:6] or ".bin"
        cache_dir = os.path.join(MEDIA, "hf_cache")
        os.makedirs(cache_dir, exist_ok=True)
        fp = os.path.join(cache_dir, hashlib.sha1(url.encode()).hexdigest() + ext)
        if not os.path.exists(fp):
            try:
                part = f"{fp}.{threading.get_ident()}.part"     # concurrent first requests for one clip must not share a temp file
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "RWSE/1.0"}), timeout=60) as r, open(part, "wb") as f:
                    while True:
                        chunk = r.read(1 << 16)
                        if not chunk:
                            break
                        f.write(chunk)
                os.replace(part, fp)
            except Exception as e:
                return self._send(502, {"error": f"fetch failed: {e}"})
        ctype = mimetypes.guess_type(fp)[0] or "application/octet-stream"
        size = os.path.getsize(fp)
        rng = self.headers.get("Range")
        with open(fp, "rb") as f:
            if rng and rng.startswith("bytes="):
                a, _, z = rng[6:].partition("-")
                a = int(a or 0)
                z = int(z) if z else size - 1
                f.seek(a)
                data = f.read(z - a + 1)
                self.send_response(206)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Range", f"bytes {a}-{z}/{size}")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "max-age=86400")
                self.end_headers()
                self.wfile.write(data)
                return
            self._send(200, f.read(), ctype, {"Accept-Ranges": "bytes"})

    def _static(self, path):
        if path.startswith("/media/"):
            fp = os.path.normpath(os.path.join(MEDIA, urllib.parse.unquote(path[7:])))
            base = MEDIA
        else:
            fp = os.path.normpath(os.path.join(STATIC, urllib.parse.unquote(path.lstrip("/")) or "index.html"))
            base = STATIC
        if not fp.startswith(os.path.normpath(base)) or not os.path.isfile(fp):
            fp = os.path.join(STATIC, "index.html")
            if not os.path.isfile(fp):
                return self._send(404, {"error": "frontend not built"})
        ctype = mimetypes.guess_type(fp)[0] or "application/octet-stream"
        if fp.endswith(".glb"):
            ctype = "model/gltf-binary"
        if base == MEDIA and (self.headers.get("Range") or "").startswith("bytes="):   # video seeking (WebView/Safari need 206)
            size = os.path.getsize(fp)
            a, _, z = self.headers["Range"][6:].partition("-")
            try:
                a = int(a or 0); z = min(int(z) if z else size - 1, size - 1)
            except ValueError:
                a, z = 0, size - 1
            if a >= size or a > z:
                self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.send_header("Content-Length", "0"); self.end_headers(); return
            with open(fp, "rb") as f:
                f.seek(a); data = f.read(z - a + 1)
            self.send_response(206)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Range", f"bytes {a}-{z}/{size}")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data); return
        with open(fp, "rb") as f:
            self._send(200, f.read(), ctype, {"Accept-Ranges": "bytes"} if base == MEDIA else None)

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_DELETE(self):
        self._dispatch("DELETE")


def seed_books():
    """First run: ingest any EPUBs placed in ./books."""
    folder = os.path.join(llm.ROOT, "books")
    if not os.path.isdir(folder):
        return
    have = {r["filename"] for r in db.q("SELECT filename FROM books")}
    for f in sorted(os.listdir(folder)):
        if f.lower().endswith(".epub") and f not in have:
            try:
                info = retrieval.add_book(os.path.join(folder, f), f)
                print(f"  + {info['title']}: {info['chapters']} chapters, {info['words']:,} words")
            except Exception as e:
                print(f"  ! {f}: {e}")


def _backup_if_upgraded():
    """Before a new version touches the database, keep a copy of it (data/backups/rwse-<date>-from-v<old>.db)."""
    try:
        import shutil
        prev = db.get_setting("app_version", None)
        if prev != VERSION:
            src = db.DB_PATH
            if os.path.exists(src) and prev:
                bdir = os.path.join(db.DATA_DIR, "backups")
                os.makedirs(bdir, exist_ok=True)
                dst = os.path.join(bdir, f"engine-{time.strftime('%Y%m%d-%H%M%S')}-from-v{prev}.db")
                shutil.copy2(src, dst)
                print(f"  Yedek alındı: {dst}")
            db.set_setting("app_version", VERSION)
    except Exception as e:
        print("  Yedek alınamadı:", e)


def _occupant(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=2) as r:
            return json.loads(r.read())
    except Exception:
        return None


def _bind(port):
    """Start on the port. If an older copy of this app is still running there (a common reason for 'my changes don't
    show up'), ask it to quit; if the port stays busy, use the next free port instead of silently serving the old app."""
    for attempt in range(3):
        try:
            return ThreadingHTTPServer((phone.bind_host(), port), Handler)
        except OSError:
            occ = _occupant(port)
            if occ is not None:
                print(f"  Port {port} üzerinde eski bir sürüm çalışıyor (v{occ.get('version', '?')}); kapatılıyor…")
                try:
                    urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/api/shutdown", data=b"{}",
                                                                  headers={"Content-Type": "application/json"}, method="POST"), timeout=2)
                except Exception:
                    pass
            time.sleep(1.2)
    for alt in range(port + 1, port + 20):
        try:
            srv = ThreadingHTTPServer((phone.bind_host(), alt), Handler)
            print(f"  UYARI: Port {port} hâlâ dolu (eski sürümün penceresini kapat). Bu sürüm {alt} portunda açıldı.")
            return srv
        except OSError:
            continue
    raise SystemExit("Boş port bulunamadı.")


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    port = int(os.environ.get("RWSE_PORT", "8765"))
    print("Real World Strategy Engine")
    print(f"  LLM: {'ON (' + llm.model() + ')' if llm.available() else 'OFF — offline engine (add ANTHROPIC_API_KEY in .env or Settings)'}")
    _backup_if_upgraded()
    seed_books()
    retrieval.index()

    def _scan_clips():
        try:
            d = clips.scan()
            figs = clips.figures()
            print(f"  Gerçek figür klipleri: {len(d['clips'])} klip, {len(figs)} figür ({len(d['hits'])} Sherlock Gym dosyası)")
        except Exception as e:
            llm.log_error("clip scan", e)
            print("  Klip taraması başarısız:", e)
    threading.Thread(target=_scan_clips, daemon=True).start()
    def _check_key():
        if llm.available():
            try:
                llm.complete("Reply with the single word OK.", [{"role": "user", "content": "ping"}], max_tokens=16)
                print(f"  API anahtarı çalışıyor ({llm.key_hint()}, kaynak: {llm.STATE['source']})")
            except Exception as e:
                print("  UYARI:", str(e)[:300])
    threading.Thread(target=_check_key, daemon=True).start()
    srv = _bind(port)
    SERVER[0] = srv
    port = srv.server_address[1]
    PORT_IN_USE[0] = port
    url = f"http://127.0.0.1:{port}/"
    print(f"  Sürüm {VERSION} · Open: {url}")
    if phone.ENABLED:
        pi = phone.info(port)
        print("  TELEFON ERİŞİMİ AÇIK (aynı Wi-Fi):")
        for a in pi["addresses"] or ["(yerel IP bulunamadı — ipconfig ile IPv4 adresine bak)"]:
            print(f"    Adres: {a}")
        print(f"    Eşleşme kodu: {pi['code']}")
        print("    Windows Güvenlik Duvarı sorarsa 'Özel ağlar' için izin ver.")
    if not os.environ.get("RWSE_NO_BROWSER"):
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
