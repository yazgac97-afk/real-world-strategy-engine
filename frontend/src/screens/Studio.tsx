// Scenario Studio — three clear paths: A · AI suggested, B · custom (natural language), C · existing library.
import { useEffect, useMemo, useState } from "react";
import { api, hf, L, type CastMember, type Place, type ScenarioView } from "../api";
import { useApp } from "../App";
import ApiKeyBanner from "../ui/ApiKeyBanner";
import { GenError, GenProgress, useGeneration } from "../ui/GenFlow";
import SceneCard, { Diff } from "../ui/SceneCard";

const SKILLS: Record<string, [string, string]> = {
  A: ["Etki, karşılıklılık, sosyal kanıt", "Influence, reciprocity, social proof"], B: ["Güç dinamikleri, sınır koyma", "Power dynamics, boundaries"],
  C: ["BATNA, çıpalama, taviz yönetimi", "BATNA, anchoring, concessions"], D: ["Psikolojik oyunları tanıma", "Spotting psychological games"],
  E: ["Aldatmayı tanıma, doğrulama", "Detecting deception, verification"], F: ["Gerilim düşürme, güvenlik", "De-escalation, safety"],
  G: ["Kurumsal pazarlık, bilgi asimetrisi", "Institutional bargaining, information asymmetry"], H: ["Sosyal zekâ, uyum kurma", "Social intelligence, rapport"],
  I: ["Kalibrasyon, merak, zarif çıkış", "Calibration, curiosity, graceful exit"],
};
type Tab = "suggest" | "custom" | "library";

export default function Studio() {
  const { lang, vocab, setSession, go, arg, status } = useApp();
  const tr = lang === "tr";
  const [tab, setTab] = useState<Tab>(arg?.tab || "suggest");
  useEffect(() => { if (arg?.tab) setTab(arg.tab); }, [arg?.tab]);
  const [cast, setCast] = useState<CastMember[]>([]);
  const [places, setPlaces] = useState<Place[]>([]);
  useEffect(() => { api.cast().then((d) => { setCast(d.cast); setPlaces(d.places); }); }, []);
  const castOf = (id?: string) => cast.find((c) => c.id === id);
  const placeOf = (id?: string | null) => places.find((p) => p.id === id);
  const g = useGeneration();

  // ---------------- A · suggestions
  const [sugs, setSugs] = useState<any[] | null>(() => { try { return JSON.parse(sessionStorage.getItem("rwse.sugs") || "null"); } catch { return null; } });
  const [sugBusy, setSugBusy] = useState(false);
  const [sugErr, setSugErr] = useState("");
  const [sugCat, setSugCat] = useState("");
  const [auto, setAuto] = useState(false);
  const suggest = async () => {
    setSugBusy(true); setSugErr("");
    try {
      const r = await api.studioSuggest({ lang, category: sugCat || undefined });
      setSugs(r.suggestions); sessionStorage.setItem("rwse.sugs", JSON.stringify(r.suggestions));
      if (r.warning) setSugErr(r.warning);
    } catch (e: any) { setSugErr(e.message); } finally { setSugBusy(false); }
  };

  // ---------------- B · custom (draft and selections persist)
  const draft = (k: string, d: any) => { try { const v = localStorage.getItem("rwse.studio." + k); return v === null ? d : JSON.parse(v); } catch { return d; } };
  const [text, setTextS] = useState<string>(draft("text", ""));
  const [adv, setAdvS] = useState<any>(draft("adv", { cast_id: "", place_id: "", category: "", difficulty: 3, objective: "", atmosphere: "", language: lang, autoplay: false }));
  const setText = (v: string) => { setTextS(v); localStorage.setItem("rwse.studio.text", JSON.stringify(v)); };
  const setAdv = (p: any) => { const n = { ...adv, ...p }; setAdvS(n); localStorage.setItem("rwse.studio.adv", JSON.stringify(n)); };
  const generate = () => text.trim() && g.run({ mode: "compose", lang: adv.language || lang, text, cast_id: adv.cast_id || undefined, place_id: adv.place_id || undefined,
    category: adv.category || undefined, difficulty: adv.difficulty, objective: adv.objective || undefined, atmosphere: adv.atmosphere || undefined }, { autostart: true, autoplay: adv.autoplay });
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (tab === "custom" && e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); generate(); } };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  });

  // ---------------- C · library
  const [lib, setLib] = useState<{ seeds: ScenarioView[]; generated: ScenarioView[] } | null>(null);
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("");
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  useEffect(() => { if (tab === "library" && !lib) api.scenarios(lang).then(setLib).catch((e) => setErr(e.message)); }, [tab]);
  const startScenario = async (id: string, autoplay = false) => {
    setBusy(id); setErr("");
    try { const s = await api.start(id, lang); setSession(s); go("sim", autoplay ? { autoplay: true } : undefined); } catch (e: any) { setErr(e.message); } finally { setBusy(""); }
  };
  const libList = useMemo(() => {
    const all = [...(lib?.generated || []), ...(lib?.seeds || [])];
    const n = q.toLocaleLowerCase("tr");
    return all.filter((s) => (!cat || s.category === cat) && (!n || (L(s.title, lang) + " " + L(s.briefing, lang) + " " + s.npc.name).toLocaleLowerCase("tr").includes(n)));
  }, [lib, q, cat, lang]);

  const tabs: [Tab, string, string, string][] = [
    ["suggest", "A", tr ? "AI önerileri" : "AI suggested", tr ? "AI, karakter ve mekânlarına göre sahne önerir" : "The AI proposes scenes for your characters and places"],
    ["custom", "B", tr ? "Kendi senaryon" : "Custom scenario", tr ? "Kendi cümlelerinle yaz, AI kursun ve oynatsın" : "Write it; the AI builds and plays it"],
    ["library", "C", tr ? "Senaryo kütüphanesi" : "Scenario library", tr ? "Hazır ve daha önce üretilmiş senaryolar" : "Built-in and generated scenarios"],
  ];

  return (
    <div className="page">
      <div className="eyebrow">{tr ? "Senaryo Stüdyosu" : "Scenario Studio"}</div>
      <h1 className="h1" style={{ margin: "4px 0 16px" }}>{tr ? "Bir sahne kur." : "Build a scene."}</h1>
      <ApiKeyBanner compact />
      <div className="studio-tabs" role="tablist">
        {tabs.map(([k, n, t1, d]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)} title={d}><span className="k">{n}</span>{t1}</button>
        ))}
      </div>
      {g.busy && <div style={{ marginBottom: 16 }}><GenProgress job={g.job} starting={g.starting} /></div>}
      {g.fail && <GenError fail={g.fail} busy={g.busy} onRetry={g.retry} onOffline={g.offline} />}

      {tab === "suggest" && (
        <>
          <div className="row wrap" style={{ marginBottom: 16 }}>
            <select className="in" style={{ width: 280 }} value={sugCat} onChange={(e) => setSugCat(e.target.value)} aria-label={tr ? "Kategori" : "Category"}>
              <option value="">{tr ? "Tüm kategoriler" : "All categories"}</option>
              {Object.entries(vocab?.categories || {}).map(([k, v]: any) => <option key={k} value={k}>{k} · {L(v, lang)}</option>)}
            </select>
            <button className={`btn primary ${sugBusy ? "is-loading" : ""}`} onClick={suggest} disabled={sugBusy}>{sugs ? (tr ? "Yeni öneriler" : "New suggestions") : (tr ? "Senaryo öner" : "Suggest scenarios")}</button>
            <label className="row note" style={{ cursor: "pointer" }}><input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} /> {tr ? "Otomatik canlandır (iki tarafı AI oynasın)" : "Auto-play (AI plays both sides)"}</label>
            {!status?.llm && <span className="note">{tr ? "AI bağlı değil: öneriler hazır senaryoların yeniden kurgusudur." : "AI offline: suggestions are recasts of built-in scenarios."}</span>}
          </div>
          {sugErr && <div className="alert" style={{ marginBottom: 12 }}>{sugErr}</div>}
          {!sugs && !sugBusy && (
            <div className="empty-hero">
              <div className="eyebrow">{tr ? "Nasıl çalışır" : "How it works"}</div>
              <div className="steps3">
                <div><b>1</b><span>{tr ? "AI, karakterlerine ve mekânlarına bakıp altı sahne önerir." : "The AI looks at your characters and locations and proposes six scenes."}</span></div>
                <div><b>2</b><span>{tr ? "Birini seçersin; sahne yazılır, oyuncu seçilir, klipler hazırlanır." : "You pick one; the scene is written, cast and its clips prepared."}</span></div>
                <div><b>3</b><span>{tr ? "Sahne açılır. Konuş ya da yaz; sonunda analizini al." : "The scene opens. Speak or type; get your analysis at the end."}</span></div>
              </div>
              <div className="row" style={{ gap: 10, marginTop: 18 }}>
                <button className="btn primary lg" onClick={suggest}>{tr ? "Senaryo öner" : "Suggest scenarios"}</button>
                <button className="btn lg" onClick={() => setTab("library")}>{tr ? "Hazır sahnelere bak" : "Browse ready-made scenes"}</button>
              </div>
            </div>
          )}
          <div className="scene-grid">
            {(sugs || []).map((s, i) => {
              const c = castOf(s.cast_id), p = placeOf(s.place_id);
              const mins = s.minutes || 6 + 2 * (s.difficulty || 3);
              return (
                <div key={i} className="card click scene-card" role="button" tabIndex={0} onKeyDown={(e) => e.key === "Enter" && g.run({ mode: "suggestion", lang, suggestion: s, cast_id: s.cast_id, place_id: s.place_id, category: s.category, difficulty: s.difficulty }, { autoplay: auto })}
                  onClick={() => !g.busy && g.run({ mode: "suggestion", lang, suggestion: s, cast_id: s.cast_id, place_id: s.place_id, category: s.category, difficulty: s.difficulty }, { autoplay: auto })}>
                  <div className="art">
                    {p && <div className="bgimg" style={{ backgroundImage: `url(${hf(p.image)})` }} />}
                    <div className="shade" />
                    {c && <div className="face" style={{ backgroundImage: `url(${hf(c.image)})` }} />}
                    <div className="loc">{p ? L(p.name, lang) : (vocab?.environments?.[s.environment]?.[lang] || s.environment)}</div>
                  </div>
                  <div className="body">
                    <div className="ttl">{L(s.title, lang)}</div>
                    <div className="meta"><span>{c?.name}</span><Diff n={s.difficulty} /><span>~{mins} {tr ? "dk" : "min"}{s.minutes ? "" : (tr ? " (tahmini)" : " (est.)")}</span></div>
                    <div className="prem">{L(s.pitch, lang)}</div>
                    <div className="note"><span className="eyebrow" style={{ fontSize: 9.5 }}>{tr ? "Çalıştırdığı beceriler" : "Skills"}</span> {s.skills ? L(s.skills, lang) : (SKILLS[s.category]?.[tr ? 0 : 1] || "")}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      )}

      {tab === "custom" && (
        <div style={{ maxWidth: 980 }}>
          <div className="composer">
            <textarea className="in" rows={5} value={text} onChange={(e) => setText(e.target.value)} aria-label={tr ? "Senaryo tarifi" : "Scenario description"}
              placeholder={tr ? "Örn: İstanbul'da lüks bir restoranda, önerime şüpheyle yaklaşan deneyimli bir yatırım bankacısıyla gerçekçi bir pazarlık. Belirsizlik ve birden fazla olası sonuç olsun."
                : "e.g. A realistic negotiation in a luxury Istanbul restaurant with an experienced investment banker who is sceptical about my proposal."} />
            <div className="bar2">
              <span className="note" style={{ flex: 1 }}>{tr ? "Metnin ve seçimlerin otomatik kaydedilir." : "Your text and selections are saved automatically."} <kbd>Ctrl</kbd>+<kbd>Enter</kbd></span>
              <button className={`btn primary xl ${g.busy ? "is-loading" : ""}`} onClick={generate} disabled={g.busy || !text.trim()}>{tr ? "Üret ve oyna" : "Generate & play"}</button>
            </div>
          </div>
          <details className="adv">
            <summary>{tr ? "Gelişmiş ayarlar (isteğe bağlı)" : "Advanced settings (optional)"}</summary>
            <div className="adv-grid">
              <label>{tr ? "Mekân" : "Location"}<select className="in" value={adv.place_id} onChange={(e) => setAdv({ place_id: e.target.value })}>
                <option value="">{tr ? "AI seçsin" : "Let AI choose"}</option>{places.map((p) => <option key={p.id} value={p.id}>{L(p.name, lang)}</option>)}</select></label>
              <label>{tr ? "Karakter" : "Character"}<select className="in" value={adv.cast_id} onChange={(e) => setAdv({ cast_id: e.target.value })}>
                <option value="">{tr ? "AI seçsin" : "Let AI choose"}</option>{cast.map((c) => <option key={c.id} value={c.id}>{c.name} · {c.age}</option>)}</select></label>
              <label>{tr ? "Kategori" : "Category"}<select className="in" value={adv.category} onChange={(e) => setAdv({ category: e.target.value })}>
                <option value="">{tr ? "AI seçsin" : "Let AI choose"}</option>{Object.entries(vocab?.categories || {}).map(([k, v]: any) => <option key={k} value={k}>{k} · {L(v, lang)}</option>)}</select></label>
              <label>{tr ? "Zorluk" : "Difficulty"}<select className="in" value={adv.difficulty} onChange={(e) => setAdv({ difficulty: +e.target.value })}>{[1, 2, 3, 4, 5].map((d) => <option key={d} value={d}>{d}</option>)}</select></label>
              <label>{tr ? "Hedef" : "Objective"}<input className="in" value={adv.objective} onChange={(e) => setAdv({ objective: e.target.value })} placeholder={tr ? "örn. ücreti %20 altında tutmak" : "e.g. keep the fee"} /></label>
              <label>{tr ? "Duygusal atmosfer" : "Emotional atmosphere"}<input className="in" value={adv.atmosphere} onChange={(e) => setAdv({ atmosphere: e.target.value })} placeholder={tr ? "örn. gergin ama kibar" : "e.g. tense but polite"} /></label>
              <label>{tr ? "Konuşma dili" : "Conversation language"}<select className="in" value={adv.language} onChange={(e) => setAdv({ language: e.target.value })}><option value="tr">Türkçe</option><option value="en">English</option></select></label>
              <label>{tr ? "Oynatma" : "Playback"}<select className="in" value={adv.autoplay ? "auto" : "me"} onChange={(e) => setAdv({ autoplay: e.target.value === "auto" })}>
                <option value="me">{tr ? "Ben oynarım" : "I play"}</option><option value="auto">{tr ? "Otomatik canlandır (AI iki tarafı oynar)" : "Auto-play (AI plays both sides)"}</option></select></label>
            </div>
            <div className="note" style={{ marginTop: 8 }}>{tr ? "Animasyon modu sahne içinde seçilir: Video (gerçek insan klipleri), Portre ya da 3D." : "Animation mode is chosen in the scene: Video, Portrait or 3D."}</div>
          </details>
        </div>
      )}

      {tab === "library" && (
        <>
          <div className="row wrap" style={{ marginBottom: 14 }}>
            <input className="in" style={{ width: 300 }} placeholder={tr ? "Ara: başlık, karakter, durum…" : "Search…"} value={q} onChange={(e) => setQ(e.target.value)} aria-label={tr ? "Ara" : "Search"} />
            <div className="row wrap" style={{ gap: 6 }}>
              <span className={`chip ${!cat ? "on" : ""}`} onClick={() => setCat("")}>{tr ? "Tümü" : "All"}</span>
              {Object.entries(vocab?.categories || {}).map(([k, v]: any) => <span key={k} className={`chip ${cat === k ? "on" : ""}`} onClick={() => setCat(k)} title={L(v, lang)}>{k} · {L(v, lang)}</span>)}
            </div>
          </div>
          {err && <div className="err" style={{ marginBottom: 10 }}>{err}</div>}
          <div className="scene-grid">{libList.map((s) => <SceneCard key={s.id} s={s} onStart={(id) => startScenario(id)} busy={busy === s.id} />)}</div>
          {lib && libList.length === 0 && <div className="note">{tr ? "Eşleşen senaryo yok." : "No matching scenario."}</div>}
        </>
      )}
    </div>
  );
}
