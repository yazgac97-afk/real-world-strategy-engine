"""EPUB ingestion — standard library only (zipfile + xml + html.parser).

Rules (per Eray): keep only the books' own text.
  * front/back matter is skipped: cover, title, copyright, dedication, contents,
    foreword, preface, introduction, acknowledgments, notes, bibliography, index,
    about-the-author/translator/publisher, praise, postscript …
  * translator apparatus is removed (Giles' introduction and the bracketed
    commentary notes inside The Art of War).
"""
from __future__ import annotations

import html
import posixpath
import re
import zipfile
from html.parser import HTMLParser
from urllib.parse import unquote
from xml.etree import ElementTree as ET

SKIP_TITLE = re.compile(
    r"^\s*(cover|title\s*page|title|copyright|copyright page|dedication|contents|table of contents|"
    r"foreword|preface|preface and acknowledgments|acknowledg(e)?ments?|introduction|a decade later|"
    r"about the authors?|about the technical editor|about the translator|about the publisher|"
    r"credits|thanks|list of collaborators|notes|endnotes|footnotes|bibliography|"
    r"selected bibliography.*|bibliography and additional readings|index.*|praise.*|"
    r"postscript.*|start|also by .*|other books by .*)\s*$",
    re.I,
)

# Evidence-type labels (shown in the UI so theory, history, data and fiction are not mixed up)
EVIDENCE = [
    (re.compile(r"art of war", re.I), "historical_strategy"),
    (re.compile(r"\bprince\b", re.I), "historical_strategy"),
    (re.compile(r"games people play", re.I), "theoretical_framework"),
    (re.compile(r"art of seduction", re.I), "speculative_interpretation"),
    (re.compile(r"predictably irrational", re.I), "empirical_findings"),
    (re.compile(r"nudge", re.I), "empirical_findings"),
    (re.compile(r"social engineering", re.I), "practitioner_technique"),
    (re.compile(r"verbal judo", re.I), "practitioner_technique"),
    (re.compile(r"art of deception", re.I), "narrative_fiction"),
]


class _Text(HTMLParser):
    BLOCK = {"p", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "blockquote", "section", "hr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.skip += 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head") and self.skip:
            self.skip -= 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(raw: bytes) -> str:
    p = _Text()
    p.feed(raw.decode("utf-8", errors="ignore"))
    t = "".join(p.out)
    t = re.sub(r"[ \t\xa0]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def _ln(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def read_epub(path: str) -> dict:
    z = zipfile.ZipFile(path)
    container = ET.fromstring(z.read("META-INF/container.xml"))
    opf_path = next(e.attrib["full-path"] for e in container.iter() if _ln(e.tag) == "rootfile")
    base = posixpath.dirname(opf_path)
    opf = ET.fromstring(z.read(opf_path))

    meta = {"title": "", "author": ""}
    for e in opf.iter():
        n = _ln(e.tag)
        if n == "title" and not meta["title"]:
            meta["title"] = (e.text or "").strip()
        if n == "creator" and not meta["author"]:
            meta["author"] = (e.text or "").strip()

    manifest, nav_href, ncx_href = {}, None, None
    for e in opf.iter():
        if _ln(e.tag) == "item":
            href = posixpath.normpath(posixpath.join(base, unquote(e.attrib.get("href", ""))))
            manifest[e.attrib.get("id")] = (href, e.attrib.get("media-type", ""))
            if "nav" in e.attrib.get("properties", ""):
                nav_href = href
            if e.attrib.get("media-type") == "application/x-dtbncx+xml":
                ncx_href = href
    spine = [manifest[e.attrib["idref"]][0] for e in opf.iter()
             if _ln(e.tag) == "itemref" and e.attrib.get("idref") in manifest]

    toc = []  # (href_without_fragment, title, depth)
    if ncx_href and ncx_href in z.namelist():
        ncx = ET.fromstring(z.read(ncx_href))
        nb = posixpath.dirname(ncx_href)

        def walk(node, depth):
            for np in node:
                if _ln(np.tag) != "navPoint":
                    continue
                label = "".join(t for x in np.iter() if _ln(x.tag) == "text" for t in [x.text or ""]).strip()
                label = next((x.text or "").strip() for x in np.iter() if _ln(x.tag) == "text")
                src = next((x.attrib.get("src", "") for x in np if _ln(x.tag) == "content"), "")
                href = posixpath.normpath(posixpath.join(nb, unquote(src.split("#")[0])))
                toc.append((href, label, depth))
                walk(np, depth + 1)
        nm = next((x for x in ncx.iter() if _ln(x.tag) == "navMap"), None)
        if nm is not None:
            walk(nm, 0)
    elif nav_href:
        nav = z.read(nav_href).decode("utf-8", "ignore")
        nb = posixpath.dirname(nav_href)
        for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', nav, re.S):
            href = posixpath.normpath(posixpath.join(nb, unquote(m.group(1).split("#")[0])))
            toc.append((href, html.unescape(re.sub("<[^>]+>", "", m.group(2))).strip(), 0))

    docs = []
    for href in spine:
        try:
            docs.append((href, html_to_text(z.read(href))))
        except KeyError:
            pass
    return {"meta": meta, "toc": toc, "docs": docs}


# ---------------------------------------------------------------- chaptering
def _clean_common(t: str) -> str:
    t = re.sub(r"^.*•\s*[ivxlc\d]+\s*$", "", t, flags=re.M | re.I)   # running heads "The Siren • 9"
    t = re.sub(r"^\s*[ivxlc\d]+\s*•.{0,80}$", "", t, flags=re.M | re.I)  # left-page heads "20 • The Rake"
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def _norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


PART = re.compile(r"^\s*part\b", re.I)


def chapters_by_headings(book: dict) -> list[dict] | None:
    """Split the whole book text at TOC titles found as heading lines (robust to split files)."""
    full = "\n\n".join(t for _, t in book["docs"])
    lines = full.split("\n")
    norms = [_norm(l) for l in lines]
    entries = [(t, d) for _, t, d in book["toc"] if _norm(t)]
    if not entries:
        return None

    def occurrences(title):
        nt, hits = _norm(title), []
        for i, n in enumerate(norms):
            if not n:
                continue
            if n == nt or (n.startswith(nt + " ") is False and n.startswith(nt) and n[len(nt):].isdigit()):
                hits.append((i, 1))
            elif nt.startswith(n) and i + 2 < len(norms):
                j = i + 1
                while j < len(norms) and not norms[j]:
                    j += 1
                if j < len(norms) and _norm(lines[i] + " " + lines[j]) == nt:
                    hits.append((i, j - i + 1))
        return hits

    occ = [occurrences(t) for t, _ in entries]
    firsts = sorted(h[0][0] for h in occ if h)
    if len(firsts) < max(2, len(entries) // 2):
        return None
    # contents page = dense cluster of first occurrences at the start
    span_limit = max(200, len(lines) // 25)
    contents_end = -1
    if len(firsts) > 3 and firsts[min(len(firsts) - 1, len(firsts) * 3 // 4)] - firsts[0] < span_limit:
        contents_end = max(f for f in firsts if f - firsts[0] < span_limit)
    pos, found = contents_end, []
    for (title, depth), hits in zip(entries, occ):
        nxt = next((h for h in hits if h[0] > pos), None)
        if nxt:
            found.append((nxt[0], nxt[1], title, depth))
            pos = nxt[0]
    if len(found) < max(2, len(entries) // 2):
        return None
    segs, chapter = [], None
    for k, (i, nl, title, depth) in enumerate(found):
        end = found[k + 1][0] if k + 1 < len(found) else len(lines)
        body = "\n".join(lines[i + nl:end]).strip()
        sub = depth > 0 or re.match(r"^\s*\d+\.\s", title)
        if not sub and not PART.match(title):
            chapter = title
        name = title if (not sub or chapter is None) else f"{chapter} › {title}"
        segs.append({"title": name.strip(), "own": title, "text": body})
    out = []
    for s in segs:
        if SKIP_TITLE.match(s["own"]) or re.match(r"^\s*introduction\b", s["own"], re.I) or PART.match(s["own"]):
            continue
        txt = _clean_common(s["text"])
        if re.match(r"^chapter \d+$", s["title"], re.I):          # "CHAPTER 7" + its heading line
            first = txt.split("\n", 1)[0].strip()
            if 0 < len(first) < 140 and first.upper() == first:
                s["title"] = f"{s['title']} — {first.title()}"
                txt = txt.split("\n", 1)[1].strip() if "\n" in txt else ""
        if len(txt.split()) < 40:
            continue
        out.append({"title": s["title"], "text": txt})
    return out


def chapters_from_toc(book: dict) -> list[dict]:
    first_title = {}
    for href, title, depth in book["toc"]:
        if href not in first_title:
            first_title[href] = (title, depth)
    chapters, cur, seen_toc = [], None, False
    for href, text in book["docs"]:
        if href in first_title:
            seen_toc = True
            title, _ = first_title[href]
            cur = {"title": title.strip(), "text": text}
            chapters.append(cur)
        elif seen_toc and cur is not None:
            cur["text"] += "\n\n" + text           # continuation file
        # docs before the first TOC target are front matter → dropped
    out = []
    for c in chapters:
        if SKIP_TITLE.match(c["title"]) or PART.match(c["title"]) or re.match(r"^\s*introduction\b", c["title"], re.I):
            continue
        txt = _clean_common(c["text"])
        if len(txt.split()) < 40:                  # part dividers, blank pages
            continue
        out.append({"title": c["title"], "text": txt})
    return out


def chapters_by_printed_pages(book: dict) -> list[dict] | None:
    """For PDF-converted EPUBs: contents lines 'Title page N' + running heads 'Title • N'."""
    full = "\n\n".join(t for _, t in book["docs"])
    full = re.sub(r"(\w)[¬\xad]\s*\n\s*\n?\s*(\w)", r"\1\2", full)      # re-join hyphenated words
    lines = full.split("\n")
    contents, floor = [], 0
    for i, l in enumerate(lines[:3000]):
        m = re.match(r"^\s*(.+?)\s+(?:page|•)\s+(\d+)\s*$", l)
        if m and i < 1500:
            t = re.sub(r"^((?:\w ){2,}\w)\b", lambda x: x.group(1).replace(" ", ""), m.group(1).strip())
            contents.append((t, int(m.group(2))))
            floor = i
    for i, l in enumerate(lines):                       # roman-numbered front matter (preface …)
        if re.search(r"•\s*[ivxlc]+\s*$", l) and len(l) < 90:
            floor = max(floor, i)
    heads, contents_end = [], floor
    for i, l in enumerate(lines):
        m = re.search(r"•\s*(\d+)\s*$", l)
        if m and len(l) < 90 and i > contents_end:
            heads.append((int(m.group(1)), i))
    if len(contents) < 5 or len(heads) < 20:
        return None
    pages = sorted(heads)
    known = {}
    for pg, ln in pages:
        known.setdefault(pg, ln)

    def end_of_page(p):                       # line index where printed page p ends (running heads = footers)
        if p in known:
            return known[p]
        lo = max((k for k in known if k < p), default=None)
        hi = min((k for k in known if k > p), default=None)
        if lo is None:
            return 0
        if hi is None:
            return len(lines)
        return int(known[lo] + (known[hi] - known[lo]) * (p - lo) / (hi - lo))

    contents.sort(key=lambda x: x[1])
    out = []
    for k, (title, pg) in enumerate(contents):
        start = max(end_of_page(pg - 1) + 1, floor + 1)
        end = end_of_page(contents[k + 1][1] - 1) + 1 if k + 1 < len(contents) else len(lines)
        if SKIP_TITLE.match(title) or PART.match(title) or end <= start:
            continue
        txt = "\n".join(l for l in lines[start:end] if not re.search(r"•\s*\d+\s*$", l))
        txt = _clean_common(txt)
        if len(txt.split()) >= 40:
            out.append({"title": title, "text": txt})
    return out or None


ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII"]


def art_of_war_giles(full: str) -> list[dict]:
    """Single-file Giles edition: drop introduction, footnotes, page heads, bracketed commentary."""
    full = re.sub(r"The Puppet Press\s+www\.puppetpress\.com\s*", "", full)
    full = re.sub(r"^The Art of War by Sun Tzu\s*\d*\s*$", "", full, flags=re.M)
    lines = full.split("\n")
    heads = []
    for i, ln in enumerate(lines):
        m = re.match(r"^\s*(X{0,1}I{0,3}|IV|V|VI{0,3}|IX|X|XI{1,3})\.\s+([A-Z][A-Za-z ,'-]+?)\s*$", ln)
        if m and m.group(1) in ROMAN and "---" not in ln:
            heads.append((i, m.group(1), m.group(2)))
    # keep the last run I..XIII that is spread over the text (the body, not the contents page)
    body, start = [], None
    for idx, (i, r, t) in enumerate(heads):
        if r == "I":
            nxt = [h for h in heads[idx + 1:] if h[1] == "II"]
            if nxt and nxt[0][0] - i > 40:
                start = idx
    if start is None:
        return []
    seq = heads[start:]
    wanted, picked = list(ROMAN), []
    for h in seq:
        if wanted and h[1] == wanted[0]:
            picked.append(h)
            wanted.pop(0)
    out = []
    for k, (i, r, t) in enumerate(picked):
        end = picked[k + 1][0] if k + 1 < len(picked) else len(lines)
        txt = "\n".join(lines[i + 1:end])
        txt = re.sub(r"\[[^\]]*\]", "", txt, flags=re.S)          # commentary notes
        txt = re.sub(r"^\s*Footnotes.*", "", txt, flags=re.S | re.M) if k + 1 == len(picked) else txt
        txt = re.sub(r"\n\s*\n+", "\n\n", txt).strip()
        out.append({"title": f"{r}. {t.strip()}", "text": txt})
    return out


def parse_book(path: str) -> dict:
    book = read_epub(path)
    meta = book["meta"]
    full = "\n\n".join(t for _, t in book["docs"])
    if re.search(r"art of war", meta["title"], re.I) and "Lionel Giles" in full:
        chapters = art_of_war_giles(full)
    else:
        chapters = chapters_by_headings(book) or chapters_from_toc(book) or chapters_by_printed_pages(book) or []
    evidence = next((ev for rx, ev in EVIDENCE if rx.search(meta["title"])), "unclassified")
    return {"title": meta["title"] or path.rsplit("/", 1)[-1], "author": meta["author"],
            "evidence_type": evidence, "chapters": chapters}


def chunk(text: str, target: int = 320) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    out, cur, n = [], [], 0
    for p in paras:
        w = len(p.split())
        if n + w > target and cur:
            out.append("\n\n".join(cur))
            cur, n = [], 0
        cur.append(p)
        n += w
    if cur:
        out.append("\n\n".join(cur))
    return out
