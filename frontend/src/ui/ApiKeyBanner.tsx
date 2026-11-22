import { useState } from "react";
import { api } from "../api";
import { useApp } from "../App";
import { Spinner } from "./common";

/** Prominent "paste your Anthropic API key" box, shown wherever the AI matters while no key is configured. */
export default function ApiKeyBanner({ compact = false }: { compact?: boolean }) {
  const { lang, status, refreshStatus } = useApp();
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  if (status?.llm && !msg) return null;
  const bad = status?.key?.auth_ok === false;
  const save = async () => {
    if (!key.trim()) return;
    setBusy(true); setMsg("");
    try {
      const r: any = await api.config({ api_key: key.trim() });
      const ok = r.test ? r.test.ok : (await api.testConfig()).ok;
      setMsg(ok ? (lang === "tr" ? "✓ Bağlandı — anahtar çalışıyor." : "✓ Connected — the key works.") : `✗ ${r.test?.error || ""}`);
      setKey(""); refreshStatus();
    } catch (e: any) { setMsg(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="card metal" style={{ marginBottom: 16, borderColor: "#6b5a36" }}>
      <div className="row between wrap">
        <div style={{ maxWidth: 640 }}>
          <div className="h2" style={{ color: bad ? "#ffb4a8" : "var(--gold2)" }}>{bad
            ? (lang === "tr" ? `API anahtarı geçersiz (${status.key.hint}${status.key.source === "system" ? ", Windows ortam değişkeninden" : ""}) — yenisini yapıştır` : `API key rejected (${status.key.hint}) — paste a new one`)
            : (lang === "tr" ? "AI'ı bağla — API anahtarını yapıştır" : "Connect the AI — paste your API key")}</div>
          {bad && <div className="muted" style={{ fontSize: 12.5, lineHeight: 1.5, marginBottom: 4 }}>{lang === "tr"
            ? "Anthropic bu anahtarı reddetti (401). console.anthropic.com → API Keys'ten yeni bir anahtar oluştur; sk-ant-api03- ile başlar. Claude.ai aboneliği API anahtarı değildir."
            : "Anthropic rejected this key (401). Create a new key at console.anthropic.com → API Keys (starts with sk-ant-api03-)."}</div>}
          {!compact && <div className="muted" style={{ fontSize: 13, lineHeight: 1.5 }}>{lang === "tr"
            ? "Anahtar yalnızca bu bilgisayardaki .env dosyasına kaydedilir. Bağlanınca: karakterler serbest konuşur, AI senaryo önerir, senin yazdığın senaryoyu kurar ve otomatik canlandırır, danışmana soru sorabilirsin."
            : "The key is saved only to the local .env file. Once connected: characters speak freely, the AI suggests scenarios, builds and auto-plays your own scenarios, and you can ask the adviser anything."}</div>}
        </div>
        <div className="row" style={{ flex: 1, minWidth: 320, maxWidth: 560 }}>
          <input className="in mono" type="password" placeholder="sk-ant-api03-…" value={key} onChange={(e) => setKey(e.target.value)} onKeyDown={(e) => e.key === "Enter" && save()} />
          <button className="btn primary" onClick={save} disabled={busy}>{busy ? <Spinner /> : (lang === "tr" ? "Kaydet & bağlan" : "Save & connect")}</button>
        </div>
      </div>
      {msg && <div className="mono" style={{ fontSize: 12, marginTop: 6 }}>{msg}</div>}
    </div>
  );
}
