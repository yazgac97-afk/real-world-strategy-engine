import { useEffect, useState } from "react";
import { api, hf, L, type ScenarioView } from "../api";
import ApiKeyBanner from "../ui/ApiKeyBanner";
import { Composer, GenError } from "../ui/GenFlow";
import type { GenFail } from "../api";
import { useApp } from "../App";
import { t } from "../i18n";
import { ENV_ART, Page, Spinner } from "../ui/common";

export default function WorldSelect() {
  const { lang, setSession, go, vocab, session, status } = useApp();
  const [data, setData] = useState<{ seeds: ScenarioView[]; generated: ScenarioView[] } | null>(null);
  const [cat, setCat] = useState("all");
  const [gen, setGen] = useState({ category: "C", environment: "", difficulty: 3 });
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [fail, setFail] = useState<GenFail | null>(null);
  const load = () => api.scenarios(lang).then(setData);
  useEffect(() => { load(); }, [lang]);

  const start = async (id: string) => {
    setBusy(id); setErr("");
    try { const s = await api.start(id, lang); setSession(s); go("sim"); } catch (e: any) { setErr(e.message); } finally { setBusy(""); }
  };
  const generate = async (offline = false) => {
    setBusy("gen"); setErr(""); setFail(null);
    try {
      const sc: any = await api.generate({ ...gen, environment: gen.environment || undefined, lang, offline });
      if (sc.failed) { setFail(sc); return; }
      if (sc.warning) setErr(sc.warning);
      await load();
      const s = await api.start(sc.id, lang);   // start the new scenario right away
      setSession(s); go("sim");
    } catch (e: any) { setErr((lang === "tr" ? "Senaryo üretilemedi: " : "Could not generate: ") + e.message); } finally { setBusy(""); }
  };
  const rawCats = vocab?.categories || {};
  const cats: any = Object.fromEntries([...Object.entries(rawCats).filter(([k]) => k === "I"), ...Object.entries(rawCats).filter(([k]) => k !== "I")]);
  const envs = vocab?.environments || {};
  const all = [...(data?.generated || []), ...(data?.seeds || [])].filter((s) => cat === "all" || s.category === cat);

  return (
    <Page title={t("nav_world", lang)} lead={lang === "tr"
      ? "Bir ortam ve senaryo seç. Karşındaki karakterin gizli hedefleri, teşvikleri ve bilgi boşlukları var; bunları kanıtla çıkarmak zorundasın."
      : "Pick an environment and scenario. The character in front of you has hidden goals, incentives and information gaps; you must infer them from evidence."}
      right={session?.status === "active" ? <button className="btn primary" onClick={() => go("sim")}>{t("continue", lang)}: {L(session.scenario.title, lang)}</button> : undefined}>
      <ApiKeyBanner compact />
      {err && <div className="err" style={{ marginBottom: 12 }}>{err}</div>}
      {fail && <GenError fail={fail} busy={busy === "gen"} onRetry={() => generate(false)} onOffline={() => generate(true)} />}
      <Composer />
      <div className="card metal" style={{ marginBottom: 18 }}>
        <div className="h2">{t("generate", lang)}</div>
        <div className="row wrap">
          <select className="in" style={{ width: 260 }} value={gen.category} onChange={(e) => setGen({ ...gen, category: e.target.value })}>
            {Object.entries(cats).map(([k, v]: any) => <option key={k} value={k}>{k} · {L(v, lang)}</option>)}
          </select>
          <select className="in" style={{ width: 260 }} value={gen.environment} onChange={(e) => setGen({ ...gen, environment: e.target.value })}>
            <option value="">{lang === "tr" ? "Ortam: otomatik" : "Environment: auto"}</option>
            {Object.entries(envs).map(([k, v]: any) => <option key={k} value={k}>{L(v, lang)}</option>)}
          </select>
          <div className="row">{t("difficulty", lang)}
            {[1, 2, 3, 4, 5].map((d) => <span key={d} className={`chip ${gen.difficulty === d ? "on" : ""}`} onClick={() => setGen({ ...gen, difficulty: d })}>{d}</span>)}
          </div>
          <button className="btn primary" onClick={() => generate(false)} disabled={busy === "gen"}>{busy === "gen" ? <><Spinner /> {lang === "tr" ? "Üretiliyor… (AI ile 30-90 sn sürebilir)" : "Generating… (30-90 s with AI)"}</> : t("generate", lang)}</button>
          <span className="note">{status?.llm ? (lang === "tr" ? "Claude sınırsız yeni senaryo üretir." : "Claude generates unlimited new scenarios.")
            : (lang === "tr" ? "Çevrimdışı: mevcut senaryolardan kişilik ve zorluk varyasyonu üretilir." : "Offline: produces personality/difficulty variants of existing scenarios.")}</span>
        </div>
      </div>
      <div className="tablist">
        <span className={`chip ${cat === "all" ? "on" : ""}`} onClick={() => setCat("all")}>{lang === "tr" ? "Tümü" : "All"}</span>
        {Object.entries(cats).map(([k, v]: any) => <span key={k} className={`chip ${cat === k ? "on" : ""}`} onClick={() => setCat(k)}>{k} · {L(v, lang)}</span>)}
      </div>
      {!data ? <Spinner /> : (
        <div className="grid scgrid">
          {all.map((s) => (
            <div key={s.id} className="card click sccard" onClick={() => start(s.id)}>
              <div className="art" style={{ background: ENV_ART[s.environment] || ENV_ART.meeting }}>
                {s.media?.place_image && <div style={{ position: "absolute", inset: 0, background: `url(${hf(s.media.place_image)}) center / cover`, opacity: 0.55 }} />}
                {s.media?.portrait && <div style={{ position: "absolute", right: 46, bottom: 0, width: 84, height: 112, background: `url(${hf(s.media.portrait)}) center 6% / 165% no-repeat`, borderRadius: "8px 8px 0 0", boxShadow: "0 0 0 1px #3a414c" }} />}
                <div className="cat">{s.category}</div>
                <div className="env">{L(envs[s.environment], lang)}</div>
              </div>
              <div className="body">
                <div className="row between"><div className="h3">{L(s.title, lang)}</div>{busy === s.id && <Spinner />}</div>
                <div className="muted" style={{ fontSize: 13, lineHeight: 1.5, margin: "4px 0 10px" }}>{L(s.briefing, lang)}</div>
                <div className="row wrap">
                  <span className="tag">{L(cats[s.category], lang)}</span>
                  <span className="tag">{t("difficulty", lang)} {s.difficulty}/5</span>
                  <span className="tag">{s.npc.name} · {L(s.npc.role, lang)}</span>
                  {s.id.includes("~") || s.id.startsWith("GEN") ? <span className="tag" style={{ color: "var(--gold)" }}>{lang === "tr" ? "üretildi" : "generated"}</span> : null}
                  {s.safety && <span className="tag" style={{ color: "var(--warn)" }}>{lang === "tr" ? "güvenlik" : "safety"}</span>}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </Page>
  );
}
