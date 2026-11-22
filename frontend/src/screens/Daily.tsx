import { useEffect, useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { t } from "../i18n";
import { ENV_ART, Page, Spinner } from "../ui/common";

export default function Daily() {
  const { lang, setSession, go, vocab } = useApp();
  const [d, setD] = useState<any>(null);
  const [dash, setDash] = useState<any>(null);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const load = () => { api.daily(lang).then(setD).catch((e) => setErr(e.message)); api.dashboard().then(setDash); };
  useEffect(load, [lang]);

  const start = async (slot: any) => {
    setBusy(slot.slot);
    try {
      const s = slot.session_id ? await api.session(slot.session_id) : await api.dailyStart(d.date, slot.slot, lang);
      setSession(s); go(s.status === "ended" ? "analysis" : "sim");
    } catch (e: any) { setErr(e.message); } finally { setBusy(""); }
  };
  const done = d?.slots.filter((x: any) => x.status === "ended").length || 0;

  return (
    <Page title={t("nav_daily", lang)} lead={lang === "tr"
      ? "Her gün beş senaryo: gündelik, pazarlık, zor kişilerarası, karşıt psikolojik ve yüksek baskı/güvenlik. Zorluk, kategori bazındaki performansına göre otomatik ayarlanır."
      : "Five scenarios every day: ordinary, negotiation, difficult interpersonal, adversarial and high-pressure/safety. Difficulty adapts to your per-category performance."}
      right={dash && <div className="row"><span className="pill">{t("streak", lang)}: <b className="mono" style={{ color: "var(--gold2)" }}>{dash.streak}</b></span><span className="pill">{done}/5</span></div>}>
      {err && <div className="err">{err}</div>}
      {!d ? <Spinner /> : (
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))" }}>
          {d.slots.map((x: any, i: number) => (
            <div key={x.slot} className="card click sccard" onClick={() => start(x)}>
              <div className="art" style={{ background: ENV_ART[x.scenario.environment], height: 90 }}>
                <div className="cat">{i + 1}</div><div className="env">{L(x.label, lang)}</div>
              </div>
              <div className="body">
                <div className="h3" style={{ fontSize: 19 }}>{L(x.scenario.title, lang)}</div>
                <div className="muted" style={{ fontSize: 12.5, lineHeight: 1.5, margin: "4px 0 10px" }}>{L(x.scenario.briefing, lang).slice(0, 170)}…</div>
                <div className="row wrap">
                  <span className="tag">{L(vocab?.categories?.[x.scenario.category], lang)}</span>
                  <span className="tag">{t("level", lang)} {x.scenario.difficulty}</span>
                  <span className="tag" style={{ color: x.status === "ended" ? "var(--good)" : x.status === "active" ? "var(--warn)" : undefined }}>
                    {x.status === "ended" ? `✓ ${x.score}` : x.status === "active" ? (lang === "tr" ? "devam ediyor" : "in progress") : (lang === "tr" ? "yeni" : "new")}</span>
                  {busy === x.slot && <Spinner />}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
      {dash && (
        <div className="card" style={{ marginTop: 18 }}>
          <div className="h2">{lang === "tr" ? "Kategori seviyeleri (uyarlanabilir zorluk)" : "Category levels (adaptive difficulty)"}</div>
          <div className="row wrap">{Object.entries(dash.levels).map(([c, l]: any) => <span key={c} className="pill">{c} · {L(vocab?.categories?.[c], lang)} · <b className="mono">{l}</b></span>)}</div>
          {dash.weakest?.length > 0 && <div className="note" style={{ marginTop: 10 }}>{lang === "tr" ? "En zayıf boyutların" : "Your weakest dimensions"}: {dash.weakest.map((w: any) => `${w[0]} (${w[1]})`).join(", ")}</div>}
        </div>
      )}
    </Page>
  );
}
