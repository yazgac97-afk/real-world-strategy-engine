// Cinematic simulation screen.
// The scene owns the viewport. Three modes share it without leaving the scene:
//   C · Cinematic  — scene, subtitles, microphone, minimal controls
//   T · Tactical   — + contextual sidebar: objective & facts, observations, choices, history, dossier, notes
//   A · Analyst    — + wide sidebar: timeline (replay any decision), decision metrics, probabilities, coach, sources
import { lazy, Suspense, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { api, hf, L, type Figure, type NonVerbal, type Session, figLabel } from "../api";
import { useApp } from "../App";
import { MOOD, nv, OUTCOME, SCORE, t } from "../i18n";
import { loadVoiceCfg, makeRecognizer, saveVoiceCfg, speakNPC, stopSpeaking, sttSupported } from "../speech";
import { Bar, MetricsTable } from "../ui/common";
import { Tex } from "../ui/Math";
import RealStage, { type Phase } from "../ui/RealStage";
import SceneVideoStage, { pickBeat } from "../ui/SceneVideoStage";
import { useShortcuts } from "../ui/shortcuts";

// three.js loads only when the 3D view is actually used
const World = lazy(() => import("../three/World").then((m) => ({ default: m.World })));
const MOVE_ORDER = ["ask_question", "request_evidence", "challenge", "set_boundary", "empathize", "reframe", "propose", "make_offer",
  "accept_offer", "stay_silent", "change_topic", "concede", "seek_help", "walk_away"];
const TONES = ["calm", "warm", "playful", "firm", "assertive", "aggressive"];
// Bandersnatch-style decision moments: natural phrasing of a move for the choice cards
const CHOICE: Record<string, [string, string]> = {
  ask_question: ["Merakla soru sor", "Ask with curiosity"], empathize: ["Onu anla, duygusunu yansıt", "Show you get how she feels"],
  reframe: ["Konuyu başka bir açıdan aç", "Open it from another angle"], propose: ["Somut bir öneri yap", "Make a concrete suggestion"],
  make_offer: ["Teklif ver", "Make an offer"], stay_silent: ["Sessiz kal, alan bırak", "Stay quiet, give space"],
  change_topic: ["Konuyu değiştir", "Change the subject"], challenge: ["Nazikçe itiraz et", "Push back gently"],
  set_boundary: ["Sınırını söyle", "State your boundary"], request_evidence: ["Kanıt iste", "Ask for evidence"], concede: ["Taviz ver", "Concede"],
  walk_away: ["Kibarca çekil", "Step back gracefully"], seek_help: ["Yardım iste", "Get help"], accept_offer: ["Teklifi kabul et", "Accept the offer"],
};
const DECISION_SECONDS = 12;
type Mode = "cinematic" | "tactical" | "analyst";
const lsGet = (k: string, d: any) => { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } };
const lsSet = (k: string, v: any) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage unavailable */ } };

export default function Simulation() {
  const { lang, session, setSession, go, coach, voice, vocab, manifest, arg, openAdviser } = useApp();
  const tr = lang === "tr";
  const [mode, setModeS] = useState<Mode>(lsGet("rwse.mode", "cinematic"));
  const [sheet, setSheet] = useState(false);
  const setMode = (m: Mode) => { setModeS(m); lsSet("rwse.mode", m); setSheet(m !== "cinematic"); };
  const [view, setViewS] = useState<"auto" | "scene" | "real" | "cine" | "3d">("auto");
  const setView = (v: "scene" | "real" | "cine" | "3d") => { setViewS(v); lsSet("rwse.view", v); };
  const [bands, setBandsS] = useState<boolean>(lsGet("rwse.bands", true));
  const setBands = (v: boolean) => { setBandsS(v); lsSet("rwse.bands", v); };
  const [decision, setDecision] = useState<{ at: number; key: string } | null>(null);
  const [now, setNow] = useState(Date.now());
  const [freshUntil, setFreshUntil] = useState(0);
  const [figs, setFigs] = useState<Figure[]>([]);
  const [voiceMap, setVoiceMap] = useState<Record<string, any>>({});
  const [realFailed, setRealFailed] = useState(false);
  const [auto, setAuto] = useState<boolean>(!!arg?.autoplay);
  const [paused, setPaused] = useState(false);
  const [handsFree, setHandsFree] = useState<boolean>(!!loadVoiceCfg().handsFree);
  const [showChoices, setShowChoices] = useState(false);
  const [showTranscript, setShowTranscript] = useState(false);
  const [typing, setTyping] = useState(false);
  const [subs, setSubsS] = useState<{ on: boolean; size: number; who: boolean; player: boolean }>(lsGet("rwse.subs", { on: true, size: 19, who: true, player: true }));
  const setSubs = (p: Partial<typeof subs>) => { const n = { ...subs, ...p }; setSubsS(n); lsSet("rwse.subs", n); };
  const [showSubMenu, setShowSubMenu] = useState(false);
  const [text, setText] = useState("");
  const [tone, setTone] = useState("calm");
  const [offer, setOffer] = useState("");
  const [busy, setBusy] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [listening, setListening] = useState(false);
  const [err, setErr] = useState("");
  const [tacticLog, setTacticLog] = useState<string[]>([]);
  const [tab, setTab] = useState<string>("context");
  const [dossier, setDossier] = useState<any>(null);
  const [notes, setNotesS] = useState("");
  const recRef = useRef<any>(null);
  const lastSpoken = useRef<string>("");
  const inputRef = useRef<HTMLInputElement>(null);
  const hfTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const touchY = useRef<number | null>(null);

  useEffect(() => {
    api.clips().then((o) => setFigs(o.figures.filter((f) => f.enabled && f.usable > 0))).catch(() => {});
    api.characters().then((r: any) => setVoiceMap(Object.fromEntries((r.characters || []).filter((c: any) => c.voice).map((c: any) => [c.id, c.voice])))).catch(() => {});
  }, []);
  const s = session;
  useEffect(() => { if (s) setNotesS(lsGet("rwse.notes." + s.id, "")); setViewS("auto"); setDecision(null); }, [s?.id]);
  useEffect(() => { setFreshUntil(Date.now() + 4500); }, [s?.transcript.length]);
  // a decision moment opens when the character has finished her line
  const wasSpeaking = useRef(false);
  const decisionPicks = useRef<string[]>([]);
  const actRef = useRef<(m: string) => void>(() => {});
  useEffect(() => {
    if (!decision) return;
    const on = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      // digits go to the choices unless the person is already writing something
      if (t && (t.tagName === "TEXTAREA" || t.isContentEditable || (t.tagName === "INPUT" && ((t as HTMLInputElement).value || (t as HTMLInputElement).type !== "text")))) return;
      const i = ["1", "2", "3"].indexOf(e.key);
      if (i >= 0 && decisionPicks.current[i]) { e.preventDefault(); actRef.current(decisionPicks.current[i]); }
    };
    window.addEventListener("keydown", on);
    return () => window.removeEventListener("keydown", on);
  }, [decision]);
  useEffect(() => {
    if (wasSpeaking.current && !speaking && s && s.status === "active" && bands && !auto && s.transcript.length >= 1)
      setDecision({ at: Date.now(), key: s.id + ":" + s.transcript.length });
    if (speaking) setDecision(null);
    wasSpeaking.current = speaking;
  }, [speaking]);
  // no voice (muted, or speech unavailable): open the moment shortly after her line appears
  useEffect(() => {
    if (!s || s.status !== "active" || !bands || auto || busy || s.transcript.length < 1) return;
    const id = setTimeout(() => { if (!wasSpeaking.current) setDecision((d) => d || { at: Date.now(), key: s.id + ":" + s.transcript.length }); }, 1800);
    return () => clearTimeout(id);
  }, [s?.transcript.length, busy, bands, auto]);
  useEffect(() => {
    if (!decision) return;
    const iv = setInterval(() => { const t = Date.now(); setNow(t); if (t - decision.at > DECISION_SECONDS * 1000) setDecision(null); }, 200);
    return () => clearInterval(iv);
  }, [decision]);
  useEffect(() => { if (typing || listening || busy) setDecision(null); }, [typing, listening, busy]);
  useEffect(() => { if (s && (tab === "dossier")) api.dossier(s.id).then(setDossier).catch(() => {}); }, [s?.id, s?.transcript.length, tab]);
  const lastNpc = useMemo(() => [...(s?.transcript || [])].reverse().find((x) => x.role === "npc"), [s]);
  const lastPlayer = useMemo(() => [...(s?.transcript || [])].reverse().find((x) => x.role === "player"), [s]);
  const nonverbal: NonVerbal = lastNpc?.nonverbal || { expression: "neutral", posture: "open", gaze: "direct", gesture: "none" };
  const media = s ? manifest?.[`npc:${s.scenario.npc.key}`] || manifest?.[`npc:${s.scenario.npc.key.split("_")[0]}`] || {} : {};
  const envMedia = s ? manifest?.[`env:${s.scenario.environment}`] || {} : {};
  const scMedia = s?.scenario.media || {};
  const portrait = scMedia.portrait || media?.portrait;
  const castClips: Record<string, string> = scMedia.clips || {};
  const castClip = (speaking && castClips.talking) || castClips[nonverbal.gesture] || castClips[nonverbal.posture] || castClips[nonverbal.expression] || castClips.default || "";
  const figure = s?.scenario.figure ?? null;
  const sceneVideos: Record<string, string> = (scMedia as any).scene_videos || {};
  const hasScene = Object.keys(sceneVideos).length > 0;
  const wantView = view === "auto" ? (hasScene ? "scene" : lsGet("rwse.view", "real")) : view;
  const vmode: "scene" | "real" | "cine" | "3d" = wantView === "scene" && hasScene ? "scene"
    : wantView === "real" && figure && !realFailed ? "real" : wantView === "3d" ? "3d" : portrait ? "cine" : (figure && !realFailed ? "real" : "3d");
  const engagement = s?.mood?.engagement;
  const connMood = s?.scenario.win.type === "connection" ? (engagement === "high" ? "interested" : engagement === "low" ? "cold" : "neutral") : null;
  const voiceFor = (): string | undefined => (figure && voiceMap[`fig${figure}`]?.voice) || (s?.scenario.cast_id && voiceMap[s.scenario.cast_id]?.voice) || undefined;

  const speakLine = (txt: string, style?: string) => {
    if (!s) return;
    if (voice) speakNPC(txt, lang, { ...s.scenario.npc.voice, gender: s.scenario.npc.gender, style, voiceName: voiceFor() } as any, () => setSpeaking(true), () => setSpeaking(false));
    else { setSpeaking(true); setTimeout(() => setSpeaking(false), Math.min(6000, 600 + txt.length * 45)); }
  };
  useEffect(() => {
    if (!s || !lastNpc) return;
    const key = s.id + ":" + s.transcript.length;
    if (lastSpoken.current === key) return;
    lastSpoken.current = key;
    speakLine(lastNpc.text, (lastNpc as any).style);
  }, [s?.transcript.length, s?.id]);
  useEffect(() => () => stopSpeaking(), []);
  useEffect(() => {
    if (!auto || paused || !s || s.status !== "active" || busy || speaking) return;
    const tm = setTimeout(async () => {
      setBusy(true);
      try { setSession(await api.autoplay(s.id)); } catch (e: any) { setErr(e.message); setAuto(false); } finally { setBusy(false); }
    }, 1400);
    return () => clearTimeout(tm);
  }, [auto, paused, s?.transcript.length, s?.status, busy, speaking]);
  useEffect(() => {
    if (!handsFree || !s || s.status !== "active" || auto || busy || speaking || listening) return;
    const tm = setTimeout(() => startListening(true), 500);
    return () => clearTimeout(tm);
  }, [handsFree, s?.status, auto, busy, speaking, listening, s?.transcript.length]);

  // ------- actions
  const act = async (move: string, explicitText?: string) => {
    if (!s || busy || s.status !== "active") return;
    setBusy(true); setErr(""); stopSpeaking(); setShowChoices(false); setDecision(null);
    const val = offer.trim() ? parseFloat(offer.replace(",", ".")) : null;
    try {
      const r: Session = await api.turn(s.id, { move, tone, text: explicitText ?? (move === "stay_silent" ? "" : text),
        value: move === "make_offer" || (move === "free_speech" && val !== null) ? val : null });
      setSession(r); setText(""); setOffer("");
      if (r.last?.tactics?.length) setTacticLog((p) => [...r.last!.tactics, ...p].slice(0, 6));
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  actRef.current = (m: string) => { act(m); };
  const end = async () => {
    if (!s) return; setBusy(true); stopSpeaking(); setAuto(false);
    try { setSession(await api.end(s.id)); if (mode !== "cinematic") { setModeS("analyst"); setTab("result"); } } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  function startListening(continuous: boolean) {
    const r = makeRecognizer(lang, (txt, fin) => {
      if (txt) stopSpeaking();
      setText(txt);
      if (fin && continuous && txt.trim()) {
        if (hfTimer.current) clearTimeout(hfTimer.current);
        hfTimer.current = setTimeout(() => { try { r?.stop(); } catch { /* */ } act("free_speech", txt.trim()); }, 900);
      } else if (fin) setListening(false);
    }, () => setListening(false), continuous);
    if (!r) { setErr(tr ? "Bu tarayıcı konuşma tanımayı desteklemiyor; Chrome ya da Edge kullan." : "Speech recognition unsupported; use Chrome or Edge."); setHandsFree(false); return; }
    recRef.current = r; setListening(true);
    try { r.start(); } catch { setListening(false); }
  }
  const mic = () => { if (listening) { recRef.current?.stop(); return; } stopSpeaking(); startListening(false); };
  const toggleHandsFree = () => { const v = !handsFree; setHandsFree(v); saveVoiceCfg({ ...loadVoiceCfg(), handsFree: v }); if (!v) recRef.current?.stop(); };
  const restart = async () => { if (!s) return; stopSpeaking(); setAuto(false); setPaused(false); setBusy(true); try { setSession(await api.start(s.scenario.id, lang)); } catch (e: any) { setErr(e.message); } finally { setBusy(false); } };
  const replay = () => { if (lastNpc) { stopSpeaking(); speakLine(lastNpc.text, (lastNpc as any).style); } };
  const togglePause = () => { if (auto) { if (!paused) stopSpeaking(); setPaused(!paused); } else if (speaking) stopSpeaking(); else replay(); };
  const branchFrom = async (turn: number) => {
    if (!s) return; setBusy(true); setErr("");
    try { const b = await api.branch(s.id, turn); stopSpeaking(); setSession(b); setModeS("cinematic"); lsSet("rwse.mode", "cinematic"); setSheet(false); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const setBelief = async (hid: string, p: number) => { if (!s) return; setSession({ ...s, beliefs: s.beliefs.map((b) => (b.id === hid ? { ...b, player: p } : b)) }); api.belief(s.id, hid, p).catch(() => {}); };
  const setNotes = (v: string) => { setNotesS(v); if (s) lsSet("rwse.notes." + s.id, v); };

  useShortcuts({
    cinematic: () => setMode("cinematic"),
    tactical: () => { setMode("tactical"); setTab("context"); },
    analyst: () => { setMode("analyst"); setTab(s?.status === "ended" ? "result" : "timeline"); },
    mic: () => { if (s?.status === "active") mic(); }, replay: () => replay(), pause: () => togglePause(),
    transcript: () => setShowTranscript((v) => !v), choices: () => setShowChoices((v) => !v),
    submit: () => { if (text.trim()) act("free_speech"); },
    back: () => { if (showChoices) setShowChoices(false); else if (showTranscript) setShowTranscript(false); else if (showSubMenu) setShowSubMenu(false); else if (mode !== "cinematic") setMode("cinematic"); },
  }, !!s);

  if (!s) return (
    <div className="page"><div className="eyebrow">{t("nav_sim", lang)}</div><h1 className="h1">{tr ? "Henüz bir sahne yok." : "No scene yet."}</h1>
      <p className="lead">{tr ? "Bir senaryo seç ya da kendin yaz." : "Pick or write a scenario."}</p>
      <div className="row"><button className="btn primary lg" onClick={() => go("studio", { tab: "custom" })}>{tr ? "Senaryo yaz" : "Write a scenario"}</button><button className="btn lg" onClick={() => go("studio", { tab: "library" })}>{tr ? "Kütüphaneden seç" : "Choose from library"}</button></div></div>
  );

  const sc = s.scenario;
  const moveName = (m: string) => (sc.win.type === "connection" && m === "propose" ? (tr ? "Buluşma / iletişim teklif et" : "Ask her out / for contact")
    : vocab?.moves?.[m]?.[lang] || (m === "accept_offer" ? t("acceptOffer", lang) : m));
  const coachData: any = s.tree.length ? s.tree[s.tree.length - 1].coach : null;
  const best = s.options?.[0]?.move;
  const optMap = Object.fromEntries((s.options || []).map((o) => [o.move, o]));
  const phase: Phase = s.status === "ended" ? (s.outcome?.type === "npc_left" ? "exiting" : "attentive") : busy ? "processing" : speaking ? "speaking" : (listening || typing) ? "listening" : "attentive";
  const aiError = (s as any).last?.ai_error as string | undefined;
  const stress = s.mood?.tension === "high" ? 0.8 : s.mood?.tension === "mid" ? 0.45 : 0.2;
  const neg = sc.negotiation;
  const isNego = !!neg || sc.category === "C" || sc.category === "G";
  const moves = MOVE_ORDER.filter((m) => (m === "accept_offer" || m === "make_offer" ? !!neg : true) && (m !== "seek_help" || sc.win.type === "deescalate")
    && !(sc.win.type === "connection" && ["request_evidence", "set_boundary", "concede"].includes(m)));
  const location = scMedia.place_name ? L(scMedia.place_name as any, lang) : (vocab?.environments?.[sc.environment]?.[lang] || sc.environment);
  const playerIsLast = s.transcript.length > 0 && s.transcript[s.transcript.length - 1].role === "player";
  const branched = (sc as any).branched_from as { turn: number } | undefined;
  const modeBtn = (m: Mode, k: string, label: string) => <button className={mode === m ? "on" : ""} onClick={() => setMode(m)} aria-pressed={mode === m} title={`${label} (${k})`}>{label} <kbd>{k}</kbd></button>;
  const tabsFor: [string, string][] = mode === "analyst"
    ? [...(s.status === "ended" ? [["result", tr ? "Sonuç" : "Result"] as [string, string]] : []), ["timeline", tr ? "Zaman çizelgesi" : "Timeline"], ["decisions", tr ? "Kararlar" : "Decisions"], ["probs", tr ? "Olasılıklar" : "Probabilities"], ["coach", tr ? "Koç" : "Coach"], ["sources", tr ? "Kaynaklar" : "Sources"]]
    : [["context", tr ? "Hedef" : "Objective"], ["observe", tr ? "Gözlemler" : "Observations"], ["choices", tr ? "Seçenekler" : "Choices"], ["history", tr ? "Geçmiş" : "History"], ["dossier", tr ? "Dosya" : "Dossier"], ...(isNego ? [["notes", tr ? "Notlar" : "Notes"] as [string, string]] : [])];
  const curTab = tabsFor.some(([k]) => k === tab) ? tab : tabsFor[0][0];

  return (
    <div className={`cine mode-${mode} ${sheet ? "sheet-open" : ""}`} data-testid="cine">
      <section className="scene" aria-label={tr ? "Sahne" : "Scene"}
        onTouchStart={(e) => { touchY.current = e.touches[0].clientY; }}
        onTouchEnd={(e) => { if (touchY.current !== null && touchY.current - e.changedTouches[0].clientY > 80) { setSheet(true); if (mode === "cinematic") setModeS("tactical"); } touchY.current = null; }}>
        {vmode === "scene" && (
          <SceneVideoStage videos={sceneVideos} placeImage={scMedia.place_image} label={mode !== "cinematic"} lang={lang}
            beat={pickBeat({ phase, nonverbal, engagement, turns: s.tree.length, ended: s.status === "ended", outcome: s.outcome?.type,
              lastTone: tone, fresh: Date.now() < freshUntil })} />
        )}
        {vmode === "real" && figure && (
          <RealStage figure={figure} nonverbal={nonverbal} turnKey={`${s.id}:${figure}:${s.transcript.length}`} phase={phase} placeImage={scMedia.place_image}
            npcName={sc.npc.name} connection={connMood} showLabel={mode !== "cinematic"} lang={lang} onFail={() => setRealFailed(true)} />
        )}
        {(vmode === "cine" || vmode === "3d") && (
          <div className="stage">
            {!(vmode === "cine" && scMedia.place_image) && <Suspense fallback={null}><World env={sc.environment} look={sc.npc.look} gender={sc.npc.gender} nonverbal={nonverbal} speaking={speaking} stress={stress}
              glbUrl={media?.glb} backdropUrl={envMedia?.backdrop} envGlbUrl={envMedia?.glb} hideNpc={vmode === "cine"} /></Suspense>}
            {vmode === "cine" && (
              <div className="portrait-stage">
                {scMedia.place_image && <div className="cine-bg" style={{ backgroundImage: `url(${hf(scMedia.place_image)})` }} />}
                <div className={`cine-char mood-${s.mood?.hostility} ${nonverbal.posture} ${speaking ? "talking" : ""}`}>
                  {castClip ? <video key={castClip} src={hf(castClip)} autoPlay muted loop playsInline /> : <div className="still" style={{ backgroundImage: `url(${hf(portrait)})` }} />}
                </div>
              </div>
            )}
            <div className="stage-badge">{vmode === "3d" ? (tr ? "PROSEDÜREL 3D · basit animasyon" : "PROCEDURAL 3D · basic animation") : castClip ? (tr ? "VİDEO KLİP · dudak senkronu yok" : "VIDEO CLIP · no lip-sync") : (tr ? "PORTRE · durağan görsel" : "PORTRAIT · still image")}</div>
          </div>
        )}

        <div className="ov tl">
          <div className="t">{L(sc.title, lang)}</div>
          <div className="l">{location} · {sc.npc.name}{branched ? (tr ? ` · T${branched.turn}'den dal` : ` · branch from T${branched.turn}`) : ""}</div>
        </div>

        <div className="ov tr">
          <div className="seg" role="group" aria-label={tr ? "Arayüz modu" : "Interface mode"}>
            {modeBtn("cinematic", "C", tr ? "Sinematik" : "Cinematic")}{modeBtn("tactical", "T", tr ? "Taktik" : "Tactical")}{modeBtn("analyst", "A", tr ? "Analist" : "Analyst")}
          </div>
          <div className="seg" role="group" aria-label={tr ? "Görüntü" : "View"}>
            {hasScene && <button className={vmode === "scene" ? "on" : ""} onClick={() => setView("scene")} title={tr ? "Bu sahne için üretilmiş videolar" : "Videos made for this scene"}>{tr ? "Sahne" : "Scene"}</button>}
            {figure && <button className={vmode === "real" ? "on" : ""} onClick={() => { setRealFailed(false); setView("real"); lsSet("rwse.view", "real"); }} title={tr ? "Gerçek insan video klipleri (Higgsfield figürleri)" : "Real-person clips (Higgsfield figures)"}>Video</button>}
            {portrait && <button className={vmode === "cine" ? "on" : ""} onClick={() => { setView("cine"); lsSet("rwse.view", "cine"); }}>{tr ? "Portre" : "Portrait"}</button>}
            <button className={vmode === "3d" ? "on" : ""} onClick={() => { setView("3d"); lsSet("rwse.view", "3d"); }}>3D</button>
          </div>
          {figs.length > 0 && mode !== "cinematic" && (
            <select className="in glass figsel" style={{ width: 180 }} value={figure ?? ""} aria-label={tr ? "Bu karakteri oynayan figür" : "Figure playing this character"}
              onChange={async (e) => { const v = e.target.value ? parseInt(e.target.value) : null; try { const r = await api.sessionFigure(s.id, v); setSession(r); setRealFailed(false); setView("real"); if (v) api.figurePin(sc.id.split("~")[0], v).catch(() => {}); } catch (x: any) { setErr(x.message); } }}>
              <option value="">{tr ? "Figür: yok" : "Figure: none"}</option>
              {figs.map((f) => <option key={f.id} value={f.id}>{(f.name || `#${f.id}`) + " · " + figLabel(f.label, lang)}</option>)}
            </select>
          )}
          <button className={`btn sm glass ${subs.on ? "on" : ""}`} onClick={() => setShowSubMenu(!showSubMenu)} aria-expanded={showSubMenu} title={tr ? "Altyazı ayarları" : "Subtitle settings"}>CC</button>
          {showSubMenu && (
            <div className="glass submenu" role="dialog" aria-label={tr ? "Altyazı" : "Subtitles"}>
              <label className="row between"><span>{tr ? "Altyazı" : "Subtitles"}</span><input type="checkbox" checked={subs.on} onChange={(e) => setSubs({ on: e.target.checked })} /></label>
              <label className="row between"><span>{tr ? "Konuşanı göster" : "Speaker label"}</span><input type="checkbox" checked={subs.who} onChange={(e) => setSubs({ who: e.target.checked })} /></label>
              <label className="row between"><span>{tr ? "Kendi cümlelerim" : "My own lines"}</span><input type="checkbox" checked={subs.player} onChange={(e) => setSubs({ player: e.target.checked })} /></label>
              <label className="row between"><span>{tr ? "Seçim anları (süreli)" : "Timed decision moments"}</span><input type="checkbox" checked={bands} onChange={(e) => setBands(e.target.checked)} /></label>
              <label className="row between"><span>{tr ? "Boyut" : "Size"}</span><input type="range" min={14} max={30} value={subs.size} onChange={(e) => setSubs({ size: +e.target.value })} style={{ width: 110 }} /></label>
              <div className="note">{tr ? `Altyazı dili konuşmanın dilidir (${lang.toUpperCase()}); dili Ayarlar'dan değiştir.` : `Subtitle language = conversation language (${lang.toUpperCase()}).`}</div>
            </div>
          )}
        </div>

        {busy && s.status === "active" && <div className="ai-thinking glass" role="status">{auto ? (tr ? "AI iki tarafı oynuyor…" : "AI is playing both sides…") : (tr ? `${sc.npc.name} düşünüyor…` : `${sc.npc.name} is thinking…`)}</div>}
        {aiError && s.status === "active" && !busy && <button className="ai-err" role="alert" onClick={() => go("diag")}>{tr ? "Bu tur AI'sız (kural motoruyla) oynandı — " : "This turn ran without AI — "}{aiError}</button>}

        {showTranscript && (
          <div className="transcript-pop glass" role="log" aria-label={tr ? "Konuşma geçmişi" : "Transcript"}>
            {s.transcript.map((m, i) => (
              <div key={i} className={`ln ${m.role}`}><b>{m.role === "npc" ? sc.npc.name : m.auto ? (tr ? "AI (senin rolünde)" : "AI (as you)") : (tr ? "Sen" : "You")}{m.move && m.move !== "free_speech" ? ` · ${moveName(m.move)}` : ""}</b>{m.text || <i style={{ opacity: .6 }}>{t("silence", lang)}</i>}</div>
            ))}
          </div>
        )}
        {showChoices && s.status === "active" && (
          <div className="choices-pop glass" role="menu" aria-label={tr ? "Hamleler" : "Moves"}>
            <div className="row between wrap" style={{ marginBottom: 8, gap: 6 }}><span className="h2" style={{ margin: 0, color: "rgba(239,232,218,.7)" }}>{tr ? "Hazır hamleler" : "Suggested moves"}</span>
              <div className="row wrap" style={{ gap: 4 }}>{TONES.map((x) => <button key={x} className={`btn sm glass ${tone === x ? "on" : ""}`} onClick={() => setTone(x)}>{vocab?.tones?.[x]?.[lang] || x}</button>)}</div></div>
            <div className="grid2">
              {moves.map((m) => <button key={m} className={`choice ${coach && m === best ? "best" : ""}`} onClick={() => act(m)} role="menuitem" disabled={busy}>{moveName(m)}{coach && optMap[m] && mode === "analyst" && <small> · U {Math.round(optMap[m].utility)}</small>}</button>)}
            </div>
          </div>
        )}

        {s.status === "ended" && mode === "cinematic" && (
          <div className="end-banner glass" role="dialog" aria-label={t("ended", lang)}>
            <div className="eyebrow">{t("ended", lang)}</div>
            <div className="h3" style={{ color: "#f1ebe0", margin: "6px 0" }}>{OUTCOME[s.outcome?.type || ""]?.[tr ? 0 : 1] || s.outcome?.type}</div>
            <div style={{ fontFamily: "var(--display)", fontSize: 54, color: "var(--gold2)", lineHeight: 1 }}>{s.scores?.total}</div>
            <div className="row wrap" style={{ justifyContent: "center", marginTop: 14 }}>
              <button className="btn primary" onClick={() => { setMode("analyst"); setTab("result"); }}>{tr ? "Analizi incele" : "Review analysis"}</button>
              <button className="btn glass" onClick={() => { setMode("analyst"); setTab("timeline"); }}>{tr ? "Bir kararı farklı oyna" : "Replay a decision"}</button>
              <button className="btn glass" onClick={restart}>{tr ? "Baştan" : "Restart"}</button>
              <button className="btn glass" onClick={() => go("studio", { tab: "library" })}>{tr ? "Yeni sahne" : "New scene"}</button>
            </div>
          </div>
        )}

        {decision && s.status === "active" && !showChoices && (() => {
          const ranked = (s.options || []).map((o) => o.move).filter((m) => moves.includes(m) && m !== "walk_away");
          const picks = [...ranked.slice(0, 2), moves.includes("walk_away") ? "walk_away" : ranked[2]].filter(Boolean) as string[];
          decisionPicks.current = picks;
          const left = Math.max(0, DECISION_SECONDS - (now - decision.at) / 1000);
          return (
            <div className="decision" role="group" aria-label={tr ? "Karar anı" : "Decision moment"}>
              <div className="dq">{tr ? "Ne yaparsın?" : "What do you do?"} <span className="note">{tr ? "ya da kendi cümleni söyle" : "or say it in your own words"}</span></div>
              <div className="dopts">
                {picks.map((m, i) => (
                  <button key={m} className="dopt" onClick={() => act(m)} title={`${i + 1}`}>
                    <kbd>{i + 1}</kbd><span>{sc.win.type === "connection" && m === "propose" ? moveName(m) : (CHOICE[m]?.[tr ? 0 : 1] || moveName(m))}</span>
                  </button>
                ))}
              </div>
              <div className="dbar"><i style={{ width: `${(left / DECISION_SECONDS) * 100}%` }} /></div>
            </div>
          );
        })()}

        <div className="ov bc">
          {subs.on && subs.player && playerIsLast && lastPlayer?.text && (
            <div className="sub2 player" style={{ ["--subsize" as any]: `${Math.round(subs.size * 0.82)}px` }}>{subs.who && <span className="who" style={{ color: "var(--steel2, #9fb3c8)" }}>{lastPlayer.auto ? (tr ? "AI (senin rolünde)" : "AI (as you)") : (tr ? "Sen" : "You")}</span>}{lastPlayer.text}</div>
          )}
          {subs.on && lastNpc && !playerIsLast && (
            <div className="sub2" style={{ ["--subsize" as any]: `${subs.size}px` }} key={s.transcript.length} aria-live="polite" data-testid="subtitle">
              {subs.who && <span className="who">{sc.npc.name}</span>}{lastNpc.text}
            </div>
          )}
          {err && <div className="err" role="alert">{err}</div>}
          {s.status === "active" && (
            <div className="inputbar">
              <button className={`micbtn ${listening ? "on" : ""}`} onClick={mic} aria-pressed={listening} aria-label={tr ? "Konuş (M)" : "Speak (M)"} title={tr ? "Konuş (M)" : "Speak (M)"}>{listening ? "●" : "🎙"}</button>
              <input ref={inputRef} value={text} placeholder={listening ? t("listening", lang) : auto ? (tr ? "Otomatik mod — yazarsan kontrolü alırsın" : "Auto mode — type to take control") : t("say", lang)}
                aria-label={tr ? "Söyleyeceğin" : "Your line"} data-testid="say"
                onFocus={() => setTyping(true)} onBlur={() => setTyping(false)}
                onChange={(e) => { if (!text && e.target.value) { stopSpeaking(); if (auto) setAuto(false); } setText(e.target.value); }}
                onKeyDown={(e) => { if (e.key === "Enter" && !e.ctrlKey && text.trim()) act("free_speech"); if (e.key === "Escape") (e.target as HTMLInputElement).blur(); }} disabled={busy} />
              {neg && <input className="mono offer-in" value={offer} placeholder={t("offer", lang)} onChange={(e) => setOffer(e.target.value)} aria-label={t("offer", lang)} />}
              <button className="sendbtn" onClick={() => act("free_speech")} disabled={busy || (!text.trim() && !offer.trim())}>{t("send", lang)}</button>
            </div>
          )}
        </div>

        <div className="ov bl">
          <button className={`btn sm glass ${showTranscript ? "on" : ""}`} onClick={() => setShowTranscript(!showTranscript)} title="H">{tr ? "Geçmiş" : "History"} <kbd>H</kbd></button>
          {s.status === "active" && <button className={`btn sm glass ${handsFree ? "on" : ""}`} onClick={toggleHandsFree} disabled={!sttSupported()} title={tr ? "Eller serbest: sen konuşunca dinler, susunca gönderir" : "Hands-free: listens and sends when you pause"}>{tr ? "Eller serbest" : "Hands-free"}</button>}
        </div>

        {s.status === "active" && (
          <div className="ov br">
            <button className={`btn sm glass ${showChoices ? "on" : ""}`} onClick={() => setShowChoices(!showChoices)} title="O">{tr ? "Hamleler" : "Moves"} <kbd>O</kbd></button>
            {!auto ? <button className="btn sm glass" onClick={() => { setAuto(true); setPaused(false); }} title={tr ? "AI iki tarafı oynasın" : "AI plays both sides"}>▶ {tr ? "Otomatik" : "Auto"}</button>
              : <><button className="btn sm glass" onClick={togglePause} title="Space">{paused ? `▶ ${tr ? "Sürdür" : "Resume"}` : `❚❚ ${tr ? "Duraklat" : "Pause"}`}</button>
                <button className="btn sm primary" onClick={() => { setAuto(false); setPaused(false); stopSpeaking(); inputRef.current?.focus(); }}>{tr ? "Kontrolü al" : "Take control"}</button></>}
            <button className="btn sm glass" onClick={replay} title="R" disabled={!lastNpc}>↻ {tr ? "Tekrarla" : "Repeat"}</button>
            <button className="btn sm glass" onClick={() => act("stay_silent")} title={tr ? "Sessiz kal; karşı taraf devam etsin" : "Stay silent; let them continue"} disabled={busy}>{tr ? "Devam" : "Continue"} …</button>
            <button className="btn sm glass" onClick={openAdviser} title="Ctrl+J">{tr ? "Koça sor" : "Ask coach"}</button>
            <button className="btn sm glass" onClick={restart} title={tr ? "Baştan başlat" : "Restart"} aria-label={tr ? "Baştan başlat" : "Restart"}>↺</button>
            <button className="btn sm danger glass" onClick={end} disabled={busy}>{tr ? "Sahneyi bitir" : "End scene"}</button>
          </div>
        )}
        {/* mobile-only compact controls (bottom corners hidden on small screens) */}
        <div className="ov mobile-ctl">
          {s.status === "active" && <button className="btn sm glass" onClick={() => setShowChoices(!showChoices)}>{tr ? "Hamleler" : "Moves"}</button>}
          <button className="btn sm glass" onClick={() => { if (mode === "cinematic") setModeS("tactical"); setSheet(true); }}>{tr ? "Panel" : "Panel"} ▴</button>
          {s.status === "active" && <button className="btn sm danger glass" onClick={end} disabled={busy}>{tr ? "Bitir" : "End"}</button>}
        </div>
      </section>

      <aside className="ctx" aria-label={tr ? "Bağlam paneli" : "Context panel"}>
        <span className="grab" role="button" aria-label={tr ? "Paneli kapat" : "Close panel"} onClick={() => setSheet(false)}
          onTouchStart={(e) => { touchY.current = e.touches[0].clientY; }}
          onTouchEnd={(e) => { if (touchY.current !== null && e.changedTouches[0].clientY - touchY.current > 50) setSheet(false); touchY.current = null; }} />
        <div className="ctx-tabs" role="tablist">
          {tabsFor.map(([k, l]) => <button key={k} role="tab" aria-selected={curTab === k} className={curTab === k ? "on" : ""} onClick={() => setTab(k)}>{l}</button>)}
        </div>
        <div className="ctx-body" key={curTab}>
          {curTab === "context" && <>
            <Sec t={tr ? "Hedefin" : "Your objective"}><div style={{ fontSize: 14, lineHeight: 1.55 }}>{L(sc.objective, lang)}</div></Sec>
            <Sec t={tr ? "Durum" : "Situation"}><div className="muted" style={{ fontSize: 13, lineHeight: 1.6 }}>{L(sc.briefing, lang)}</div></Sec>
            {neg && <Sec t={tr ? "Rakamlar" : "Facts"}><div className="kv">
              <span className="k">{tr ? "Birim" : "Unit"}</span><span>{neg.unit}</span>
              <span className="k">{tr ? "Hedefin" : "Your target"}</span><span className="mono">{neg.player_target}</span>
              <span className="k">{tr ? "Çekilme noktan" : "Walk-away point"}</span><span className="mono">{neg.player_reservation}</span>
              <span className="k">{t("npcOffer", lang)}</span><span className="mono" style={{ color: "var(--gold2)" }}>{s.npc_offer ?? neg.npc_anchor}</span>
            </div><div className="note" style={{ marginTop: 6 }}>{tr ? "Çekilme noktası: anlaşmasız alternatifinin (BATNA) sana bıraktığı sınır." : "Walk-away point: the limit set by your no-deal alternative (BATNA)."}</div></Sec>}
            {s.history && s.history.sessions > 0 && <Sec t={tr ? "İlişki geçmişi" : "Relationship history"}><div className="fact">{s.history.sessions} {t("previousEncounters", lang)}</div></Sec>}
            {coach && coachData?.next && s.status === "active" && <Sec t={tr ? "Koçun önerisi" : "Coach suggests"}><div className="infer">{moveName(coachData.next.move)} — {coachData.next.why}</div></Sec>}
          </>}
          {curTab === "observe" && <>
            <div className="legend"><span><i />{tr ? "gözlenen" : "observed"}</span><span><i className="inf" />{tr ? "simülasyon tahmini" : "simulated estimate"}</span></div>
            <Sec t={tr ? "Şu an" : "Right now"}>
              <div className="fact">{nv(nonverbal.expression, lang)} · {nv(nonverbal.posture, lang)} · {nv(nonverbal.gaze, lang)}{nonverbal.gesture !== "none" ? ` · ${nv(nonverbal.gesture, lang)}` : ""}</div>
              <div className="infer">{tr ? "Gerilim" : "Tension"} {MOOD[s.mood.tension]?.[tr ? 0 : 1]} · {tr ? "katılım" : "engagement"} {MOOD[s.mood.engagement]?.[tr ? 0 : 1]} — {L(s.mood.note, lang)}</div>
              <div className="note">{tr ? "Tek bir sinyal niyet kanıtı değildir; kümelere ve kişinin kendi taban çizgisine bak." : "One signal is not proof of intent; look for clusters against a baseline."}</div>
            </Sec>
            {tacticLog.length > 0 && coach && <Sec t={tr ? "Fark edilen taktikler" : "Tactics spotted"}>{[...new Set(tacticLog)].slice(0, 3).map((tid) => <div key={tid} className="infer"><b>{vocab?.tactics?.[tid]?.[lang] || tid}</b> — {tr ? vocab?.tactics?.[tid]?.counter_tr : vocab?.tactics?.[tid]?.counter_en}</div>)}</Sec>}
            <Sec t={tr ? "Kanıt / ipuçları" : "Evidence"}>
              {s.tree.flatMap((n) => n.cues.map((c) => ({ ...c, turn: n.turn }))).reverse().slice(0, 10).map((c, i) => <div key={i} className="obs-line"><span className="tn">T{c.turn}</span><span>{L(c.label, lang)}</span></div>)}
              {!s.tree.some((n) => n.cues.length) && <div className="note">{tr ? "Henüz kanıt yok. Soru sor ya da sessiz kal." : "No evidence yet."}</div>}
            </Sec>
            <Sec t={tr ? "Senin tahminlerin" : "Your estimates"}>
              {s.beliefs.map((b) => (
                <div key={b.id} style={{ margin: "8px 0" }}>
                  <div style={{ fontSize: 13 }}>{L(b.text, lang)}</div>
                  <div className="row"><input type="range" min={1} max={99} value={Math.round(b.player * 100)} onChange={(e) => setBelief(b.id, +e.target.value / 100)} style={{ flex: 1 }} aria-label={L(b.text, lang)} /><span className="mono" style={{ color: "var(--gold2)", width: 38, textAlign: "right" }}>{Math.round(b.player * 100)}%</span></div>
                </div>
              ))}
              <div className="note">{tr ? "Sahne sonunda tahminlerinin isabeti (kalibrasyon) puanlanır." : "Your calibration is scored at the end."}</div>
            </Sec>
          </>}
          {curTab === "choices" && <>
            <Sec t={t("tone", lang)}><div className="row wrap" style={{ gap: 5 }}>{TONES.map((x) => <button key={x} className={`chip ${tone === x ? "on" : ""}`} onClick={() => setTone(x)}>{vocab?.tones?.[x]?.[lang] || x}</button>)}</div></Sec>
            <Sec t={tr ? "Stratejik seçenekler" : "Strategic options"}>
              {moves.map((m) => <button key={m} className={`btn ${coach && m === best ? "gold-edge" : ""}`} style={{ width: "100%", justifyContent: "space-between", marginBottom: 6 }} onClick={() => act(m)} disabled={busy || s.status !== "active"}>
                <span>{moveName(m)}</span>{coach && m === best && <span className="note" style={{ color: "var(--gold)" }}>{tr ? "önerilen" : "suggested"}</span>}</button>)}
            </Sec>
          </>}
          {curTab === "history" && <Sec t={tr ? "Konuşma" : "Conversation"}>
            {s.transcript.map((m, i) => <div key={i} style={{ marginBottom: 10, fontSize: 13, lineHeight: 1.5 }}><div className="h2" style={{ margin: 0, color: m.role === "npc" ? "var(--gold)" : "var(--steel)" }}>{m.role === "npc" ? sc.npc.name : (tr ? "Sen" : "You")} · T{m.turn}</div>{m.text || <i className="dim">{t("silence", lang)}</i>}
              {m.coach_note && <div className="note" style={{ fontStyle: "italic" }}>↳ {L(m.coach_note, lang)}</div>}</div>)}
          </Sec>}
          {curTab === "dossier" && <Dossier d={dossier} lang={lang} />}
          {curTab === "notes" && <Sec t={tr ? "Taktik notların" : "Tactical notes"}>
            <textarea className="in" rows={12} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder={tr ? "BATNA'n, karşı tarafın olası BATNA'sı, verilebilecek tavizler, kırmızı çizgiler, doğrulanması gereken iddialar…" : "Your BATNA, theirs, tradeable concessions, red lines, claims to verify…"} />
            <div className="note" style={{ marginTop: 6 }}>{tr ? "Notlar bu sahneye özel olarak bu bilgisayarda saklanır." : "Notes are saved for this scene on this computer."}</div>
          </Sec>}
          {curTab === "timeline" && <Sec t={tr ? "Karar zaman çizelgesi" : "Decision timeline"}>
            <div className="timeline">
              {s.tree.map((n) => {
                const alt: any = n.alternatives?.[0];
                const chosenU = (n.chosen as any).utility;
                const good = chosenU === undefined || !alt ? true : chosenU >= alt.utility - 5;
                return (
                  <div key={n.turn} className={`tl-item ${good ? "good" : "bad"}`}>
                    <div className="h"><span>T{n.turn} · {moveName(n.chosen.move)}</span><button className="btn sm" onClick={() => branchFrom(n.turn)} disabled={busy} title={tr ? "Bu karardan önceki ana dön ve farklı oyna" : "Go back to just before this decision"}>{tr ? "Farklı dene" : "Try differently"}</button></div>
                    {n.player && <div className="note">“{n.player}”</div>}
                    <div style={{ marginTop: 3 }}>{n.npc}</div>
                    {n.cues.length > 0 && <div className="note">⟶ {n.cues.map((c) => L(c.label, lang)).join(" · ")}</div>}
                    {!good && alt && <div className="infer" style={{ fontSize: 12 }}>{tr ? "Daha iyi bir alternatif:" : "A better alternative:"} {moveName(alt.move)}</div>}
                  </div>
                );
              })}
              {!s.tree.length && <div className="note">{tr ? "Henüz karar yok." : "No decisions yet."}</div>}
            </div>
          </Sec>}
          {curTab === "decisions" && <Sec t={t("metricsTitle", lang)}>
            <MetricsTable rows={(s.options || []).slice(0, 10)} lang={lang} highlight={best} onPick={s.status === "active" ? (m) => act(m.move) : undefined} />
            <div className="note" style={{ marginTop: 8 }}>{t("simAssumption", lang)}</div>
            <div style={{ marginTop: 6 }}><Tex src="U = B - 0.7\,R + 40\,IG + 0.2\,LT" /></div>
          </Sec>}
          {curTab === "probs" && <>
            <div className="legend"><span><i className="you" />{tr ? "senin tahminin" : "your estimate"}</span><span><i />{tr ? "kanıta göre model" : "evidence model"}</span></div>
            {s.beliefs.map((b) => (
              <div key={b.id} className="prob"><span>{L(b.text, lang)}</span><span className="mono" style={{ textAlign: "right" }}>{Math.round(b.engine * 100)}%</span>
                <div className="track"><i style={{ left: `${b.player * 100}%` }} /><b style={{ left: `${b.engine * 100}%` }} /></div></div>
            ))}
            <div className="note" style={{ marginTop: 10 }}>{tr ? "Bunlar simülasyonun Bayes tahminleridir; gerçek bir kişinin zihni hakkında ölçüm değildir." : "Simulated Bayesian estimates, not measurements of a real mind."}</div>
            <div style={{ marginTop: 6 }}><Tex src="P(H\mid E) = \frac{P(E\mid H)\,P(H)}{P(E)}" /></div>
          </>}
          {curTab === "coach" && (coachData?.headline ? <>
            <Sec t={tr ? "Son tur" : "Last turn"}><div style={{ fontWeight: 600 }}>{coachData.headline}</div><div className="note" style={{ color: String(coachData.verdict || "").startsWith(tr ? "İyi" : "Good") ? "var(--good)" : "var(--warn)" }}>{coachData.verdict}</div>
              {coachData.reaction?.map((r: string, i: number) => <div key={i} className="infer">{r}</div>)}</Sec>
            {coachData.evidence?.length > 0 && <Sec t={tr ? "Bayes güncellemesi" : "Bayes update"}>{coachData.evidence.map((e: any, i: number) => <div key={i} style={{ fontSize: 12.5, margin: "6px 0" }}><div className="muted">{e.cue} → <b>{e.hypothesis}</b>: {Math.round(e.before * 100)}% → {Math.round(e.after * 100)}%</div>{e.formula && <Tex src={e.formula} />}</div>)}</Sec>}
            {coachData.tactics?.map((x: any) => <div key={x.id} className="alert" style={{ margin: "6px 0", fontSize: 12.5 }}><b>{x.name}</b><br />{x.counter} <a href="#" onClick={(ev) => { ev.preventDefault(); go("academy", { core: x.id }); }}>{tr ? "Ders →" : "Lesson →"}</a></div>)}
            {coachData.note && <div className="note">{coachData.note}</div>}
          </> : <div className="note">{tr ? "İlk hamlenden sonra koç burada ne olduğunu açıklar." : "After your first move the coach explains what happened."}</div>)}
          {curTab === "sources" && <>
            <Sec t={tr ? "Bu sahnenin kavramları" : "Concepts in this scene"}>
              {(sc as any).concepts?.length ? (sc as any).concepts.map((c: string) => <button key={c} className="btn sm" style={{ margin: "0 6px 6px 0" }} onClick={() => go("academy", { core: c })}>{c}</button>) : <div className="note">—</div>}
            </Sec>
            {coachData?.concept && <Sec t={tr ? "Son turla ilgili kavram" : "Concept for the last turn"}><a href="#" onClick={(e) => { e.preventDefault(); go("academy", { core: coachData.concept.id }); }}>{coachData.concept.title}</a></Sec>}
            {(s as any).analysis?.passages && <Sec t={tr ? "Kitap pasajları" : "Book passages"}>{(s as any).analysis.passages.slice(0, 8).map((p: any) => <div key={p.chunk_id} className="obs-line"><span className="tn">P{p.chunk_id}</span><span>{p.book} — {p.chapter}</span></div>)}</Sec>}
            <button className="btn" onClick={openAdviser}>{tr ? "Danışmana kavramı sor" : "Ask the adviser"}</button>
          </>}
          {curTab === "result" && s.status === "ended" && <>
            <Sec t={t("outcome", lang)}><div className="h3">{OUTCOME[s.outcome?.type || ""]?.[tr ? 0 : 1] || s.outcome?.type}</div>{s.outcome?.deal != null && <div className="mono">{s.outcome.deal} {neg?.unit}</div>}
              <div style={{ fontFamily: "var(--display)", fontSize: 46, color: "var(--gold2)" }}>{s.scores?.total}</div></Sec>
            {s.scores && Object.entries(s.scores).filter(([k]) => k !== "total").map(([k, v]) => <div key={k} className="score-row"><span className="muted">{SCORE[k]?.[tr ? 0 : 1] || k}</span><Bar v={v as number} kind="gold" /><span className="mono">{v as number}</span></div>)}
            <div className="row wrap" style={{ marginTop: 12 }}>
              <button className="btn primary" onClick={() => go("analysis")}>{tr ? "Tam analiz" : "Full analysis"}</button>
              <button className="btn" onClick={() => setTab("timeline")}>{tr ? "Bir kararı farklı oyna" : "Replay a decision"}</button>
              <button className="btn" onClick={() => go("tree")}>{t("nav_tree", lang)}</button><button className="btn" onClick={() => go("intel")}>{t("nav_intel", lang)}</button>
            </div>
          </>}
        </div>
      </aside>
    </div>
  );
}

function Sec({ t: title, children }: { t: string; children: ReactNode }) {
  return <section className="ctx-sec"><div className="h2">{title}</div>{children}</section>;
}

function Dossier({ d, lang }: { d: any; lang: any }) {
  const tr = lang === "tr";
  if (!d) return <div className="note"><span className="spinner" /> {tr ? "Dosya yükleniyor…" : "Loading dossier…"}</div>;
  const B: Record<string, string> = { expression: tr ? "yüz" : "face", posture: tr ? "duruş" : "posture", gaze: tr ? "bakış" : "gaze", gesture: tr ? "jest" : "gesture" };
  return <>
    <div className="legend"><span><i />{tr ? "gözlenen bilgi" : "observed"}</span><span><i className="inf" />{tr ? "simülasyon çıkarımı" : "simulated inference"}</span></div>
    <Sec t={tr ? "Kimlik" : "Identity"}><div className="fact">{d.identity?.name}{d.identity?.age ? `, ${d.identity.age}` : ""}{d.identity?.role ? ` — ${d.identity.role}` : ""}</div></Sec>
    {d.background && <Sec t={tr ? "Arka plan" : "Background"}><div className="fact" style={{ whiteSpace: "pre-wrap" }}>{d.background}</div></Sec>}
    <Sec t={tr ? "Gözlenen davranış" : "Observed behaviour"}>
      {(d.observed || []).map((o: any, i: number) => <div key={i} className="obs-line"><span className="tn">T{o.turn}</span><span>{Object.entries(o.body || {}).filter(([, v]) => v && v !== "none").map(([k, v]) => `${B[k] || k}: ${nv(v as string, lang)}`).join(" · ")}</span></div>)}
      {!(d.observed || []).length && <div className="note">—</div>}
    </Sec>
    <Sec t={tr ? "Konuşma geçmişi" : "Conversation history"}>
      {(d.conversation || []).slice(-6).map((c: any, i: number) => <div key={i} className="obs-line"><span className="tn">T{c.turn}</span><span><b>{c.role === "npc" ? d.identity?.name : (tr ? "Sen" : "You")}:</b> {c.text}</span></div>)}
    </Sec>
    <Sec t={tr ? "İlişki geçmişi" : "Relationship history"}>{d.relationship && Object.keys(d.relationship).length ? <div className="fact">{tr ? "Önceki karşılaşmalar" : "Previous encounters"}: {d.relationship.sessions ?? "—"}{d.relationship.trust != null ? ` · ${tr ? "güven" : "trust"} ${Math.round(d.relationship.trust)}` : ""}{d.relationship.respect != null ? ` · ${tr ? "saygı" : "respect"} ${Math.round(d.relationship.respect)}` : ""}</div> : <div className="note">{tr ? "İlk karşılaşma." : "First encounter."}</div>}</Sec>
    {d.context && <Sec t={tr ? "İlgili bağlam" : "Relevant context"}><div className="fact">{typeof d.context === "string" ? d.context : d.context.briefing}</div></Sec>}
    <Sec t={tr ? "Olası motivasyonlar" : "Possible motivations"}>{(d.motivations || []).map((m: any) => <div key={m.id} className="infer">{m.text} — <span className="mono">{Math.round((m.estimate ?? 0) * 100)}%</span>{m.probes?.length ? <span className="note"> ({tr ? "test eden hamleler" : "tested by"}: {m.probes.slice(0, 3).join(", ")})</span> : null}</div>)}</Sec>
    {d.note && <div className="note">{d.note}</div>}
  </>;
}
