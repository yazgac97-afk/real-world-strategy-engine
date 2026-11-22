"""Anthropic Messages API via urllib (no SDK needed). Falls back gracefully when no key is configured."""
import json
import os
import re
import urllib.error
import urllib.request

# RWSE_HOME: the folder holding .env and books/ (the desktop app sets it to %LOCALAPPDATA%\\StratejiMotoru)
ROOT = os.environ.get("RWSE_HOME") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


SYSTEM_KEY = os.environ.get("ANTHROPIC_API_KEY")   # a key set in Windows environment variables (may be stale)
STATE = {"source": "system" if SYSTEM_KEY else None, "auth_ok": None, "auth_error": None,
         "last_ok": None, "last_err": None, "last_err_kind": None, "last_err_at": None, "last_latency_ms": None, "calls": 0, "fails": 0}


def classify(err):
    """Map an exception from an AI call to (kind, Turkish explanation) so the UI can show the real cause."""
    m = str(err)
    if "API anahtarı geçersiz" in m or "HTTP 401" in m or "HTTP 403" in m:
        return "auth", "API anahtarı reddedildi (401/403). Ayarlar'dan geçerli bir Anthropic API anahtarı yapıştır."
    if "not set" in m:
        return "no_key", "API anahtarı girilmemiş. AI'sız devam etmek için etiketli çevrimdışı seçeneği kullanabilirsin."
    if "HTTP 404" in m or "not_found" in m or ("model" in m.lower() and "HTTP 400" in m):
        return "model", f"Model bulunamadı ya da bu parametrelerle kullanılamıyor ({model()}). Ayarlar'dan model adını kontrol et."
    if "HTTP 429" in m:
        return "rate", "Anthropic istek sınırına takıldın (429). Bir dakika sonra tekrar dene."
    if "HTTP 529" in m or "HTTP 5" in m or "overloaded" in m:
        return "overloaded", "Anthropic tarafı şu an yoğun ya da hata verdi (5xx). Biraz sonra tekrar dene."
    if "TRUNCATED" in m:
        return "truncated", "Model cevabı yarıda kesildi (max_tokens). Tekrar denemek genellikle çözer."
    if "JSON" in m or "Expecting" in m or "json" in m:
        return "json", "Model geçerli JSON döndürmedi; tekrar dene."
    if "URLError" in m or "timed out" in m or "Connection" in m or "getaddrinfo" in m or "SSL" in m:
        return "network", "Anthropic sunucusuna bağlanılamadı (internet, proxy ya da SSL). Bağlantını kontrol et."
    return "other", m[:300]


def clean_key(k):
    """Pasted keys often carry spaces, quotes, line breaks, zero-width characters or a 'ANTHROPIC_API_KEY=' prefix."""
    k = (k or "").strip()
    if "=" in k and k.split("=", 1)[0].strip().upper() in ("ANTHROPIC_API_KEY", "API_KEY", "X-API-KEY"):
        k = k.split("=", 1)[1]
    k = re.sub(r"[\s\u200b\u200c\u200d\ufeff\u00a0\"'`]", "", k)
    return k


def load_env():
    """The key saved in this app's .env wins over a Windows environment variable, so pasting a new key always takes effect."""
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8-sig"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k == "ANTHROPIC_API_KEY":
                    v = clean_key(v)
                    if v:
                        os.environ[k] = v
                        STATE["source"] = "app"
                elif k == "ANTHROPIC_MODEL" and v:
                    os.environ[k] = v
                else:
                    os.environ.setdefault(k, v)


load_env()


def set_key(k):
    k = clean_key(k)
    os.environ["ANTHROPIC_API_KEY"] = k
    STATE.update(source="app", auth_ok=None, auth_error=None)
    return k


def key_hint():
    k = os.environ.get("ANTHROPIC_API_KEY") or ""
    if not k:
        return ""
    return (k[:10] + "…" + k[-4:]) if len(k) > 16 else "…" + k[-4:]


def key_info():
    k = os.environ.get("ANTHROPIC_API_KEY") or ""
    return {"has_key": bool(k), "source": STATE["source"], "hint": key_hint(), "auth_ok": STATE["auth_ok"],
            "auth_error": STATE["auth_error"], "looks_valid": k.startswith("sk-ant-"),
            "system_key_present": bool(SYSTEM_KEY), "system_key_hint": ("…" + SYSTEM_KEY[-4:]) if SYSTEM_KEY else ""}


def model():
    return os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")


def available():
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


class LLMError(Exception):
    pass


LOG_DIR = os.path.join(os.environ.get("RWSE_DATA") or os.path.join(ROOT, "data"), "logs")


def log_error(where, err):
    import time as _t
    STATE["fails"] += 1
    STATE.update(last_err=f"{where}: {str(err)[:400]}", last_err_kind=classify(err)[0], last_err_at=_t.strftime("%Y-%m-%d %H:%M:%S"))
    _log_file(where, err)


def _log_file(where, err):
    """Append to data/logs/errors.log so problems on the user's PC can be read in Settings and sent to support."""
    import datetime
    import traceback
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(os.path.join(LOG_DIR, "errors.log"), "a", encoding="utf-8") as f:
            tb = "".join(traceback.format_exception(type(err), err, err.__traceback__)) if err.__traceback__ else str(err)
            f.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {where} | model={model()}\n{tb.strip()}\n\n")
    except Exception:
        pass


def recent_errors(n=30):
    p = os.path.join(LOG_DIR, "errors.log")
    if not os.path.exists(p):
        return ""
    txt = open(p, encoding="utf-8", errors="replace").read()
    blocks = [b for b in txt.split("\n\n") if b.strip()]
    return "\n\n".join(blocks[-n:])


def _wants_sampling(m):
    # Claude Sonnet 5 / 5.5 and newer reject temperature/top_p/top_k with HTTP 400; only legacy 3.x / 4.x models get it.
    return bool(re.match(r"claude-(3|3-5|3-7|instant)|claude-(sonnet|opus|haiku)-4(-[0-5])?(-\d{8})?$", m or ""))


def complete(system, messages, max_tokens=1500, temperature=None):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise LLMError("ANTHROPIC_API_KEY not set")
    payload = {"model": model(), "max_tokens": max_tokens, "system": system, "messages": messages}
    if temperature is not None and _wants_sampling(model()) and os.environ.get("RWSE_SEND_TEMPERATURE") == "1":
        payload["temperature"] = temperature
    body = json.dumps(payload).encode()
    base = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
    import time as _t
    t0 = _t.time()
    STATE["calls"] += 1
    req = urllib.request.Request(base + "/v1/messages", data=body, method="POST", headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.loads(r.read())
        STATE.update(auth_ok=True, auth_error=None, last_ok=_t.strftime("%Y-%m-%d %H:%M:%S"), last_latency_ms=int((_t.time() - t0) * 1000))
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors='ignore')[:400]
        if e.code in (401, 403):
            src = "bu uygulamaya yapıştırdığın anahtar" if STATE["source"] == "app" else "Windows ortam değişkenindeki ANTHROPIC_API_KEY"
            msg = (f"API anahtarı geçersiz (HTTP {e.code}). Kullanılan anahtar: {key_hint() or '—'} ({src}). "
                   "console.anthropic.com → API Keys'ten yeni bir anahtar oluştur (sk-ant-api03-… ile başlar), "
                   "Ayarlar'a ya da AI Senaryo Atölyesi'ndeki kutuya yapıştırıp Kaydet'e bas. | " + raw[:160])
            STATE.update(auth_ok=False, auth_error=msg)
            err = LLMError(msg)
        else:
            err = LLMError(f"HTTP {e.code}: {raw}")
        log_error("llm", err)
        raise err
    except Exception as e:  # network
        err = LLMError(f"{type(e).__name__}: {e}")
        log_error("llm", err)
        raise err
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    if data.get("stop_reason") == "max_tokens":
        raise LLMError("TRUNCATED:" + text)
    return text


def _parse_json(txt):
    txt = re.sub(r"^```(?:json)?|```$", "", txt.strip(), flags=re.M).strip()
    start = txt.find("{")
    if start < 0:
        raise LLMError("No JSON in model response")
    body = txt[start:]
    for candidate in (body, body[: body.rfind("}") + 1]):
        try:
            return json.loads(candidate)
        except Exception:
            pass
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", candidate))
        except Exception:
            pass
    raise LLMError("Model returned invalid JSON")


def complete_json(system, messages, max_tokens=1800, temperature=None):
    sys_j = system + "\n\nRespond with ONE valid JSON object only. No markdown fences, no prose outside JSON. Be concise."
    try:
        return _parse_json(complete(sys_j, messages, max_tokens, temperature))
    except LLMError as e:
        if not (str(e).startswith("TRUNCATED") or "JSON" in str(e)):
            raise
    # one retry: more room, stricter brevity
    retry_sys = sys_j + " Your previous answer was cut off or malformed: keep every text field short (max 2 sentences)."
    return _parse_json(complete(retry_sys, messages, min(16000, max_tokens * 2)))
