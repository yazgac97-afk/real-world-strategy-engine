import { L } from "../api";
import { useApp } from "../App";
import { t } from "../i18n";
import { Bar, Page } from "../ui/common";

const TRAIT: Record<string, [string, string]> = {
  dominance: ["Baskınlık", "Dominance"], agreeableness: ["Uyumluluk", "Agreeableness"], neuroticism: ["Duygusal tepkisellik", "Emotional reactivity"],
  conscientiousness: ["Özdisiplin", "Conscientiousness"], openness: ["Deneyime açıklık", "Openness"],
  trust: ["Güven", "Trust"], respect: ["Saygı", "Respect"], stress: ["Stres", "Stress"], anger: ["Öfke", "Anger"], confidence: ["Özgüven", "Confidence"], cooperation: ["İşbirliği", "Cooperation"],
};

export default function Intel() {
  const { lang, session: s, go, vocab } = useApp();
  if (!s) return <div className="empty">{t("noSession", lang)}</div>;
  const sc = s.scenario, rv = s.reveal;
  const li = (x: any) => (Array.isArray(x) ? x : []).map((o: any, i: number) => <li key={i}>{L(o, lang)}</li>);
  const T = (k: string) => TRAIT[k]?.[lang === "tr" ? 0 : 1] || k;

  return (
    <Page title={t("nav_intel", lang)} lead={lang === "tr"
      ? "Karakter dosyası: gözlenebilir bilgiler, topladığın kanıtlar ve inançların. Gizli profil yalnızca senaryo bitince açılır."
      : "Character dossier: observable facts, the evidence you gathered and your beliefs. The hidden profile unlocks only when the scenario ends."}>
      <div className="grid" style={{ gridTemplateColumns: "1fr 1fr 1fr" }}>
        <div className="card metal">
          <div className="h2">{lang === "tr" ? "Gözlenebilir" : "Observable"}</div>
          <div className="h3">{sc.npc.name}</div>
          <div className="kv" style={{ marginTop: 8 }}>
            <span className="k">{lang === "tr" ? "Rol" : "Role"}</span><span>{L(sc.npc.role, lang)}</span>
            <span className="k">{lang === "tr" ? "Yaş" : "Age"}</span><span>{sc.npc.age}</span>
            <span className="k">{t("environment", lang)}</span><span>{L(vocab?.environments?.[sc.environment], lang)}</span>
            <span className="k">{lang === "tr" ? "Açılış" : "Opening"}</span><span className="muted">“{L(sc.npc.opening, lang)}”</span>
            <span className="k">{t("relationship", lang)}</span><span>{s.history?.sessions || 0} {t("previousEncounters", lang)}</span>
          </div>
        </div>
        <div className="card">
          <div className="h2">{lang === "tr" ? "Kanıt panosu" : "Evidence board"}</div>
          {s.tree.length === 0 && <div className="dim">—</div>}
          {s.tree.map((n) => (
            <div key={n.turn} style={{ marginBottom: 10, fontSize: 13 }}>
              <div className="mono dim">T{n.turn} · {vocab?.moves?.[n.chosen.move]?.[lang] || n.chosen.move}</div>
              {n.cues.map((c) => <div key={c.id}>• {L(c.label, lang)} <span className="dim mono">({c.id.startsWith("not_") ? "−" : "+"}{c.id.replace("not_", "")})</span></div>)}
              {!n.cues.length && <div className="dim">{lang === "tr" ? "yeni kanıt yok" : "no new evidence"}</div>}
            </div>
          ))}
        </div>
        <div className="card">
          <div className="h2">{t("beliefs", lang)}</div>
          {s.beliefs.map((b) => (
            <div key={b.id} style={{ marginBottom: 14 }}>
              <div style={{ fontSize: 13, marginBottom: 6 }}>{L(b.text, lang)}</div>
              <div className="score" style={{ gridTemplateColumns: "110px 1fr 40px" }}><span className="muted">{lang === "tr" ? "Önsel" : "Prior"}</span><Bar v={b.prior * 100} /><span className="mono">{Math.round(b.prior * 100)}</span></div>
              <div className="score" style={{ gridTemplateColumns: "110px 1fr 40px" }}><span className="muted">{t("evidenceEstimate", lang)}</span><Bar v={b.engine * 100} kind="green" /><span className="mono">{Math.round(b.engine * 100)}</span></div>
              <div className="score" style={{ gridTemplateColumns: "110px 1fr 40px" }}><span className="muted">{t("yourEstimate", lang)}</span><Bar v={b.player * 100} kind="gold" /><span className="mono">{Math.round(b.player * 100)}</span></div>
              {rv && <div style={{ fontSize: 12.5 }}>{t("truth", lang)}: <b style={{ color: rv.truths[b.id] ? "var(--good)" : "var(--bad)" }}>{rv.truths[b.id] ? (lang === "tr" ? "DOĞRU" : "TRUE") : (lang === "tr" ? "YANLIŞ" : "FALSE")}</b></div>}
            </div>
          ))}
          <div className="note">{lang === "tr" ? "Kanıt-temelli tahmin: her ipucu, olabilirlik oranıyla log-odds güncellemesi yapar (simülasyon varsayımı)." : "Evidence-based estimate: each cue applies a likelihood-ratio update to log-odds (simulation assumption)."}</div>
        </div>
      </div>

      <div className="h2" style={{ marginTop: 22 }}>{t("reveal", lang)}</div>
      {!rv ? (
        <div className="card"><span className="muted">{lang === "tr" ? "Senaryo bitmeden gizli hedefler, teşvikler ve kişilik görünmez — tıpkı gerçek hayatta olduğu gibi kanıttan çıkarım yapman gerekir." : "Hidden goals, incentives and personality stay hidden until the scenario ends — as in real life, infer from evidence."}</span>
          {s.status === "active" && <div style={{ marginTop: 10 }}><button className="btn" onClick={() => go("sim")}>{t("nav_sim", lang)}</button></div>}</div>
      ) : (
        <div className="grid" style={{ gridTemplateColumns: "1.2fr 1fr 1fr" }}>
          <div className="card">
            <div className="kv">
              <span className="k">{lang === "tr" ? "Gizli hedefler" : "Hidden objectives"}</span><ul style={{ margin: 0, paddingLeft: 16 }}>{li(rv.hidden.objectives)}</ul>
              <span className="k">{lang === "tr" ? "Teşvikler" : "Incentives"}</span><ul style={{ margin: 0, paddingLeft: 16 }}>{li(rv.hidden.incentives)}</ul>
              <span className="k">{lang === "tr" ? "Kaldıraç" : "Leverage"}</span><ul style={{ margin: 0, paddingLeft: 16 }}>{li(rv.hidden.leverage)}</ul>
              <span className="k">{lang === "tr" ? "Bilgi boşlukları" : "Info gaps"}</span><ul style={{ margin: 0, paddingLeft: 16 }}>{li(rv.hidden.info_gaps)}</ul>
              <span className="k">{lang === "tr" ? "Sınırlar" : "Boundaries"}</span><ul style={{ margin: 0, paddingLeft: 16 }}>{li(rv.hidden.boundaries)}</ul>
              <span className="k">{lang === "tr" ? "Algılanan tehditler" : "Perceived threats"}</span><ul style={{ margin: 0, paddingLeft: 16 }}>{li(rv.hidden.perceived_threats)}</ul>
              <span className="k">{lang === "tr" ? "Yanlılıklar" : "Biases"}</span><span>{(rv.hidden.biases || []).map((b: string) => vocab?.biases?.[b]?.[lang] || b).join(", ") || "—"}</span>
              <span className="k">{lang === "tr" ? "Aldatma eğilimi" : "Deception propensity"}</span><span className="mono">{rv.hidden.deception}/100</span>
              <span className="k">{lang === "tr" ? "Risk toleransı / statü" : "Risk tolerance / status"}</span><span className="mono">{rv.hidden.risk_tolerance} / {rv.hidden.status}</span>
              {rv.negotiation && <><span className="k">{lang === "tr" ? "Gizli çekilme noktası" : "Secret reservation"}</span><span className="mono" style={{ color: "var(--gold2)" }}>{rv.negotiation.npc_reservation} {rv.negotiation.unit}</span></>}
            </div>
          </div>
          <div className="card">
            <div className="h2">{lang === "tr" ? "Kişilik (simülasyon)" : "Personality (simulation)"}</div>
            {Object.entries(rv.traits).map(([k, v]) => <div key={k} className="score" style={{ gridTemplateColumns: "150px 1fr 34px" }}><span className="muted">{T(k)}</span><Bar v={v} /><span className="mono">{v}</span></div>)}
          </div>
          <div className="card">
            <div className="h2">{lang === "tr" ? "Durum: başlangıç → son" : "State: start → end"}</div>
            {Object.keys(rv.final_state).map((k) => (
              <div key={k} className="score" style={{ gridTemplateColumns: "100px 1fr 70px" }}><span className="muted">{T(k)}</span><Bar v={rv.final_state[k]} kind={rv.final_state[k] >= rv.start_state[k] ? "green" : "red"} />
                <span className="mono">{rv.start_state[k]}→{Math.round(rv.final_state[k])}</span></div>
            ))}
          </div>
        </div>
      )}
    </Page>
  );
}
