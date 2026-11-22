"""End-to-end regression tests for the failures seen in earlier versions.

Run:  python tests/test_regressions.py
They start a mock Anthropic server (behaves like Claude Sonnet 5.5: rejects `temperature`, answers 401 for the key
"sk-bad") and real copies of the app server on free ports with a throw-away data folder. A mock proves the app's own
code paths; it does NOT prove the real Anthropic / TTS services work on your PC (use the Diagnostics screen for that).
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "backend"))
RESULTS = []


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def http(port, method, path, body=None, raw=False, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = r.read()
        return out if raw else json.loads(out)


def wait(port, path="/api/status", secs=20):
    t0 = time.time()
    while time.time() - t0 < secs:
        try:
            return http(port, "GET", path, timeout=2)
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"server on {port} did not start")


def check(name, cond, info=""):
    RESULTS.append((name, bool(cond), info))
    print(("PASS " if cond else "FAIL ") + name + (f"  — {info}" if info and not cond else ""))


def start_app(port, data, key, mock_port, extra=None):
    env = dict(os.environ, RWSE_PORT=str(port), RWSE_DATA=data, RWSE_NO_BROWSER="1", ANTHROPIC_BASE_URL=f"http://127.0.0.1:{mock_port}",
               PYTHONIOENCODING="utf-8")
    env.pop("ANTHROPIC_API_KEY", None)
    if key:
        env["ANTHROPIC_API_KEY"] = key
    env.update(extra or {})
    return subprocess.Popen([sys.executable, os.path.join(ROOT, "backend", "server.py")], env=env, cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def main():
    import turkish
    import clips
    tmp = tempfile.mkdtemp(prefix="rwse_test_")
    envfile = os.path.join(ROOT, ".env")
    env_backup = open(envfile).read() if os.path.exists(envfile) else None
    if env_backup is not None:
        os.rename(envfile, envfile + ".testbak")
    mock_port = free_port()
    mock = subprocess.Popen([sys.executable, os.path.join(HERE, "mock_anthropic.py")], env=dict(os.environ, MOCK_PORT=str(mock_port)),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    procs = [mock]
    try:
        # ---------- pure units
        p = turkish.prepare("Toplantı 14:30'da, %5,5 iskonto ve 1.250.000 TL. Gelir misin")
        check("TR normalize: time/percent/thousands/question mark", "on dört otuz" in p["text"] and "yüzde beş virgül beş" in p["text"]
              and "bir milyon iki yüz elli bin lira" in p["text"] and p["text"].endswith("?"), p["text"])
        check("TR normalize: ordinal and date", turkish.prepare("3. tur 21.11.2026 günü")["text"].startswith("üçüncü tur yirmi bir Kasım"))
        bundle = ('var V="https://d8j0ntlcm91z4.cloudfront.net/user_X/hf_20261114_";const C=[{k:"a",p:"043841_7cf6543c-6997-4025-b00b-ea91838156d3",'
                  'f:"w10",g:10,fr:"upper",c:["x"],n:"Kollar\\u0131n\\u0131 kavu\\u015Fturma",t:"K"}];const F={10:"Kad\\u0131n \\xB7 ye\\u015Fil blazer"};')
        cl, lb = clips.parse_text(bundle)
        check("Clip catalogue parser (minified bundle)", len(cl) == 1 and cl[0]["fig"] == 10 and cl[0]["title"] == "Kollarını kavuşturma"
              and cl[0]["url"].endswith("hf_20261114_043841_7cf6543c-6997-4025-b00b-ea91838156d3.mp4") and lb.get(10, "").startswith("Kadın"), str(cl)[:200])
        check("Clip tagging", "arms_crossed" in clips.tag_text("Kollarını kavuşturma") and "CROSSING_ARMS" in clips.classes_for({"tags": ["arms_crossed"]}))

        # ---------- app with a valid key
        port = free_port()
        data = os.path.join(tmp, "d1")
        procs.append(start_app(port, data, "sk-ant-good", mock_port))
        st = wait(port)
        check("Correct version is running", st["version"].startswith("6."), st["version"])
        time.sleep(1.5)
        g = http(port, "POST", "/api/scenarios/generate", {"category": "I", "difficulty": 3, "lang": "tr"})
        check("TEST 1 AI scenario generation (no temperature sent)", not g.get("failed") and g.get("mode") == "llm", json.dumps(g)[:200])
        c = http(port, "POST", "/api/scenarios/compose", {"text": "Kadıköy'de kafede kitap okuyan zeki bir kadınla tanışmak istiyorum, mesafeli olsun.", "lang": "tr"})
        check("TEST 2 scenario from own description (plan + build)", not c.get("failed") and c.get("plan", {}).get("cast_id") == "hf_e4495554"
              and c.get("cast_id") == "hf_e4495554", json.dumps(c)[:300])
        s = http(port, "POST", "/api/session/start", {"scenario_id": "D1_yesbut", "lang": "tr"})
        fig0 = s["scenario"].get("figure")
        for i in range(20):
            s = http(port, "POST", f"/api/session/{s['id']}/turn", {"move": "free_speech", "tone": "warm", "text": f"Soru {i}: ne okuyorsun?"})
            if s["status"] != "active":
                break
        modes = {n.get("mode") for n in s["tree"]}
        check("TEST 10 twenty dialogue turns via AI path", len([t for t in s["transcript"] if t["role"] == "npc"]) >= 21 and modes == {"llm"},
              f"{len(s['transcript'])} lines, modes={modes}, status={s['status']}")
        check("TEST 11 visual identity stays the same figure", s["scenario"].get("figure") == fig0)
        check("Voice style travels with each NPC line", s["transcript"][-1].get("style") in ("reserved", "calm", "warm", "hesitant", "irritated", "playful", "curious"))
        a = http(port, "POST", "/api/session/start", {"scenario_id": "G1_block", "lang": "tr"})
        for _ in range(4):
            a = http(port, "POST", f"/api/session/{a['id']}/autoplay", {})
        check("TEST 12 cinematic autoplay (AI plays the player side)", sum(1 for t in a["transcript"] if t.get("auto")) >= 3)
        e = http(port, "POST", f"/api/session/{a['id']}/end", {})
        secs = [x["key"] for x in e["analysis"]["sections"]]
        check("TEST 15/16 business scenario ends with source-grounded 17-part analysis", len(secs) >= 16 and "observations" in secs and "exercises" in secs, str(secs))
        prep = http(port, "POST", "/api/tts/prepare", {"text": "Saat 09:00'da %20 indirim mi", "lang": "tr"})
        check("Pre-speech layer endpoint", prep["text"].startswith("Saat dokuzda yüzde yirmi indirim mi") and prep["text"].endswith("?"), prep["text"])
        # ---------- v6: generation job with real stages
        def job(payload):
            jid = http(port, "POST", "/api/gen/start", payload)["id"]
            for _ in range(200):
                j = http(port, "GET", f"/api/gen/job/{jid}")
                if j["done"]:
                    return j
                time.sleep(0.15)
            return j
        j = job({"mode": "compose", "text": "Karaköy'de bir sergi açılışında tanışma, mesafeli olsun.", "lang": "tr"})
        seen = [x["stage"] for x in j["log"]]
        check("v6 GEN JOB runs through real stages and produces a playable scenario", j.get("result", {}).get("id") and "writing" in seen and "casting" in seen and seen[-1] == "ready", str(seen))
        st_ = http(port, "POST", "/api/session/start", {"scenario_id": j["result"]["id"], "lang": "tr"})
        check("v6 generated scenario starts in the simulation", st_.get("status") == "active" and st_["transcript"], st_.get("status"))
        j2 = job({"mode": "suggestion", "lang": "tr", "suggestion": {"title": "Kitapçıda", "premise": "Kadıköy'de bir sahafta aynı kitaba uzanıyorsunuz.", "category": "I"}})
        check("v6 GEN JOB from an AI suggestion", bool(j2.get("result", {}).get("id")), json.dumps(j2)[:200])
        b0 = http(port, "POST", "/api/session/start", {"scenario_id": "C1_fee", "lang": "tr"})
        for txt in ("Merhaba, ücreti konuşalım.", "Bu rakam piyasanın üstünde.", "Peki referanslarınız?"):
            b0 = http(port, "POST", f"/api/session/{b0['id']}/turn", {"move": "free_speech", "tone": "calm", "text": txt})
        br = http(port, "POST", f"/api/session/{b0['id']}/branch", {"turn": 2})
        check("v6 BRANCH returns to just before decision 2 (1 player turn kept, original untouched)", br["id"] != b0["id"] and len([t for t in br["transcript"] if t["role"] == "player"]) == 1
              and len(http(port, "GET", f"/api/session/{b0['id']}")["tree"]) == 3, f"{len(br['transcript'])} lines")
        br2 = http(port, "POST", f"/api/session/{br['id']}/turn", {"move": "ask_question", "tone": "calm", "text": "Neye göre fiyatlıyorsunuz?"})
        check("v6 branch is playable", br2["status"] == "active" and len(br2["tree"]) == 2)
        ds = http(port, "GET", f"/api/session/{b0['id']}/dossier?lang=tr")
        check("v6 DOSSIER separates observed behaviour from inferred motivations", ds["identity"]["name"] and len(ds["observed"]) >= 1 and ds["motivations"] and "estimate" in ds["motivations"][0], str(list(ds)))
        pr = http(port, "GET", "/api/practice/anchoring?lang=tr")
        check("v6 PRACTISE THIS CONCEPT gives a scenario or a generation brief", bool(pr.get("scenario_id") or pr.get("brief")), str(pr))
        ch = http(port, "GET", "/api/characters")
        check("v6 CHARACTER LIBRARY lists characters", len(ch["characters"]) >= 8, str(len(ch["characters"])))
        d = http(port, "GET", "/api/diagnostics")
        check("Diagnostics lists version, AI status and masked key", d["version"] and d["ai"]["hint"] and "sk-ant-good" not in json.dumps(d), d["ai"].get("hint"))

        # ---------- persistence across restart
        sessions_before = http(port, "GET", "/api/sessions")
        procs[-1].terminate(); procs[-1].wait(5)
        procs.append(start_app(port, data, "sk-ant-good", mock_port))
        wait(port)
        sessions_after = http(port, "GET", "/api/sessions")
        n_before = len(sessions_before if isinstance(sessions_before, list) else sessions_before.get("sessions", []))
        n_after = len(sessions_after if isinstance(sessions_after, list) else sessions_after.get("sessions", []))
        check("TEST 17 restart keeps saved data", n_after == n_before and n_after > 0, f"{n_before} -> {n_after}")

        # ---------- a newer copy takes the port over from an older one
        port_b_proc = start_app(port, os.path.join(tmp, "d2"), "sk-ant-good", mock_port)
        procs.append(port_b_proc)
        time.sleep(6)
        st2 = wait(port)
        check("TEST 19 new start replaces the running copy on the same port", st2.get("port") == port and port_b_proc.poll() is None)

        # ---------- invalid key: real cause, no silent template
        port3 = free_port()
        procs.append(start_app(port3, os.path.join(tmp, "d3"), "sk-bad", mock_port))
        wait(port3)
        time.sleep(1.5)
        f = http(port3, "POST", "/api/scenarios/generate", {"category": "C", "difficulty": 3, "lang": "tr"})
        check("TEST 18 failed request shows the real cause (auth), no silent fallback", f.get("failed") and f.get("kind") == "auth" and "id" not in f, json.dumps(f)[:200])
        d3 = http(port3, "GET", "/api/diagnostics")
        check("Diagnostics records last error kind", d3["ai"]["last_err_kind"] == "auth" and d3["ai"]["auth_ok"] is False)
        jid = http(port3, "POST", "/api/gen/start", {"mode": "compose", "text": "Bir kafede tanışma", "lang": "tr"})["id"]
        for _ in range(200):
            jj = http(port3, "GET", f"/api/gen/job/{jid}")
            if jj["done"]:
                break
            time.sleep(0.15)
        check("v6 GEN JOB failure carries the real cause and no scenario", jj.get("fail", {}).get("kind") == "auth" and not jj.get("result"), json.dumps(jj)[:240])
        o = http(port3, "POST", "/api/scenarios/generate", {"category": "C", "difficulty": 3, "lang": "tr", "offline": True})
        check("Explicit offline template is labelled", o.get("mode") == "offline" and "Çevrimdışı" in json.dumps(o, ensure_ascii=False))
        sv = http(port3, "POST", "/api/session/start", {"scenario_id": "I1_moda_queue", "lang": "tr"})
        sv = http(port3, "POST", f"/api/session/{sv['id']}/turn", {"move": "ask_question", "tone": "warm", "text": "Merhaba"})
        check("Turn played without AI tells the player why", bool(sv["last"].get("ai_error")) and sv["last"]["mode"] == "offline")
        # app key wins over a stale system key
        port4 = free_port()
        d4 = os.path.join(tmp, "d4")
        with open(envfile, "w") as fh:
            fh.write("ANTHROPIC_API_KEY=sk-ant-good\n")
        procs.append(start_app(port4, d4, "sk-bad", mock_port))
        wait(port4)
        time.sleep(1.5)
        k = http(port4, "GET", "/api/status")["key"]
        check("Key saved in the app overrides a stale Windows environment key", k["source"] == "app" and k["auth_ok"] is not False, str(k))
        os.remove(envfile)
    finally:
        for pr in procs:
            try:
                pr.terminate()
                pr.wait(5)
            except Exception:
                pass
        if env_backup is not None:
            if os.path.exists(envfile):
                os.remove(envfile)
            os.rename(envfile + ".testbak", envfile)
        shutil.rmtree(tmp, ignore_errors=True)
    ok = sum(1 for _, c, _ in RESULTS if c)
    print(f"\n{ok}/{len(RESULTS)} passed")
    return 0 if ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
