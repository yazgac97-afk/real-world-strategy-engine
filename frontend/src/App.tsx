import { createContext, lazy, Suspense, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, type Lang, type Session } from "./api";
import { t, type Key } from "./i18n";
import Dating from "./screens/Dating";
import Home from "./screens/Home";
import Studio from "./screens/Studio";
import AdviserDock from "./ui/AdviserDock";
import CommandPalette, { ShortcutHelp, type Cmd } from "./ui/CommandPalette";
import { useShortcuts } from "./ui/shortcuts";
// heavy screens (3D, KaTeX, graphs) load on demand
const Academy = lazy(() => import("./screens/Academy"));
const Adviser = lazy(() => import("./screens/Adviser"));
const Analysis = lazy(() => import("./screens/Analysis"));
const AssetManager = lazy(() => import("./screens/AssetManager"));
const Characters = lazy(() => import("./screens/Characters"));
const Daily = lazy(() => import("./screens/Daily"));
const Dashboard = lazy(() => import("./screens/Dashboard"));
const DecisionTree = lazy(() => import("./screens/DecisionTree"));
const Diagnostics = lazy(() => import("./screens/Diagnostics"));
const Intel = lazy(() => import("./screens/Intel"));
const KnowledgeBase = lazy(() => import("./screens/KnowledgeBase"));
const Library = lazy(() => import("./screens/Library"));
const Settings = lazy(() => import("./screens/Settings"));
const Simulation = lazy(() => import("./screens/Simulation"));
const VoiceLab = lazy(() => import("./screens/VoiceLab"));

export type Screen = "home" | "characters" | "business" | "diag" | "assets" | "voice" | "dating" | "academy" | "studio" | "world" | "sim" | "intel" | "tree"
  | "analysis" | "library" | "daily" | "dash" | "adviser" | "kb" | "settings";
type Ctx = {
  lang: Lang; setLang: (l: Lang) => void; session: Session | null; setSession: (s: Session | null) => void;
  go: (s: Screen, arg?: any) => void; arg: any; coach: boolean; setCoach: (b: boolean) => void; voice: boolean; setVoice: (b: boolean) => void;
  status: any; refreshStatus: () => void; vocab: any; manifest: any; refreshMedia: () => void;
  theme: string; setTheme: (t: string) => void; openAdviser: () => void; openPalette: () => void;
};
export const AppCtx = createContext<Ctx>(null as any);
export const useApp = () => useContext(AppCtx);

type NavItem = [Screen, Key | string, string];
const GROUPS: { tr: string; en: string; items: NavItem[] }[] = [
  { tr: "Deneyim", en: "Experience", items: [["home", "nav_home", "◇"], ["dating", "nav_dating", "♡"], ["business", "nav_business", "§"], ["sim", "nav_sim", "▶"],
    ["studio", "nav_studio", "✦"], ["characters", "nav_characters", "◐"]] },
  { tr: "Değerlendirme", en: "Review", items: [["analysis", "nav_analysis", "≡"], ["tree", "nav_tree", "⋔"], ["intel", "nav_intel", "◎"], ["dash", "nav_dash", "▤"]] },
  { tr: "Öğrenme", en: "Learn", items: [["academy", "nav_academy", "◆"], ["library", "nav_library", "❖"], ["daily", "nav_daily", "◷"], ["kb", "nav_kb", "▣"]] },
  { tr: "Sistem", en: "System", items: [["assets", "nav_assets", "▦"], ["voice", "nav_voice", "◖"], ["diag", "nav_diag", "✚"], ["settings", "nav_settings", "⚙"]] },
];

const ls = (k: string, d: any) => { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } };
const lsSet = (k: string, v: any) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* ignore */ } };

export default function App() {
  const [lang, setLangS] = useState<Lang>(ls("rwse.lang", "tr"));
  const [screen, setScreen] = useState<Screen>(() => (ls("rwse.screen", "home") as Screen));
  const [arg, setArg] = useState<any>(null);
  const [session, setSessionS] = useState<Session | null>(null);
  const [coach, setCoachS] = useState<boolean>(ls("rwse.coach", true));
  const [voice, setVoiceS] = useState<boolean>(ls("rwse.voice", true));
  const [status, setStatus] = useState<any>(null);
  const [vocab, setVocab] = useState<any>(null);
  const [manifest, setManifest] = useState<any>({});
  const [theme, setThemeS] = useState<string>(ls("rwse.theme", "graphite"));
  const [collapsed, setCollapsed] = useState<boolean>(ls("rwse.rail", false));
  const [palette, setPalette] = useState(false);
  const [help, setHelp] = useState(false);
  const [dock, setDock] = useState(false);

  const [askLang, setAskLang] = useState<boolean>(() => { try { return localStorage.getItem("rwse.lang") === null; } catch { return false; } });
  const setLang = (l: Lang) => { setLangS(l); lsSet("rwse.lang", l); document.documentElement.lang = l; };
  const setCoach = (b: boolean) => { setCoachS(b); lsSet("rwse.coach", b); };
  const setVoice = (b: boolean) => { setVoiceS(b); lsSet("rwse.voice", b); };
  const setTheme = (x: string) => { setThemeS(x); lsSet("rwse.theme", x); };
  const setSession = (s: Session | null) => { setSessionS(s); if (s) lsSet("rwse.session", s.id); };
  const refreshStatus = useCallback(() => { api.status().then(setStatus).catch(() => setStatus(null)); }, []);
  const refreshMedia = useCallback(() => { api.media().then((m) => setManifest(m.manifest || {})).catch(() => {}); }, []);
  useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);
  useEffect(() => { document.documentElement.lang = lang; }, []);
  // heartbeat: lets the desktop launcher notice when the app window has been closed
  useEffect(() => {
    const beat = () => fetch("/api/heartbeat", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(() => {});
    beat(); const iv = setInterval(beat, 10000); return () => clearInterval(iv);
  }, []);

  useEffect(() => {
    refreshStatus(); refreshMedia();
    const t1 = setTimeout(refreshStatus, 5000), t2 = setTimeout(refreshStatus, 15000);   // the server checks the API key in the background
    api.vocab().then((v) => { setVocab(v); (window as any).__vocab = v; });
    const last = ls("rwse.session", null);
    if (last) api.session(last).then(setSessionS).catch(() => {});
    return () => { clearTimeout(t1); clearTimeout(t2); };
  }, []);

  const go = (s: Screen, a?: any) => {
    const target = s === "world" ? "studio" : s;
    setScreen(target); setArg(s === "world" ? { tab: "library" } : a ?? null); lsSet("rwse.screen", target === "sim" ? "sim" : target);
    document.querySelector(".main")?.scrollTo({ top: 0 });
  };
  useEffect(() => {
    const lbl = { home: tr ? "Başla" : "Start" } as Record<string, string>;
    const name = lbl[screen] || t(("nav_" + screen) as any, lang) || "";
    document.title = `${name && !name.startsWith("nav_") ? name + " · " : ""}${tr ? "Strateji Motoru" : "Strategy Engine"}`;
  }, [screen, lang]);
  // Android app: the hardware back button asks the page first (close an overlay, then return to Start).
  useEffect(() => {
    (window as any).rwseBack = () => {
      if (palette) { setPalette(false); return true; }
      if (help) { setHelp(false); return true; }
      if (dock) { setDock(false); return true; }
      if (document.querySelector(".modal, .transcript-pop, .choices-pop, .cine.sheet-open")) {
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true })); return true;
      }
      if (screen !== "home") { go("home"); return true; }
      return false;
    };
  });
  const tr = lang === "tr";
  const cmds: Cmd[] = useMemo(() => [
    { id: "new", group: tr ? "Eylem" : "Action", label: tr ? "Yeni senaryo oluştur" : "Create new scenario", keys: "Ctrl+N", run: () => go("studio", { tab: "custom" }) },
    { id: "adv", group: tr ? "Eylem" : "Action", label: tr ? "AI danışmanı aç" : "Open AI adviser", keys: "Ctrl+J", run: () => setDock(true) },
    { id: "cont", group: tr ? "Eylem" : "Action", label: tr ? "Son sahneye dön" : "Return to last scene", run: () => go("sim") },
    { id: "theme", group: tr ? "Görünüm" : "View", label: theme === "graphite" ? (tr ? "Açık temaya geç (Fildişi)" : "Switch to light theme (Ivory)") : (tr ? "Koyu temaya geç (Grafit)" : "Switch to dark theme (Graphite)"),
      run: () => setTheme(theme === "graphite" ? "ivory" : "graphite") },
    { id: "lang", group: tr ? "Görünüm" : "View", label: tr ? "Switch to English" : "Türkçeye geç", run: () => setLang(tr ? "en" : "tr") },
    { id: "rail", group: tr ? "Görünüm" : "View", label: tr ? "Kenar çubuğunu daralt / genişlet" : "Collapse / expand sidebar", run: () => { setCollapsed(!collapsed); lsSet("rwse.rail", !collapsed); } },
    { id: "keys", group: tr ? "Yardım" : "Help", label: tr ? "Klavye kısayolları" : "Keyboard shortcuts", keys: "?", run: () => setHelp(true) },
  ], [lang, theme, collapsed]);

  useShortcuts({
    palette: () => setPalette((p) => !p), search: () => setPalette(true), help: () => setHelp(true), adviser: () => setDock((d) => !d),
    newScenario: () => go("studio", { tab: "custom" }),
    back: () => { if (palette) setPalette(false); else if (help) setHelp(false); else if (dock) setDock(false); },
  });

  const ctx: Ctx = { lang, setLang, session, setSession, go, arg, coach, setCoach, voice, setVoice, status, refreshStatus, vocab, manifest, refreshMedia,
    theme, setTheme, openAdviser: () => setDock(true), openPalette: () => setPalette(true) };
  const label = (k: string) => { const v = t(k as Key, lang); return v === k ? k : v; };
  const live = session?.status === "active";

  return (
    <AppCtx.Provider value={ctx}>
      {askLang && (
        <div className="lang-gate" role="dialog" aria-label="Dil / Language">
          <div className="box">
            <div className="mark">Real World <b>Strategy</b> Engine</div>
            <div className="sub">Dilini seç · Choose your language</div>
            <div className="opts">
              <button autoFocus onClick={() => { setLang("tr"); setAskLang(false); }}><b>Türkçe</b><span>Arayüz, karakterler, altyazı ve ses Türkçe</span></button>
              <button onClick={() => { setLang("en"); setAskLang(false); }}><b>English</b><span>Interface, characters, subtitles and voice in English</span></button>
            </div>
            <div className="note">Sonradan sol alttaki TR / EN ile değiştirebilirsin · You can switch any time with TR / EN at the bottom left</div>
          </div>
        </div>
      )}
      <div className={`app ${collapsed ? "collapsed" : ""} ${screen === "sim" ? "in-sim" : ""}`}>
        <aside className="side" aria-label={tr ? "Ana gezinme" : "Main navigation"}>
          <div className="brand">
            <div>
              <div className="mark">Real World <b>Strategy</b> Engine</div>
              <div className="sub">{tr ? "Sinematik strateji simülatörü" : "Cinematic strategy simulator"}</div>
              <div className="monogram">S</div>
            </div>
            <button className="btn sm ghost icon" onClick={() => { setCollapsed(!collapsed); lsSet("rwse.rail", !collapsed); }} aria-label={tr ? "Kenar çubuğu" : "Sidebar"} title={tr ? "Daralt / genişlet" : "Collapse / expand"}>{collapsed ? "»" : "«"}</button>
          </div>
          <nav className="nav">
            <button className="primary-cta" onClick={() => go("studio", { tab: "custom" })} title="Ctrl+N"><span className="ic" style={{ color: "inherit" }}>+</span><span className="lbl">{tr ? "Yeni senaryo" : "New scenario"}</span></button>
            {GROUPS.map((g) => (
              <div key={g.en}>
                <div className="grp">{tr ? g.tr : g.en}</div>
                {g.items.map(([s, k, ic]) => (
                  <button key={s} className={screen === s ? "on" : ""} onClick={() => go(s)} aria-current={screen === s ? "page" : undefined} title={label(k)}>
                    <span className="ic">{ic}</span><span className="lbl">{label(k)}</span>
                    {s === "sim" && live && <span className="dot on" style={{ marginLeft: "auto" }} aria-label={tr ? "aktif sahne" : "live scene"} />}
                  </button>
                ))}
              </div>
            ))}
          </nav>
          <div className="foot">
            <button className="btn sm ghost" onClick={() => setPalette(true)} style={{ justifyContent: "space-between" }}>
              <span className="full">{tr ? "Komut paleti" : "Command palette"}</span><span><kbd>Ctrl</kbd> <kbd>K</kbd></span></button>
            {status?.key?.auth_ok === false
              ? <button className="pill" style={{ borderColor: "var(--bad)", color: "var(--bad)", cursor: "pointer", background: "transparent" }} onClick={() => go("settings")}><span className="dot" style={{ background: "var(--bad)" }} /><span className="full">{tr ? "API anahtarı geçersiz — düzelt" : "API key invalid — fix"}</span></button>
              : <span className="pill"><span className={`dot ${status?.llm ? "on" : ""}`} /><span className="full">{status?.llm ? `${t("online", lang)} · ${status.model}` : t("offline", lang)}</span></span>}
            {status && <span className="dim full" style={{ fontSize: 11 }}>v{status.version}{status.port && status.port !== 8765 ? ` · port ${status.port}` : ""} · {status.books} {tr ? "kitap" : "books"}</span>}
            <div className="langsw full">
              <button className={lang === "tr" ? "on" : ""} onClick={() => setLang("tr")}>TR</button>
              <button className={lang === "en" ? "on" : ""} onClick={() => setLang("en")}>EN</button>
            </div>
          </div>
        </aside>
        <main className="main" id="main">
          <Suspense fallback={<div className="page"><span className="spinner" /></div>}>
          {screen === "home" && <Home />}
          {screen === "dating" && <Dating key="c" />}
          {screen === "business" && <Dating key="b" kind="business" />}
          {screen === "characters" && <Characters />}
          {screen === "diag" && <Diagnostics />}
          {screen === "assets" && <AssetManager />}
          {screen === "voice" && <VoiceLab />}
          {screen === "studio" && <Studio />}
          {screen === "academy" && <Academy />}
          {screen === "sim" && <Simulation />}
          {screen === "intel" && <Intel />}
          {screen === "tree" && <DecisionTree />}
          {screen === "analysis" && <Analysis />}
          {screen === "library" && <Library />}
          {screen === "daily" && <Daily />}
          {screen === "dash" && <Dashboard />}
          {screen === "adviser" && <Adviser />}
          {screen === "kb" && <KnowledgeBase />}
          {screen === "settings" && <Settings />}
          </Suspense>
        </main>
        <nav className="tabbar" aria-label={tr ? "Alt gezinme" : "Bottom navigation"}>
          {([["home", "◇", tr ? "Başla" : "Start"], ["dating", "♡", tr ? "Sosyal" : "Social"], ["sim", "▶", tr ? "Sahne" : "Scene"], ["academy", "◆", tr ? "Akademi" : "Academy"]] as [Screen, string, string][]).map(([s, ic, l]) => (
            <button key={s} className={screen === s ? "on" : ""} onClick={() => go(s)}><span className="ic">{ic}</span>{l}</button>
          ))}
          <button onClick={() => setPalette(true)}><span className="ic">≡</span>{tr ? "Menü" : "Menu"}</button>
        </nav>
      </div>
      <AdviserDock open={dock} setOpen={setDock} hideFab={screen === "sim"} />
      <CommandPalette open={palette} onClose={() => setPalette(false)} extra={cmds} />
      <ShortcutHelp open={help} onClose={() => setHelp(false)} />
    </AppCtx.Provider>
  );
}
