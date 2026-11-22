import { useEffect, useRef, useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { EVIDENCE_COLOR, t } from "../i18n";
import { Page, Spinner } from "../ui/common";

export default function KnowledgeBase() {
  const { lang, arg, vocab, status, refreshStatus } = useApp();
  const [books, setBooks] = useState<any[]>([]);
  const [bid, setBid] = useState<number | null>(null);
  const [chapters, setChapters] = useState<any[]>([]);
  const [chapter, setChapter] = useState<any>(null);
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<any[] | null>(null);
  const [busy, setBusy] = useState("");
  const [job, setJob] = useState<any>(null);
  const [err, setErr] = useState("");
  const file = useRef<HTMLInputElement>(null);
  const evl = vocab?.evidence_labels || {};

  const loadBooks = () => api.books().then(setBooks);
  useEffect(() => { loadBooks(); api.extractStatus().then(setJob); }, []);
  useEffect(() => { if (arg?.chapter) openChapter(arg.chapter); }, [arg]);
  useEffect(() => { if (bid) api.chapters(bid).then(setChapters); }, [bid]);
  useEffect(() => {
    if (!job?.running) return;
    const iv = setInterval(() => api.extractStatus().then((j) => { setJob(j); if (!j.running) loadBooks(); }), 2500);
    return () => clearInterval(iv);
  }, [job?.running]);

  const openChapter = async (cid: number) => { setBusy("ch"); try { const c = await api.chapter(cid); setChapter(c); setBid(c.chapter.book_id); } finally { setBusy(""); } };
  const upload = async (fl: FileList | null) => {
    if (!fl) return; setErr("");
    for (const f of Array.from(fl)) { setBusy(f.name); try { await api.uploadBook(f); } catch (e: any) { setErr(`${f.name}: ${e.message}`); } }
    setBusy(""); loadBooks(); refreshStatus();
  };
  const search = async () => { if (!q.trim()) return; setBusy("q"); setHits(await api.search(q)); setBusy(""); };
  const extract = async (book_id?: number) => { setErr(""); try { setJob(await api.extract(book_id)); } catch (e: any) { setErr(e.message); } };

  return (
    <Page title={t("nav_kb", lang)} lead={lang === "tr"
      ? "Kitaplar yerel olarak indekslenir; ön söz, giriş, notlar, kaynakça ve dizin atlanır, yalnızca kitabın kendi metni kalır. Analiz ve danışman, buradaki pasajlara P-numarasıyla atıf yapar."
      : "Books are indexed locally; forewords, introductions, notes, bibliographies and indexes are skipped — only each book's own text remains. Analysis and adviser cite passages by P-number."}
      right={<div className="row">
        <input ref={file} type="file" accept=".epub" multiple style={{ display: "none" }} onChange={(e) => upload(e.target.files)} />
        <button className="btn primary" onClick={() => file.current?.click()}>{busy && busy.endsWith(".epub") ? <Spinner /> : t("upload", lang)}</button>
        <button className="btn" onClick={() => extract()} disabled={!status?.llm || job?.running} title={status?.llm ? "" : "API key required"}>{t("deepExtract", lang)}</button>
      </div>}>
      {err && <div className="err" style={{ marginBottom: 10 }}>{err}</div>}
      {job?.running && <div className="alert" style={{ marginBottom: 12 }}><Spinner /> {job.done}/{job.total} · {job.current}</div>}
      {!status?.llm && <div className="note" style={{ marginBottom: 10 }}>{lang === "tr" ? "Derin çıkarım, her bölümü Claude ile tarayıp tüm ilke/teknik/bulguları bilgi grafiğine ekler (API anahtarı gerekir)." : "Deep extraction scans every chapter with Claude and adds every principle/technique/finding to the knowledge graph (API key required)."}</div>}
      <div className="grid" style={{ gridTemplateColumns: "330px 1fr" }}>
        <div className="col">
          <div className="row"><input className="in" placeholder={t("search", lang)} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && search()} />
            <button className="btn" onClick={search}>{busy === "q" ? <Spinner /> : "⌕"}</button></div>
          {books.map((b) => (
            <div key={b.id} className={`card click`} style={{ padding: 12, borderColor: bid === b.id ? "#6b5a36" : undefined }} onClick={() => { setBid(b.id); setChapter(null); setHits(null); }}>
              <div style={{ fontWeight: 600, fontSize: 13.5 }}>{b.title}</div>
              <div className="muted" style={{ fontSize: 12 }}>{b.author}</div>
              <div className="row wrap" style={{ marginTop: 6 }}>
                <span className="tag" style={{ borderColor: EVIDENCE_COLOR[b.evidence_type], color: EVIDENCE_COLOR[b.evidence_type] }}>{L(evl[b.evidence_type], lang)}</span>
                <span className="tag mono">{b.chapters} {lang === "tr" ? "bölüm" : "chapters"} · {Math.round(b.words / 1000)}k {t("words", lang)}</span>
                {b.extracted > 0 && <span className="tag mono">deep {b.extracted}/{b.chapters}</span>}
              </div>
            </div>
          ))}
        </div>
        <div>
          {hits ? (
            <div className="col">
              <div className="row between"><div className="h2">{hits.length} {lang === "tr" ? "sonuç" : "results"}</div><button className="btn sm" onClick={() => setHits(null)}>✕</button></div>
              {hits.map((h) => (
                <div key={h.chunk_id} className="card click" onClick={() => api.chunk(h.chunk_id).then((c) => openChapter(c.chapter_id))}>
                  <div className="row between"><b style={{ fontWeight: 600 }}>{h.book.split(":")[0]} — {h.chapter}</b><span className="mono dim">P{h.chunk_id}</span></div>
                  <div className="muted" style={{ fontSize: 13, lineHeight: 1.5 }}>{h.excerpt}</div>
                </div>
              ))}
            </div>
          ) : chapter ? (
            <div className="card">
              <div className="row between"><div><div className="h2">{chapter.chapter.book}</div><div className="h3">{chapter.chapter.title}</div></div>
                <button className="btn sm" onClick={() => setChapter(null)}>← {t("chapters", lang)}</button></div>
              {chapter.concepts?.length > 0 && (<div className="card metal" style={{ margin: "10px 0" }}>
                <div className="h2">{lang === "tr" ? "Derin çıkarım — bu bölümdeki kavramlar" : "Deep extraction — concepts in this chapter"}</div>
                {chapter.concepts.map((c: any) => <div key={c.id} style={{ fontSize: 13, marginBottom: 6 }}><b>{c[lang].name}</b> <span className="dim">· {c.kind}</span><br /><span className="muted">{c[lang].summary}</span></div>)}
              </div>)}
              <hr className="sep" />
              <div className="reader">{chapter.chunks.map((c: any) => <div key={c.id} id={`p${c.id}`} style={{ marginBottom: 18 }}><span className="mono dim" style={{ fontSize: 11 }}>P{c.id}</span>{"\n"}{c.text}</div>)}</div>
            </div>
          ) : bid ? (
            <div className="card">
              <div className="row between"><div className="h2">{t("chapters", lang)}</div>
                <div className="row"><button className="btn sm" disabled={!status?.llm || job?.running} onClick={() => extract(bid)}>{t("deepExtract", lang)}</button>
                  <button className="btn sm danger" onClick={async () => { if (confirm("Delete?")) { await api.deleteBook(bid); setBid(null); loadBooks(); refreshStatus(); } }}>✕</button></div></div>
              {books.find((b) => b.id === bid)?.note && <div className="alert" style={{ margin: "8px 0" }}>{L(books.find((b) => b.id === bid).note, lang)}
                {(books.find((b) => b.id === bid).note.sources || []).map((u: string) => <div key={u}><a href={u} target="_blank" rel="noreferrer" style={{ fontSize: 11 }}>{u}</a></div>)}</div>}
              {chapters.map((c) => (
                <div key={c.id} className="row between" style={{ padding: "8px 4px", borderBottom: "1px solid var(--line)", cursor: "pointer" }} onClick={() => openChapter(c.id)}>
                  <span>{c.title}</span><span className="mono dim" style={{ fontSize: 12 }}>{c.words.toLocaleString()} {c.extracted ? "· deep ✓" : ""}</span>
                </div>
              ))}
            </div>
          ) : <div className="card muted">{lang === "tr" ? "Bir kitap seç ya da kitaplarda ara." : "Pick a book or search the books."}</div>}
        </div>
      </div>
    </Page>
  );
}
