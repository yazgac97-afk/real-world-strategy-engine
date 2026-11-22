// Dockable, resizable, collapsible AI strategic adviser — available on every screen and aware of the current scene.
import { useEffect, useRef, useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { makeRecognizer } from "../speech";

type Pos = "right" | "bottom" | "float";
type Msg = { role: "user" | "assistant"; content: string; ctx?: string; passages?: any[] };

const ACTIONS: { id: string; tr: string; en: string; ptr: string; pen: string }[] = [
  { id: "explain", tr: "Durumu açıkla", en: "Explain situation", ptr: "Şu anki durumu açıkla: karşımdaki kişi ne yapıyor olabilir, hangi sinyaller önemli, neyi bilmiyoruz?", pen: "Explain the current situation: what might the other person be doing, which signals matter, what don't we know?" },
  { id: "alts", tr: "Alternatifler öner", en: "Suggest alternatives", ptr: "Bir sonraki hamlem için 3 farklı seçenek öner; her birinin riskini ve olası tepkisini yaz.", pen: "Suggest 3 different options for my next move with their risks and likely reactions." },
  { id: "analyse", tr: "Cevabımı analiz et", en: "Analyse my response", ptr: "Son söylediğimi analiz et: neyi iyi yaptım, neyi kaçırdım, nasıl daha iyi söylerdim?", pen: "Analyse my last line: what worked, what I missed, how I could say it better." },
  { id: "concept", tr: "İlgili kitap kavramı", en: "Relevant book concept", ptr: "Bu ana en uygun kitap kavramını kaynağıyla açıkla ve burada nasıl uygulanacağını göster.", pen: "Explain the most relevant book concept with its source and how to apply it here." },
  { id: "challenge", tr: "Varsayımlarımı sorgula", en: "Challenge my assumptions", ptr: "Bu sahnede yaptığım varsayımları sorgula; hangi alternatif açıklamalar mümkün?", pen: "Challenge the assumptions I'm making in this scene; which alternative explanations exist?" },
  { id: "exercise", tr: "Takip alıştırması üret", en: "Generate follow-up exercise", ptr: "Bu sahneden sonra çalışmam gereken kısa bir alıştırma tasarla.", pen: "Design a short follow-up exercise for me after this scene." },
];

export default function AdviserDock({ open, setOpen, hideFab }: { open: boolean; setOpen: (b: boolean) => void; hideFab?: boolean }) {
  const { lang, session, go } = useApp();
  const tr = lang === "tr";
  const [pos, setPosS] = useState<Pos>(() => (localStorage.getItem("rwse.dock.pos") as Pos) || "right");
  const [size, setSize] = useState<number>(() => +(localStorage.getItem("rwse.dock.size") || 400));
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [useScene, setUseScene] = useState(true);
  const [listening, setListening] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const inp = useRef<HTMLTextAreaElement>(null);
  const setPos = (p: Pos) => { setPosS(p); localStorage.setItem("rwse.dock.pos", p); };
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs.length, busy]);
  useEffect(() => { if (open) setTimeout(() => inp.current?.focus(), 50); }, [open]);
  const active = session && session.status === "active";
  const ctxLabel = active && useScene ? `${L(session!.scenario.title, lang)} · ${session!.scenario.npc.name}` : (tr ? "genel" : "general");

  const ask = async (q: string) => {
    if (!q.trim() || busy) return;
    setText(""); setBusy(true);
    setMsgs((m) => [...m, { role: "user", content: q, ctx: ctxLabel }]);
    try {
      const r = await api.adviser(q, lang, active && useScene ? session!.id : undefined);
      // progressive reveal of the finished answer (the backend returns the whole answer at once)
      const full: string = r.answer || "";
      setMsgs((m) => [...m, { role: "assistant", content: "", passages: r.passages }]);
      const step = Math.max(6, Math.ceil(full.length / 90));
      for (let i = step; i < full.length + step; i += step) {
        await new Promise((res) => setTimeout(res, 14));
        setMsgs((m) => { const c = [...m]; c[c.length - 1] = { ...c[c.length - 1], content: full.slice(0, i) }; return c; });
      }
    } catch (e: any) {
      setMsgs((m) => [...m, { role: "assistant", content: (tr ? "Danışman cevap veremedi: " : "Adviser failed: ") + e.message }]);
    } finally { setBusy(false); }
  };
  const mic = () => {
    if (listening) return;
    const r = makeRecognizer(lang, (t, fin) => { setText(t); if (fin) setListening(false); }, () => setListening(false));
    if (r) { setListening(true); r.start(); }
  };
  const startResize = (e: React.MouseEvent) => {
    e.preventDefault();
    const sx = e.clientX, sy = e.clientY, s0 = size;
    const mv = (ev: MouseEvent) => {
      const d = pos === "bottom" ? sy - ev.clientY : sx - ev.clientX;
      const v = Math.max(280, Math.min(pos === "bottom" ? window.innerHeight * 0.8 : window.innerWidth * 0.7, s0 + d));
      setSize(v); localStorage.setItem("rwse.dock.size", String(Math.round(v)));
    };
    const up = () => { window.removeEventListener("mousemove", mv); window.removeEventListener("mouseup", up); };
    window.addEventListener("mousemove", mv); window.addEventListener("mouseup", up);
  };

  if (!open) {
    if (hideFab) return null;   // in the scene the 'Ask coach' control opens the dock
    return (
      <button className="adv-fab" onClick={() => setOpen(true)} aria-label={tr ? "AI danışmanı aç" : "Open AI adviser"} title="Ctrl+J">
        <span className="glyph">A</span>{tr ? "Danışman" : "Adviser"}
      </button>
    );
  }
  const style = pos === "right" ? { width: size } : pos === "bottom" ? { height: Math.min(size, window.innerHeight * 0.8) } : { width: Math.min(size + 40, 560), height: Math.min(size + 160, window.innerHeight - 110) };
  const render = (txt: string) => txt.split(/(\[P\d+\])/g).map((p, i) => /\[P\d+\]/.test(p) ? <span key={i} className="mono" style={{ color: "var(--gold)" }}>{p}</span> : <span key={i}>{p}</span>);
  return (
    <aside className={`dock ${pos}`} style={style} role="complementary" aria-label={tr ? "AI stratejik danışman" : "AI strategic adviser"}
      onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); setOpen(false); } }}>
      <div className="resize" onMouseDown={startResize} aria-hidden />
      <div className="dh">
        <span className="ttl">{tr ? "Stratejik danışman" : "Strategic adviser"}</span>
        <div className="seg" style={{ background: "var(--panel2)", borderColor: "var(--line2)" }}>
          {(["right", "bottom", "float"] as Pos[]).map((p) => <button key={p} className={pos === p ? "on" : ""} onClick={() => setPos(p)} aria-label={p} style={{ color: pos === p ? "var(--gold2)" : "var(--muted)" }}>{p === "right" ? "▐" : p === "bottom" ? "▁" : "▢"}</button>)}
        </div>
        <button className="btn sm ghost" onClick={() => go("adviser")} title={tr ? "Tam ekran sohbet geçmişi" : "Full history"}>↗</button>
        <button className="btn sm ghost" onClick={() => setOpen(false)} aria-label={tr ? "Kapat" : "Close"}>✕</button>
      </div>
      <div className="acts">
        {ACTIONS.map((a) => <button key={a.id} className="btn sm" disabled={busy} onClick={() => ask(tr ? a.ptr : a.pen)}>{tr ? a.tr : a.en}</button>)}
      </div>
      <div className="msgs">
        {msgs.length === 0 && <div className="note" style={{ lineHeight: 1.6 }}>{active
          ? (tr ? `Bağlam: ${ctxLabel}. Danışman senaryoyu, karakteri, konuşma geçmişini, hedefini, gözlemleri ve kitap kaynaklarını görüyor.` : `Context: ${ctxLabel}. The adviser sees the scenario, character, transcript, objective, observations and book sources.`)
          : (tr ? "Aktif bir sahne yok; genel strateji ve kitaplar hakkında sorabilirsin." : "No active scene; ask about strategy and the books.")}</div>}
        {msgs.map((m, i) => (
          <div key={i} className={`m ${m.role}`}>
            {m.role === "user" && m.ctx && <div className="ctxnote">{m.ctx}</div>}
            {render(m.content)}
            {m.passages && m.passages.length > 0 && <div className="note" style={{ marginTop: 6 }}>{m.passages.slice(0, 4).map((p: any) => `P${p.chunk_id} · ${String(p.book).split(":")[0].slice(0, 26)}`).join("  ·  ")}</div>}
          </div>
        ))}
        {busy && <div className="m"><span className="spinner" /> <span className="note">{tr ? "düşünüyor…" : "thinking…"}</span></div>}
        <div ref={end} />
      </div>
      <div className="inp">
        <textarea ref={inp} className="in" rows={2} value={text} onChange={(e) => setText(e.target.value)} placeholder={tr ? "Sor… (Ctrl+Enter)" : "Ask… (Ctrl+Enter)"}
          onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey || !e.shiftKey)) { e.preventDefault(); ask(text); } }} />
        <div className="col" style={{ gap: 4 }}>
          <button className={`btn sm ${busy ? "is-loading" : ""}`} onClick={() => ask(text)} disabled={busy || !text.trim()}>{tr ? "Sor" : "Ask"}</button>
          <button className={`btn sm ${listening ? "on" : ""}`} onClick={mic} aria-label="mic">🎙</button>
        </div>
      </div>
      {active && <label className="note" style={{ padding: "0 12px 10px" }}><input type="checkbox" checked={useScene} onChange={(e) => setUseScene(e.target.checked)} /> {tr ? "Aktif sahneyi bağlam olarak kullan" : "Use the active scene as context"}</label>}
    </aside>
  );
}
