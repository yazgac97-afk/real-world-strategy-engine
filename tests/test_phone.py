"""Phone / APK access tests: LAN mode off by default, pairing required, keys and shutdown stay on the PC.
Needs a non-loopback IPv4 on this machine (the test talks to the server through it, like a phone on Wi-Fi)."""
import http.cookiejar
import json
import os
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from test_regressions import start_app, wait  # noqa: E402

RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  [{info}]"), flush=True)


def my_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("10.255.255.255", 1))
    ip = s.getsockname()[0]
    s.close()
    return ip


def req(opener, url, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with opener.open(r, timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def main():
    ip = my_ip()
    noproxy = urllib.request.ProxyHandler({})
    plain = urllib.request.build_opener(noproxy)
    tmp = tempfile.mkdtemp(prefix="rwse_phone_")

    # 1) default: not reachable from the network at all
    p = start_app(8791, tmp, None, 1)
    try:
        wait(8791)
        st, _ = req(plain, f"http://{ip}:8791/api/status")
        check("Default start does not listen on the network", st == 0, st)
    finally:
        p.terminate(); p.wait()

    # 2) LAN mode
    p = start_app(8792, tmp, None, 1, {"RWSE_LAN": "1"})
    try:
        wait(8792)
        code = json.load(open(os.path.join(tmp, "phone_pairing.json")))["code"]
        base = f"http://{ip}:8792"
        st, body = req(plain, base + "/api/status")
        check("LAN: unpaired API request is refused (401)", st == 401 and "pairing" in body, st)
        st, _ = req(plain, base + "/pair?code=000000")
        check("LAN: wrong code refused", st == 401, st)
        jar = http.cookiejar.CookieJar()
        ph = urllib.request.build_opener(noproxy, urllib.request.HTTPCookieProcessor(jar))
        st, body = req(ph, base + f"/pair?code={code}")
        check("LAN: right code pairs (cookie set, app page served)", st == 200 and "<title>Real World Strategy Engine" in body and len(jar) == 1, st)
        st, _ = req(ph, base + "/api/status")
        check("LAN: paired phone can use the API", st == 200, st)
        st, body = req(ph, base + "/api/session/start", "POST", {"scenario_id": "I2_kadikoy_book", "lang": "tr"})
        check("LAN: paired phone can start a scene", st == 200 and '"active"' in body, st)
        st, _ = req(ph, base + "/api/config", "POST", {"api_key": "sk-ant-should-not-pass"})
        check("LAN: phone cannot set API keys", st == 403, st)
        st, _ = req(ph, base + "/api/shutdown", "POST", {})
        check("LAN: phone cannot shut the server down", st == 403, st)
        st, _ = req(ph, base + "/api/phone")
        check("LAN: phone cannot read the pairing code", st == 403, st)
        st, body = req(plain, "http://127.0.0.1:8792/api/phone")
        check("LAN: this computer sees address and code", st == 200 and code in body, body[:120])
        st, _ = req(plain, "http://127.0.0.1:8792/api/phone/reset", "POST", {})
        st2, _ = req(ph, base + "/api/status")
        check("LAN: resetting the code un-pairs the phone", st == 200 and st2 == 401, (st, st2))
        for i in range(8):
            req(plain, base + f"/pair?code=99999{i}")
        new = json.load(open(os.path.join(tmp, "phone_pairing.json")))["code"]
        st, _ = req(plain, base + f"/pair?code={new}")
        check("LAN: 8 wrong codes lock pairing for 5 minutes", st == 429, st)
    finally:
        p.terminate(); p.wait()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)


if __name__ == "__main__":
    main()
