"""Phone / APK access over the home Wi-Fi.

Off by default: the server only listens on 127.0.0.1. With RWSE_LAN=1 (Baslat_Telefon.bat) it also listens on the
local network, and every request that does NOT come from this computer must carry a pairing cookie. The cookie is
obtained once by opening  http://<pc-ip>:<port>/pair?code=<6-digit code>  (the APK does this for you).

What a paired phone can NOT do: shut the server down, read or change API keys. Keys never leave this computer.
"""
import ipaddress
import json
import os
import secrets
import socket
import threading
import time

import db

ENABLED = os.environ.get("RWSE_LAN", "").strip() in ("1", "true", "yes", "on")
_PATH = os.path.join(db.DATA_DIR, "phone_pairing.json")
_LOCK = threading.Lock()
_FAILS = {"n": 0, "until": 0.0}
COOKIE = "rwse_pair"


def _load():
    try:
        with open(_PATH, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("code") and d.get("token"):
            return d
    except Exception:
        pass
    d = {"code": f"{secrets.randbelow(10**6):06d}", "token": secrets.token_urlsafe(32), "created": time.time()}
    os.makedirs(os.path.dirname(_PATH), exist_ok=True)
    with open(_PATH, "w", encoding="utf-8") as f:
        json.dump(d, f)
    return d


def creds():
    with _LOCK:
        return _load()


def reset():
    """New code + token: every previously paired phone has to pair again."""
    with _LOCK:
        try:
            os.remove(_PATH)
        except FileNotFoundError:
            pass
        return _load()


def bind_host():
    return "0.0.0.0" if ENABLED else "127.0.0.1"


def is_local(addr):
    try:
        return ipaddress.ip_address(addr.split("%")[0]).is_loopback
    except ValueError:
        return False


def lan_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))          # no packet is sent; only picks the outgoing interface
        ips.append(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith("127."):
                ips.append(ip)
    except Exception:
        pass
    return [ip for ip in ips if ipaddress.ip_address(ip).is_private]


def cookie_ok(cookie_header):
    if not cookie_header:
        return False
    tok = creds()["token"]
    for part in cookie_header.split(";"):
        k, _, v = part.strip().partition("=")
        if k == COOKIE and secrets.compare_digest(v, tok):
            return True
    return False


def try_pair(code):
    """Returns the token on success, None on a wrong code. Locks for 5 minutes after 8 wrong codes."""
    now = time.time()
    if _FAILS["until"] > now:
        raise PermissionError("Çok fazla hatalı deneme; 5 dakika sonra tekrar dene.")
    c = creds()
    if code and secrets.compare_digest(str(code).strip(), c["code"]):
        _FAILS["n"] = 0
        return c["token"]
    _FAILS["n"] += 1
    if _FAILS["n"] >= 8:
        _FAILS["n"] = 0
        _FAILS["until"] = now + 300
    return None


def info(port):
    c = creds() if ENABLED else None
    return {"enabled": ENABLED, "port": port, "addresses": [f"http://{ip}:{port}" for ip in lan_ips()] if ENABLED else [],
            "code": c["code"] if c else None}


REMOTE_BLOCKED = {("POST", "/api/shutdown"), ("GET", "/api/logs"), ("POST", "/api/logs/clear"), ("GET", "/api/phone"),
                  ("POST", "/api/phone/reset"), ("POST", "/api/scene-videos")}
KEY_FIELDS = ("api_key", "anthropic_key", "azure_key", "elevenlabs_key", "openai_key", "google_key")

PAIR_PAGE = """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Eşleştirme</title><body style="background:#0b0b0c;color:#ece6da;font:16px system-ui;padding:28px;max-width:520px;margin:auto">
<h2 style="font-weight:500">Real World Strategy Engine</h2><p>{msg}</p>
<form action="/pair" method="get"><input name="code" inputmode="numeric" maxlength="6" placeholder="6 haneli kod"
style="font-size:22px;padding:10px;width:180px;background:#141416;color:#ece6da;border:1px solid #444;border-radius:6px">
<button style="font-size:18px;padding:10px 18px;margin-left:8px;background:#b89a5e;border:0;border-radius:6px">Eşleştir</button></form>
<p style="color:#8d877c;font-size:13px">Kod, bilgisayardaki siyah pencerede ve Ayarlar › Telefon / APK kartında yazar.</p></body></html>"""
