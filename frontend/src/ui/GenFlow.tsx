// Scenario generation shared by every screen.
// The backend runs generation as a job and reports the stage it is actually in; we only show those stages
// (no invented percentages). Failures show the real cause, keep the user's prompt and selections, and offer an
// explicitly labelled offline template.
import { useEffect, useRef, useState } from "react";
import { api, type GenFail, type Lang } from "../api";
import { useApp } from "../App";

const KIND_TR: Record<string, string> = { auth: "API anahtarı", no_key: "API anahtarı yok", model: "Model", rate: "İstek sınırı", overloaded: "Sunucu yoğun",
  truncated: "Cevap kesildi", json: "Bozuk cevap", network: "Bağlantı", other: "Hata" };
const STAGE: Record<string, [string, string]> = {
  queued: ["Sıraya alındı", "Queued"], validating: ["İstek doğrulanıyor", "Validating request"],
  planning: ["İstek yorumlanıyor, karakter ve mekân seçiliyor", "Interpreting request, choosing character and location"],
  writing: ["AI'a bağlanılıyor ve senaryo yazılıyor", "Contacting AI and writing the scenario"],
  validating_output: ["Çıktı doğrulanıyor", "Validating output"], casting: ["Karakter ve figür atanıyor", "Selecting characters"],
  media: ["Görsel ve klipler hazırlanıyor", "Preparing available media"], ready: ["Hazır", "Ready"], starting: ["Simülasyon başlatılıyor", "Starting simulation"],
};

export type GenPayload = { mode: "compose" | "generate" | "suggestion"; lang: Lang; text?: string; category?: string; environment?: string; difficulty?: number;
  brief?: string; cast_id?: string; place_id?: string; objective?: string; atmosphere?: string; suggestion?: any; offline?: boolean };
type JobState = { id: string; stage: string; log: { stage: string; t: number; note?: string }[]; done: boolean; elapsed: number; stages: string[]; result?: any; fail?: GenFail; mode: string };

export function useGeneration() {
  const { lang, setSession, go } = useApp();
  const [job, setJob] = useState<JobState | null>(null);
  const [fail, setFail] = useState<GenFail | null>(null);
  const [busy, setBusy] = useState(false);
  const [starting, setStarting] = useState(false);
  const last = useRef<GenPayload | null>(null);
  const alive = useRef(true);
  useEffect(() => () => { alive.current = false; }, []);

  const run = async (p: GenPayload, opts: { autostart?: boolean; autoplay?: boolean } = { autostart: true }) => {
    last.current = p;
    setBusy(true); setFail(null); setJob(null);
    try {
      const { id } = await api.genStart(p);
      for (;;) {
        await new Promise((r) => setTimeout(r, 700));
        if (!alive.current) return null;
        const j = await api.genJob(id);
        setJob(j);
        if (j.done) {
          if (j.fail) { setFail(j.fail); return null; }
          if (opts.autostart !== false) {
            setStarting(true);
            const s = await api.start(j.result.id, lang);
            setSession(s); go("sim", opts.autoplay ? { autoplay: true } : undefined);
          }
          return j.result;
        }
      }
    } catch (e: any) {
      setFail({ failed: true, kind: "other", error: e.message, offline_available: true });
      return null;
    } finally { if (alive.current) { setBusy(false); setStarting(false); } }
  };
  const retry = () => last.current && run({ ...last.current, offline: false });
  const offline = () => last.current && run({ ...last.current, offline: true });
  return { run, job, fail, busy, starting, retry, offline, clearFail: () => setFail(null) };
}

export function GenProgress({ job, starting, mode }: { job: JobState | null; starting?: boolean; mode?: string }) {
  const { lang } = useApp();
  const tr = lang === "tr";
  const stages = (job?.stages || ["validating", "planning", "writing", "validating_output", "casting", "media", "ready"])
    .filter((s) => s !== "planning" || (job?.mode || mode) === "compose");
  const list = [...stages, "starting"];
  const cur = starting ? "starting" : job?.stage || "validating";
  const ci = list.indexOf(cur);
  const at = (s: string) => job?.log.find((l) => l.stage === s);
  return (
    <div className="gen-progress" role="status" aria-live="polite">
      <div className="row between"><div className="h2" style={{ margin: 0 }}>{tr ? "Senaryo hazırlanıyor" : "Preparing scenario"}</div>
        <span className="mono note">{job ? `${job.elapsed.toFixed(0)} sn` : ""}</span></div>
      <ul className="gen-steps">
        {list.map((s, i) => (
          <li key={s} className={i < ci || (s === "ready" && ci > i) ? "done" : i === ci ? "cur" : ""}>
            <span className="m" /><span>{STAGE[s]?.[tr ? 0 : 1] || s}{i === ci && at(s)?.note ? <span className="note"> — {at(s)!.note}</span> : null}</span>
            <span className="t">{at(s) ? `${at(s)!.t.toFixed(1)}s` : ""}</span>
          </li>
        ))}
      </ul>
      {cur === "writing" && <div className="note" style={{ marginTop: 8 }}>{tr ? "Claude tam bir senaryo yazıyor; bu adım genellikle 20–90 saniye sürer. Bu sırada uygulamanın geri kalanını kullanabilirsin." : "Claude is writing a full scenario; usually 20–90 s."}</div>}
    </div>
  );
}

export function GenError({ fail, onRetry, onOffline, busy }: { fail: GenFail; onRetry: () => void; onOffline: () => void; busy?: boolean }) {
  const { lang, go } = useApp();
  const tr = lang === "tr";
  return (
    <div className="card" role="alert" style={{ borderColor: "rgba(194,122,110,.45)", marginBottom: 14 }}>
      <div className="h2" style={{ color: "var(--bad)" }}>{tr ? "Senaryo AI ile üretilemedi" : "The AI could not generate the scenario"} · {tr ? KIND_TR[fail.kind] || fail.kind : fail.kind}</div>
      <div style={{ fontSize: 13.5, lineHeight: 1.55 }}>{fail.error}</div>
      <div className="note" style={{ marginTop: 6 }}>{tr ? "Yazdığın metin ve seçimlerin korunuyor." : "Your text and selections are kept."}</div>
      {fail.detail && <details style={{ marginTop: 6 }}><summary className="note" style={{ cursor: "pointer" }}>{tr ? "Teknik ayrıntı" : "Technical detail"}</summary><pre className="mono" style={{ whiteSpace: "pre-wrap", fontSize: 11.5 }}>{fail.detail}</pre></details>}
      <div className="row wrap" style={{ marginTop: 12 }}>
        {fail.kind !== "no_key" && <button className={`btn ${busy ? "is-loading" : ""}`} onClick={onRetry} disabled={busy}>{tr ? "Tekrar dene" : "Retry"}</button>}
        {(fail.kind === "auth" || fail.kind === "no_key" || fail.kind === "model") && <button className="btn primary" onClick={() => go("settings")}>{tr ? "API anahtarını düzelt" : "Fix API key"}</button>}
        {fail.offline_available && <button className="btn outline" onClick={onOffline} disabled={busy}>{tr ? "AI'sız devam et · etiketli çevrimdışı şablon" : "Continue without AI · labelled offline template"}</button>}
        <button className="btn ghost" onClick={() => go("diag")}>{tr ? "Teşhis" : "Diagnostics"}</button>
      </div>
    </div>
  );
}

/** Natural-language scene composer with collapsed advanced controls and a prominent GENERATE & PLAY. */
export function Composer({ category, placeholder, compact }: { category?: string; placeholder?: string; compact?: boolean }) {
  const { lang } = useApp();
  const tr = lang === "tr";
  const draftKey = "rwse.draft." + (category || "any");
  const [text, setTextS] = useState<string>(() => { try { return localStorage.getItem(draftKey) || ""; } catch { return ""; } });
  const setText = (v: string) => { setTextS(v); try { localStorage.setItem(draftKey, v); } catch { /* */ } };
  const g = useGeneration();
  const go = () => text.trim() && g.run({ mode: "compose", lang, text, category });
  return (
    <div style={{ marginBottom: compact ? 0 : 18 }}>
      <div className="composer">
        <textarea className="in" rows={compact ? 2 : 3} value={text} onChange={(e) => setText(e.target.value)} aria-label={tr ? "Sahne tarifi" : "Scene description"}
          onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); go(); } }}
          placeholder={placeholder || (tr ? "Sahneyi kendi cümlelerinle anlat. Örn: Nişantaşı'nda şık bir kitapçıda felsefe raflarına bakan zeki bir kadınla konuşma başlatıyorum. Mesafeli, hemen açılmıyor."
            : "Describe the scene in your own words.")} />
        <div className="bar2">
          <span className="note" style={{ flex: 1 }}>{tr ? "AI isteği yorumlar, mevcut karakter ve mekânlarından seçer, senaryoyu yazar ve başlatır." : "The AI interprets, casts from your characters and locations, writes and starts it."} <kbd>Ctrl</kbd>+<kbd>Enter</kbd></span>
          <button className={`btn primary lg ${g.busy ? "is-loading" : ""}`} onClick={go} disabled={g.busy || !text.trim()}>{tr ? "Üret ve oyna" : "Generate & play"}</button>
        </div>
      </div>
      {g.busy && <div style={{ marginTop: 12 }}><GenProgress job={g.job} starting={g.starting} mode="compose" /></div>}
      {g.fail && <div style={{ marginTop: 12 }}><GenError fail={g.fail} busy={g.busy} onRetry={g.retry} onOffline={g.offline} /></div>}
    </div>
  );
}
