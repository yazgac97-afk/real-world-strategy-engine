// Studio panel: the real-person figures found in the Sherlock Gym clip catalogue on this PC.
import { useEffect, useState } from "react";
import { api, hf, type ClipOverview, figLabel } from "../api";
import { Spinner } from "./common";

const TAG_TR: Record<string, string> = {
  neutral: "nötr", smile: "gülümseme", genuine_smile: "gerçek gülümseme", frown: "kaş çatma", anger: "öfke", contempt: "küçümseme",
  surprise: "şaşkınlık", arms_crossed: "kol kavuşturma", lean_in: "öne eğilme", lean_back: "geri yaslanma", turn_away: "dönüp uzaklaşma",
  nod: "baş sallama", gaze_avert: "bakış kaçırma", gaze_direct: "göz teması", steeple: "çatı parmak", palm_up: "açık avuç",
  shrug: "omuz silkme", eyebrow_flash: "kaş flaşı", head_tilt: "baş eğme", hair_touch: "saçla oynama",
};

export default function FiguresPanel({ lang }: { lang: "tr" | "en" }) {
  const [o, setO] = useState<ClipOverview | null>(null);
  const [busy, setBusy] = useState("");
  const [dir, setDir] = useState("");
  const [err, setErr] = useState("");
  const [open, setOpen] = useState(false);
  const load = () => api.clips().then(setO).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  const scan = async () => {
    setBusy("scan"); setErr("");
    try { setO(await api.clipsScan(dir || undefined)); setDir(""); } catch (e: any) { setErr(e.message); } finally { setBusy(""); }
  };
  const edit = async (id: number, b: any) => { try { setO(await api.figureEdit(id, b)); } catch (e: any) { setErr(e.message); } };
  const tr = lang === "tr";
  const figs = o?.figures || [];

  return (
    <div className="card metal" style={{ marginBottom: 16 }}>
      <div className="row between">
        <div>
          <div className="h2" style={{ marginBottom: 2 }}>{tr ? "Gerçek figürler — Sherlock Gym klipleri" : "Real figures — Sherlock Gym clips"}</div>
          <div className="muted" style={{ fontSize: 12.5, lineHeight: 1.5 }}>
            {o ? (tr ? `${figs.length} figür · ${o.usable}/${o.total} klip sahnede kullanılabilir · son tarama ${o.at || "—"}`
                     : `${figs.length} figures · ${o.usable}/${o.total} clips usable on stage · last scan ${o.at || "—"}`) : <Spinner />}
          </div>
        </div>
        <div className="row">
          <button className="btn" onClick={() => setOpen(!open)}>{open ? (tr ? "Gizle" : "Hide") : (tr ? "Figürleri göster" : "Show figures")}</button>
          <button className="btn primary" onClick={scan} disabled={busy === "scan"}>{busy === "scan" ? <Spinner /> : (tr ? "Yeniden tara" : "Rescan")}</button>
        </div>
      </div>
      <div className="muted" style={{ fontSize: 12.5, lineHeight: 1.6, marginTop: 8 }}>
        {tr ? "Simülasyonda karakteri bu figürlerden biri oynar: NPC'nin her turdaki beden dili (ifade, duruş, bakış, jest) Sherlock Gym'deki o figürün aynı hareketi yaptığı Higgsfield videosuyla gösterilir. Klipler ilk oynatmada indirilip bilgisayarına kaydedilir, sonra internetsiz de açılır."
            : "In the simulation one of these figures plays the character: each turn's body language (expression, posture, gaze, gesture) is shown with that figure's Higgsfield clip of the same movement from Sherlock Gym. Clips are cached on this PC on first play."}
      </div>
      {err && <div className="err" style={{ marginTop: 8 }}>{err}</div>}
      {o && o.total === 0 && (
        <div className="alert" style={{ marginTop: 10, fontSize: 13, lineHeight: 1.55 }}>
          {tr ? "Bu bilgisayarda Sherlock Gym klip kataloğu bulunamadı. Sherlock Gym klasörünün yolunu yapıştır (örn. C:\\Users\\…\\Downloads\\SherlockGym-Windows-8.12) ve Tara'ya bas."
              : "No Sherlock Gym clip catalogue found on this PC. Paste the Sherlock Gym folder path and press Scan."}
          <div className="note" style={{ marginTop: 6 }}>{tr ? "Taranan klasörler" : "Scanned folders"}: {(o.dirs || []).join(" · ") || "—"} · {o.scanned_files} {tr ? "dosya" : "files"}</div>
        </div>
      )}
      <div className="row" style={{ marginTop: 10 }}>
        <input className="in mono" style={{ flex: 1 }} placeholder={tr ? "Sherlock Gym klasörü (isteğe bağlı) — C:\\Users\\…\\Downloads\\SherlockGym-Windows-8.12" : "Sherlock Gym folder (optional)"}
          value={dir} onChange={(e) => setDir(e.target.value)} />
        <button className="btn" onClick={scan} disabled={!dir || busy === "scan"}>{tr ? "Bu klasörü ekle ve tara" : "Add folder & scan"}</button>
      </div>
      {open && (
        <div style={{ display: "flex", gap: 10, overflowX: "auto", paddingTop: 12 }}>
          {figs.map((f) => (
            <div key={f.id} className="card fig-card" style={{ opacity: f.enabled ? 1 : 0.45 }}>
              <video src={hf(f.thumb) + "#t=1.5"} muted playsInline loop preload="metadata" onMouseEnter={(e) => e.currentTarget.play().catch(() => {})}
                onMouseLeave={(e) => e.currentTarget.pause()} />
              <div className="meta">
                <div className="row between"><b>#{f.id}</b><span className="dim">{f.usable}/{f.count}</span></div>
                <div className="dim" style={{ fontSize: 11, height: 28, overflow: "hidden" }}>{figLabel(f.label, lang)}</div>
                <input className="in" style={{ padding: "3px 6px", fontSize: 12, margin: "4px 0" }} placeholder={tr ? "Ad (isteğe bağlı)" : "Name (optional)"}
                  defaultValue={f.name} onBlur={(e) => e.target.value !== f.name && edit(f.id, { name: e.target.value })} />
                <div className="row between">
                  <select className="in" style={{ padding: "2px 4px", fontSize: 11.5, width: 74 }} value={f.gender || ""} onChange={(e) => edit(f.id, { gender: e.target.value || null })}>
                    <option value="">?</option><option value="f">{tr ? "Kadın" : "Woman"}</option><option value="m">{tr ? "Erkek" : "Man"}</option>
                  </select>
                  <label className="dim" style={{ fontSize: 11 }}><input type="checkbox" checked={f.enabled} onChange={(e) => edit(f.id, { enabled: e.target.checked })} /> {tr ? "oynasın" : "cast"}</label>
                </div>
                <div className="dim" style={{ fontSize: 10.5, marginTop: 4 }} title={Object.keys(f.tags).map((t) => TAG_TR[t] || t).join(", ")}>
                  {tr ? "hareket kapsamı" : "movement coverage"} {Math.round(f.coverage * 100)}%
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
