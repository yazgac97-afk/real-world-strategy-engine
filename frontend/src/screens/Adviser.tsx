import { useEffect, useRef, useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { EVIDENCE_COLOR, t } from "../i18n";
import { makeRecognizer } from "../speech";
import { Page, Spinner } from "../ui/common";

export default function Adviser() {
  const { lang, session, arg } = useApp();
  const [hist, setHist] = useState<{ role: string; content: string; passages?: any[]; concepts?: any[] }[]>([]);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [attach, setAttach] = useState<boolean>(!!arg?.session || session?.status === "active");
  const [open, setOpen] = useState<any>(null);
  const [listening, setListening] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { api.adviserHistory().then((h) => setHist(h.map((x) => ({ role: x.role, content: x.content })))); }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [hist.length]);

  const send = async () => {
    if (!msg.trim()) return;
    const m = msg; setMsg(""); setBusy(true);
    setHist((h) => [...h, { role: "user", content: m }]);
    try {
      const r = await api.adviser(m, lang, attach ? (arg?.session || session?.id) : undefined);
      setHist((h) => [...h, { role: "assistant", content: r.answer, passages: r.passages, concepts: r.concepts }]);
    } catch (e: any) { setHist((h) => [...h, { role: "assistant", content: "⚠ " + e.message }]); } finally { setBusy(false); }
  };
  const showChunk = async (id: number) => setOpen(await api.chunk(id));
  const render = (txt: string) => txt.split(/(\[P\d+\])/g).map((p, i) => {
    const m = p.match(/\[P(\d+)\]/);
    return m ? <a key={i} href="#" className="mono" style={{ color: "var(--gold)" }} onClick={(e) => { e.preventDefault(); showChunk(+m[1]); }}>{p}</a> : <span key={i}>{p}</span>;
  });
  const prompts = lang === "tr"
    ? ["Karşı taraf 'teklif 10 dakika geçerli' dedi. Nasıl test ederim?", "Berne'ün 'Evet ama' oyununu iş yerinde nasıl kırarım?", "Sun Tzu ile Verbal Judo'nun gerilim düşürme yaklaşımlarını karşılaştır.", "Son senaryomda hangi varsayımım yanlıştı?"]
    : ["They said 'the offer is good for 10 minutes'. How do I test it?", "How do I break Berne's 'Yes, But' game at work?", "Compare Sun Tzu and Verbal Judo on de-escalation.", "Which of my assumptions was wrong in my last scenario?"];

  return (
    <Page title={t("nav_adviser", lang)} lead={lang === "tr"
      ? "Durumları yorumlar, kitaplardaki teorileri açıklar, alternatif sonuçları simüle eder ve varsayımlarını sorgular. Zihin okumaz; belirsizliği adlandırır."
      : "Interprets situations, explains the books' theories, simulates alternatives and challenges your assumptions. It doesn't read minds; it names uncertainty."}>
      <div className="chat" style={{ marginBottom: 14 }}>
        {hist.length === 0 && <div className="row wrap">{prompts.map((p) => <span key={p} className="chip" onClick={() => setMsg(p)}>{p}</span>)}</div>}
        {hist.map((h, i) => (
          <div key={i} className={`bubble ${h.role}`}>
            {render(h.content)}
            {h.passages && h.passages.length > 0 && (
              <div className="row wrap" style={{ marginTop: 10, gap: 6 }}>
                {h.passages.slice(0, 6).map((p: any) => <span key={p.chunk_id} className="chip" style={{ borderColor: EVIDENCE_COLOR[p.evidence_type] }} onClick={() => showChunk(p.chunk_id)}>P{p.chunk_id} · {p.book.split(":")[0].slice(0, 22)} — {p.chapter.slice(0, 26)}</span>)}
              </div>
            )}
          </div>
        ))}
        {busy && <div className="bubble assistant"><Spinner /></div>}
        <div ref={end} />
      </div>
      <div className="card" style={{ position: "sticky", bottom: 10 }}>
        <textarea className="in" rows={3} value={msg} placeholder={t("adviserHint", lang)} onChange={(e) => setMsg(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) send(); }} />
        <div className="row between" style={{ marginTop: 8 }}>
          <label className="row" style={{ fontSize: 13, cursor: "pointer" }}><input type="checkbox" checked={attach} onChange={(e) => setAttach(e.target.checked)} disabled={!session} /> {t("attachSession", lang)}{session ? `: ${L(session.scenario.title, lang)}` : ""}</label>
          <div className="row">
            <button className={`mic ${listening ? "on" : ""}`} onClick={() => {
              const r = makeRecognizer(lang, (txt, fin) => { setMsg(txt); if (fin) setListening(false); }, () => setListening(false));
              if (r) { setListening(true); r.start(); }
            }}>🎙</button>
            <button className="btn primary" onClick={send} disabled={busy}>{t("ask", lang)} (Ctrl+Enter)</button>
          </div>
        </div>
      </div>
      {open && (
        <div className="overlay" style={{ position: "fixed" }} onClick={() => setOpen(null)}>
          <div className="card box" style={{ width: "min(860px, 92%)", maxHeight: "80vh", overflow: "auto" }} onClick={(e) => e.stopPropagation()}>
            <div className="row between"><div className="h2">{open.book} — {open.chapter} · P{open.id}</div><button className="btn sm" onClick={() => setOpen(null)}>✕</button></div>
            <div className="reader" style={{ fontSize: 17 }}>{open.text}</div>
          </div>
        </div>
      )}
    </Page>
  );
}
