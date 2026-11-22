// Start screen: the three ways into a scene, plus "continue" — a first-time user knows what to do immediately.
import { useEffect, useState } from "react";
import { api, hf, L, type ScenarioView } from "../api";
import { useApp } from "../App";
import ApiKeyBanner from "../ui/ApiKeyBanner";
import SceneCard from "../ui/SceneCard";

export default function Home() {
  const { lang, go, session, setSession, status } = useApp();
  const tr = lang === "tr";
  const [data, setData] = useState<{ seeds: ScenarioView[]; generated: ScenarioView[] } | null>(null);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  useEffect(() => { api.scenarios(lang).then(setData).catch((e) => setErr(e.message)); }, [lang]);
  const start = async (id: string) => {
    setBusy(id); setErr("");
    try { const s = await api.start(id, lang); setSession(s); go("sim"); } catch (e: any) { setErr(e.message); } finally { setBusy(""); }
  };
  const picks = (data?.seeds || []).filter((s) => ["I2_kadikoy_book", "G1_block", "I6_gallery"].includes(s.id));
  const live = session && session.status === "active";
  return (
    <div className="page">
      <div className="eyebrow">{tr ? "Gerçek dünya strateji simülatörü" : "Real-world strategy simulator"}</div>
      <h1 className="h1" style={{ fontSize: 44, margin: "6px 0 6px" }}>{tr ? "Bir sahneye gir." : "Step into a scene."}</h1>
      <p className="lead" style={{ maxWidth: 760 }}>{tr
        ? "Gerçek insan videolarıyla canlanan karakterlerle konuş, sinyallerini oku, kararlarını sonra kitaplardaki kavramlarla birlikte incele."
        : "Talk to characters played by real-person video, read their signals, then review your decisions against the books."}</p>
      <ApiKeyBanner compact />
      {err && <div className="err" style={{ margin: "10px 0" }}>{err}</div>}
      {live && (
        <div className="card click continue-card" style={{ marginBottom: 18 }} role="button" tabIndex={0} onClick={() => go("sim")} onKeyDown={(e) => e.key === "Enter" && go("sim")}>
          <div className="img" data-initial={(session!.scenario.npc?.name || "?").slice(0, 1)}><i style={{ backgroundImage: session!.scenario.media?.portrait ? `url(${hf(session!.scenario.media.portrait)})` : undefined }} /></div>
          <div className="b">
            <div className="eyebrow">{tr ? "Devam eden sahne" : "Scene in progress"}</div>
            <div className="h3" style={{ marginTop: 4 }}>{L(session!.scenario.title, lang)}</div>
            <div className="note">{session!.scenario.npc.name} · {tr ? "tur" : "turn"} {session!.tree.length}</div>
            <button className="btn primary" style={{ marginTop: 12 }}>{tr ? "Sahneye dön" : "Return to scene"} →</button>
          </div>
        </div>
      )}
      <div className="paths" style={{ marginBottom: 30 }}>
        {[
          { k: "A", t: tr ? "AI önersin" : "AI suggests", d: tr ? "Karakterlerine ve mekânlarına göre AI'ın önerdiği sahnelerden birini seç; tek tıkla başlar." : "Pick one of the scenes the AI proposes for your characters and locations.", tab: "suggest", cta: tr ? "Önerileri gör" : "See suggestions" },
          { k: "B", t: tr ? "Kendin yaz" : "Write your own", d: tr ? "Sahneyi kendi cümlelerinle anlat. AI yorumlar, karakteri ve mekânı seçer, senaryoyu yazar ve oynatır." : "Describe the scene; the AI casts, writes and plays it.", tab: "custom", cta: tr ? "Sahne yaz" : "Write a scene" },
          { k: "C", t: tr ? "Kütüphaneden seç" : "Choose from library", d: tr ? `${(data?.seeds.length || 0) + (data?.generated.length || 0)} hazır ve üretilmiş senaryo; tanışma, pazarlık, güç oyunları ve daha fazlası.` : "Built-in and generated scenarios.", tab: "library", cta: tr ? "Kütüphaneyi aç" : "Open library" },
        ].map((p) => (
          <div key={p.k} className="card click path" role="button" tabIndex={0} onClick={() => go("studio", { tab: p.tab })} onKeyDown={(e) => e.key === "Enter" && go("studio", { tab: p.tab })}>
            <span className="k">{p.k}</span><span className="t">{p.t}</span><span className="d">{p.d}</span>
            <span className="btn sm outline" style={{ alignSelf: "flex-start" }}>{p.cta} →</span>
          </div>
        ))}
      </div>
      <div className="group-title"><div className="h3">{tr ? "Hemen başla" : "Start right away"}</div><span className="note">{tr ? "Bir karta tıkla, sahne açılır." : "Click a card to open the scene."}</span></div>
      <div className="scene-grid">{picks.map((s) => <SceneCard key={s.id} s={s} onStart={start} busy={busy === s.id} />)}</div>
      {!status?.llm && <div className="note" style={{ marginTop: 18 }}>{tr ? "AI bağlı değilken hazır senaryolar kural motoruyla oynar; yeni senaryo üretmek için API anahtarı gerekir." : "Without AI, built-in scenarios run on the rule engine; generating new ones needs an API key."}</div>}
    </div>
  );
}
