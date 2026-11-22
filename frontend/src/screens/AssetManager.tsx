// Higgsfield Asset Manager: figures, every clip (preview, search, classify, reassign), locations and bulk import.
import { useEffect, useMemo, useState } from "react";
import { api, hf, L, type ClipItem, type ClipOverview, type Place, figLabel, clipName } from "../api";
import { useApp } from "../App";
import FiguresPanel from "../ui/FiguresPanel";
import { Page, Spinner } from "../ui/common";

export default function AssetManager() {
  const { lang } = useApp();
  const tr = lang === "tr";
  const [tab, setTab] = useState<"clips" | "figures" | "places" | "import">("clips");
  const [ov, setOv] = useState<ClipOverview | null>(null);
  const [items, setItems] = useState<ClipItem[] | null>(null);
  const [classes, setClasses] = useState<Record<string, string>>({});
  const [q, setQ] = useState("");
  const [fig, setFig] = useState<number | null>(null);
  const [cls, setCls] = useState("");
  const [sel, setSel] = useState<ClipItem | null>(null);
  const [places, setPlaces] = useState<Place[]>([]);
  const [bulk, setBulk] = useState("");
  const [msg, setMsg] = useState("");
  const [limit, setLimit] = useState(60);

  const load = () => {
    api.clips().then(setOv).catch(() => {});
    api.clipsAll({ q, fig, cls }).then((r) => { setItems(r.clips); setClasses(r.classes); }).catch((e) => setMsg(e.message));
  };
  useEffect(() => { load(); }, [q, fig, cls]);
  useEffect(() => { api.cast().then((r: any) => setPlaces(r.places || [])).catch(() => {}); }, []);
  const figs = ov?.figures || [];
  const shown = useMemo(() => (items || []).slice(0, limit), [items, limit]);

  const save = async (c: ClipItem, b: any) => {
    await api.clipEdit(c.id, b);
    setSel({ ...c, ...b, edited: true });
    load();
  };
  const importBulk = async () => {
    const rows = bulk.split(/\n+/).map((l) => l.split("|").map((x) => x.trim())).filter((r) => r[0]?.startsWith("http"));
    if (!rows.length) { setMsg(tr ? "Her satır: URL | figür no | hareket adı" : "Each line: URL | figure no | movement"); return; }
    await api.clipsManual(rows.map((r) => ({ url: r[0], fig: parseInt(r[1] || "0") || 0, title: r[2] || "" })));
    setBulk(""); setMsg(`${rows.length} ${tr ? "klip eklendi ve etiketlendi." : "clips imported and tagged."}`); load();
  };

  return (
    <Page title={tr ? "Higgsfield Varlık Yöneticisi" : "Higgsfield Asset Manager"} lead={tr
      ? "Higgsfield'da ürettiğin figürler, hareket klipleri ve mekânlar. Klipler önceden çekilmiş videodur; uygulama yalnızca gerçekten var olan hareketleri oynatır. Otomatik önerilen sınıfları burada düzeltebilir, klibi başka figüre atayabilir ya da sahneden çıkarabilirsin."
      : "Your Higgsfield figures, movement clips and locations. Clips are pre-rendered video; only movements that exist are played. Correct the proposed classes, reassign figures or exclude clips here."}>
      <div className="tablist">
        {([["clips", tr ? `Klipler (${ov?.total ?? "…"})` : `Clips (${ov?.total ?? "…"})`], ["figures", tr ? `Figürler (${figs.length})` : `Figures (${figs.length})`],
          ["places", tr ? `Mekânlar (${places.length})` : `Locations (${places.length})`], ["import", tr ? "İçe aktar" : "Import"]] as const).map(([k, v]) =>
          <span key={k} className={`chip ${tab === k ? "on" : ""}`} onClick={() => setTab(k as any)}>{v}</span>)}
      </div>
      {msg && <div className="alert" style={{ marginBottom: 10 }}>{msg}</div>}

      {tab === "figures" && <FiguresPanel lang={lang} />}

      {tab === "clips" && (
        <div style={{ display: "grid", gridTemplateColumns: sel ? "1fr 340px" : "1fr", gap: 14 }}>
          <div>
            <div className="row wrap" style={{ marginBottom: 10 }}>
              <input className="in" style={{ width: 260 }} placeholder={tr ? "Ara: gülümseme, kol, bakış…" : "Search…"} value={q} onChange={(e) => setQ(e.target.value)} />
              <select className="in" style={{ width: 210 }} value={fig ?? ""} onChange={(e) => setFig(e.target.value ? parseInt(e.target.value) : null)}>
                <option value="">{tr ? "Tüm figürler" : "All figures"}</option>
                {figs.map((f) => <option key={f.id} value={f.id}>#{f.id} {f.name || figLabel(f.label, lang)} ({f.count})</option>)}
              </select>
              <select className="in" style={{ width: 210 }} value={cls} onChange={(e) => setCls(e.target.value)}>
                <option value="">{tr ? "Tüm sınıflar" : "All classes"}</option>
                {Object.entries(classes).map(([k, v]) => <option key={k} value={k}>{tr ? v : k}</option>)}
              </select>
              <span className="note">{items ? `${items.length} ${tr ? "sonuç" : "results"}` : ""}</span>
            </div>
            {!items ? <Spinner /> : items.length === 0 ? (
              <div className="alert">{tr ? "Klip yok. Figürler sekmesinden Sherlock Gym klasörünü tara ya da İçe aktar sekmesinden Higgsfield video linklerini yapıştır." : "No clips. Scan the Sherlock Gym folder or import Higgsfield video links."}</div>
            ) : (
              <>
                <div className="clipgrid">
                  {shown.map((c) => (
                    <div key={c.id} className={`card clipcard click ${sel?.id === c.id ? "sel" : ""}`} style={{ opacity: c.usable ? 1 : 0.45, outline: sel?.id === c.id ? "1px solid var(--gold)" : "none" }} onClick={() => setSel(c)}>
                      <video src={hf(c.url) + "#t=1.6"} muted playsInline loop preload="metadata" onMouseEnter={(e) => e.currentTarget.play().catch(() => {})} onMouseLeave={(e) => e.currentTarget.pause()} />
                      <div className="meta">
                        <div className="row between"><b style={{ fontSize: 12 }}>{clipName(c, lang)}</b><span className="dim">#{c.fig ?? "?"}</span></div>
                        <div>{c.classes.slice(0, 3).map((k) => <span key={k} className="cls">{tr ? classes[k] || k : k}</span>)}{c.edited && <span className="cls on">✎</span>}</div>
                      </div>
                    </div>
                  ))}
                </div>
                {items.length > limit && <button className="btn" style={{ marginTop: 12 }} onClick={() => setLimit(limit + 60)}>{tr ? "Daha fazla göster" : "Show more"} ({items.length - limit})</button>}
              </>
            )}
          </div>
          {sel && (
            <div className="card" style={{ position: "sticky", top: 0, alignSelf: "start" }}>
              <video src={hf(sel.url)} controls autoPlay muted loop playsInline style={{ width: "100%", borderRadius: 8, background: "#bbb" }} />
              <div className="h3" style={{ marginTop: 8 }}>{clipName(sel, lang)}</div>
              <div className="note" style={{ wordBreak: "break-all" }}>{sel.url}</div>
              <div className="row" style={{ margin: "8px 0" }}>
                <span className="dim" style={{ fontSize: 12 }}>{tr ? "Figür" : "Figure"}</span>
                <select className="in" style={{ width: 180 }} value={sel.fig ?? ""} onChange={(e) => save(sel, { fig: e.target.value ? parseInt(e.target.value) : null })}>
                  <option value="">—</option>
                  {figs.map((f) => <option key={f.id} value={f.id}>#{f.id} {f.name || figLabel(f.label, lang)}</option>)}
                </select>
                <label className="dim" style={{ fontSize: 12 }}><input type="checkbox" checked={sel.usable} onChange={(e) => save(sel, { usable: e.target.checked })} /> {tr ? "sahnede kullan" : "use on stage"}</label>
              </div>
              <div className="dim" style={{ fontSize: 12, marginBottom: 4 }}>{tr ? "Sınıflar (tıklayarak düzelt)" : "Classes (click to correct)"}</div>
              <div>{Object.entries(classes).map(([k, v]) => (
                <span key={k} className={`cls ${sel.classes.includes(k) ? "on" : ""}`}
                  onClick={() => save(sel, { classes: sel.classes.includes(k) ? sel.classes.filter((x) => x !== k) : [...sel.classes, k] })}>{tr ? v : k}</span>))}</div>
              <div className="note" style={{ marginTop: 8 }}>{tr ? "Hareket etiketleri" : "Movement tags"}: {sel.tags.join(", ") || "—"}</div>
              <div className="note">{tr ? "Bir hareket görüntüde yoksa sınıfını kaldır; uygulama olmayan bir hareketi oynatmaz." : "If the footage doesn't contain a movement, remove its class."}</div>
            </div>
          )}
        </div>
      )}

      {tab === "places" && (
        <div className="clipgrid">
          {places.map((p) => (
            <div key={p.id} className="card clipcard">
              <div style={{ height: 160, background: `url(${hf(p.image)}) center / cover` }} />
              <div className="meta"><b>{L(p.name, lang)}</b><div className="dim">{p.env}</div><div className="note">{L(p.desc, lang)}</div></div>
            </div>
          ))}
          <div className="card" style={{ fontSize: 12.5, lineHeight: 1.5 }}>{tr
            ? "Higgsfield hesabında yalnızca bu mekân görselleri var. Yeni mekân eklemek için AI Senaryo Atölyesi'nin altındaki 'Higgsfield'dan yeni görsel ekle' alanına görsel URL'sini yapıştır."
            : "Only these location images exist in your Higgsfield account. Add more from the Studio's 'add a Higgsfield image' field."}</div>
        </div>
      )}

      {tab === "import" && (
        <div className="card">
          <div className="h2">{tr ? "Toplu klip içe aktarma" : "Bulk clip import"}</div>
          <div className="muted" style={{ fontSize: 13, lineHeight: 1.55, marginBottom: 8 }}>{tr
            ? "Higgsfield'da 'Download' ya da 'Copy link' ile aldığın video linklerini her satıra bir tane yapıştır. Biçim: URL | figür numarası | hareketin adı. Hareketin adından sınıf otomatik önerilir; sonra Klipler sekmesinden düzeltebilirsin. Higgsfield'ın bu uygulamanın doğrudan bağlanabileceği herkese açık bir API'si olup olmadığını bilmiyorum; bu yüzden içe aktarma link ya da Sherlock Gym kataloğu üzerinden yapılıyor."
            : "Paste one Higgsfield video link per line: URL | figure number | movement name. Classes are proposed from the name."}</div>
          <textarea className="in mono" rows={8} style={{ width: "100%" }} value={bulk} onChange={(e) => setBulk(e.target.value)}
            placeholder={"https://d8j0ntlcm91z4.cloudfront.net/…/hf_20261120_183600_….mp4 | 12 | Utangaç bakış ve gülümseme"} />
          <button className="btn primary" style={{ marginTop: 8 }} onClick={importBulk}>{tr ? "İçe aktar" : "Import"}</button>
        </div>
      )}
    </Page>
  );
}
