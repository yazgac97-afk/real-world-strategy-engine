// Voice Lab: compare Turkish voices with the same script, set keys and the voice the simulation uses.
import { useEffect, useState } from "react";
import { api } from "../api";
import { useApp } from "../App";
import { browserVoices, loadVoiceCfg, saveVoiceCfg, speakNPC, stopSpeaking, voiceStats, type VoiceCfg } from "../speech";
import { Page, Spinner } from "../ui/common";

const PROVIDERS: { id: string; tr: string; en: string; key: string }[] = [
  { id: "browser", tr: "Tarayıcı (Edge 'Online (Natural)' sesleri önerilir, ücretsiz)", en: "Browser (Edge 'Online (Natural)' voices recommended, free)", key: "" },
  { id: "azure", tr: "Azure AI Speech (tr-TR Emel / Ahmet neural)", en: "Azure AI Speech", key: "azure" },
  { id: "elevenlabs", tr: "ElevenLabs (kendi voice_id'n)", en: "ElevenLabs (your voice_id)", key: "elevenlabs" },
  { id: "openai", tr: "OpenAI gpt-4o-mini-tts (2027-01-06'da kapanacak)", en: "OpenAI gpt-4o-mini-tts (shuts down 2027-01-06)", key: "openai" },
  { id: "google", tr: "Google Cloud TTS (test edilmedi)", en: "Google Cloud TTS (untested)", key: "google" },
];

export default function VoiceLab() {
  const { lang } = useApp();
  const tr = lang === "tr";
  const [cfg, setCfg] = useState<any>(null);
  const [vc, setVc] = useState<VoiceCfg>(loadVoiceCfg());
  const [script, setScript] = useState("");
  const [style, setStyle] = useState("warm");
  const [gender, setGender] = useState<"f" | "m">("f");
  const [prep, setPrep] = useState<any>(null);
  const [busy, setBusy] = useState("");
  const [results, setResults] = useState<Record<string, { ms?: number; err?: string; rating?: number }>>(() => { try { return JSON.parse(localStorage.getItem("rwse.voice.ratings") || "{}"); } catch { return {}; } });
  const [keys, setKeys] = useState<any>({});
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const load = () => api.ttsConfig().then((c) => { setCfg(c); if (!script) setScript(c.test_script); });
  useEffect(() => {
    load();
    const upd = () => setVoices(browserVoices(lang));
    upd(); window.speechSynthesis?.addEventListener?.("voiceschanged", upd);
    return () => { stopSpeaking(); window.speechSynthesis?.removeEventListener?.("voiceschanged", upd); };
  }, []);
  const setV = (p: Partial<VoiceCfg>) => { const n = { ...vc, ...p }; setVc(n); saveVoiceCfg(n); };
  const rate = (id: string, r: number) => { const n = { ...results, [id]: { ...results[id], rating: r } }; setResults(n); localStorage.setItem("rwse.voice.ratings", JSON.stringify(n)); };

  const play = async (provider: string) => {
    setBusy(provider);
    const prev = loadVoiceCfg();
    saveVoiceCfg({ ...prev, provider });
    const t0 = performance.now();
    await new Promise<void>((res) => speakNPC(script, lang, { gender, style },
      () => { setResults((r) => ({ ...r, [provider]: { ...r[provider], ms: Math.round(performance.now() - t0), err: voiceStats.lastError || undefined } })); },
      () => res()));
    saveVoiceCfg(prev);
    setBusy("");
  };
  const showPrep = async () => setPrep(await api.ttsPrepare(script, lang));
  const saveKeys = async () => {
    setBusy("keys");
    try { await api.config(keys); setKeys({}); await load(); } finally { setBusy(""); }
  };
  const saveVoices = async (prov: string, k: string, v: string) => { await api.ttsSave({ voices: { [prov]: { [k]: v } } }); load(); };
  if (!cfg) return <Page title={tr ? "Ses Laboratuvarı" : "Voice Lab"}><Spinner /></Page>;
  const conf = cfg.configured || {};

  return (
    <Page title={tr ? "Ses Laboratuvarı" : "Voice Lab"} lead={tr
      ? "Aynı Türkçe metni farklı seslerle dinle, gecikmeyi gör, puan ver ve simülasyonda kullanılacak sesi seç. Her cümle önce Türkçe ön-işlemeden geçer: sayılar, tarihler, saatler, yüzdeler, kısaltmalar ve soru tonlaması."
      : "Hear the same text with different voices, compare latency, rate them and choose the simulation voice."}>
      <div className="card" style={{ marginBottom: 14 }}>
        <div className="h2">{tr ? "Test metni" : "Test script"}</div>
        <textarea className="in" rows={3} style={{ width: "100%" }} value={script} onChange={(e) => setScript(e.target.value)} />
        <div className="row wrap" style={{ marginTop: 8 }}>
          <select className="in" style={{ width: 150 }} value={gender} onChange={(e) => setGender(e.target.value as any)}>
            <option value="f">{tr ? "Kadın sesi" : "Female"}</option><option value="m">{tr ? "Erkek sesi" : "Male"}</option>
          </select>
          <select className="in" style={{ width: 170 }} value={style} onChange={(e) => setStyle(e.target.value)}>
            {(cfg.styles || []).map((x: string) => <option key={x} value={x}>{x}</option>)}
          </select>
          <button className="btn" onClick={showPrep}>{tr ? "Ön-işlenmiş metni göster" : "Show prepared text"}</button>
          <button className="btn ghost" onClick={() => stopSpeaking()}>■ {tr ? "Durdur" : "Stop"}</button>
        </div>
        {prep && <div className="note" style={{ marginTop: 8, lineHeight: 1.6 }}><b>{tr ? "Sese giden metin" : "Text sent to the voice"}:</b> {prep.text}
          {prep.warnings?.length > 0 && <div className="warnc">{prep.warnings.join(" · ")}</div>}</div>}
      </div>

      <div className="card" style={{ marginBottom: 14 }}>
        <div className="h2">{tr ? "Karşılaştır" : "Compare"}</div>
        <table className="tbl" style={{ width: "100%", fontSize: 13 }}>
          <thead><tr><th style={{ textAlign: "left" }}>{tr ? "Sağlayıcı" : "Provider"}</th><th>{tr ? "Durum" : "Status"}</th><th>{tr ? "İlk ses" : "First audio"}</th><th>{tr ? "Puanın" : "Your rating"}</th><th></th></tr></thead>
          <tbody>
            {PROVIDERS.map((p) => (
              <tr key={p.id}>
                <td>{tr ? p.tr : p.en}{vc.provider === p.id && <b style={{ color: "var(--gold2)" }}> · {tr ? "simülasyonda kullanılıyor" : "in use"}</b>}</td>
                <td style={{ textAlign: "center" }}>{conf[p.id] ? <span className="ok">{tr ? "hazır" : "ready"}</span> : <span className="dim">{tr ? "anahtar yok" : "no key"}</span>}</td>
                <td className="mono" style={{ textAlign: "center" }}>{results[p.id]?.err ? <span className="bad" title={results[p.id].err}>{tr ? "hata" : "error"}</span> : results[p.id]?.ms ? `${results[p.id].ms} ms` : "—"}</td>
                <td style={{ textAlign: "center" }}>{[1, 2, 3, 4, 5].map((r) => <span key={r} style={{ cursor: "pointer", color: (results[p.id]?.rating || 0) >= r ? "var(--gold2)" : "#555" }} onClick={() => rate(p.id, r)}>★</span>)}</td>
                <td style={{ whiteSpace: "nowrap" }}>
                  <button className="btn sm" disabled={!conf[p.id] || !!busy} onClick={() => play(p.id)}>{busy === p.id ? <Spinner /> : "▶"}</button>{" "}
                  <button className="btn sm" disabled={!conf[p.id]} onClick={() => setV({ provider: p.id })}>{tr ? "Bunu kullan" : "Use"}</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="note" style={{ marginTop: 8 }}>{tr
          ? "Hiçbir sağlayıcı otomatik olarak daha iyi kabul edilmiyor; aynı metni dinleyip puanla. Sunucu sesleri ilk seferde üretilir, sonra diskten anında çalar. Ses bağlantısı koparsa uygulama tarayıcı sesine geçer ve hatayı Teşhis ekranında gösterir."
          : "No provider is assumed better; listen and rate. Server voices are cached on disk after the first time."}</div>
      </div>

      <div className="card" style={{ marginBottom: 14 }}>
        <div className="h2">{tr ? "Tarayıcı sesleri" : "Browser voices"}</div>
        <div className="muted" style={{ fontSize: 12.5, marginBottom: 6 }}>{tr
          ? "Microsoft Edge, Windows'ta adında 'Online (Natural)' geçen bulut nöral seslerini web sayfalarına açar; Türkçe için en doğal ücretsiz seçenek genellikle bunlardır. Chrome'da bu sesler görünmez."
          : "Edge exposes cloud 'Online (Natural)' neural voices to web pages; Chrome does not."}</div>
        <div className="row wrap">
          <span className="dim" style={{ fontSize: 12 }}>{tr ? "Kadın" : "Female"}</span>
          <select className="in" style={{ width: 320 }} value={vc.browserF || ""} onChange={(e) => setV({ browserF: e.target.value })}>
            <option value="">{tr ? "otomatik" : "auto"}</option>{voices.map((v) => <option key={v.name} value={v.name}>{v.name}</option>)}
          </select>
          <span className="dim" style={{ fontSize: 12 }}>{tr ? "Erkek" : "Male"}</span>
          <select className="in" style={{ width: 320 }} value={vc.browserM || ""} onChange={(e) => setV({ browserM: e.target.value })}>
            <option value="">{tr ? "otomatik" : "auto"}</option>{voices.map((v) => <option key={v.name} value={v.name}>{v.name}</option>)}
          </select>
        </div>
        <div className="row" style={{ marginTop: 8 }}>
          <span className="dim" style={{ fontSize: 12 }}>{tr ? "Konuşma hızı" : "Rate"} {vc.rate > 0 ? "+" : ""}{vc.rate}%</span>
          <input type="range" min={-25} max={25} value={vc.rate} onChange={(e) => setV({ rate: +e.target.value })} />
        </div>
        {voices.length === 0 && <div className="warnc" style={{ fontSize: 12.5 }}>{tr ? "Bu tarayıcıda Türkçe ses bulunamadı. Edge'de aç ya da Windows → Ayarlar → Zaman ve Dil → Konuşma'dan Türkçe ses ekle." : "No Turkish voice in this browser."}</div>}
      </div>

      <div className="card">
        <div className="h2">{tr ? "Sunucu ses sağlayıcı anahtarları" : "Server voice provider keys"}</div>
        <div className="muted" style={{ fontSize: 12.5, marginBottom: 8 }}>{tr
          ? "Anahtarlar yalnızca bu klasördeki .env dosyasına yazılır, ekrana ve kayıtlara düz metin olarak çıkmaz. Seslendirilecek metin seçtiğin sağlayıcıya gönderilir."
          : "Keys are written only to the local .env; the spoken text is sent to the provider you choose."}</div>
        <div className="diag-row" style={{ gridTemplateColumns: "190px 1fr", alignItems: "center" }}>
          <span className="k">Azure key</span><input className="in mono" type="password" value={keys.azure_key || ""} onChange={(e) => setKeys({ ...keys, azure_key: e.target.value })} placeholder={conf.azure ? "••• kayıtlı" : ""} />
          <span className="k">Azure region</span><input className="in mono" value={keys.azure_region || ""} onChange={(e) => setKeys({ ...keys, azure_region: e.target.value })} placeholder="westeurope" />
          <span className="k">ElevenLabs key</span><input className="in mono" type="password" value={keys.elevenlabs_key || ""} onChange={(e) => setKeys({ ...keys, elevenlabs_key: e.target.value })} placeholder={conf.elevenlabs ? "••• kayıtlı" : ""} />
          <span className="k">OpenAI key</span><input className="in mono" type="password" value={keys.openai_key || ""} onChange={(e) => setKeys({ ...keys, openai_key: e.target.value })} placeholder={conf.openai ? "••• kayıtlı" : ""} />
          <span className="k">Google TTS key</span><input className="in mono" type="password" value={keys.google_key || ""} onChange={(e) => setKeys({ ...keys, google_key: e.target.value })} placeholder={conf.google ? "••• kayıtlı" : ""} />
        </div>
        <button className="btn primary" style={{ marginTop: 10 }} onClick={saveKeys} disabled={busy === "keys"}>{tr ? "Anahtarları kaydet" : "Save keys"}</button>
        <div className="h3" style={{ marginTop: 14 }}>{tr ? "Ses kimlikleri" : "Voice IDs"}</div>
        {["azure", "elevenlabs", "openai", "google"].map((p) => (
          <div key={p} className="row wrap" style={{ marginTop: 6 }}>
            <span className="mono" style={{ width: 90, fontSize: 12 }}>{p}</span>
            {["f", "m"].map((g) => (
              <input key={g} className="in mono" style={{ width: 260 }} defaultValue={cfg.settings.voices?.[p]?.[g] || ""} placeholder={`${g === "f" ? (tr ? "kadın" : "female") : (tr ? "erkek" : "male")}: ${cfg.defaults?.[p]?.[g] || (p === "elevenlabs" ? "voice_id" : "")}`}
                onBlur={(e) => saveVoices(p, g, e.target.value.trim())} />
            ))}
          </div>
        ))}
      </div>
    </Page>
  );
}
