"""Real-person video clips for the NPCs.

The Sherlock Gym app (Eray's people-reading trainer) ships a catalogue of several hundred Higgsfield Seedance clips:
each clip shows one of the gym's figures (figür 1..N, plain studio background) performing one body-language movement
from the books (arms crossed, eyebrow flash, contempt smirk, gaze aversion ...). This module finds that catalogue on
this PC, parses it, tags every clip with canonical cues and lets the simulator play the clip that matches what the
NPC's body is doing on each turn, so the scene shows a real moving person instead of a procedural mannequin.

Sources, in order:
  1. folders the user chose in the Studio (setting "clip_dirs");
  2. any folder whose name contains "Sherlock" or "Bell Method" under Downloads / Desktop / Documents / home;
  3. clips the user pasted by hand (setting "clip_manual").
Nothing is downloaded here: URLs are streamed and cached by the /api/hf proxy when first played.
"""
import hashlib
import json
import os
import re
import time
import unicodedata

import db

CDN_USER = "https://d8j0ntlcm91z4.cloudfront.net/user_3M3iX8JKoTXoTQUAk4aPovDgiLl/"

# Sherlock Gym's own labels for the first ten figures (from its Videos screen); later figures are read from the bundle.
FIG_DEFAULT = {1: "Erkek · lacivert takım", 2: "Kadın · çiçekli bluz", 3: "Kadın · kot ceket", 4: "Erkek · yeşil kazak",
               5: "Kadın · deve tüyü palto", 6: "Erkek · gri tişört", 7: "Erkek · açık mavi gömlek", 8: "Kadın · siyah bomber",
               9: "Erkek · siyah ceket", 10: "Kadın · yeşil blazer"}

# ---------------------------------------------------------------- tagging
def norm(s):
    s = (s or "").replace("İ", "i").replace("I", "ı").lower()
    s = s.replace("ı", "i")
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


# canonical tag -> keywords (already normalised: no Turkish diacritics, lower case)
TAG_WORDS = {
    "genuine_smile": ["gercek gulumseme", "duchenne", "genuine smile", "icten gulumseme", "sicak gulumseme", "big genuine grin"],
    "smile": ["gulumse", "smile", "tebessum", "grin", "mutlu", "happy"],
    "laugh": ["kahkaha", "gulme", "guluyor", "gulus", "laugh", "giggle", "kikirda"],
    "smirk": ["smirk", "yarim gulumseme", "carpik gulumseme", "sirit"],
    "contempt": ["kucumse", "contempt", "tek tarafli", "asagila"],
    "frown": ["kas cat", "kaslarini cat", "frown", "catik"],
    "anger": ["ofke", "kizgin", "anger", "angry", "sinir"],
    "fear": ["korku", "fear", "kork"],
    "surprise": ["saskin", "surprise", "hayret"],
    "sad": ["uzgun", "uzuntu", "sad", "keder"],
    "disgust": ["tiksin", "igren", "disgust", "burun kivir"],
    "neutral": ["notr", "neutral", "sakin yuz", "dinleme", "dinliyor", "listening", "baseline", "temel cizgi"],
    "arms_crossed": ["kollarini kavustur", "kol kavustur", "kavustur", "arms cross", "crossing her arms", "crossing his arms", "crossed arms", "kol bariyer"],
    "barrier": ["bariyer", "barrier", "kalkan", "cantayi one", "fincani one"],
    "lean_in": ["one egil", "lean in", "leans in", "leaning in", "lean forward", "leans forward", "yaklas"],
    "lean_back": ["geriye yaslan", "arkaya yaslan", "lean back", "leans back", "geri cekil", "uzaklas"],
    "turn_away": ["arkasini don", "yuzunu cevir", "turn away", "turns away", "govdesini cevir", "cikisa don", "ayaklari cikis"],
    "hands_on_hips": ["eller belde", "elleri belde", "hands on hips", "akimbo"],
    "nod": ["bas salla", "basini salla", "onayla", "nod", "onay"],
    "shake": ["basini iki yana", "head shake", "shakes his head", "shakes her head", "hayir anlaminda"],
    "shrug": ["omuz silk", "shrug"],
    "palm_up": ["avuc", "avuclar yukari", "palm up", "palms up", "acik avuc", "open palm"],
    "steeple": ["cati parmak", "steepl", "parmak uclari", "kule"],
    "point": ["isaret parmag", "point", "parmak salla", "finger wag"],
    "wave_off": ["el salla", "gecistir", "wave off", "dismissive wave", "eliyle itme"],
    "gaze_direct": ["goz temasi", "eye contact", "meets the viewer", "gozlerine bak", "bakisini tut", "holds the gaze", "direkt bak"],
    "gaze_avert": ["bakis kac", "gozlerini kacir", "goz kacir", "avert", "looks away", "asagi bak", "yana bak", "gozunu kacir"],
    "gaze_scan": ["etrafa bak", "etrafi tara", "odayi tara", "scans", "scanning", "gozleri gezin", "looks around"],
    "stare": ["dik dik", "stare", "sabit bakis", "kirpmadan"],
    "shy_glance": ["utangac", "shy", "kacamak bakis", "glance", "yan bakis", "sidelong", "asagi bakip tekrar"],
    "eyebrow_flash": ["kas kaldir", "kas kalkis", "eyebrow flash", "kas flasi", "brow flash", "kaslar yukari"],
    "head_tilt": ["basini egme", "bas egme", "basini yana", "head tilt", "tilts her head", "tilts his head"],
    "hair_touch": ["saci", "sacla", "sacini", "sacina", "saclarini", "saclarina", "sac oyna", "sac savur", "hair", "perce"],
    "face_touch": ["yuze dokun", "yuzune dokun", "yanagina", "cenesini", "cenesine", "chin", "cheek", "face touch"],
    "nose_touch": ["burun", "burnu", "burnun", "nose"],
    "neck_touch": ["boyun", "neck", "gerdan", "suprasternal"],
    "lip_compress": ["dudak", "lip", "dudaklarini bastir", "lip compress", "dudak isir"],
    "lip_bite": ["dudak isir", "lip bite", "bites her lip", "bites his lip"],
    "self_touch": ["kendine dokun", "self-touch", "self touch", "ovus", "kolunu ov", "rubbing", "yatistirici", "pacifier", "kendini yatistir"],
    "check_watch": ["saate bak", "saatine", "check watch", "watch", "telefona bak", "phone", "sabirsiz"],
    "fidget": ["kipir", "fidget", "ayak tik", "parmak tikirdat", "tapping", "huzursuz", "sallan"],
    "mirror": ["ayna", "mirror", "taklit", "eslestir"],
    "preen": ["ceket duzelt", "kiyafet duzelt", "preen", "yakasini", "kravat", "duzeltme", "straightens"],
    "blink": ["goz kirp", "blink"],
    "pupil": ["gozbebek", "pupil"],
}
# tags that make a clip unsuitable for a two-person face-to-face scene
EXCLUDE_WORDS = ["el sikis", "handshake", "sigara", "cigar", "puro", "pipo", "kadeh", "ruj", "evrak cantasi", "briefcase",
                 "iki kisi", "two people", "the other person", "diger kisi", "cicek buketi", "katapult"]


def tag_text(text):
    t = norm(text)
    tags = []
    for tag, words in TAG_WORDS.items():
        if any(w in t for w in words):
            tags.append(tag)
    if "genuine_smile" in tags and "smile" not in tags:
        tags.append("smile")
    if ("contempt" in tags or "smirk" in tags) and "genuine_smile" not in tags:
        tags = [t for t in tags if t != "smile"]
    if "lip_bite" in tags and "lip_compress" in tags:
        tags.remove("lip_compress")
    return tags


def excluded(text, frame):
    t = norm(text)
    return frame == "two" or any(w in t for w in EXCLUDE_WORDS)


# ---------------------------------------------------------------- animation classes (Asset Manager taxonomy)
# Each class is proposed from movement tags / frame / title words; the user can correct it per clip.
CLASSES = {
    "NEUTRAL": ["neutral"], "LISTENING": ["neutral", "nod", "head_tilt", "gaze_direct"], "SPEAKING": [],
    "SMILING": ["smile", "genuine_smile"], "LAUGHING": ["laugh"], "THINKING": ["face_touch", "steeple"],
    "CONFUSED": ["frown", "head_tilt"], "SURPRISED": ["surprise", "eyebrow_flash"], "SCEPTICAL": ["contempt", "smirk"],
    "INTERESTED": ["lean_in", "eyebrow_flash", "head_tilt", "shy_glance", "hair_touch"], "BORED": ["check_watch", "fidget", "gaze_scan"],
    "DISTRACTED": ["gaze_scan", "check_watch"], "ANNOYED": ["lip_compress", "frown"], "ANGRY": ["anger", "stare"],
    "UNCOMFORTABLE": ["self_touch", "neck_touch", "nose_touch", "fidget", "lip_compress"], "FRIENDLY": ["genuine_smile", "palm_up", "nod"],
    "DEFENSIVE": ["arms_crossed", "barrier"], "RELAXED": ["lean_back"], "LOOKING_AWAY": ["gaze_avert", "shy_glance"],
    "EYE_CONTACT": ["gaze_direct", "stare"], "NODDING": ["nod"], "SHAKING_HEAD": ["shake"], "CROSSING_ARMS": ["arms_crossed"],
    "LEANING_FORWARD": ["lean_in"], "LEANING_BACK": ["lean_back"], "TURNING": ["turn_away"], "WALKING": [], "SITTING": [],
    "STANDING": [], "LEAVING": ["turn_away"],
}
CLASS_TR = {"NEUTRAL": "Nötr", "LISTENING": "Dinliyor", "SPEAKING": "Konuşuyor", "SMILING": "Gülümsüyor", "LAUGHING": "Gülüyor",
            "THINKING": "Düşünüyor", "CONFUSED": "Kafası karışık", "SURPRISED": "Şaşkın", "SCEPTICAL": "Şüpheci", "INTERESTED": "İlgili",
            "BORED": "Sıkılmış", "DISTRACTED": "Dalgın", "ANNOYED": "Rahatsız", "ANGRY": "Kızgın", "UNCOMFORTABLE": "Huzursuz",
            "FRIENDLY": "Samimi", "DEFENSIVE": "Savunmada", "RELAXED": "Rahat", "LOOKING_AWAY": "Bakışını kaçırıyor",
            "EYE_CONTACT": "Göz teması", "NODDING": "Başını sallıyor", "SHAKING_HEAD": "Başını iki yana sallıyor",
            "CROSSING_ARMS": "Kollarını kavuşturuyor", "LEANING_FORWARD": "Öne eğiliyor", "LEANING_BACK": "Geriye yaslanıyor",
            "TURNING": "Dönüyor", "WALKING": "Yürüyor", "SITTING": "Oturuyor", "STANDING": "Ayakta", "LEAVING": "Ayrılıyor"}
CLASS_WORDS = {"WALKING": ["yuru", "walk", "adim at", "steps"], "LEAVING": ["ayril", "leaves", "walks away", "uzaklas", "cikisa"],
               "SPEAKING": ["konus", "speaks", "talking", "anlat"], "SITTING": ["oturuy", "oturarak", "seated", "sitting"]}


def classes_for(c):
    tags = set(c.get("tags") or [])
    text = norm(" ".join([c.get("key", ""), c.get("title", ""), c.get("topic", "")]))
    out = [k for k, tl in CLASSES.items() if tl and tags & set(tl)]
    for k, words in CLASS_WORDS.items():
        if any(w in text for w in words) and k not in out:
            out.append(k)
    fr = c.get("frame")
    if fr == "seated" and "SITTING" not in out:
        out.append("SITTING")
    if fr == "full" and "STANDING" not in out:
        out.append("STANDING")
    return out


# ---------------------------------------------------------------- engine nonverbal -> wanted tags
# Each engine cue maps to tags in priority order. The picker scores clips by the best-ranked tags they carry.
NV_WANT = {
    "expression": {
        "neutral": ["neutral", "gaze_direct", "blink", "nod"], "smile": ["genuine_smile", "smile", "laugh", "eyebrow_flash"],
        "smirk": ["smirk", "contempt"], "frown": ["frown", "lip_compress", "anger"], "anger": ["anger", "frown", "stare", "lip_compress"],
        "fear": ["fear", "self_touch", "neck_touch", "lip_compress"], "contempt": ["contempt", "smirk"],
        "surprise": ["surprise", "eyebrow_flash"], "sad": ["sad", "gaze_avert", "self_touch"],
    },
    "posture": {
        "open": ["palm_up", "lean_in", "nod"], "closed": ["arms_crossed", "barrier", "self_touch"], "lean_in": ["lean_in", "head_tilt"],
        "lean_back": ["lean_back", "steeple"], "turn_away": ["turn_away", "gaze_avert"], "arms_crossed": ["arms_crossed", "barrier"],
        "hands_on_hips": ["hands_on_hips"],
    },
    "gaze": {"direct": ["gaze_direct"], "avert": ["gaze_avert", "shy_glance"], "scan": ["gaze_scan", "check_watch"], "stare": ["stare", "gaze_direct"]},
    "gesture": {
        "none": [], "nod": ["nod"], "shake": ["shake"], "point": ["point"], "palm_up": ["palm_up"], "shrug": ["shrug"],
        "wave_off": ["wave_off"], "steeple": ["steeple"],
    },
}
# extra colour for dating / connection scenes, chosen from the NPC's hidden interest
CONNECTION_WANT = {
    "interested": ["eyebrow_flash", "hair_touch", "head_tilt", "shy_glance", "genuine_smile", "laugh", "lean_in", "mirror", "lip_bite"],
    "neutral": ["neutral", "smile", "gaze_direct", "nod"],
    "cold": ["gaze_avert", "check_watch", "lip_compress", "arms_crossed", "turn_away", "lean_back", "fidget"],
}


def wanted(nonverbal, mood=None, connection=None):
    """Ordered list of (tag, weight) the next clip should show."""
    nv = nonverbal or {}
    out = []
    # the gesture is the most specific, then posture, expression, gaze
    for part, w in (("gesture", 5.0), ("posture", 4.0), ("expression", 3.5), ("gaze", 2.0)):
        for i, tag in enumerate(NV_WANT[part].get(nv.get(part) or "", [])):
            out.append((tag, w / (1 + i * 0.6)))
    if connection in CONNECTION_WANT:
        for i, tag in enumerate(CONNECTION_WANT[connection]):
            out.append((tag, 2.5 / (1 + i * 0.25)))
    return out


# ---------------------------------------------------------------- catalogue scanning
_cache = {"t": 0, "data": None}
MAX_FILE = 60 * 1024 * 1024
TEXT_EXT = (".js", ".mjs", ".html", ".htm", ".json", ".txt", ".asar")


def _home():
    return os.path.expanduser("~")


def candidate_dirs(extra=None):
    dirs = list(extra or []) + list(db.get_setting("clip_dirs", []) or [])
    env = os.environ.get("RWSE_CLIP_DIRS")
    if env:
        dirs += [d for d in env.split(os.pathsep) if d]
    roots = [os.path.join(_home(), x) for x in ("Downloads", "Desktop", "Documents", "OneDrive")] + [_home()]
    pat = re.compile(r"sherlock|bell.?method", re.I)
    for r in roots:
        try:
            for name in os.listdir(r):
                p = os.path.join(r, name)
                if os.path.isdir(p) and pat.search(name):
                    dirs.append(p)
                elif os.path.isdir(p) and r != _home():
                    try:  # one level deeper (e.g. Desktop/Apps/SherlockGym-Windows-8.12)
                        for sub in os.listdir(p):
                            q = os.path.join(p, sub)
                            if pat.search(sub) and os.path.isdir(q):
                                dirs.append(q)
                    except OSError:
                        pass
        except OSError:
            pass
    seen, out = set(), []
    for d in dirs:
        d = os.path.abspath(os.path.expanduser(d))
        if d not in seen and os.path.isdir(d):
            seen.add(d)
            out.append(d)
    return out


def _files(d, depth=7):
    base = d.rstrip(os.sep).count(os.sep)
    for root, subdirs, files in os.walk(d):
        if root.count(os.sep) - base >= depth:
            subdirs[:] = []
        subdirs[:] = [s for s in subdirs if s not in ("node_modules", ".git", "__pycache__")]
        for f in files:
            if f.lower().endswith(TEXT_EXT):
                p = os.path.join(root, f)
                try:
                    if os.path.getsize(p) <= (MAX_FILE * 5 if f.lower().endswith(".asar") else MAX_FILE):
                        yield p
                except OSError:
                    pass


Q = r'"?'          # optional quote around a key (minified bundles drop them)
OBJ = re.compile(r'\{\s*' + Q + r'k' + Q + r'\s*:\s*"((?:[^"\\]|\\.)*)"\s*,\s*' + Q + r'p' + Q + r'\s*:\s*"((?:[^"\\]|\\.)*)"([^{}]{0,1600}?)\}')
FIELD = {
    "g": re.compile(r',\s*' + Q + r'g' + Q + r'\s*:\s*"?(\d+)'),
    "fr": re.compile(r',\s*' + Q + r'fr' + Q + r'\s*:\s*"((?:[^"\\]|\\.)*)"'),
    "n": re.compile(r',\s*' + Q + r'n' + Q + r'\s*:\s*"((?:[^"\\]|\\.)*)"'),
    "t": re.compile(r',\s*' + Q + r't' + Q + r'\s*:\s*"((?:[^"\\]|\\.)*)"'),
    "f": re.compile(r',\s*' + Q + r'f' + Q + r'\s*:\s*"((?:[^"\\]|\\.)*)"'),
    "c": re.compile(r',\s*' + Q + r'c' + Q + r'\s*:\s*\[([^\]]*)\]'),
    "u": re.compile(r',\s*' + Q + r'(?:u|url)' + Q + r'\s*:\s*"(https?://[^"]+)"'),
}
VBASE = re.compile(r'(https://d8j0ntlcm91z4\.cloudfront\.net/user_[A-Za-z0-9]+/)hf_(\d{8}_)?["\'`]')
FIGLBL = re.compile(r'[{,]\s*["\']?(\d{1,2})["\']?\s*:\s*["\']((?:Erkek|Kad(?:ı|\\u0131|i)n|Man|Woman)[^"\']{0,90})["\']')
SGLINK = re.compile(r'\[SG(\d{3,4})\]')


_ESC = re.compile(r"\\(u\{([0-9a-fA-F]+)\}|u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})|(.))", re.S)
_SIMPLE = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


def _unesc(s):
    """Undo JavaScript string escapes (esbuild writes non-ASCII as \\u0131 / \\xE7)."""
    def rep(m):
        cp = m.group(2) or m.group(3) or m.group(4)
        if cp:
            return chr(int(cp, 16))
        return _SIMPLE.get(m.group(5), m.group(5))
    out = _ESC.sub(rep, s or "")
    try:  # re-pair UTF-16 surrogates
        return out.encode("utf-16", "surrogatepass").decode("utf-16")
    except Exception:
        return out


def _url(p, user_base, date_prefix):
    p = _unesc(p)
    if p.startswith("http"):
        return p if p.endswith(".mp4") else p + ".mp4"
    p = p[:-4] if p.endswith(".mp4") else p
    if p.startswith("hf_"):
        return user_base + p + ".mp4"
    if re.match(r"^\d{8}_\d{6}_[0-9a-f-]{36}$", p):
        return user_base + "hf_" + p + ".mp4"
    if re.match(r"^\d{6}_[0-9a-f-]{36}$", p):
        return user_base + "hf_" + (date_prefix or "20261114_") + p + ".mp4"
    return None


def parse_text(txt, source=""):
    """Extract clip records from one Sherlock Gym file (minified bundle, videos.js or JSON)."""
    bases = VBASE.findall(txt)
    user_base = bases[0][0] if bases else CDN_USER
    date_prefix = next((b[1] for b in bases if b[1]), None)
    clips = []
    for m in OBJ.finditer(txt):
        key, p, rest = m.group(1), m.group(2), m.group(3)
        rec = {"k": _unesc(key)}
        for f, rx in FIELD.items():
            mm = rx.search(rest)
            if mm:
                rec[f] = mm.group(1)
        url = rec.get("u") or _url(p, user_base, date_prefix)
        if not url or "cloudfront" not in url and not url.startswith("http"):
            continue
        cards = [_unesc(x.strip().strip('"\'')) for x in (rec.get("c") or "").split(",") if x.strip()]
        clips.append({"url": url, "key": rec["k"], "title": _unesc(rec.get("n", "")), "topic": _unesc(rec.get("t", "")),
                      "frame": _unesc(rec.get("fr", "")), "fig": int(rec["g"]) if rec.get("g") else None,
                      "figkey": _unesc(rec.get("f", "")), "cards": cards, "source": source})
    labels = {}
    for num, lbl in FIGLBL.findall(txt):
        labels.setdefault(int(num), _unesc(lbl))
    return clips, labels


def scan(extra_dirs=None):
    t0 = time.time()
    found, labels, scanned, hits = {}, {}, 0, []
    for d in candidate_dirs(extra_dirs):
        for p in _files(d):
            scanned += 1
            try:
                txt = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if "cloudfront" not in txt and '"p"' not in txt and "p:" not in txt:
                continue
            clips, lbl = parse_text(txt, p)
            if clips:
                hits.append({"file": p, "clips": len(clips)})
                for c in clips:
                    found.setdefault(c["url"], c)
            # labels only count when they come from a file that also carries clips (avoids unrelated apps)
            if clips:
                for k, v in lbl.items():
                    labels.setdefault(k, v)
    clips = list(found.values()) + [c for c in (db.get_setting("clip_manual", []) or []) if c.get("url") not in found]
    overrides = db.get_setting("clip_overrides", {}) or {}
    for c in clips:
        text = " ".join([c.get("key", ""), c.get("title", ""), c.get("topic", ""), " ".join(c.get("cards") or [])])
        c["tags"] = c.get("tags") or tag_text(text)
        c["usable"] = not excluded(text, c.get("frame")) and bool(c.get("fig"))
        c["id"] = hashlib.md5(c["url"].encode()).hexdigest()[:10]
        c["classes"] = classes_for(c)
        o = overrides.get(c["id"])
        if o:                                   # manual corrections from the Asset Manager win
            for k in ("fig", "title", "usable", "classes", "frame"):
                if k in o:
                    c[k] = o[k]
            if "classes" in o:                 # classes chosen by hand also drive the movement tags
                extra = [t for k in o["classes"] for t in CLASSES.get(k, [])]
                c["tags"] = list(dict.fromkeys((o.get("tags") or c["tags"]) + extra))
            if "tags" in o:
                c["tags"] = o["tags"]
            c["edited"] = True
    data = {"clips": clips, "labels": {str(k): v for k, v in labels.items()}, "scanned_files": scanned, "hits": hits,
            "dirs": candidate_dirs(extra_dirs), "seconds": round(time.time() - t0, 2), "at": time.strftime("%Y-%m-%d %H:%M")}
    db.set_setting("clip_catalog", data)
    _cache.update(t=time.time(), data=data)
    return data


def catalog(refresh=False):
    if refresh:
        return scan()
    if _cache["data"] is not None:
        return _cache["data"]
    data = db.get_setting("clip_catalog", None)
    if data is None:
        data = scan()
    _cache.update(t=time.time(), data=data)
    return data


# ---------------------------------------------------------------- figures
def _gender_from(label):
    l = norm(label)
    if l.startswith("kadin") or l.startswith("woman"):
        return "f"
    if l.startswith("erkek") or l.startswith("man"):
        return "m"
    return None


def figures(lang="tr"):
    cat = catalog()
    edits = db.get_setting("figure_edits", {}) or {}
    figs = {}
    for c in cat["clips"]:
        if not c.get("fig"):
            continue
        f = figs.setdefault(c["fig"], {"id": c["fig"], "clips": [], "usable": 0, "tags": {}})
        f["clips"].append(c)
        if c["usable"]:
            f["usable"] += 1
            for t in c["tags"]:
                f["tags"][t] = f["tags"].get(t, 0) + 1
    out = []
    for n, f in sorted(figs.items()):
        label = cat["labels"].get(str(n)) or FIG_DEFAULT.get(n) or f"Figür {n}"
        e = edits.get(str(n), {})
        gender = e.get("gender") or _gender_from(label)
        if not gender:  # last resort: pronouns used by most clip titles/keys are not available; fall back to unknown
            gender = None
        # a calm, front-facing clip for the thumbnail
        thumb = next((c for c in f["clips"] if c["usable"] and "neutral" in c["tags"]), None) or \
            next((c for c in f["clips"] if c["usable"] and c.get("frame") in ("face", "upper")), None) or f["clips"][0]
        out.append({"id": n, "label": label, "name": e.get("name") or "", "gender": gender, "enabled": e.get("enabled", True),
                    "count": len(f["clips"]), "usable": f["usable"], "tags": f["tags"], "thumb": thumb["url"],
                    "coverage": round(len([t for t in ALL_NEEDED if t in f["tags"]]) / len(ALL_NEEDED), 2)})
    return out


ALL_NEEDED = ["neutral", "smile", "genuine_smile", "frown", "anger", "contempt", "surprise", "arms_crossed", "lean_in", "lean_back",
              "turn_away", "nod", "gaze_avert", "gaze_direct", "steeple", "palm_up", "shrug", "eyebrow_flash", "head_tilt", "hair_touch"]


def edit_figure(fid, data):
    edits = db.get_setting("figure_edits", {}) or {}
    e = edits.get(str(fid), {})
    for k in ("name", "gender", "enabled"):
        if k in data:
            e[k] = data[k]
    edits[str(fid)] = e
    db.set_setting("figure_edits", edits)
    return figures()


def assign(scenario, sid=""):
    """Pick the figure that plays this scenario's NPC: a user-pinned one, else same gender with the best coverage."""
    pins = db.get_setting("figure_pins", {}) or {}
    npc = scenario.get("npc", {})
    pin = pins.get(scenario.get("id", "").split("~")[0]) or pins.get(npc.get("key", ""))
    figs = [f for f in figures() if f["enabled"] and f["usable"] >= 6]
    if pin:
        f = next((x for x in figs if x["id"] == int(pin)), None)
        if f:
            return f["id"]
    g = npc.get("gender")
    pool = [f for f in figs if f["gender"] == g] or [f for f in figs if f["gender"] is None] or []
    if not pool:
        return None
    pool.sort(key=lambda f: (-f["coverage"], -f["usable"]))
    top = pool[: max(1, min(4, len(pool)))]
    h = int(hashlib.md5((scenario.get("id", "") + npc.get("name", "")).encode()).hexdigest(), 16)
    return top[h % len(top)]["id"]


def pin(scenario_key, fid):
    pins = db.get_setting("figure_pins", {}) or {}
    if fid:
        pins[scenario_key] = int(fid)
    else:
        pins.pop(scenario_key, None)
    db.set_setting("figure_pins", pins)
    return pins


def clips_for(fid):
    return [{"id": c["id"], "url": c["url"], "tags": c["tags"], "title": c["title"], "frame": c.get("frame"), "classes": c.get("classes", [])}
            for c in catalog()["clips"] if c.get("fig") == fid and c["usable"]]


def all_clips(q="", fig=None, cls=None):
    qn = norm(q)
    out = []
    for c in catalog()["clips"]:
        if fig is not None and c.get("fig") != fig:
            continue
        if cls and cls not in c.get("classes", []):
            continue
        if qn and qn not in norm(" ".join([c.get("title", ""), c.get("key", ""), " ".join(c.get("tags", []))])):
            continue
        out.append({k: c.get(k) for k in ("id", "url", "fig", "title", "key", "frame", "tags", "classes", "usable", "source", "edited")})
    return out


def edit_clip(cid, data):
    ov = db.get_setting("clip_overrides", {}) or {}
    o = ov.get(cid, {})
    for k in ("fig", "title", "usable", "classes", "tags", "frame"):
        if k in data:
            o[k] = data[k]
    ov[cid] = o
    db.set_setting("clip_overrides", ov)
    return scan()


def add_manual(items):
    """items: [{url, fig, title, tags?}] pasted by the user (e.g. new Higgsfield clips not yet in Sherlock Gym)."""
    cur = db.get_setting("clip_manual", []) or []
    have = {c["url"] for c in cur}
    for it in items:
        u = (it.get("url") or "").strip()
        if not u.startswith("http") or u in have:
            continue
        cur.append({"url": u, "key": "manual", "title": it.get("title", ""), "topic": "", "frame": it.get("frame", "upper"),
                    "fig": int(it["fig"]) if it.get("fig") else None, "cards": [], "source": "manual",
                    "tags": it.get("tags") or tag_text(it.get("title", ""))})
        have.add(u)
    db.set_setting("clip_manual", cur)
    return scan()
