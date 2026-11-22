"""Server-side text-to-speech providers for natural Turkish NPC voices.

Providers (each needs the user's own credentials, stored only in the local .env):
  azure       Azure AI Speech REST  POST https://{region}.tts.speech.microsoft.com/cognitiveservices/v1  (SSML)
  elevenlabs  ElevenLabs            POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}
  openai      OpenAI Audio API      POST https://api.openai.com/v1/audio/speech  (gpt-4o-mini-tts; deprecated 2027-01-06)
  google      Google Cloud TTS      POST https://texttospeech.googleapis.com/v1/text:synthesize
The browser provider (Edge/Chrome speechSynthesis, incl. Edge's "Online (Natural)" voices) runs in the frontend.
Audio is cached on disk by a hash of (provider, voice, style, rate, text) so repeated lines play instantly.
"""
import base64
import hashlib
import json
import os
import time
import urllib.error
import urllib.request

import db
import turkish

ROOT = os.environ.get("RWSE_HOME") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CACHE = os.path.join(os.environ.get("RWSE_DATA") or os.path.join(ROOT, "data"), "media", "tts_cache")

ENV_KEYS = {"azure": ["AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION"], "elevenlabs": ["ELEVENLABS_API_KEY"],
            "openai": ["OPENAI_API_KEY"], "google": ["GOOGLE_TTS_API_KEY"]}

# Default voices. Azure tr-TR neural voices EmelNeural (female) and AhmetNeural (male) are listed in Microsoft's
# language-support documentation. ElevenLabs and Google voices are chosen by the user (IDs differ per account).
DEFAULT_VOICES = {
    "azure": {"f": "tr-TR-EmelNeural", "m": "tr-TR-AhmetNeural", "f_en": "en-GB-SoniaNeural", "m_en": "en-GB-RyanNeural"},
    "openai": {"f": "coral", "m": "ash", "f_en": "coral", "m_en": "ash"},
    "elevenlabs": {"f": "", "m": "", "f_en": "", "m_en": ""},
    "google": {"f": "", "m": "", "f_en": "", "m_en": ""},
}
STYLE_PROSODY = {  # Azure tr-TR voices have no documented speaking styles, so styles map to rate/pitch only.
    "calm": (-4, -2), "warm": (-2, 1), "professional": (0, 0), "confident": (2, -1), "reserved": (-6, -3), "curious": (2, 3),
    "playful": (4, 4), "serious": (-3, -4), "assertive": (3, -2), "hesitant": (-8, 0), "irritated": (5, -3), "soft": (-6, 1),
}
STYLE_INSTR_TR = {
    "calm": "sakin ve yumuşak", "warm": "sıcak ve samimi", "professional": "profesyonel ve net", "confident": "kendinden emin",
    "reserved": "mesafeli ve ölçülü", "curious": "meraklı", "playful": "hafif şakacı", "serious": "ciddi", "assertive": "kararlı",
    "hesitant": "biraz tereddütlü, doğal duraksamalarla", "irritated": "hafif sinirli ama kontrollü", "soft": "alçak sesle, yumuşak",
}
STATE = {"last_ok": None, "last_err": None, "last_latency_ms": None}


def configured():
    out = {}
    for p, keys in ENV_KEYS.items():
        out[p] = all(os.environ.get(k) for k in keys)
    out["browser"] = True
    return out


def settings():
    s = db.get_setting("tts", None) or {}
    s.setdefault("provider", "browser")
    s.setdefault("voices", {})
    s.setdefault("rate", 0)
    s.setdefault("model_elevenlabs", "eleven_multilingual_v2")
    s.setdefault("model_openai", "gpt-4o-mini-tts")
    return s


def save_settings(b):
    s = settings()
    for k in ("provider", "rate", "model_elevenlabs", "model_openai", "google_voice"):
        if k in b:
            s[k] = b[k]
    if isinstance(b.get("voices"), dict):
        for prov, v in b["voices"].items():
            s["voices"].setdefault(prov, {}).update({k: x for k, x in v.items() if isinstance(x, str)})
    db.set_setting("tts", s)
    return s


def voice_for(provider, gender, lang):
    key = (gender or "f") + ("" if lang == "tr" else "_en")
    s = settings()
    return (s["voices"].get(provider, {}) or {}).get(key) or DEFAULT_VOICES.get(provider, {}).get(key, "")


def _post(url, body, headers, raw=True, timeout=60):
    req = urllib.request.Request(url, data=body, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            return data if raw else json.loads(data)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='ignore')[:300]}")


def synth(text, provider=None, gender="f", lang="tr", style="calm", rate=None, voice=None):
    """Returns (mp3_bytes, meta). Raises RuntimeError with the provider's message on failure."""
    s = settings()
    provider = provider or s["provider"]
    if provider == "browser":
        raise RuntimeError("browser provider runs in the frontend")
    if not configured().get(provider):
        raise RuntimeError(f"{provider} için anahtar girilmemiş (Ayarlar → Ses).")
    prep = turkish.prepare(text, lang, db.get_setting("tts_lexicon", {}) or {})
    voice = voice or voice_for(provider, gender, lang)
    rate = s.get("rate", 0) if rate is None else rate
    h = hashlib.sha1(json.dumps([provider, voice, style, rate, prep["text"], s.get("model_elevenlabs"), s.get("model_openai")]).encode()).hexdigest()
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, h + ".mp3")
    meta = {"provider": provider, "voice": voice, "text": prep["text"], "warnings": prep["warnings"], "cached": False}
    if os.path.exists(path):
        meta["cached"] = True
        return open(path, "rb").read(), meta
    t0 = time.time()
    try:
        if provider == "azure":
            r_adj, p_adj = STYLE_PROSODY.get(style, (0, 0))
            body = turkish.ssml(prep["sentences"], lang, voice or "tr-TR-EmelNeural", int(rate) + r_adj, p_adj).encode("utf-8")
            region = os.environ["AZURE_SPEECH_REGION"].strip()
            audio = _post(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", body, {
                "Ocp-Apim-Subscription-Key": os.environ["AZURE_SPEECH_KEY"].strip(), "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3", "User-Agent": "RealWorldStrategyEngine"})
        elif provider == "elevenlabs":
            if not voice:
                raise RuntimeError("ElevenLabs için ses kimliği (voice_id) gir: Ayarlar → Ses.")
            model = s.get("model_elevenlabs") or "eleven_multilingual_v2"
            payload = {"text": prep["text"], "model_id": model}
            if model != "eleven_multilingual_v2":      # docs: language_code is not supported for multilingual_v2
                payload["language_code"] = "tr" if lang == "tr" else "en"
            audio = _post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
                          json.dumps(payload).encode(), {"xi-api-key": os.environ["ELEVENLABS_API_KEY"].strip(), "Content-Type": "application/json"})
        elif provider == "openai":
            instr = (f"Doğal, eğitimli bir İstanbul Türkçesiyle konuş; {STYLE_INSTR_TR.get(style, 'doğal')} bir tonla. Kelimeleri doğru vurgula, "
                     "soru cümlelerinde sesi doğal yükselt." if lang == "tr" else f"Speak naturally in a {style} tone.")
            audio = _post("https://api.openai.com/v1/audio/speech", json.dumps({
                "model": s.get("model_openai") or "gpt-4o-mini-tts", "input": prep["text"], "voice": voice or "coral",
                "instructions": instr, "response_format": "mp3"}).encode(),
                {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"].strip(), "Content-Type": "application/json"})
        elif provider == "google":
            v = {"languageCode": "tr-TR" if lang == "tr" else "en-GB", "ssmlGender": "FEMALE" if gender == "f" else "MALE"}
            if voice:
                v["name"] = voice
            r_adj, _ = STYLE_PROSODY.get(style, (0, 0))
            res = _post("https://texttospeech.googleapis.com/v1/text:synthesize", json.dumps({
                "input": {"text": prep["text"]}, "voice": v,
                "audioConfig": {"audioEncoding": "MP3", "speakingRate": round(1 + (int(rate) + r_adj) / 100, 2)}}).encode(),
                {"X-Goog-Api-Key": os.environ["GOOGLE_TTS_API_KEY"].strip(), "Content-Type": "application/json"}, raw=False)
            audio = base64.b64decode(res["audioContent"])
        else:
            raise RuntimeError(f"bilinmeyen sağlayıcı: {provider}")
    except Exception as e:
        STATE["last_err"] = f"{provider}: {str(e)[:300]}"
        raise
    STATE["last_ok"] = time.strftime("%Y-%m-%d %H:%M:%S")
    STATE["last_latency_ms"] = int((time.time() - t0) * 1000)
    meta["latency_ms"] = STATE["last_latency_ms"]
    with open(path, "wb") as f:
        f.write(audio)
    return audio, meta


TEST_SCRIPT_TR = ("Merhaba, ben Defne. Bu sabah Moda'da kahve kuyruğunda yirmi dakika bekledim, inanabiliyor musun? "
                  "Aslında acelem yoktu... ama toplantı on dört otuzda. Sence yüzde beş virgül beş iskonto makul mü, "
                  "yoksa biraz daha mı pazarlık etmeliyiz? Neyse, Instagram'dan yaz bana, konuşuruz.")
