import { useEffect, useMemo, useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { EVIDENCE_COLOR, t } from "../i18n";
import { Page, Spinner } from "../ui/common";

type Node = { id: string; name: string; summary: string; use: string; evidence: string; group: string; refs: any[]; source: string; x?: number; y?: number; vx?: number; vy?: number };

function layout(nodes: Node[], links: { source: string; target: string }[], W: number, H: number) {
  const groups = [...new Set(nodes.map((n) => n.group))];
  const centers = Object.fromEntries(groups.map((g, i) => {
    const a = (i / groups.length) * Math.PI * 2;
    const r = groups.length === 1 ? 0 : 1;
    return [g, { x: W / 2 + Math.cos(a) * W * 0.33 * r, y: H / 2 + Math.sin(a) * H * 0.33 * r }];
  }));
  let seed = 7; const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  nodes.forEach((n) => { const c = centers[n.group]; n.x = c.x + (rnd() - 0.5) * 120; n.y = c.y + (rnd() - 0.5) * 120; n.vx = 0; n.vy = 0; });
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  for (let it = 0; it < 300; it++) {
    const alpha = 1 - it / 300;
    nodes.forEach((n) => { n.vx = 0; n.vy = 0; });
    for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) {
      const a = nodes[i], b = nodes[j];
      const dx = a.x! - b.x!, dy = a.y! - b.y!; const d2 = dx * dx + dy * dy + 1;
      if (d2 > 6400) continue;
      const f = 260 / d2;
      a.vx! += dx * f; a.vy! += dy * f; b.vx! -= dx * f; b.vy! -= dy * f;
    }
    links.forEach((l) => {
      const a = byId[l.source], b = byId[l.target]; if (!a || !b) return;
      const dx = b.x! - a.x!, dy = b.y! - a.y!, d = Math.sqrt(dx * dx + dy * dy) || 1, f = ((d - 70) / d) * 0.02;
      a.vx! += dx * f; a.vy! += dy * f; b.vx! -= dx * f; b.vy! -= dy * f;
    });
    nodes.forEach((n) => {
      const c = centers[n.group]; n.vx! += (c.x - n.x!) * 0.04; n.vy! += (c.y - n.y!) * 0.04;
      const sp = Math.hypot(n.vx!, n.vy!), cap = 6 * alpha + 0.5;
      if (sp > cap) { n.vx! *= cap / sp; n.vy! *= cap / sp; }
      n.x = Math.max(20, Math.min(W - 20, n.x! + n.vx!)); n.y = Math.max(20, Math.min(H - 20, n.y! + n.vy!));
    });
  }
  return { centers };
}

export default function Library() {
  const { lang, go, vocab } = useApp();
  const [g, setG] = useState<any>(null);
  const [tab, setTab] = useState<"graph" | "list" | "tactics" | "biases">("graph");
  const [ev, setEv] = useState<string>("all");
  const [book, setBook] = useState<string>("all");
  const [sel, setSel] = useState<Node | null>(null);
  const [q, setQ] = useState("");
  useEffect(() => { api.knowledge(lang).then(setG); }, [lang]);
  const W = 1000, H = 680;
  const filtered = useMemo(() => {
    if (!g) return null;
    const nodes: Node[] = g.nodes.filter((n: Node) => (ev === "all" || n.evidence === ev) && (book === "all" || n.group === book)
      && (!q || (n.name + n.summary).toLowerCase().includes(q.toLowerCase()))).map((n: Node) => ({ ...n }));
    const ids = new Set(nodes.map((n) => n.id));
    const links = g.links.filter((l: any) => ids.has(l.source) && ids.has(l.target));
    const lay = tab === "graph" && nodes.length < 400 ? layout(nodes, links, W, H) : { centers: {} };
    return { nodes, links, ...lay };
  }, [g, ev, book, q, tab]);

  if (!g || !filtered) return <Page title={t("nav_library", lang)}><Spinner /></Page>;
  const byId = Object.fromEntries(filtered.nodes.map((n) => [n.id, n]));
  const groups: string[] = [...new Set<string>(g.nodes.map((n: Node) => n.group))];

  return (
    <Page title={t("nav_library", lang)} lead={lang === "tr"
      ? "Dokuz kitabı birbirine bağlayan bilgi grafiği. Renk = kanıt türü. Seçili kavram: özet, savunma amaçlı kullanım ve kitap/bölüm referansları."
      : "A knowledge graph connecting all nine books. Colour = evidence type. Selected concept: summary, defensive use, book/chapter references."}>
      <div className="tablist">
        {(["graph", "list", "tactics", "biases"] as const).map((x) => <span key={x} className={`chip ${tab === x ? "on" : ""}`} onClick={() => setTab(x)}>
          {{ graph: lang === "tr" ? "Grafik" : "Graph", list: lang === "tr" ? "Liste" : "List", tactics: lang === "tr" ? "Taktikler & karşı hamleler" : "Tactics & counters", biases: lang === "tr" ? "Yanlılıklar" : "Biases" }[x]}</span>)}
        <span style={{ flex: 1 }} />
        <input className="in" style={{ width: 240 }} placeholder={lang === "tr" ? "Kavram ara…" : "Search concepts…"} value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      <div className="tablist">
        <span className={`chip ${ev === "all" ? "on" : ""}`} onClick={() => setEv("all")}>{lang === "tr" ? "Tüm kanıt türleri" : "All evidence types"}</span>
        {Object.entries(g.evidence_labels).map(([k, v]: any) => <span key={k} className={`chip ${ev === k ? "on" : ""}`} onClick={() => setEv(k)}>
          <span style={{ width: 8, height: 8, borderRadius: 9, background: EVIDENCE_COLOR[k] }} />{L(v, lang)}</span>)}
      </div>
      <div className="tablist">
        <span className={`chip ${book === "all" ? "on" : ""}`} onClick={() => setBook("all")}>{lang === "tr" ? "Tüm kitaplar" : "All books"}</span>
        {groups.map((k) => <span key={k} className={`chip ${book === k ? "on" : ""}`} onClick={() => setBook(k)}>{g.book_names[k]?.split(" — ")[0] || (lang === "tr" ? "Kitap dışı" : "External")}</span>)}
      </div>

      {(tab === "graph" || tab === "list") && (
        <div className="grid" style={{ gridTemplateColumns: "1fr 360px" }}>
          <div className="card" style={{ padding: 0, overflow: "auto", maxHeight: 720 }}>
            {tab === "graph" ? (
              <svg width={W} height={H} style={{ display: "block", background: "radial-gradient(circle at 50% 50%, #15181d, #0d0f12)" }}>
                {Object.entries(filtered.centers as Record<string, any>).map(([k, c]) => <text key={k} x={c.x} y={c.y - 70} textAnchor="middle" fill="#3a414c" fontFamily="Cormorant Garamond" fontSize={22}>{g.book_names[k]?.split(" — ")[0] || "External"}</text>)}
                {filtered.links.map((l: any, i: number) => { const a = byId[l.source], b = byId[l.target]; return a && b ? <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#2f3540" /> : null; })}
                {filtered.nodes.map((n) => (
                  <g key={n.id} onClick={() => setSel(n)} style={{ cursor: "pointer" }}>
                    <circle cx={n.x} cy={n.y} r={sel?.id === n.id ? 9 : 6} fill={EVIDENCE_COLOR[n.evidence] || "#888"} stroke={sel?.id === n.id ? "#fff" : "#0b0c0e"} strokeWidth={1.5}><title>{n.name}</title></circle>
                    {(filtered.nodes.length < 60 || sel?.id === n.id || (sel && filtered.links.some((l: any) => (l.source === sel.id && l.target === n.id) || (l.target === sel.id && l.source === n.id)))) && <text x={n.x! + 9} y={n.y! + 4} fill="#aab3bf" fontSize={10.5}>{n.name.length > 28 ? n.name.slice(0, 27) + "…" : n.name}</text>}
                  </g>
                ))}
              </svg>
            ) : (
              <div style={{ padding: 14 }}>
                {filtered.nodes.map((n) => (
                  <div key={n.id} onClick={() => setSel(n)} style={{ padding: "8px 6px", borderBottom: "1px solid var(--line)", cursor: "pointer" }}>
                    <div className="row"><span style={{ width: 8, height: 8, borderRadius: 9, background: EVIDENCE_COLOR[n.evidence] }} /><b style={{ fontWeight: 600 }}>{n.name}</b>
                      <span className="dim" style={{ fontSize: 12 }}>{n.refs?.[0] ? `${n.refs[0].book?.split(" — ")[0]} · ${n.refs[0].chapter}` : ""}</span>{n.source === "extracted" && <span className="tag">deep</span>}</div>
                    <div className="muted" style={{ fontSize: 12.5 }}>{n.summary}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
          <div className="card metal" style={{ alignSelf: "start", position: "sticky", top: 10 }}>
            {!sel ? <div className="muted">{lang === "tr" ? "Bir düğüm seç." : "Select a node."} ({filtered.nodes.length})</div> : (<>
              <span className="tag" style={{ borderColor: EVIDENCE_COLOR[sel.evidence], color: EVIDENCE_COLOR[sel.evidence] }}>{L(g.evidence_labels[sel.evidence], lang)}</span>
              <div className="h3" style={{ marginTop: 8 }}>{sel.name}</div>
              <p style={{ lineHeight: 1.55 }}>{sel.summary}</p>
              <div className="h2">{lang === "tr" ? "Kullanım (etik / savunma)" : "Use (ethical / defensive)"}</div>
              <p className="muted" style={{ lineHeight: 1.55 }}>{sel.use}</p>
              <div className="h2">{lang === "tr" ? "Kaynak" : "Source"}</div>
              {(sel.refs || []).length === 0 && <div className="dim">{L(g.evidence_labels.external_framework, lang)}</div>}
              {(sel.refs || []).map((r: any, i: number) => (
                <div key={i} style={{ fontSize: 13, marginBottom: 4 }}>
                  {r.book} — <i>{r.chapter}</i> {r.chapter_id && <a href="#" onClick={(e) => { e.preventDefault(); go("kb", { chapter: r.chapter_id }); }}>{t("open", lang)}</a>}
                </div>
              ))}
              {g.evidence_notes[sel.group] && <div className="alert" style={{ marginTop: 10 }}>{L(g.evidence_notes[sel.group], lang)}
                {(g.evidence_notes[sel.group].sources || []).map((u: string) => <div key={u}><a href={u} target="_blank" rel="noreferrer" style={{ fontSize: 11 }}>{u}</a></div>)}</div>}
              <div className="h2" style={{ marginTop: 10 }}>{lang === "tr" ? "Bağlantılar" : "Links"}</div>
              <div className="row wrap">{g.links.filter((l: any) => l.source === sel.id || l.target === sel.id).map((l: any) => {
                const other = g.nodes.find((n: Node) => n.id === (l.source === sel.id ? l.target : l.source));
                return other ? <span key={other.id} className="chip" onClick={() => setSel(other)}>{other.name}</span> : null;
              })}</div>
            </>)}
          </div>
        </div>
      )}

      {tab === "tactics" && (
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(380px, 1fr))" }}>
          {Object.entries(vocab?.tactics || {}).map(([k, v]: any) => (
            <div key={k} className="card">
              <div className="h3" style={{ fontSize: 19 }}>{v[lang]}</div>
              <div className="h2" style={{ marginTop: 8 }}>{t("counter", lang)}</div>
              <p style={{ margin: "0 0 8px", lineHeight: 1.5 }}>{lang === "tr" ? v.counter_tr : v.counter_en}</p>
              <div className="dim" style={{ fontSize: 12 }}>{v.refs.map((r: any) => `${g.book_names[r[0]]?.split(" — ")[0]}: ${r[1]}`).join(" · ")}</div>
            </div>
          ))}
        </div>
      )}
      {tab === "biases" && (
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))" }}>
          {Object.entries(vocab?.biases || {}).map(([k, v]: any) => (
            <div key={k} className="card"><div className="h3" style={{ fontSize: 19 }}>{v[lang]}</div>
              <div className="dim" style={{ fontSize: 12 }}>{v.refs.map((r: any) => `${g.book_names[r[0]]?.split(" — ")[0]}: ${r[1]}`).join(" · ")}</div></div>
          ))}
        </div>
      )}
    </Page>
  );
}
