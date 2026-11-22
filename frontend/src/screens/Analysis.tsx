import { useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { EVIDENCE_COLOR, OUTCOME, SCORE, t } from "../i18n";
import { Bar, Page, Spinner } from "../ui/common";

export default function Analysis() {
  const { lang, session: s, setSession, go, vocab } = useApp();
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState<any>(null);
  if (!s) return <div className="empty">{t("noSession", lang)}</div>;
  if (s.status === "active") return (
    <div className="empty">{lang === "tr" ? "Analiz senaryo bitince üretilir." : "The analysis is produced when the scenario ends."}<br /><br />
      <button className="btn primary" disabled={busy} onClick={async () => { setBusy(true); setSession(await api.end(s.id)); setBusy(false); }}>{busy ? <Spinner /> : t("endAnalyse", lang)}</button></div>
  );
  const a = s.analysis;
  const showChunk = async (id: number) => setOpen(await api.chunk(id));
  const renderBody = (txt: string) => txt.split(/(\[P\d+\])/g).map((part, i) => {
    const m = part.match(/\[P(\d+)\]/);
    return m ? <a key={i} href="#" onClick={(e) => { e.preventDefault(); showChunk(+m[1]); }} className="mono" style={{ color: "var(--gold)" }}>{part}</a> : <span key={i}>{part}</span>;
  });

  return (
    <Page title={t("nav_analysis", lang)} lead={`${L(s.scenario.title, lang)} · ${t("outcome", lang)}: ${OUTCOME[s.outcome?.type || ""]?.[lang === "tr" ? 0 : 1] || s.outcome?.type}${s.outcome?.deal != null ? ` (${s.outcome.deal} ${s.scenario.negotiation?.unit})` : ""}`}
      right={<div className="row"><button className="btn" onClick={() => go("sim")}>{lang === "tr" ? "Sahneye dön · bir kararı farklı oyna" : "Back to scene · replay a decision"}</button><button className="btn" onClick={() => go("tree")}>{t("nav_tree", lang)}</button><button className="btn" onClick={() => go("intel")}>{t("nav_intel", lang)}</button>
        <button className="btn primary" onClick={() => go("adviser", { session: s.id })}>{t("nav_adviser", lang)}</button></div>}>
      <div className="grid" style={{ gridTemplateColumns: "320px 1fr", marginBottom: 16 }}>
        <div className="card metal">
          <div className="h2">{t("scores", lang)}</div>
          <div className="bigscore">{s.scores?.total}</div>
          <div className="muted" style={{ marginBottom: 12, fontSize: 12 }}>/100</div>
          {s.scores && Object.entries(s.scores).filter(([k]) => k !== "total").map(([k, v]) => (
            <div key={k} className="score" style={{ gridTemplateColumns: "140px 1fr 32px" }}><span className="muted">{SCORE[k]?.[lang === "tr" ? 0 : 1]}</span><Bar v={v} kind="gold" /><span className="mono">{v}</span></div>
          ))}
          <div className="note">{lang === "tr" ? "Kalibrasyon = kendi olasılık tahminlerinin Brier skoru. Bilgi = kanıt-temelli inancın gerçeğe yaklaşması." : "Calibration = Brier score of your own probability estimates. Information = movement of evidence-based belief toward the truth."}</div>
        </div>
        <div className="card">
          {a?.key_lesson && <><div className="h2">{lang === "tr" ? "Ana ders" : "Key lesson"}</div><div style={{ fontFamily: "var(--display)", fontSize: 22, lineHeight: 1.35, marginBottom: 12 }}>{a.key_lesson}</div></>}
          <div className="h2">{t("passages", lang)}</div>
          <div className="col" style={{ gap: 8 }}>
            {(a?.passages || []).map((p) => (
              <div key={p.chunk_id} style={{ fontSize: 12.5, borderLeft: `2px solid ${EVIDENCE_COLOR[p.evidence_type] || "#555"}`, paddingLeft: 10, cursor: "pointer" }} onClick={() => showChunk(p.chunk_id)}>
                <div className="row between"><b style={{ fontWeight: 600 }}>{p.book.split(":")[0]} — {p.chapter}</b><span className="mono dim">P{p.chunk_id}</span></div>
                <div className="muted">{p.excerpt.slice(0, 220)}…</div>
              </div>
            ))}
          </div>
          {a?.note && <div className="note" style={{ marginTop: 8 }}>{a.note}</div>}
        </div>
      </div>
      <div className="grid sections">
        {(a?.sections || []).map((sec) => (
          <div key={sec.key} className="card">
            <div className="h3" style={{ fontSize: 19 }}>{sec.title}</div>
            <p>{renderBody(sec.body)}</p>
          </div>
        ))}
      </div>
      {(a as any)?.study_ids?.length > 0 && (
        <div className="card metal" style={{ marginTop: 14 }}>
          <div className="h2">{lang === "tr" ? "Akademi'de çalış" : "Study in the Academy"}</div>
          <div className="row wrap">{(a as any).study_ids.map((id: string) => <button key={id} className="btn sm" onClick={() => go("academy", { core: id })}>{id.replace(/^(tac_|bias_|conn_)/, "").replace(/_/g, " ")}</button>)}</div>
        </div>
      )}
      <div className="note" style={{ marginTop: 12 }}>{lang === "tr" ? "Mod" : "Mode"}: {a?.mode === "llm" ? "Claude" : t("offline", lang)} · {t("simAssumption", lang)}</div>
      {open && (
        <div className="overlay" style={{ position: "fixed" }} onClick={() => setOpen(null)}>
          <div className="card box" style={{ width: "min(860px, 92%)", maxHeight: "80vh", overflow: "auto" }} onClick={(e) => e.stopPropagation()}>
            <div className="row between"><div className="h2">{open.book} — {open.chapter} · P{open.id}</div><button className="btn sm" onClick={() => setOpen(null)}>✕</button></div>
            <div className="reader" style={{ fontSize: 17 }}>{open.text}</div>
            <div style={{ marginTop: 10 }}><button className="btn sm" onClick={() => go("kb", { chapter: open.chapter_id })}>{lang === "tr" ? "Bölümü aç" : "Open chapter"}</button></div>
          </div>
        </div>
      )}
    </Page>
  );
}
