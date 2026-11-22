import { useEffect, useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { EVIDENCE_COLOR } from "../i18n";
import ApiKeyBanner from "../ui/ApiKeyBanner";
import { Page, Spinner } from "../ui/common";
import { GenError, GenProgress, useGeneration } from "../ui/GenFlow";
import { RefText, Tex } from "../ui/Math";

type Sel = { kind: "core"; id: string } | { kind: "chapter"; id: number; title: string; book: string } | { kind: "review" } | null;

function Quiz({ items, idPrefix, lang }: { items: any[]; idPrefix: string; lang: string }) {
  const [ans, setAns] = useState<Record<number, number>>({});
  const score = Object.entries(ans).filter(([i, a]) => items[+i]?.a === a).length;
  return (
    <div className="col" style={{ gap: 12 }}>
      {items.map((q, i) => (
        <div key={i} className="card" style={{ padding: 14 }}>
          <div style={{ fontWeight: 600, marginBottom: 8 }}>{i + 1}. {q.q}</div>
          <div className="col" style={{ gap: 6 }}>
            {q.options.map((o: string, j: number) => {
              const chosen = ans[i] === j, done = ans[i] !== undefined, right = q.a === j;
              return (
                <button key={j} className="btn" style={{ textAlign: "left", borderColor: done ? (right ? "#3f6f55" : chosen ? "#6a3434" : undefined) : undefined,
                  background: done && right ? "#14241b" : done && chosen ? "#2a1616" : undefined }}
                  disabled={done} onClick={() => { setAns({ ...ans, [i]: j }); fetch("/api/academy/progress", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ item_id: `${idPrefix}:q${i}`, kind: "quiz", correct: j === q.a }) }); }}>
                  {String.fromCharCode(65 + j)}) {o}
                </button>
              );
            })}
          </div>
          {ans[i] !== undefined && <div className="muted" style={{ marginTop: 8, fontSize: 13, lineHeight: 1.55 }}><b style={{ color: q.a === ans[i] ? "var(--good)" : "var(--bad)" }}>{q.a === ans[i] ? (lang === "tr" ? "Doğru." : "Correct.") : (lang === "tr" ? "Yanlış." : "Not quite.")}</b> {q.why}</div>}
        </div>
      ))}
      {Object.keys(ans).length > 0 && <div className="pill">{score}/{Object.keys(ans).length}</div>}
    </div>
  );
}

function Cards({ cards, lang }: { cards: { front: string; back: string }[]; lang: string }) {
  const [i, setI] = useState(0);
  const [flip, setFlip] = useState(false);
  if (!cards?.length) return <div className="muted">—</div>;
  const c = cards[i % cards.length];
  return (
    <div className="col" style={{ alignItems: "center" }}>
      <div className="card metal click" style={{ width: "min(640px, 100%)", minHeight: 220, display: "grid", placeItems: "center", textAlign: "center", fontSize: 19, lineHeight: 1.5, fontFamily: flip ? "var(--ui)" : "var(--display)" }}
        onClick={() => setFlip(!flip)}>
        <div style={{ padding: 18 }}>{flip ? c.back : c.front}</div>
      </div>
      <div className="row"><button className="btn" onClick={() => { setI((i - 1 + cards.length) % cards.length); setFlip(false); }}>←</button>
        <span className="mono dim">{(i % cards.length) + 1}/{cards.length}</span>
        <button className="btn" onClick={() => { setI(i + 1); setFlip(false); }}>→</button></div>
      <div className="note">{lang === "tr" ? "Karta tıkla: çevir" : "Click the card to flip"}</div>
    </div>
  );
}

function CoreLesson({ id, lang, go }: { id: string; lang: string; go: (s: any, a?: any) => void }) {
  const [d, setD] = useState<any>(null);
  const [tab, setTab] = useState("ders");
  useEffect(() => { setD(null); setTab("ders"); fetch(`/api/academy/core/${id}?lang=${lang}`).then((r) => r.json()).then(setD); }, [id, lang]);
  if (!d) return <Spinner />;
  const T = (tr: string, en: string) => (lang === "tr" ? tr : en);
  return (
    <div className="col" style={{ gap: 14 }}>
      <div><div className="h2">{d.evidence && <span style={{ color: EVIDENCE_COLOR[d.evidence] }}>●</span>} {T("Çekirdek ders", "Core lesson")}</div>
        <h2 className="h1" style={{ fontSize: 30 }}>{d.title}</h2></div>
      <div className="tablist">{[["ders", T("Ders", "Lesson")], ["test", T("Test", "Quiz")]].map(([k, v]) => <span key={k} className={`chip ${tab === k ? "on" : ""}`} onClick={() => setTab(k)}>{v}</span>)}</div>
      {tab === "ders" ? (<>
        <div className="card"><div className="h2">{T("Nedir?", "What is it?")}</div><p className="lesson-p">{d.what}</p></div>
        <div className="card"><div className="h2">{T("Neden işe yarar? (mekanizma)", "Why does it work? (mechanism)")}</div><p className="lesson-p">{d.why}</p>
          {d.formula && <div style={{ marginTop: 10 }}><Tex src={d.formula} block /></div>}</div>
        <div className="grid" style={{ gridTemplateColumns: "1fr 1fr" }}>
          <div className="card"><div className="h2">{T("Nasıl tanınır?", "How to recognise it")}</div><ul className="lesson-ul">{d.signs.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul></div>
          <div className="card"><div className="h2">{T("Örnekler", "Examples")}</div><ul className="lesson-ul">{d.examples.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul></div>
        </div>
        <div className="card metal"><div className="h2">{T("Karşı hamle / doğru kullanım — adım adım", "Counter / right use — step by step")}</div>
          <ol className="lesson-ul">{d.counter.map((x: string, i: number) => <li key={i}>{x}</li>)}</ol></div>
        <div className="grid" style={{ gridTemplateColumns: "1fr 1fr" }}>
          {d.ethics && <div className="card"><div className="h2">{T("Etik sınır", "Ethical line")}</div><p className="lesson-p">{d.ethics}</p></div>}
          <div className="card"><div className="h2">{T("Sık hatalar", "Common mistakes")}</div><ul className="lesson-ul">{d.mistakes.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul></div>
        </div>
        {d.refs?.length > 0 && <div className="note">{T("Kaynak", "Source")}: {d.refs.map((r: any) => `${r[0]} · ${r[1]}`).join("  |  ")}</div>}
        <div className="row"><button className="btn" onClick={() => go("library")}>{T("Bilgi grafiğinde gör", "See in the knowledge graph")}</button>
          <button className="btn" onClick={() => go("studio")}>{T("Bu konuyla senaryo oyna", "Play a scenario on this")}</button></div>
      </>) : <Quiz items={[d.quiz]} idPrefix={`core:${id}`} lang={lang} />}
    </div>
  );
}

function ChapterLesson({ sel, lang, status, onGenerate, busy, job }: any) {
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");
  const [tab, setTab] = useState("ders");
  const [chunk, setChunk] = useState<any>(null);
  const load = () => { setErr(""); setD(null); fetch(`/api/academy/lesson/${sel.id}?lang=${lang}`).then(async (r) => { const j = await r.json(); if (!r.ok) setErr(j.error); else setD(j); }); };
  useEffect(() => { load(); setTab("ders"); }, [sel.id]);
  useEffect(() => { if (!job?.running && err) load(); }, [job?.running]);
  const T = (tr: string, en: string) => (lang === "tr" ? tr : en);
  const showRef = async (id: number) => setChunk(await api.chunk(id));
  if (err) return (
    <div className="card metal">
      <div className="h2">{sel.book}</div><h2 className="h1" style={{ fontSize: 28 }}>{sel.title}</h2>
      <p className="muted" style={{ lineHeight: 1.6 }}>{T("Bu bölümün derin dersi henüz üretilmedi. Uygulama bölümün tamamını kitabın kendi metninden parça parça okur, her noktayı not eder ve hiçbirini atlamadan şunları yazar: mekanizma anlatımı, kitaptan P-numaralı dayanaklar, gündelik / iş / finans / tanışma örnekleri, tanıma ve karşı hamle, alıştırmalar, 8-12 test sorusu ve 10-20 kart.",
        "This chapter's deep lesson hasn't been generated yet. The app reads the whole chapter from the book's own text, notes every point and writes, without skipping any: mechanisms, P-numbered evidence from the book, everyday / work / finance / dating examples, recognition and counters, drills, 8-12 quiz questions and 10-20 cards.")}</p>
      {status?.llm ? <button className="btn primary" disabled={busy || job?.running} onClick={() => onGenerate({ chapter_id: sel.id })}>{job?.running ? <><Spinner /> {job.done}/{job.total}</> : T("Bu bölümü derinleştir", "Deepen this chapter")}</button>
        : <ApiKeyBanner compact />}
    </div>
  );
  if (!d) return <Spinner />;
  return (
    <div className="col" style={{ gap: 14 }}>
      <div><div className="h2">{d.book}</div><h2 className="h1" style={{ fontSize: 30 }}>{d.title || d.chapter}</h2>
        <div className="muted" style={{ fontSize: 15 }}>{d.one_line}</div>
        <div className="note">{d.notes_count} {T("not çıkarıldı · hepsi derse işlendi", "notes extracted · all covered")}</div></div>
      <div className="tablist">{[["ders", T("Ders", "Lesson")], ["kart", T("Kartlar", "Cards")], ["test", T("Test", "Quiz")], ["alistirma", T("Alıştırmalar", "Drills")], ["notlar", T("Tüm notlar", "All notes")]].map(([k, v]) =>
        <span key={k} className={`chip ${tab === k ? "on" : ""}`} onClick={() => setTab(k)}>{v}</span>)}</div>
      {tab === "ders" && (<>
        <div className="card"><div className="h2">{T("Genel bakış", "Overview")}</div>{(d.overview || "").split(/\n\n+/).map((p: string, i: number) => <p key={i} className="lesson-p"><RefText text={p} onRef={showRef} /></p>)}</div>
        {(d.key_ideas || []).map((k: any, i: number) => (
          <div key={i} className="card">
            <div className="h3">{i + 1}. {k.title}</div>
            {(k.explanation || "").split(/\n\n+/).map((p: string, j: number) => <p key={j} className="lesson-p"><RefText text={p} onRef={showRef} /></p>)}
            {k.formula && <Tex src={k.formula} block />}
            {k.from_the_book && <div className="quote-box"><div className="h2">{T("Kitaptan", "From the book")}</div><RefText text={k.from_the_book} onRef={showRef} /></div>}
            {k.real_world?.length > 0 && <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", marginTop: 10 }}>
              {k.real_world.map((r: any, j: number) => <div key={j} className="card" style={{ padding: 10, background: "#12151a" }}><div className="h2" style={{ marginBottom: 4 }}>{r.context}</div><div style={{ fontSize: 13.5, lineHeight: 1.55 }}>{r.example}</div></div>)}</div>}
            <div className="grid" style={{ gridTemplateColumns: "1fr 1fr 1fr", marginTop: 10 }}>
              {k.recognize && <div><div className="h2">{T("Nasıl tanınır", "Recognise")}</div><div className="lesson-small">{k.recognize}</div></div>}
              {k.use_or_counter && <div><div className="h2">{T("Kullanım / karşı hamle", "Use / counter")}</div><div className="lesson-small">{k.use_or_counter}</div></div>}
              {k.mistakes && <div><div className="h2">{T("Sık hatalar", "Mistakes")}</div><div className="lesson-small">{k.mistakes}</div></div>}
            </div>
          </div>
        ))}
        {d.evidence_note && <div className="alert">{d.evidence_note}</div>}
      </>)}
      {tab === "kart" && <Cards cards={d.flashcards || []} lang={lang} />}
      {tab === "test" && <Quiz items={d.quiz || []} idPrefix={`ch${sel.id}`} lang={lang} />}
      {tab === "alistirma" && (d.drills || []).map((x: any, i: number) => <div key={i} className="card"><div className="h3">{x.title}</div><ol className="lesson-ul">{(x.steps || []).map((s: string, j: number) => <li key={j}>{s}</li>)}</ol></div>)}
      {tab === "notlar" && <div className="card">{(d.notes || []).map((n: any, i: number) => (
        <div key={i} style={{ padding: "8px 0", borderBottom: "1px solid var(--line)" }}><b>{n.point}</b> <span className="tag">{n.kind}</span>
          <div className="lesson-small">{n.detail} {n.example && <i>— {n.example}</i>} {(n.refs || []).map((r: string) => <a key={r} href="#" className="mono" style={{ color: "var(--gold)", marginLeft: 6 }} onClick={(e) => { e.preventDefault(); showRef(+r.replace("P", "")); }}>[{r}]</a>)}</div></div>))}</div>}
      {chunk && (
        <div className="overlay" style={{ position: "fixed" }} onClick={() => setChunk(null)}>
          <div className="card box" style={{ width: "min(860px, 92%)", maxHeight: "80vh", overflow: "auto" }} onClick={(e) => e.stopPropagation()}>
            <div className="row between"><div className="h2">{chunk.book} — {chunk.chapter} · P{chunk.id}</div><button className="btn sm" onClick={() => setChunk(null)}>✕</button></div>
            <div className="reader" style={{ fontSize: 17 }}>{chunk.text}</div>
          </div>
        </div>
      )}
    </div>
  );
}

function Review({ lang }: { lang: string }) {
  const [d, setD] = useState<any>(null);
  useEffect(() => { fetch(`/api/academy/review?lang=${lang}`).then((r) => r.json()).then(setD); }, []);
  if (!d) return <Spinner />;
  if (!d.items.length) return <div className="card muted">{lang === "tr" ? "Bugün tekrar edilecek soru yok. Test çözdükçe aralıklı tekrar listesi dolar." : "Nothing due today. The spaced-repetition list fills as you answer quizzes."}</div>;
  return <div className="col">{d.items.map((it: any) => <div key={it.item_id}><div className="h2">{it.source}</div><Quiz items={[it.quiz]} idPrefix={it.item_id.replace(/:q\d+$/, "")} lang={lang} /></div>)}</div>;
}

export default function Academy() {
  const { lang, status, go, arg, setSession } = useApp();
  const gen = useGeneration();
  const [pBusy, setPBusy] = useState(false);
  const [pErr, setPErr] = useState("");
  const [a, setA] = useState<any>(null);
  const [sel, setSel] = useState<Sel>(arg?.core ? { kind: "core", id: arg.core } : null);
  useEffect(() => { if (arg?.core) setSel({ kind: "core", id: arg.core }); }, [arg]);
  const [open, setOpen] = useState<Record<number, boolean>>({});
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const load = () => api.status().then(() => fetch(`/api/academy?lang=${lang}`).then((r) => r.json()).then(setA));
  useEffect(() => { load(); }, [lang]);
  useEffect(() => {
    if (!a?.job?.running) return;
    const iv = setInterval(() => fetch(`/api/academy?lang=${lang}`).then((r) => r.json()).then(setA), 4000);
    return () => clearInterval(iv);
  }, [a?.job?.running]);
  const generate = async (b: any) => {
    setBusy(true); setErr("");
    try { const r = await fetch("/api/academy/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...b, lang }) }); const j = await r.json(); if (!r.ok) throw new Error(j.error); load(); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const T = (tr: string, en: string) => (lang === "tr" ? tr : en);
  if (!a) return <Page title="Akademi"><Spinner /></Page>;
  const coreGroup = sel?.kind === "core" ? a.core.find((g: any) => g.items.some((it: any) => it.id === sel.id)) : null;
  const coreItem = coreGroup?.items.find((it: any) => sel?.kind === "core" && it.id === sel.id);
  const crumbs: [string, (() => void) | null][] = [[T("Akademi", "Academy"), () => setSel(null)]];
  if (sel?.kind === "core" && coreGroup) crumbs.push([L(coreGroup.group, lang as any), null], [coreItem?.title || sel.id, null]);
  if (sel?.kind === "chapter") crumbs.push([sel.book.split(":")[0], null], [sel.title, null]);
  if (sel?.kind === "review") crumbs.push([T("Bugünkü tekrar", "Today's review"), null]);
  const practise = async () => {
    if (!sel || sel.kind === "review") return;
    setPBusy(true); setPErr("");
    try {
      if (sel.kind === "core") {
        const r = await api.practice(sel.id, lang);
        if (r.scenario_id) { const s = await api.start(r.scenario_id, lang); setSession(s); go("sim"); return; }
        await gen.run({ mode: "generate", lang, category: r.category, brief: r.brief });
      } else {
        await gen.run({ mode: "compose", lang, text: T(`Kitap: ${sel.book}. Bölüm: ${sel.title}. Bu bölümdeki fikirleri gerçek hayatta sınayan gerçekçi bir sahne kur; oyuncu bölümdeki ilkeleri uygulamak zorunda kalsın.`,
          `Book: ${sel.book}. Chapter: ${sel.title}. Build a realistic scene that tests this chapter's ideas in real life; the player must apply its principles.`) });
      }
    } catch (e: any) { setPErr(e.message); } finally { setPBusy(false); }
  };
  const total = a.books.reduce((n: number, b: any) => n + b.chapters.length, 0);
  const done = a.books.reduce((n: number, b: any) => n + b.lessons, 0);

  return (
    <div className="academy">
      <aside className="acad-nav">
        <div className="h2" style={{ marginTop: 4 }}>{T("Akademi", "Academy")}</div>
        <div className={`acad-item ${sel?.kind === "review" ? "on" : ""}`} onClick={() => setSel({ kind: "review" })}>⟳ {T("Bugünkü tekrar", "Today's review")} {a.due > 0 && <span className="pill" style={{ marginLeft: 6 }}>{a.due}</span>}</div>
        {a.core.map((g: any) => (
          <div key={L(g.group, "en")}>
            <div className="acad-group">{L(g.group, lang as any)}</div>
            {g.items.map((it: any) => <div key={it.id} className={`acad-item ${sel?.kind === "core" && sel.id === it.id ? "on" : ""}`} onClick={() => setSel({ kind: "core", id: it.id })}>{it.done ? "✓ " : ""}{it.title}</div>)}
          </div>
        ))}
        <div className="acad-group">{T("Kitaplar — bölüm bölüm", "Books — chapter by chapter")}</div>
        {a.books.map((b: any) => (
          <div key={b.id}>
            <div className="acad-item book" onClick={() => setOpen({ ...open, [b.id]: !open[b.id] })}>
              <span style={{ color: EVIDENCE_COLOR[b.evidence_type] }}>●</span> {b.title.split(":")[0].slice(0, 34)} <span className="mono dim" style={{ marginLeft: "auto" }}>{b.lessons}/{b.chapters.length}</span></div>
            {open[b.id] && b.chapters.map((c: any) => (
              <div key={c.id} className={`acad-item ch ${sel?.kind === "chapter" && sel.id === c.id ? "on" : ""}`} onClick={() => setSel({ kind: "chapter", id: c.id, title: c.title, book: b.title })}>
                {c.lesson ? "◆" : "◇"} {c.title.slice(0, 46)}{c.quiz_attempted > 0 && <span className="mono dim" style={{ marginLeft: "auto" }}>{c.quiz_correct}/{c.quiz_attempted}</span>}</div>
            ))}
          </div>
        ))}
      </aside>
      <div className="acad-main page">
        <nav className="crumbs" aria-label={T("Konum", "Breadcrumb")}>
          {crumbs.map(([label, fn], i) => <span key={i}>{i > 0 && <span className="sep">›</span>}{fn && i < crumbs.length - 1 ? <a href="#" onClick={(e) => { e.preventDefault(); fn(); }}>{label}</a> : <span className={i === crumbs.length - 1 ? "cur" : ""}>{label}</span>}</span>)}
          {sel && sel.kind !== "review" && <><span className="sep">›</span><span className="dim">{T("Uygula", "Practise")}</span><span className="sep">›</span><span className="dim">{T("Simülasyon", "Simulation")}</span></>}
        </nav>
        {err && <div className="err" style={{ marginBottom: 10 }}>{err}</div>}
        {pErr && <div className="err" style={{ marginBottom: 10 }}>{pErr}</div>}
        {(gen.busy || gen.job) && !gen.fail && <GenProgress job={gen.job} starting={gen.starting} mode="generate" />}
        {gen.fail && <GenError fail={gen.fail} busy={gen.busy} onRetry={gen.retry} onOffline={gen.offline} />}
        {a.job?.running && <div className="alert" style={{ marginBottom: 12 }}><Spinner /> {T("Dersler üretiliyor", "Generating lessons")}: {a.job.done}/{a.job.total} · {a.job.current}{a.job.errors > 0 && ` · ${a.job.errors} ${T("hata", "errors")}`}</div>}
        {!sel && (<>
          <h1 className="h1">{T("Akademi", "Academy")}</h1>
          <p className="lead">{T("Strateji, ikna, pazarlık, sosyal dinamikler ve tanışma için derin dersler. Çekirdek dersler hazır. Kitap dersleri, dokuz kitabın her bölümünden kitabın kendi metnine dayanarak üretilir; hiçbir nokta atlanmaz ve her iddia P-numaralı pasajla kitaba bağlanır.",
            "Deep lessons on strategy, persuasion, negotiation, social dynamics and meeting people. Core lessons are ready; book lessons are generated from each chapter of the nine books, grounded in the book's own text, with nothing skipped and every claim linked to a P-numbered passage.")}</p>
          <ApiKeyBanner />
          <div className="grid" style={{ gridTemplateColumns: "1fr 1fr 1fr", marginBottom: 16 }}>
            <div className="card metal"><div className="h2">{T("Çekirdek dersler", "Core lessons")}</div><div className="bigscore">{a.core.reduce((n: number, g: any) => n + g.items.length, 0)}</div><div className="muted">{T("hazır, çevrimdışı", "ready, offline")}</div></div>
            <div className="card metal"><div className="h2">{T("Kitap dersleri", "Book lessons")}</div><div className="bigscore">{done}<span style={{ fontSize: 26 }}>/{total}</span></div><div className="muted">{T("bölüm derinleştirildi", "chapters deepened")}</div></div>
            <div className="card metal"><div className="h2">{T("Bugünkü tekrar", "Due today")}</div><div className="bigscore">{a.due}</div><div className="muted">{T("aralıklı tekrar sorusu", "spaced-repetition items")}</div></div>
          </div>
          <div className="card">
            <div className="h2">{T("Tüm kitapları derinleştir", "Deepen all books")}</div>
            <p className="muted" style={{ lineHeight: 1.6, fontSize: 13.5 }}>{T(`${total} bölümün her biri parça parça okunur (her parça yaklaşık 5.000 kelime). Önce her nokta not edilir, sonra notların tamamı derse işlenir. Toplam metin yaklaşık 750 bin kelime; işlem uzun sürer ve API kullanımı ücretlidir. İstersen önce tek bir kitapla ya da tek bir bölümle başla. İşlem yarıda kalırsa kaldığı yerden devam eder.`,
              `Each of the ${total} chapters is read in segments (~5,000 words): every point is noted first, then all notes are written into the lesson. The full text is ~750k words, so this takes a while and API usage is billed. You can start with one book or one chapter; if interrupted, it resumes where it stopped.`)}</p>
            <div className="row wrap">
              <button className="btn primary" disabled={!status?.llm || busy || a.job?.running} onClick={() => generate({ all: true })}>{T("Tümünü derinleştir", "Deepen everything")}</button>
              {a.books.map((b: any) => <button key={b.id} className="btn sm" disabled={!status?.llm || busy || a.job?.running} onClick={() => generate({ book_id: b.id })}>{b.title.split(":")[0].slice(0, 26)}</button>)}
            </div>
          </div>
        </>)}
        {sel?.kind === "core" && <CoreLesson id={sel.id} lang={lang} go={go} />}
        {sel?.kind === "chapter" && <ChapterLesson sel={sel} lang={lang} status={status} busy={busy} job={a.job} onGenerate={generate} />}
        {sel?.kind === "review" && <Review lang={lang} />}
        {sel && sel.kind !== "review" && (
          <div className="practice-fab"><button className="btn primary lg" onClick={practise} disabled={pBusy || gen.busy} title={T("Bu kavramı bir sahnede çalış", "Practise this concept in a scene")}>
            {pBusy || gen.busy ? <Spinner /> : "▶"} {T("BU KAVRAMI ÇALIŞ", "PRACTISE THIS CONCEPT")}</button></div>
        )}
      </div>
    </div>
  );
}
