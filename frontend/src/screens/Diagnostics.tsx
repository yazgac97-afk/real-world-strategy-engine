// Diagnostics: what is actually running, what works, and the last real error — secrets masked.
import { useEffect, useState } from "react";
import { api } from "../api";
import { useApp } from "../App";
import { browserVoices, sttSupported, voiceStats } from "../speech";
import { Page, Spinner } from "../ui/common";

const Yes = ({ v, t, f }: { v: any; t?: string; f?: string }) => <span className={v ? "ok" : "bad"}>{v ? t || "✓" : f || "✗"}</span>;

export default function Diagnostics() {
  const { lang, go } = useApp();
  const [d, setD] = useState<any>(null);
  const [busy, setBusy] = useState("");
  const [test, setTest] = useState<any>(null);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const tr = lang === "tr";
  const load = () => api.diagnostics(lang).then(setD).catch((e) => setD({ error: e.message }));
  useEffect(() => {
    load();
    const upd = () => setVoices(browserVoices("tr"));
    upd(); window.speechSynthesis?.addEventListener?.("voiceschanged", upd);
    return () => window.speechSynthesis?.removeEventListener?.("voiceschanged", upd);
  }, []);
  const runTest = async () => { setBusy("t"); try { setTest(await api.testConfig()); } finally { setBusy(""); load(); } };
  const runGen = async () => {
    setBusy("g");
    try { const r: any = await api.generate({ category: "I", difficulty: 2, lang }); setTest(r.failed ? { ok: false, error: `${r.kind}: ${r.error}` } : { ok: true, reply: `${tr ? "Senaryo üretildi" : "Scenario generated"}: ${typeof r.title === "object" ? r.title[lang] : r.title}` }); }
    catch (e: any) { setTest({ ok: false, error: e.message }); } finally { setBusy(""); load(); }
  };
  if (!d) return <Page title={tr ? "Teşhis" : "Diagnostics"}><Spinner /></Page>;
  if (d.error) return <Page title={tr ? "Teşhis" : "Diagnostics"}><div className="err">{d.error}</div></Page>;
  const ai = d.ai || {};
  const natural = voices.filter((v) => /natural/i.test(v.name));
  return (
    <Page title={tr ? "Teşhis" : "Diagnostics"} lead={tr ? "Uygulamanın gerçekten çalışan sürümü, bağlantılar ve son hata. Anahtarlar maskelenir." : "The running version, connections and the last error. Keys are masked."}
      right={<button className="btn" onClick={load}>{tr ? "Yenile" : "Refresh"}</button>}>
      {d.missing?.length > 0 && <div className="alert" style={{ marginBottom: 14 }}><b>{tr ? "Eksikler" : "Missing"}:</b><ul style={{ margin: "4px 0 0 18px" }}>{d.missing.map((m: string) => <li key={m}>{m}</li>)}</ul></div>}
      <div className="diag-grid">
        <div className="card">
          <div className="h2">{tr ? "Uygulama" : "Application"}</div>
          <div className="diag-row">
            <span className="k">{tr ? "Sürüm" : "Version"}</span><span className="mono">v{d.version}</span>
            <span className="k">{tr ? "Sunucu süreci" : "Server process"}</span><span className="mono">PID {d.pid} · port {d.port}</span>
            <span className="k">Python</span><span className="mono">{d.python}</span>
            <span className="k">{tr ? "Veri klasörü" : "Data folder"}</span><span className="mono" style={{ fontSize: 11 }}>{d.data_dir}</span>
            <span className="k">{tr ? "Kitaplar" : "Books"}</span><span>{d.books} · {d.chunks} {tr ? "pasaj" : "passages"}</span>
            <span className="k">{tr ? "Senaryolar" : "Scenarios"}</span><span>{d.scenarios} {tr ? "hazır" : "built-in"} · {d.generated} {tr ? "üretilmiş" : "generated"}</span>
          </div>
        </div>
        <div className="card">
          <div className="h2">{tr ? "AI (Anthropic)" : "AI (Anthropic)"}</div>
          <div className="diag-row">
            <span className="k">{tr ? "Anahtar" : "Key"}</span><span><Yes v={ai.has_key} /> <span className="mono">{ai.hint || "—"}</span> {ai.source && <span className="dim">({ai.source === "app" ? (tr ? "uygulamada" : "app") : (tr ? "Windows ortam değişkeni" : "system env")})</span>}</span>
            <span className="k">{tr ? "Kimlik doğrulama" : "Credential"}</span><span>{ai.auth_ok === true ? <span className="ok">{tr ? "geçerli" : "valid"}</span> : ai.auth_ok === false ? <span className="bad">{tr ? "reddedildi" : "rejected"}</span> : <span className="warnc">{tr ? "henüz test edilmedi" : "not tested yet"}</span>}</span>
            <span className="k">Model</span><span className="mono">{ai.model}</span>
            <span className="k">Endpoint</span><span className="mono" style={{ fontSize: 11 }}>{ai.base_url}</span>
            <span className="k">{tr ? "Son başarılı istek" : "Last success"}</span><span className="mono">{ai.last_ok || "—"}{ai.last_latency_ms ? ` · ${ai.last_latency_ms} ms` : ""}</span>
            <span className="k">{tr ? "Son hata" : "Last error"}</span><span className="bad" style={{ fontSize: 12 }}>{ai.last_err ? `[${ai.last_err_kind}] ${ai.last_err_at}: ${ai.last_err}` : "—"}</span>
            <span className="k">{tr ? "İstek / hata" : "Calls / failures"}</span><span className="mono">{ai.calls} / {ai.fails}</span>
          </div>
          <div className="row wrap" style={{ marginTop: 10 }}>
            <button className="btn" onClick={runTest} disabled={!!busy}>{busy === "t" ? <Spinner /> : (tr ? "Bağlantıyı test et" : "Test connection")}</button>
            <button className="btn" onClick={runGen} disabled={!!busy}>{busy === "g" ? <Spinner /> : (tr ? "Senaryo üretimini test et" : "Test scenario generation")}</button>
            <button className="btn ghost" onClick={() => go("settings")}>{tr ? "Ayarlar" : "Settings"}</button>
          </div>
          {test && <div className={test.ok ? "ok" : "bad"} style={{ fontSize: 12.5, marginTop: 8 }}>{test.ok ? `✓ ${test.reply || ""}` : `✗ ${test.error}`}</div>}
        </div>
        <div className="card">
          <div className="h2">{tr ? "Ses (TTS) ve konuşma tanıma" : "Voice (TTS) and speech recognition"}</div>
          <div className="diag-row">
            <span className="k">{tr ? "Seçili ses sağlayıcı" : "Voice provider"}</span><span className="mono">{voiceStats.lastProvider || "—"}</span>
            {Object.entries(d.tts?.configured || {}).flatMap(([k, v]) => [<span className="k" key={k + "k"}>{k}</span>, <span key={k}><Yes v={v} t={tr ? "hazır" : "ready"} f={tr ? "anahtar yok" : "no key"} /></span>])}
            <span className="k">{tr ? "Tarayıcı Türkçe sesleri" : "Browser Turkish voices"}</span><span>{voices.length} ({natural.length} "Natural")</span>
            <span className="k">{tr ? "Son ses gecikmesi" : "Last voice latency"}</span><span className="mono">{voiceStats.lastLatencyMs ? `${voiceStats.lastLatencyMs} ms` : "—"}</span>
            <span className="k">{tr ? "Son ses hatası" : "Last voice error"}</span><span className="bad" style={{ fontSize: 12 }}>{voiceStats.lastError || d.tts?.last_err || "—"}</span>
            <span className="k">{tr ? "Konuşma tanıma" : "Speech recognition"}</span><span><Yes v={sttSupported()} t={tr ? "destekleniyor (Web Speech API)" : "supported"} f={tr ? "bu tarayıcıda yok — Chrome/Edge kullan" : "not in this browser"} /></span>
          </div>
          {voices.length > 0 && <div className="note" style={{ marginTop: 6 }}>{voices.slice(0, 6).map((v) => v.name).join(" · ")}</div>}
          <button className="btn" style={{ marginTop: 10 }} onClick={() => go("voice")}>{tr ? "Ses Laboratuvarı" : "Voice Lab"}</button>
        </div>
        <div className="card">
          <div className="h2">{tr ? "Higgsfield varlıkları" : "Higgsfield assets"}</div>
          <div className="diag-row">
            <span className="k">{tr ? "Klip kataloğu" : "Clip catalogue"}</span><span><Yes v={d.clips?.total > 0} /> {d.clips?.total} {tr ? "klip" : "clips"} · {d.clips?.usable} {tr ? "kullanılabilir" : "usable"}</span>
            <span className="k">{tr ? "Animasyonlu figür" : "Animated figures"}</span><span>{d.clips?.figures}</span>
            <span className="k">{tr ? "Karakter görseli" : "Character stills"}</span><span>{d.characters}</span>
            <span className="k">{tr ? "Mekânlar" : "Locations"}</span><span style={{ fontSize: 12 }}>{(d.places || []).join(" · ")}</span>
            <span className="k">{tr ? "Kaynak dosyalar" : "Source files"}</span><span className="mono" style={{ fontSize: 11 }}>{(d.clips?.files || []).map((f: any) => `${f.file} (${f.clips})`).join("\n") || "—"}</span>
            <span className="k">{tr ? "Son tarama" : "Last scan"}</span><span className="mono">{d.clips?.at || "—"}</span>
          </div>
          <button className="btn" style={{ marginTop: 10 }} onClick={() => go("assets")}>{tr ? "Varlık Yöneticisi" : "Asset Manager"}</button>
        </div>
      </div>
      <div className="card" style={{ marginTop: 14 }}>
        <div className="h2">{tr ? "Son hata kayıtları" : "Recent error log"}</div>
        <pre className="mono" style={{ maxHeight: 260, overflow: "auto", fontSize: 11.5, whiteSpace: "pre-wrap", background: "#0b0c0f", padding: 10, borderRadius: 8, margin: 0 }}>{d.errors_tail || (tr ? "Kayıtlı hata yok." : "No errors.")}</pre>
      </div>
    </Page>
  );
}
