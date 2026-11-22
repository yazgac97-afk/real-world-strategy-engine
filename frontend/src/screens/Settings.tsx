import { Fragment, useEffect, useRef, useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { t } from "../i18n";
import { Page, Spinner } from "../ui/common";
import { ACTION_LABEL, comboOf, DEFAULT_KEYS, loadKeys, saveKeys, type Action } from "../ui/shortcuts";

const CLIP_KEYS = ["default", "neutral", "smile", "smirk", "frown", "anger", "fear", "contempt", "surprise", "sad"];

export default function Settings() {
  const { lang, coach, setCoach, voice, setVoice, status, refreshStatus, refreshMedia, vocab } = useApp();
  const [key, setKey] = useState("");
  const [model, setModel] = useState(status?.model || "claude-sonnet-5-5");
  const [msg, setMsg] = useState("");
  const [media, setMedia] = useState<any>({ files: [], manifest: {} });
  const [scen, setScen] = useState<any[]>([]);
  const [target, setTarget] = useState("");
  const [busy, setBusy] = useState("");
  const [logs, setLogs] = useState<{ text: string; path: string } | null>(null);
  const loadLogs = () => api.logs().then(setLogs).catch(() => {});
  useEffect(() => { loadLogs(); }, []);
  const file = useRef<HTMLInputElement>(null);
  const loadMedia = () => api.media().then(setMedia);
  useEffect(() => { loadMedia(); api.scenarios(lang).then((d) => setScen([...d.seeds, ...d.generated])); }, []);
  useEffect(() => { if (status?.model) setModel(status.model); }, [status?.model]);

  const keyLine = (k: any) => k ? (lang === "tr"
    ? ` · anahtar ${k.hint || "—"} (${k.source === "app" ? "bu uygulamada kayıtlı" : k.source === "system" ? "Windows ortam değişkeni" : "yok"})`
    : ` · key ${k.hint || "—"} (${k.source || "none"})`) : "";
  const save = async () => {
    setBusy("cfg");
    try {
      const r: any = await api.config({ api_key: key || undefined, model }); setKey(""); refreshStatus();
      setMsg((r.test ? (r.test.ok ? (lang === "tr" ? "✓ Kaydedildi, anahtar çalışıyor" : "✓ Saved, key works") : `✗ ${r.test.error}`) : (r.llm ? "✓" : "—")) + keyLine(r.key));
    } catch (e: any) { setMsg(e.message); } finally { setBusy(""); loadLogs(); }
  };
  const test = async () => { setBusy("test"); const r = await api.testConfig(); setMsg((r.ok ? `✓ ${r.model}: ${r.reply}` : `✗ ${r.error}`) + keyLine(r.key)); setBusy(""); loadLogs(); refreshStatus(); };
  const upload = async (fl: FileList | null) => { if (!fl) return; for (const f of Array.from(fl)) { setBusy(f.name); await api.uploadMedia(f).catch((e) => setMsg(e.message)); } setBusy(""); loadMedia(); };
  const setAsset = async (slot: string, field: string, url: string) => {
    const m = { ...(media.manifest || {}) };
    const [k, sub] = field.split(".");
    m[slot] = { ...(m[slot] || {}) };
    if (sub) m[slot][k] = { ...(m[slot][k] || {}), [sub]: url || undefined };
    else m[slot][k] = url || undefined;
    await api.saveManifest(m); loadMedia(); refreshMedia();
  };
  const npcSlots = [...new Map(scen.map((s) => [s.npc.key, s])).values()];
  const envSlots = Object.keys(vocab?.environments || {});
  const sel = target || (npcSlots[0] ? `npc:${npcSlots[0].npc.key}` : "");
  const cur = media.manifest?.[sel] || {};
  const files = media.files as any[];
  const pick = (field: string, filter: RegExp, value?: string) => (
    <select className="in" value={value || ""} onChange={(e) => setAsset(sel, field, e.target.value)}>
      <option value="">—</option>{files.filter((f) => filter.test(f.path)).map((f) => <option key={f.url} value={f.url}>{f.path}</option>)}
    </select>
  );

  return (
    <Page title={t("nav_settings", lang)}>
      <Interface />
      <PhoneCard />
      <div className="grid" style={{ gridTemplateColumns: "1fr 1fr" }}>
        <div className="card metal">
          <div className="h2">Claude (Anthropic API)</div>
          <div className="muted" style={{ fontSize: 13, lineHeight: 1.55, marginBottom: 10 }}>{lang === "tr"
            ? "Anahtar yalnızca bu bilgisayardaki .env dosyasına yazılır (ANTHROPIC_API_KEY). Anahtar yoksa uygulama çevrimdışı kural motoruyla tam çalışır; Claude ile NPC'ler serbest diyalog kurar, analizler ve senaryo üretimi derinleşir."
            : "The key is written only to the local .env file (ANTHROPIC_API_KEY). Without a key the app runs fully on the offline rule engine; with Claude, NPCs hold free dialogue and analysis/scenario generation deepen."}</div>
          <div className="col">
            <input className="in mono" type="password" placeholder="sk-ant-…" value={key} onChange={(e) => setKey(e.target.value)} />
            <input className="in mono" value={model} onChange={(e) => setModel(e.target.value)} />
            <div className="row"><button className="btn primary" onClick={save}>{busy === "cfg" ? <Spinner /> : (lang === "tr" ? "Kaydet" : "Save")}</button>
              <button className="btn" onClick={test} disabled={!status?.llm}>{busy === "test" ? <Spinner /> : (lang === "tr" ? "Bağlantıyı test et" : "Test connection")}</button>
              <span className="mono" style={{ fontSize: 12 }}>{msg}</span></div>
          </div>
        </div>
        <div className="card">
          <div className="h2">{lang === "tr" ? "Deneyim" : "Experience"}</div>
          <label className="row" style={{ marginBottom: 8, cursor: "pointer" }}><input type="checkbox" checked={coach} onChange={(e) => setCoach(e.target.checked)} />
            <span><b>{t("coach", lang)}</b> — <span className="muted">{lang === "tr" ? "hamle analizi, taktik uyarıları ve kanıt-temelli olasılıklar oyun sırasında görünür. Kapatırsan yalnızca oyun sonrası analizde görürsün (daha zor)." : "move analysis, tactic alerts and evidence-based probabilities are shown during play. Turn off to see them only in the post-game analysis (harder)."}</span></span></label>
          <label className="row" style={{ cursor: "pointer" }}><input type="checkbox" checked={voice} onChange={(e) => setVoice(e.target.checked)} />
            <span><b>{t("voice", lang)}</b> — <span className="muted">{lang === "tr" ? "Tarayıcının yerleşik sesleri (Windows'ta Türkçe ses paketi kuruluysa Türkçe konuşur)." : "Browser built-in voices (Turkish speech requires a Turkish voice pack on Windows)."}</span></span></label>
        </div>
      </div>

      <div className="card" style={{ marginTop: 14 }}>
        <div className="row between">
          <div className="h2">{lang === "tr" ? "Hata kaydı" : "Error log"}</div>
          <div className="row">
            <button className="btn sm" onClick={loadLogs}>{lang === "tr" ? "Yenile" : "Refresh"}</button>
            <button className="btn sm" onClick={() => navigator.clipboard?.writeText(logs?.text || "")}>{lang === "tr" ? "Kopyala" : "Copy"}</button>
            <button className="btn sm ghost" onClick={async () => { await api.logsClear(); loadLogs(); }}>{lang === "tr" ? "Temizle" : "Clear"}</button>
          </div>
        </div>
        <div className="muted" style={{ fontSize: 12.5, margin: "4px 0 8px" }}>{lang === "tr"
          ? "AI çağrıları, senaryo üretimi ve sunucu hataları buraya yazılır. Bir şey çalışmazsa bu metni kopyalayıp gönder."
          : "AI calls, scenario generation and server errors are written here. If something fails, copy this text and send it."}</div>
        <pre className="mono" style={{ maxHeight: 220, overflow: "auto", fontSize: 11.5, whiteSpace: "pre-wrap", background: "#0b0c0f", padding: 10, borderRadius: 8, margin: 0 }}>
          {logs?.text || (lang === "tr" ? "Kayıtlı hata yok." : "No errors logged.")}</pre>
        <div className="note" style={{ marginTop: 6 }}>{logs?.path}</div>
      </div>

      <div className="card" style={{ marginTop: 14 }}>
        <div className="row between"><div className="h2">{lang === "tr" ? "Varlıklar — Higgsfield içe aktarma hattı" : "Assets — Higgsfield import pipeline"}</div>
          <div className="row"><input ref={file} type="file" multiple accept=".glb,.gltf,.mp4,.webm,.png,.jpg,.jpeg,.webp" style={{ display: "none" }} onChange={(e) => upload(e.target.files)} />
            <button className="btn primary" onClick={() => file.current?.click()}>{busy && busy.includes(".") ? <Spinner /> : (lang === "tr" ? "Dosya yükle" : "Upload files")}</button></div></div>
        <div className="muted" style={{ fontSize: 13, lineHeight: 1.6, margin: "6px 0 12px" }}>{lang === "tr"
          ? "Higgsfield'da ürettiğin dosyaları buraya yükle ve bir karaktere ya da ortama bağla: GLB (Higgsfield 3D: Meshy/Tripo/Hunyuan image-to-3D, isteğe bağlı rig + animasyon) prosedürel karakterin yerine geçer; MP4 klipler (Seedance vb. gerçekçi video) NPC'nin o anki yüz ifadesine göre sahnede resim-içinde-resim olarak oynar; görsel ortam arka planı olur. Sınırlama: Higgsfield GLB çıktılarında yüz blendshape'i yoktur — 3D modelde mimik yerine iskelet animasyonu oynar; mimik için ifade başına video klip kullan."
          : "Upload files you generated in Higgsfield and bind them to a character or environment: a GLB (Higgsfield 3D: Meshy/Tripo/Hunyuan image-to-3D, optional rig + animation) replaces the procedural character; MP4 clips (Seedance etc. realistic video) play picture-in-picture according to the NPC's current expression; an image becomes the environment backdrop. Limitation: Higgsfield GLBs carry no facial blendshapes — the 3D model plays skeletal animation, not facial expressions; use per-expression video clips for faces."}</div>
        <div className="grid" style={{ gridTemplateColumns: "300px 1fr" }}>
          <div className="col" style={{ gap: 4, maxHeight: 420, overflow: "auto" }}>
            <div className="h2">{lang === "tr" ? "Karakterler" : "Characters"}</div>
            {npcSlots.map((s) => <span key={s.npc.key} className={`chip ${sel === `npc:${s.npc.key}` ? "on" : ""}`} onClick={() => setTarget(`npc:${s.npc.key}`)}>{s.npc.name} · {L(s.title, lang)}</span>)}
            <div className="h2" style={{ marginTop: 8 }}>{lang === "tr" ? "Ortamlar" : "Environments"}</div>
            {envSlots.map((e) => <span key={e} className={`chip ${sel === `env:${e}` ? "on" : ""}`} onClick={() => setTarget(`env:${e}`)}>{L(vocab.environments[e], lang)}</span>)}
          </div>
          <div>
            <div className="h3">{sel}</div>
            {sel.startsWith("npc:") ? (
              <div className="grid" style={{ gridTemplateColumns: "160px 1fr", alignItems: "center", gap: 8 }}>
                <span className="muted">GLB (3D)</span>{pick("glb", /\.(glb|gltf)$/i, cur.glb)}
                <span className="muted">{lang === "tr" ? "Portre" : "Portrait"}</span>{pick("portrait", /\.(png|jpe?g|webp)$/i, cur.portrait)}
                {CLIP_KEYS.map((k) => <Fragment key={k}><span className="muted">{lang === "tr" ? "Klip" : "Clip"}: {k}</span><span>{pick(`clips.${k}`, /\.(mp4|webm)$/i, cur.clips?.[k])}</span></Fragment>)}
              </div>
            ) : (
              <div className="grid" style={{ gridTemplateColumns: "160px 1fr", alignItems: "center", gap: 8 }}>
                <span className="muted">{lang === "tr" ? "Arka plan görseli" : "Backdrop image"}</span>{pick("backdrop", /\.(png|jpe?g|webp)$/i, cur.backdrop)}
                <span className="muted">GLB {lang === "tr" ? "sahne" : "scene"}</span>{pick("glb", /\.(glb|gltf)$/i, cur.glb)}
              </div>
            )}
            <div className="note" style={{ marginTop: 10 }}>{files.length} {lang === "tr" ? "dosya" : "files"} · data/media</div>
          </div>
        </div>
      </div>
    </Page>
  );
}

function Interface() {
  const { lang, setLang, theme, setTheme } = useApp();
  const tr = lang === "tr";
  const [keys, setKeys] = useState(loadKeys());
  const [rec, setRec] = useState<Action | null>(null);
  const [mode, setMode] = useState<string>(() => { try { return JSON.parse(localStorage.getItem("rwse.mode") || '"cinematic"'); } catch { return "cinematic"; } });
  useEffect(() => {
    if (!rec) return;
    const on = (e: KeyboardEvent) => {
      e.preventDefault(); e.stopPropagation();
      if (e.key === "Escape") { setRec(null); return; }
      if (["Control", "Shift", "Alt", "Meta"].includes(e.key)) return;
      const n = { ...keys, [rec]: comboOf(e) }; setKeys(n); saveKeys(n); setRec(null);
    };
    window.addEventListener("keydown", on, true);
    return () => window.removeEventListener("keydown", on, true);
  }, [rec, keys]);
  const dup = (a: Action) => Object.entries(keys).some(([k, v]) => k !== a && v.toLowerCase() === keys[a].toLowerCase());
  return (
    <div className="card" style={{ marginBottom: 16 }}>
      <div className="h2">{tr ? "Arayüz" : "Interface"}</div>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 18 }}>
        <div><div className="note" style={{ marginBottom: 6 }}>{tr ? "Tema" : "Theme"}</div>
          <div className="seg2" role="group">{[["graphite", tr ? "Grafit (koyu)" : "Graphite (dark)"], ["ivory", tr ? "Fildişi (açık)" : "Ivory (light)"]].map(([k, l]) =>
            <button key={k} className={`btn ${theme === k ? "on" : ""}`} aria-pressed={theme === k} onClick={() => setTheme(k)}>{l}</button>)}</div></div>
        <div><div className="note" style={{ marginBottom: 6 }}>{tr ? "Dil (arayüz, konuşma, altyazı)" : "Language (UI, dialogue, subtitles)"}</div>
          <div className="seg2" role="group">{[["tr", "Türkçe"], ["en", "English"]].map(([k, l]) =>
            <button key={k} className={`btn ${lang === k ? "on" : ""}`} aria-pressed={lang === k} onClick={() => setLang(k as any)}>{l}</button>)}</div></div>
        <div><div className="note" style={{ marginBottom: 6 }}>{tr ? "Simülasyon açılış modu" : "Simulation default mode"}</div>
          <div className="seg2" role="group">{[["cinematic", tr ? "Sinematik" : "Cinematic"], ["tactical", tr ? "Taktik" : "Tactical"], ["analyst", tr ? "Analist" : "Analyst"]].map(([k, l]) =>
            <button key={k} className={`btn ${mode === k ? "on" : ""}`} aria-pressed={mode === k} onClick={() => { setMode(k); localStorage.setItem("rwse.mode", JSON.stringify(k)); }}>{l}</button>)}</div></div>
      </div>
      <div className="h2" style={{ marginTop: 18 }}>{tr ? "Klavye kısayolları" : "Keyboard shortcuts"}</div>
      <div className="note" style={{ marginBottom: 8 }}>{tr ? "Değiştirmek için tuşa tıkla, sonra yeni kombinasyona bas (Esc: vazgeç). Tek harfli kısayollar yazı yazarken çalışmaz." : "Click a key, then press the new combination (Esc cancels). Single-letter shortcuts never fire while typing."}</div>
      <table className="kb-table"><tbody>
        {(Object.keys(DEFAULT_KEYS) as Action[]).map((a) => (
          <tr key={a}><td>{ACTION_LABEL[a][tr ? 0 : 1]}</td>
            <td><button className={`btn sm ${rec === a ? "is-loading" : ""}`} onClick={() => setRec(a)} aria-label={`${ACTION_LABEL[a][tr ? 0 : 1]}: ${keys[a]}`}>{rec === a ? (tr ? "tuşa bas…" : "press keys…") : <kbd>{keys[a]}</kbd>}</button>
              {dup(a) && <span className="note" style={{ color: "var(--warn)", marginLeft: 8 }}>{tr ? "çakışma" : "conflict"}</span>}</td></tr>
        ))}
      </tbody></table>
      <button className="btn sm" style={{ marginTop: 8 }} onClick={() => { setKeys({ ...DEFAULT_KEYS }); saveKeys({}); }}>{tr ? "Varsayılanlara dön" : "Reset to defaults"}</button>
    </div>
  );
}

function PhoneCard() {
  const { lang } = useApp();
  const tr = lang === "tr";
  const [p, setP] = useState<{ enabled: boolean; port: number; addresses: string[]; code: string | null } | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const remote = !["127.0.0.1", "localhost", "[::1]"].includes(location.hostname);
  useEffect(() => { if (!remote) api.phone().then(setP).catch((e) => setErr(e.message)); }, []);
  if (remote) return null;   // on the phone itself this card is not shown (pairing data stays on the computer)
  return (
    <div className="card" style={{ marginBottom: 16 }}>
      <div className="h2">{tr ? "Telefon / Android uygulaması" : "Phone / Android app"}</div>
      {err && <div className="err">{err}</div>}
      {p && !p.enabled && <div className="muted" style={{ fontSize: 13.5, lineHeight: 1.6 }}>
        {tr ? "Telefon erişimi kapalı. Uygulamayı " : "Phone access is off. Start the app with "}<span className="mono">Baslat_Telefon.bat</span>
        {tr ? " ile başlatırsan aynı Wi-Fi'deki telefonun Android uygulamasıyla bağlanabilir. API anahtarların bilgisayarda kalır." : " so a phone on the same Wi-Fi can connect. API keys stay on this computer."}</div>}
      {p?.enabled && <>
        <div className="kv" style={{ marginTop: 6 }}>
          <span className="k">{tr ? "Adres" : "Address"}</span><span className="mono">{p.addresses.join("  ·  ") || (tr ? "bulunamadı (ipconfig → IPv4)" : "not found (ipconfig → IPv4)")}</span>
          <span className="k">{tr ? "Eşleşme kodu" : "Pairing code"}</span><span className="mono" style={{ fontSize: 22, letterSpacing: 4, color: "var(--gold2)" }}>{p.code}</span>
        </div>
        <div className="note" style={{ marginTop: 8 }}>{tr ? "Telefonda uygulamayı aç, adresi ve kodu gir. Windows Güvenlik Duvarı sorarsa 'Özel ağlar' için izin ver. Kodu yenilersen eşleşmiş tüm telefonlar yeniden eşleşmek zorunda kalır."
          : "Open the app on the phone, enter address and code. Allow 'Private networks' if Windows Firewall asks. Resetting the code un-pairs every phone."}</div>
        <button className="btn sm" style={{ marginTop: 8 }} disabled={busy} onClick={async () => { setBusy(true); try { setP(await api.phoneReset()); } catch (e: any) { setErr(e.message); } finally { setBusy(false); } }}>{tr ? "Kodu yenile" : "Reset code"}</button>
      </>}
    </div>
  );
}
