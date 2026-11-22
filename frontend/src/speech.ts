// Voice engine: NPC speech (server TTS providers or the browser's voices) + speech recognition.
// Every line goes through the backend's Turkish pre-speech layer first (numbers, dates, acronyms, question intonation).
import { api, type Lang } from "./api";

export type VoiceSettings = { provider: string; rate: number };

// ---- Android app bridge -------------------------------------------------------------------------------------
// Inside the Android APK the page runs in a WebView, which has no Web Speech API. The app injects
// window.RWSEAndroid (native TextToSpeech + SpeechRecognizer) and calls back through window.__rwseNative.
type NativeBridge = { speak(id: string, text: string, lang: string, rate: number, pitch: number): void; stop(): void;
  listen(lang: string): void; stopListening(): void; sttAvailable(): boolean; ttsReady(): boolean };
const native = (): NativeBridge | null => ((window as any).RWSEAndroid as NativeBridge) || null;
export const isAndroidApp = () => !!native();
const nativeSpeak: Record<string, { start: () => void; end: () => void; started: boolean }> = {};
let nativeStt: { onText: (t: string, f: boolean) => void; onEnd: () => void } | null = null;
(window as any).__rwseNative = {
  onSpeak(id: string, ev: string) {
    const h = nativeSpeak[id]; if (!h) return;
    if (ev === "start" && !h.started) { h.started = true; h.start(); }
    if (ev === "done" || ev === "error") { delete nativeSpeak[id]; h.end(); }
  },
  onStt(text: string, final: boolean) { nativeStt?.onText(text, final); },
  onSttEnd(_code: number) { const h = nativeStt; nativeStt = null; h?.onEnd(); },
};

function speakNative(sentences: string[], lang: Lang, opts: { rate?: number; pitch?: number; gender?: "m" | "f"; style?: string },
  onStart: () => void, onEnd: () => void) {
  const n = native()!;
  const styleRate: Record<string, number> = { calm: 0.97, warm: 0.98, reserved: 0.95, hesitant: 0.92, irritated: 1.06, playful: 1.04, assertive: 1.03, soft: 0.94 };
  const id = "u" + (++cancelled) + "_" + Date.now();
  nativeSpeak[id] = { start: onStart, end: onEnd, started: false };
  const pitch = (opts.pitch ?? 1) * (opts.gender === "m" ? 0.88 : 1.04);   // Android voices carry no gender metadata
  try { n.speak(id, sentences.join(" ").replace(/\.\.\./g, ", "), lang === "tr" ? "tr-TR" : "en-GB", (opts.rate ?? 1) * (styleRate[opts.style || ""] ?? 1), pitch); }
  catch { delete nativeSpeak[id]; onEnd(); }
}
let current: HTMLAudioElement | null = null;
let cancelled = 0;
export const voiceStats = { lastLatencyMs: 0, lastProvider: "", lastWarnings: [] as string[], lastError: "" };

const FEMALE = /emel|seda|elif|yelda|filiz|zeynep|female|kadın|zira|hazel|susan|libby|sonia|emma|aria|jenny|ava|natasha|sara|clara|google türkçe/i;
const MALE = /ahmet|tolga|cem|male(?!.*female)|erkek|david|george|ryan|guy|thomas|daniel|andrew|brian/i;

/** Best browser voice: Edge's cloud "Online (Natural)" neural voices first, then Google, then local SAPI voices. */
export function browserVoices(lang: Lang) {
  const all = window.speechSynthesis?.getVoices() || [];
  const want = lang === "tr" ? "tr" : "en";
  const vs = all.filter((v) => v.lang.toLowerCase().startsWith(want));
  const score = (v: SpeechSynthesisVoice) => (/natural/i.test(v.name) ? 100 : 0) + (/online/i.test(v.name) ? 40 : 0) + (/google/i.test(v.name) ? 20 : 0) + (v.localService ? 0 : 5);
  return vs.sort((a, b) => score(b) - score(a));
}

export function pickBrowserVoice(lang: Lang, gender?: "m" | "f", preferred?: string) {
  const vs = browserVoices(lang);
  if (preferred) { const p = vs.find((v) => v.name === preferred); if (p) return p; }
  const g = vs.filter((v) => (gender === "m" ? MALE.test(v.name) && !/female/i.test(v.name) : FEMALE.test(v.name)));
  return g[0] || vs[0] || null;
}

function speakBrowser(sentences: string[], lang: Lang, opts: { rate?: number; pitch?: number; gender?: "m" | "f"; voiceName?: string; style?: string },
  onStart: () => void, onEnd: () => void) {
  if (native() && sentences.length) { speakNative(sentences, lang, opts, onStart, onEnd); return; }
  const synth = window.speechSynthesis;
  if (!synth || !sentences.length) { onEnd(); return; }
  synth.cancel();
  const voice = pickBrowserVoice(lang, opts.gender, opts.voiceName);
  const styleRate: Record<string, number> = { calm: 0.97, warm: 0.98, reserved: 0.95, hesitant: 0.92, irritated: 1.06, playful: 1.04, assertive: 1.03, soft: 0.94 };
  let i = 0, started = false;
  const myToken = ++cancelled;
  const next = () => {
    if (myToken !== cancelled) return;
    if (i >= sentences.length) { onEnd(); return; }
    // Chrome's online voices stop after ~14 s per utterance, so each sentence is its own utterance.
    const u = new SpeechSynthesisUtterance(sentences[i++].replace(/\.\.\./g, ", "));
    u.lang = lang === "tr" ? "tr-TR" : "en-GB";
    if (voice) u.voice = voice;
    u.rate = (opts.rate ?? 1) * (styleRate[opts.style || ""] ?? 1);
    u.pitch = opts.pitch ?? 1;
    u.onstart = () => { if (!started) { started = true; onStart(); } };
    u.onend = () => setTimeout(next, 120);        // a short natural pause between sentences
    u.onerror = () => next();
    synth.speak(u);
  };
  next();
}

export async function speakNPC(text: string, lang: Lang, opts: { gender?: "m" | "f"; pitch?: number; rate?: number; style?: string; voiceName?: string },
  onStart: () => void, onEnd: () => void) {
  stopSpeaking();
  const myToken = ++cancelled;
  const t0 = performance.now();
  const cfg = loadVoiceCfg();
  let prep: { text: string; sentences: string[]; warnings: string[] };
  try { prep = await api.ttsPrepare(text, lang); } catch { prep = { text, sentences: [text.replace(/\(.*?\)/g, "")], warnings: [] }; }
  if (myToken !== cancelled) return;
  voiceStats.lastWarnings = prep.warnings;
  if (cfg.provider === "browser") {
    voiceStats.lastProvider = "browser";
    speakBrowser(prep.sentences, lang, { ...opts, rate: (opts.rate ?? 1) * (1 + cfg.rate / 100), voiceName: opts.voiceName || (opts.gender === "m" ? cfg.browserM : cfg.browserF) },
      () => { voiceStats.lastLatencyMs = Math.round(performance.now() - t0); onStart(); }, onEnd);
    return;
  }
  try {
    const r = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, provider: cfg.provider, gender: opts.gender || "f", lang, style: opts.style || "calm" }) });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `HTTP ${r.status}`);
    const blob = await r.blob();
    if (myToken !== cancelled) return;
    const a = new Audio(URL.createObjectURL(blob));
    current = a;
    voiceStats.lastProvider = cfg.provider; voiceStats.lastError = "";
    a.onplay = () => { voiceStats.lastLatencyMs = Math.round(performance.now() - t0); onStart(); };
    a.onended = () => { if (current === a) current = null; onEnd(); };
    a.onerror = () => onEnd();
    await a.play();
  } catch (e: any) {
    voiceStats.lastError = String(e.message || e);
    // the server voice failed: say it with the browser voice and keep the error visible in Diagnostics
    speakBrowser(prep.sentences, lang, opts, onStart, onEnd);
  }
}

/** Stops any NPC speech immediately (barge-in). */
export function stopSpeaking() {
  cancelled++;
  try { native()?.stop(); } catch { /* bridge gone */ }
  for (const k of Object.keys(nativeSpeak)) { const h = nativeSpeak[k]; delete nativeSpeak[k]; h.end(); }
  window.speechSynthesis?.cancel();
  if (current) { current.pause(); current = null; }
}

export type VoiceCfg = { provider: string; rate: number; browserF?: string; browserM?: string; handsFree?: boolean };
export function loadVoiceCfg(): VoiceCfg {
  try { return { provider: "browser", rate: 0, ...(JSON.parse(localStorage.getItem("rwse.voice.cfg") || "{}")) }; } catch { return { provider: "browser", rate: 0 }; }
}
export function saveVoiceCfg(c: VoiceCfg) { try { localStorage.setItem("rwse.voice.cfg", JSON.stringify(c)); } catch { /* ignore */ } }

/** Speech recognition. continuous=true keeps listening (hands-free); onFinal fires after a pause in speech. */
export function makeRecognizer(lang: Lang, onText: (t: string, final: boolean) => void, onEnd: () => void, continuous = false) {
  const n = native();
  if (n && n.sttAvailable()) {
    // Android SpeechRecognizer: one utterance per start(); hands-free mode simply starts it again.
    return {
      start() { nativeStt = { onText, onEnd }; n.listen(lang === "tr" ? "tr-TR" : "en-US"); },
      stop() { try { n.stopListening(); } catch { /* */ } },
    };
  }
  const SR: any = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
  if (!SR) return null;
  const r = new SR();
  r.lang = lang === "tr" ? "tr-TR" : "en-US";
  r.interimResults = true;
  r.continuous = continuous;
  r.onresult = (e: any) => {
    let txt = "", fin = false;
    for (let i = e.resultIndex; i < e.results.length; i++) { txt += e.results[i][0].transcript; fin = fin || e.results[i].isFinal; }
    onText(txt, fin);
  };
  r.onend = onEnd;
  r.onerror = onEnd;
  return r;
}
export const sttSupported = () => { const n = native(); if (n) { try { return n.sttAvailable(); } catch { return false; } }
  return !!((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition); };
