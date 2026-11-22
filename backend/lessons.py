"""Akademi: bölüm bölüm derin dersler (kitabın kendi metninden, map-reduce ile hiçbir noktayı atlamadan),
çekirdek dersler (deep_content), kartlar, testler ve basit aralıklı tekrar."""
import json
import threading
import time

import db
import deep_content
import knowledge
import llm

db._c.executescript("""
CREATE TABLE IF NOT EXISTS lessons(chapter_id INTEGER, lang TEXT, data TEXT, created REAL, PRIMARY KEY(chapter_id, lang));
CREATE TABLE IF NOT EXISTS progress(item_id TEXT PRIMARY KEY, kind TEXT, correct INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0,
  interval REAL DEFAULT 0, due REAL DEFAULT 0, last REAL DEFAULT 0);
""")
db._c.commit()

SEGMENT_WORDS = 5000

MAP_SYS = """You are building an exhaustive study index of ONE segment of a book chapter for a strategy & human-behaviour academy.
Read the segment and list EVERY distinct point it makes — principles, arguments, examples, anecdotes, experiments, techniques,
warnings, definitions, steps. Do not skip anything, however small. Paraphrase in your own words (quotes max 10 words).
Each passage in the input starts with a marker like [P123]; attach the markers that support each point.
JSON: {"points":[{"point": short title, "detail": 2-4 sentences, "example": the book's own example/anecdote if any (paraphrased) or "",
"kind": "principle|technique|finding|anecdote|definition|warning|step|scene", "refs": ["P123", ...]}]}"""

REDUCE_SYS = """You are a master teacher writing a DEEP lesson for Eray, an Istanbul-based capital-markets professional who wants to
master strategy, persuasion, negotiation, social dynamics and meeting people. You receive the exhaustive notes of one book chapter.
Write the lesson in {lang}. Requirements:
- Cover EVERY note — nothing from the chapter may be missing. Group related notes into key ideas.
- Depth: explain the mechanism (why it works on humans), not just what it is.
- Ground every key idea in the book with paraphrase and the passage markers [P123] from the notes.
- Real-world application in at least two contexts per key idea, chosen from: everyday life, workplace/office politics,
  finance & institutional negotiation (BİST/VİOP, banks, brokers), meeting people & dating (respectful, consent-based).
- For manipulative or coercive material: explain it so he can RECOGNISE and COUNTER it; never coach using it on real people.
- Label the evidence honestly ({evidence}); note where claims are interpretive, contested or fictional.
- Any formula must be written in LaTeX (in a "formula" field, without $ signs).
JSON schema:
{{"title": str, "one_line": str, "overview": str (3-5 paragraphs, \\n\\n between paragraphs),
 "key_ideas": [{{"title": str, "explanation": str (2-4 paragraphs), "from_the_book": str (with [P..] refs),
   "real_world": [{{"context": str, "example": str}}], "recognize": str, "use_or_counter": str, "mistakes": str, "formula": str|null}}],
 "drills": [{{"title": str, "steps": [str]}}],
 "quiz": [{{"q": str, "options": [str, str, str, str], "a": int, "why": str, "refs": [str]}}] (8-12 questions),
 "flashcards": [{{"front": str, "back": str}}] (10-20 cards),
 "connections": [concept ids from the provided list],
 "evidence_note": str,
 "coverage": [short titles of every note you covered]}}"""

_job = {"running": False, "done": 0, "total": 0, "errors": 0, "current": "", "last_error": ""}


def job_status():
    return dict(_job)


def _chapter(chapter_id):
    ch = db.q("SELECT ch.id, ch.title, ch.book_id, b.title AS book, b.evidence_type FROM chapters ch JOIN books b ON b.id=ch.book_id WHERE ch.id=?",
              (chapter_id,), one=True)
    chunks = db.q("SELECT id, text FROM chunks WHERE chapter_id=? ORDER BY idx", (chapter_id,))
    return ch, chunks


def generate_lesson(chapter_id, lang="tr"):
    ch, chunks = _chapter(chapter_id)
    if not ch:
        raise KeyError("chapter not found")
    segments, cur, n = [], [], 0
    for c in chunks:
        w = len(c["text"].split())
        if n + w > SEGMENT_WORDS and cur:
            segments.append(cur)
            cur, n = [], 0
        cur.append(c)
        n += w
    if cur:
        segments.append(cur)
    notes = []
    for i, seg in enumerate(segments):
        text = "\n\n".join(f"[P{c['id']}] {c['text']}" for c in seg)
        r = llm.complete_json(MAP_SYS, [{"role": "user", "content":
              f"BOOK: {ch['book']}\nCHAPTER: {ch['title']}\nSEGMENT {i+1}/{len(segments)}\n\n{text}"}], max_tokens=6000, temperature=0.2)
        notes.extend(r.get("points", []))
    concept_ids = [c["id"] for c in knowledge.SEED]
    sys_ = REDUCE_SYS.format(lang="Turkish" if lang == "tr" else "English", evidence=ch["evidence_type"])
    payload = {"book": ch["book"], "chapter": ch["title"], "evidence_type": ch["evidence_type"], "notes": notes,
               "concept_ids": concept_ids}
    lesson = llm.complete_json(sys_, [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}], max_tokens=14000, temperature=0.4)
    lesson["chapter_id"] = chapter_id
    lesson["book"] = ch["book"]
    lesson["chapter"] = ch["title"]
    lesson["notes_count"] = len(notes)
    lesson["notes"] = notes                      # kept so nothing is lost even if the lesson summarises
    db.x("INSERT OR REPLACE INTO lessons(chapter_id, lang, data, created) VALUES(?,?,?,?)",
         (chapter_id, lang, json.dumps(lesson, ensure_ascii=False), time.time()))
    return lesson


def get_lesson(chapter_id, lang="tr"):
    r = db.q("SELECT data FROM lessons WHERE chapter_id=? AND lang=?", (chapter_id, lang), one=True) or \
        db.q("SELECT data FROM lessons WHERE chapter_id=?", (chapter_id,), one=True)
    return db.L(r["data"]) if r else None


def generate_many(chapter_ids, lang="tr"):
    if _job["running"]:
        return job_status()
    if not llm.available():
        raise RuntimeError("API anahtarı gerekli / API key required")
    todo = [cid for cid in chapter_ids if not db.q("SELECT 1 FROM lessons WHERE chapter_id=? AND lang=?", (cid, lang), one=True)]
    _job.update(running=True, done=0, total=len(todo), errors=0, current="", last_error="")

    def run():
        for cid in todo:
            ch, _ = _chapter(cid)
            _job["current"] = f"{ch['book'][:40]} — {ch['title'][:60]}" if ch else str(cid)
            for attempt in range(2):
                try:
                    generate_lesson(cid, lang)
                    break
                except Exception as e:
                    _job["last_error"] = str(e)[:200]
                    if attempt == 1:
                        _job["errors"] += 1
                    time.sleep(3)
            _job["done"] += 1
        _job["running"] = False
        _job["current"] = ""

    threading.Thread(target=run, daemon=True).start()
    return job_status()


def generate_for(chapter_id=None, book_id=None, all_=False, lang="tr"):
    if chapter_id:
        ids = [int(chapter_id)]
    elif book_id:
        ids = [r["id"] for r in db.q("SELECT id FROM chapters WHERE book_id=? ORDER BY idx", (int(book_id),))]
    else:
        ids = [r["id"] for r in db.q("SELECT id FROM chapters ORDER BY book_id, idx")]
    return generate_many(ids, lang)


CORE_GROUPS = [("tac_", {"tr": "Karşı taktikler", "en": "Adversarial tactics"}), ("bias_", {"tr": "Bilişsel yanlılıklar", "en": "Cognitive biases"}),
               ("conn_", {"tr": "Tanışma ve çekim", "en": "Meeting & attraction"}), ("", {"tr": "Kitaplardan çerçeveler", "en": "Frameworks from the books"})]


def academy(lang="tr"):
    books = db.q("SELECT id, title, author, evidence_type, words FROM books ORDER BY id")
    have = {(r["chapter_id"]) for r in db.q("SELECT chapter_id FROM lessons")}
    prog = {r["item_id"]: r for r in db.q("SELECT * FROM progress")}
    out = []
    for b in books:
        chs = db.q("SELECT id, idx, title, words FROM chapters WHERE book_id=? ORDER BY idx", (b["id"],))
        for c in chs:
            c["lesson"] = c["id"] in have
            qs = [v for k, v in prog.items() if k.startswith(f"ch{c['id']}:q")]
            c["quiz_attempted"] = len(qs)
            c["quiz_correct"] = sum(1 for v in qs if v["correct"])
        b["chapters"] = chs
        b["key"] = knowledge._book_key(b["title"])
        b["lessons"] = sum(1 for c in chs if c["lesson"])
        out.append(b)
    core = []
    used = set()
    for prefix, label in CORE_GROUPS:
        items = []
        for k, v in deep_content.DEEP.items():
            if k in used or (prefix and not k.startswith(prefix)):
                continue
            used.add(k)
            p = prog.get(f"core:{k}:q0")
            items.append({"id": k, "title": deep_content.title(k, lang), "done": bool(p and p["correct"])})
        core.append({"group": label, "items": items})
    due = db.q("SELECT COUNT(*) AS n FROM progress WHERE due>0 AND due<=?", (time.time(),), one=True)["n"]
    return {"books": out, "core": core, "job": job_status(), "due": due}


def core(cid, lang="tr"):
    d = deep_content.get(cid, lang)
    if not d:
        raise KeyError("not found")
    k = knowledge.get(cid)
    out = dict(d)
    out["id"] = cid
    if k:
        out["refs"] = k.get("refs", [])
        out["evidence"] = k.get("evidence")
        out["links"] = k.get("links", [])
    return out


def record(item_id, kind, correct):
    now = time.time()
    r = db.q("SELECT * FROM progress WHERE item_id=?", (item_id,), one=True)
    interval = (r["interval"] if r else 0) or 0
    interval = max(1.0, interval * 2.2) if correct else 0.0          # days; wrong → see again today
    due = now + interval * 86400 if correct else now + 600
    db.x("""INSERT INTO progress(item_id, kind, correct, attempts, interval, due, last) VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(item_id) DO UPDATE SET kind=excluded.kind, correct=excluded.correct, attempts=progress.attempts+1,
            interval=excluded.interval, due=excluded.due, last=excluded.last""",
         (item_id, kind, 1 if correct else 0, 1, interval, due, now))
    return {"item_id": item_id, "due": due, "interval_days": interval}


def review(lang="tr", limit=20):
    """Due items (aralıklı tekrar) across chapter lessons and core lessons."""
    now = time.time()
    rows = db.q("SELECT * FROM progress WHERE due>0 AND due<=? ORDER BY due LIMIT ?", (now, limit))
    items = []
    for r in rows:
        iid = r["item_id"]
        try:
            if iid.startswith("core:"):
                _, cid, q = iid.split(":")
                d = deep_content.get(cid, lang)
                items.append({"item_id": iid, "source": d["title"], "quiz": d["quiz"]})
            elif iid.startswith("ch"):
                head, q = iid.split(":")
                lesson = get_lesson(int(head[2:]), lang)
                idx = int(q[1:]) if q.startswith("q") else None
                if lesson and idx is not None and idx < len(lesson.get("quiz", [])):
                    items.append({"item_id": iid, "source": f"{lesson['book'][:30]} — {lesson['chapter']}", "quiz": lesson["quiz"][idx]})
        except Exception:
            continue
    return {"items": items, "count": len(items)}
