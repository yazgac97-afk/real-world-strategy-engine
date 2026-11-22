"""Strateji Motoru — Windows desktop app.

Starts the engine inside this process and shows the interface in its own app window (Microsoft Edge in app mode:
no address bar, no tabs, its own window and profile). Closing the window stops the engine.

Where data lives:
  * Portable: if this .exe sits in the project folder (next to a `data` or `backend` folder), that folder is used,
    so existing scenes, keys (.env) and books carry over.
  * Otherwise: %LOCALAPPDATA%\\StratejiMotoru  (data\\, .env, books\\, logs\\).

Command line:
  StratejiMotoru.exe                 normal start
  StratejiMotoru.exe --selftest OUT  start the engine headless, run a few real requests, write JSON to OUT, exit
  StratejiMotoru.exe --browser       open in the default browser instead of an app window
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

APP = "StratejiMotoru"
FROZEN = getattr(sys, "frozen", False)
EXE_DIR = os.path.dirname(sys.executable if FROZEN else os.path.abspath(__file__))
BUNDLE = getattr(sys, "_MEIPASS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))


def home_dir():
    for cand in (EXE_DIR, os.path.dirname(EXE_DIR)):
        if os.path.isdir(os.path.join(cand, "data")) or os.path.isdir(os.path.join(cand, "backend")):
            return os.path.abspath(cand)
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, APP)


HOME = os.environ.get("RWSE_HOME") or home_dir()
os.makedirs(os.path.join(HOME, "logs"), exist_ok=True)
LOG = os.path.join(HOME, "logs", "desktop.log")

# A windowed .exe has no console: sys.stdout is None. Send everything to a log file instead.
_logf = open(LOG, "a", encoding="utf-8", buffering=1)
sys.stdout = sys.stderr = _logf
print(f"\n==== {time.strftime('%Y-%m-%d %H:%M:%S')} start · home={HOME} · frozen={FROZEN}")

os.environ.setdefault("RWSE_HOME", HOME)
os.environ.setdefault("RWSE_DATA", os.path.join(HOME, "data"))
os.environ["RWSE_NO_BROWSER"] = "1"
if not FROZEN:
    sys.path.insert(0, BUNDLE)


def splash(text=None, close=False):
    try:
        import pyi_splash  # only exists inside the PyInstaller build
        if close:
            pyi_splash.close()
        elif text:
            pyi_splash.update_text(text)
    except Exception:
        pass


def get(url, timeout=3):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def post(url, body, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def start_engine():
    import server  # noqa: E402  (backend, bundled)
    t = threading.Thread(target=server.main, daemon=True, name="engine")
    t.start()
    for _ in range(300):                       # up to 30 s (first start builds the search index)
        if server.PORT_IN_USE[0]:
            try:
                get(f"http://127.0.0.1:{server.PORT_IN_USE[0]}/api/status")
                return server
            except Exception:
                pass
        if not t.is_alive():
            break
        time.sleep(0.1)
    raise RuntimeError("Motor başlatılamadı — ayrıntı: " + LOG)


def stop_engine(server):
    try:
        if server and server.SERVER[0]:
            server.SERVER[0].shutdown()
    except Exception as e:
        print("stop:", e)


def find_window_browser():
    pf = [os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    cands = []
    for base in filter(None, pf):
        cands.append(os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"))
    for base in filter(None, pf):
        cands.append(os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"))
    cands += [shutil.which("msedge") or "", shutil.which("chrome") or "", shutil.which("google-chrome") or "", shutil.which("chromium") or ""]
    return next((c for c in cands if c and os.path.isfile(c)), None)


def open_window(url):
    """Edge/Chrome in app mode with a profile of its own. Returns the Popen, or None if no such browser exists."""
    exe = find_window_browser()
    if not exe:
        return None
    prof = os.path.join(HOME, "window-profile")
    args = [exe, f"--app={url}", f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check",
            "--window-size=1480,940", "--disable-features=Translate", "--autoplay-policy=no-user-gesture-required"]
    print("window:", " ".join(args))
    return subprocess.Popen(args)


def wait_closed(proc, base):
    """Block until the app window is closed. Normally the Edge process ends with its window; if Edge handed the
    window to another process, fall back to the page's heartbeat (it pings every 10 s while open)."""
    started = time.time()
    proc.wait()
    if time.time() - started > 8:
        return
    print("window process returned early; watching the page heartbeat instead")
    time.sleep(25)
    while True:
        try:
            import server
            last = server.HEARTBEAT[0]
        except Exception:
            return
        if last and time.time() - last > 35:
            return
        time.sleep(5)


def control_window(url, on_close):
    """Fallback when no Edge/Chrome is installed: the app opens in the default browser and this small window keeps
    the engine running until it is closed."""
    import tkinter as tk
    import webbrowser
    webbrowser.open(url)
    root = tk.Tk()
    root.title("Strateji Motoru")
    root.configure(bg="#0b0b0c")
    root.geometry("420x170")
    tk.Label(root, text="Strateji Motoru çalışıyor · running", fg="#d8bd84", bg="#0b0b0c", font=("Georgia", 14)).pack(pady=(22, 6))
    tk.Label(root, text=url, fg="#9a9488", bg="#0b0b0c").pack()
    tk.Button(root, text="Tarayıcıda aç · Open", command=lambda: webbrowser.open(url)).pack(pady=8)
    tk.Label(root, text="Bu pencereyi kapatınca uygulama durur · Closing this window stops the app",
             fg="#6b665d", bg="#0b0b0c", font=("Segoe UI", 8)).pack()
    root.protocol("WM_DELETE_WINDOW", lambda: (on_close(), root.destroy()))
    root.mainloop()


def selftest(out):
    res = {"ok": False, "steps": []}
    try:
        os.environ["RWSE_PORT"] = os.environ.get("RWSE_PORT", "8777")
        srv = start_engine()
        base = f"http://127.0.0.1:{srv.PORT_IN_USE[0]}"
        st = get(base + "/api/status")
        res["steps"].append({"status": st.get("version")})
        with urllib.request.urlopen(base + "/", timeout=5) as r:
            html = r.read().decode("utf-8", "replace")
        res["steps"].append({"index_has_root": 'id="root"' in html})
        sc = get(base + "/api/scenarios?lang=en", 20)
        res["steps"].append({"scenarios": len(sc.get("seeds", []))})
        s = post(base + "/api/session/start", {"scenario_id": "I9_bookshop_shelf", "lang": "en"})
        s = post(base + f"/api/session/{s['id']}/turn", {"move": "ask_question", "tone": "warm", "text": "Which one are you leaning towards?"})
        res["steps"].append({"turn_ok": len(s.get("transcript", [])) >= 3})
        core = get(base + "/api/academy/core/bias_anchoring?lang=en")
        res["steps"].append({"lesson_en": core.get("title")})
        res["home"] = HOME
        res["ok"] = (st.get("version", "").startswith("6.") and res["steps"][1]["index_has_root"] and res["steps"][2]["scenarios"] >= 30
                     and res["steps"][3]["turn_ok"] and core.get("title") == "Anchoring")
        stop_engine(srv)
    except Exception as e:
        import traceback
        res["error"] = repr(e)
        res["trace"] = traceback.format_exc()
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return 0 if res["ok"] else 1


def main():
    args = sys.argv[1:]
    if "--selftest" in args:
        i = args.index("--selftest")
        splash(close=True)
        return selftest(args[i + 1] if i + 1 < len(args) else os.path.join(HOME, "selftest.json"))

    # already running (e.g. double-clicked twice)? just show another window of it
    try:
        import server as _s
        ver = _s.VERSION
    except Exception:
        ver = None
    try:
        st = get("http://127.0.0.1:8765/api/status", 1.5)
        if ver and st.get("version") == ver:
            splash(close=True)
            p = None if "--browser" in args else open_window("http://127.0.0.1:8765/")
            if p is None:
                import webbrowser
                webbrowser.open("http://127.0.0.1:8765/")
            return 0
    except Exception:
        pass

    splash("Motor başlatılıyor · Starting the engine…")
    try:
        srv = start_engine()
    except Exception as e:
        splash(close=True)
        print("engine failed:", e)
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"Uygulama başlatılamadı.\n\n{e}\n\nGünlük: {LOG}", "Strateji Motoru", 0x10)
        except Exception:
            pass
        return 1
    url = f"http://127.0.0.1:{srv.PORT_IN_USE[0]}/"
    print("engine ready at", url)
    proc = None if "--browser" in args else open_window(url)
    splash(close=True)
    if proc is None:
        control_window(url, lambda: stop_engine(srv))
        return 0
    wait_closed(proc, url)
    print("window closed; stopping")
    stop_engine(srv)
    return 0


if __name__ == "__main__":
    code = main()
    _logf.flush()
    os._exit(code or 0)
