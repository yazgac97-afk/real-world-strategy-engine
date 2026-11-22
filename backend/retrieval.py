"""In-memory BM25 over book chunks + library management."""
import math
import os
import re
import threading
from collections import Counter

import db
from ingest import chunk, parse_book

STOP = set("""a an the and or but if of to in on at by for with from as is are was were be been being it its this that these
those he she they them his her their you your we our i me my not no so do does did have has had will would can could should
than then there here what which who whom when where why how all any some more most other such only own same too very just
into out up down over under again further once about also may might must one two""".split())

_tok = re.compile(r"[a-zçğıöşüâîû0-9']+")


def tokens(s):
    return [t for t in _tok.findall(s.lower()) if t not in STOP and len(t) > 1]


class Index:
    def __init__(self):
        self.lock = threading.RLock()
        self.rebuild()

    def rebuild(self):
        rows = db.q("""SELECT c.id, c.text, c.book_id, c.chapter_id, b.title AS book, b.author, b.evidence_type,
                       ch.title AS chapter FROM chunks c JOIN books b ON b.id=c.book_id JOIN chapters ch ON ch.id=c.chapter_id""")
        docs, df = [], Counter()
        for r in rows:
            tf = Counter(tokens(r["text"]))
            docs.append((r, tf, sum(tf.values())))
            df.update(tf.keys())
        with self.lock:
            self.docs, self.df = docs, df
            self.N = len(docs)
            self.avg = (sum(d[2] for d in docs) / self.N) if self.N else 1

    def search(self, query, k=6, book_ids=None):
        qt = tokens(query)
        if not qt or not self.N:
            return []
        k1, b = 1.4, 0.75
        scores = []
        with self.lock:
            for r, tf, dl in self.docs:
                if book_ids and r["book_id"] not in book_ids:
                    continue
                s = 0.0
                for t in qt:
                    f = tf.get(t)
                    if not f:
                        continue
                    idf = math.log(1 + (self.N - self.df[t] + 0.5) / (self.df[t] + 0.5))
                    s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / self.avg))
                if s > 0:
                    scores.append((s, r))
        scores.sort(key=lambda x: -x[0])
        out = []
        for s, r in scores[:k]:
            out.append({"chunk_id": r["id"], "book": r["book"], "author": r["author"], "chapter": r["chapter"],
                        "evidence_type": r["evidence_type"], "score": round(s, 2), "text": r["text"]})
        return out


INDEX = None


def index():
    global INDEX
    if INDEX is None:
        INDEX = Index()
    return INDEX


def add_book(path, filename=None):
    b = parse_book(path)
    if not b["chapters"]:
        raise ValueError("No chapters could be extracted from this EPUB")
    exist = db.q("SELECT id FROM books WHERE title=?", (b["title"],), one=True)
    if exist:
        remove_book(exist["id"], rebuild=False)
    words = sum(len(c["text"].split()) for c in b["chapters"])
    bid = db.x("INSERT INTO books(title,author,evidence_type,filename,words,added_at) VALUES(?,?,?,?,?,?)",
               (b["title"], b["author"], b["evidence_type"], filename or os.path.basename(path), words, db.now()))
    for i, c in enumerate(b["chapters"]):
        cid = db.x("INSERT INTO chapters(book_id,idx,title,words) VALUES(?,?,?,?)",
                   (bid, i, c["title"], len(c["text"].split())))
        db.xmany("INSERT INTO chunks(book_id,chapter_id,idx,text) VALUES(?,?,?,?)",
                 [(bid, cid, j, t) for j, t in enumerate(chunk(c["text"]))])
    index().rebuild()
    return {"id": bid, "title": b["title"], "author": b["author"], "evidence_type": b["evidence_type"],
            "chapters": len(b["chapters"]), "words": words}


def remove_book(bid, rebuild=True):
    db.x("DELETE FROM chunks WHERE book_id=?", (bid,))
    db.x("DELETE FROM chapters WHERE book_id=?", (bid,))
    db.x("DELETE FROM books WHERE id=?", (bid,))
    if rebuild:
        index().rebuild()


def chapter_text(chapter_id):
    rows = db.q("SELECT text FROM chunks WHERE chapter_id=? ORDER BY idx", (chapter_id,))
    return "\n\n".join(r["text"] for r in rows)
