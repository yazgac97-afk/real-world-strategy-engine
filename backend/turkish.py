"""Pre-speech linguistic layer for Turkish (and light English) text-to-speech.

TTS engines read raw digits, abbreviations, acronyms and stage directions badly. This module turns NPC dialogue into
text a Turkish voice can pronounce naturally, splits it into breath-sized sentences, and reports problems it could not
fix (English sentences inside Turkish dialogue, missing question marks after the question particle, very long
sentences). Nothing here changes the meaning of the line.
"""
import re

ONES = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
SCALES = [(10 ** 12, "trilyon"), (10 ** 9, "milyar"), (10 ** 6, "milyon"), (1000, "bin")]
MONTHS = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def _below_thousand(n):
    h, r = divmod(n, 100)
    t, o = divmod(r, 10)
    out = []
    if h:
        out.append("yüz" if h == 1 else ONES[h] + " yüz")
    if t:
        out.append(TENS[t])
    if o:
        out.append(ONES[o])
    return " ".join(out)


def number_words(n):
    """Integer -> Turkish words (``1250`` -> ``bin iki yüz elli``)."""
    n = int(n)
    if n == 0:
        return "sıfır"
    if n < 0:
        return "eksi " + number_words(-n)
    out = []
    for val, name in SCALES:
        q, n = divmod(n, val)
        if q:
            out.append(name if (q == 1 and name == "bin") else f"{number_words(q)} {name}")
    if n:
        out.append(_below_thousand(n))
    return " ".join(out)


ORD_SUFFIX = {"bir": "birinci", "iki": "ikinci", "üç": "üçüncü", "dört": "dördüncü", "beş": "beşinci", "altı": "altıncı",
              "yedi": "yedinci", "sekiz": "sekizinci", "dokuz": "dokuzuncu", "on": "onuncu", "yirmi": "yirminci",
              "otuz": "otuzuncu", "kırk": "kırkıncı", "elli": "ellinci", "altmış": "altmışıncı", "yetmiş": "yetmişinci",
              "seksen": "sekseninci", "doksan": "doksanıncı", "yüz": "yüzüncü", "bin": "bininci", "milyon": "milyonuncu", "milyar": "milyarıncı"}


def ordinal_words(n):
    w = number_words(n).split(" ")
    w[-1] = ORD_SUFFIX.get(w[-1], w[-1] + "inci")
    return " ".join(w)


def decimal_words(s):
    """'3,5' or '3.5' -> 'üç virgül beş' (Turkish uses the comma as decimal separator)."""
    a, b = re.split(r"[.,]", s, maxsplit=1)
    lead = len(b) - len(b.lstrip("0"))
    frac = " ".join(["sıfır"] * lead) + (" " if lead and b.lstrip("0") else "") + (number_words(int(b)) if b.lstrip("0") else "")
    return f"{number_words(int(a))} virgül {frac.strip()}"


ABBR = {r"\bvb\.": "ve benzeri", r"\bvs\.": "vesaire", r"\bDr\.": "Doktor", r"\bProf\.": "Profesör", r"\bDoç\.": "Doçent",
        r"\bSn\.": "Sayın", r"\börn\.": "örneğin", r"\bbkz\.": "bakınız", r"\byy\.": "yüzyıl", r"\bAv\.": "Avukat",
        r"\bMah\.": "Mahallesi", r"\bCad\.": "Caddesi", r"\bSok\.": "Sokağı", r"\bNo\.": "numara", r"\bvd\.": "ve diğerleri",
        r"\bAş\.": "A Ş", r"\bA\.Ş\.": "A Ş", r"\bLtd\.": "Limited", r"\bŞti\.": "Şirketi"}

# How Istanbul speakers usually say common acronyms and loanwords. Editable from Settings (setting "tts_lexicon").
LEXICON = {"BİST": "Bist", "BIST": "Bist", "VİOP": "Viyop", "VIOP": "Viyop", "SPK": "se pe ke", "TCMB": "te ce me be",
           "KAP": "kap", "CEO": "si ay o", "CFO": "si ef o", "IPO": "ay pi o", "BATNA": "batna", "KPI": "key pi ay",
           "AI": "yapay zekâ", "OK": "okey", "M&A": "em end ey", "ESG": "i es ci", "ETF": "i ti ef", "FX": "ef iks",
           "USD": "dolar", "EUR": "avro", "TRY": "Türk lirası", "TL": "lira", "NDA": "en di ey", "PDF": "pe de ef",
           "Instagram": "İnstagram", "WhatsApp": "Vatsap", "LinkedIn": "Linkedin", "e-mail": "imeyl", "email": "imeyl",
           "meeting": "miting", "deal": "dil", "feedback": "fidbek", "deadline": "dedlayn", "flat white": "flet vayt",
           "latte": "latte", "cortado": "kortado"}

QUESTION_PARTICLE = re.compile(r"\b(mı|mi|mu|mü)(yım|yim|yum|yüm|sın|sin|sun|sün|yız|yiz|yuz|yüz|sınız|siniz|sunuz|sünüz|dır|dir|dur|dür|ydı|ydi|ydu|ydü)?\b", re.I)
EN_WORDS = set("the and you are is was what this that with have for not but your about would could should really because please thanks".split())


def _apply_lexicon(text, lex):
    for k in sorted(lex, key=len, reverse=True):
        text = re.sub(r"(?<![\wÇĞİÖŞÜçğıöşü])" + re.escape(k) + r"(?![\wÇĞİÖŞÜçğıöşü])", lex[k], text)
    return text


def normalize_tr(text, lexicon=None):
    t = text or ""
    t = re.sub(r"\([^)]*\)", " ", t)                 # stage directions: (gülümser) …
    t = re.sub(r"\*[^*]+\*", " ", t)                 # *gülümser*
    for pat, rep in ABBR.items():
        t = re.sub(pat, rep, t)
    t = re.sub(r"(\d)['’](?=[a-zçğıöşü])", r"\1", t)    # 14:30'da -> 14:30da, so the spoken number takes the suffix
    # dates 21.11.2026 / 21/11/2026
    t = re.sub(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b",
               lambda m: f"{number_words(int(m[1]))} {MONTHS[int(m[2])] if 1 <= int(m[2]) <= 12 else number_words(int(m[2]))} {number_words(int(m[3]))}", t)
    # times 14:30
    t = re.sub(r"\b([01]?\d|2[0-3]):([0-5]\d)(?!\d)",
               lambda m: number_words(int(m[1])) + ("" if m[2] == "00" else " " + number_words(int(m[2]))), t)
    # percentages %5,5 / % 20
    t = re.sub(r"%\s?(\d+(?:[.,]\d+)?)", lambda m: "yüzde " + (decimal_words(m[1]) if re.search(r"[.,]", m[1]) else number_words(int(m[1]))), t)
    # currency symbols
    t = re.sub(r"([$€£₺])\s?(\d[\d.]*(?:,\d+)?)", lambda m: m[2] + " " + {"$": "dolar", "€": "avro", "£": "sterlin", "₺": "lira"}[m[1]], t)
    # ordinals: '3. tur' (digit + dot + space + lowercase letter)
    t = re.sub(r"\b(\d{1,4})\.(?=\s+[a-zçğıöşü])", lambda m: ordinal_words(int(m[1])), t)
    # thousands separators 1.250.000 -> 1250000
    t = re.sub(r"\b\d{1,3}(?:\.\d{3})+(?!\d)", lambda m: m[0].replace(".", ""), t)
    # decimals 3,5
    t = re.sub(r"\b\d+,\d+\b", lambda m: decimal_words(m[0]), t)
    # remaining integers
    t = re.sub(r"\b\d+\b", lambda m: number_words(int(m[0])) if len(m[0]) <= 15 else m[0], t)
    lex = dict(LEXICON)
    lex.update(lexicon or {})
    t = _apply_lexicon(t, lex)
    t = t.replace("…", "...").replace("—", ", ").replace("–", ", ")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def sentences(t):
    parts = re.split(r"(?<=[.!?…])\s+", t)
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        words = p.split()
        while len(words) > 28:                     # very long: break at a comma near the middle
            cut = next((i for i in range(14, len(words)) if words[i - 1].endswith(",")), 22)
            out.append(" ".join(words[:cut]))
            words = words[cut:]
        out.append(" ".join(words))
    return out


def validate(text, lang="tr"):
    """Return (fixed_sentences, warnings)."""
    warns = []
    fixed = []
    for s in sentences(text):
        core = s.rstrip(" .")
        if lang == "tr":
            last = core.split()[-3:] if core.split() else []
            if any(QUESTION_PARTICLE.fullmatch(w.strip(",;:").lower()) for w in last) and not core.endswith("?"):
                s = core + "?"                         # question particle at the end -> rising intonation
            words = re.findall(r"[a-zA-Z']+", s.lower())
            if words and sum(w in EN_WORDS for w in words) >= max(2, len(words) // 4):
                warns.append(f"İngilizce görünen cümle: “{s[:60]}”")
        fixed.append(s)
    if text and lang == "tr" and not re.search(r"[çğıöşüÇĞİÖŞÜ]", text) and len(text) > 80:
        warns.append("Metinde hiç Türkçe karakter yok; ASCII Türkçe telaffuzu bozabilir.")
    return fixed, warns


def prepare(text, lang="tr", lexicon=None):
    if lang == "tr":
        norm = normalize_tr(text, lexicon)
    else:
        norm = re.sub(r"\([^)]*\)", " ", text or "")
        norm = re.sub(r"\s+", " ", norm).strip()
    sents, warns = validate(norm, lang)
    return {"text": " ".join(sents), "sentences": sents, "warnings": warns, "original": text}


def ssml(sentences_, lang, voice, rate=0, pitch=0, hesitation_ms=350):
    """Azure SSML with prosody and short breaks for '...' hesitations."""
    from xml.sax.saxutils import escape
    body = []
    for s in sentences_:
        s = escape(s).replace("...", f'<break time="{hesitation_ms}ms"/>')
        body.append(s)
    inner = ' <break time="180ms"/> '.join(body)
    loc = "tr-TR" if lang == "tr" else "en-GB"
    return (f"<speak version='1.0' xml:lang='{loc}'><voice name='{voice}'>"
            f"<prosody rate='{rate:+d}%' pitch='{pitch:+d}%'>{inner}</prosody></voice></speak>")
