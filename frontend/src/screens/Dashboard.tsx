import { useEffect, useState } from "react";
import { api, L } from "../api";
import { useApp } from "../App";
import { OUTCOME, SCORE, t } from "../i18n";
import { Bar, Page, Spinner } from "../ui/common";

const DIMS = ["objective", "composure", "relationship", "calibration", "information", "manipulation_resistance"];
const COL: Record<string, string> = { total: "#e2c98f", objective: "#d6dce4", composure: "#7fa6d9", relationship: "#6fbf93", calibration: "#c49a8a", information: "#a98fc4", manipulation_resistance: "#d6a54a" };

function Radar({ v }: { v: Record<string, number> }) {
  const R = 110, cx = 140, cy = 135;
  const pts = DIMS.map((d, i) => { const a = -Math.PI / 2 + (i / DIMS.length) * Math.PI * 2; const r = ((v[d] || 0) / 100) * R; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });
  return (
    <svg width={280} height={270}>
      {[0.25, 0.5, 0.75, 1].map((k) => <polygon key={k} points={DIMS.map((_, i) => { const a = -Math.PI / 2 + (i / DIMS.length) * Math.PI * 2; return `${cx + Math.cos(a) * R * k},${cy + Math.sin(a) * R * k}`; }).join(" ")} fill="none" stroke="#262b33" />)}
      <polygon points={pts.map((p) => p.join(",")).join(" ")} fill="rgba(200,169,106,.18)" stroke="#c8a96a" strokeWidth={2} />
      {DIMS.map((d, i) => { const a = -Math.PI / 2 + (i / DIMS.length) * Math.PI * 2; return <text key={d} x={cx + Math.cos(a) * (R + 16)} y={cy + Math.sin(a) * (R + 16) + 4} fill="#8b93a1" fontSize={10.5} textAnchor="middle">{d.slice(0, 12)}</text>; })}
    </svg>
  );
}

export default function Dashboard() {
  const { lang, vocab, setSession, go } = useApp();
  const [d, setD] = useState<any>(null);
  const [series, setSeries] = useState<string[]>(["total"]);
  useEffect(() => { api.dashboard().then(setD); }, []);
  if (!d) return <Page title={t("nav_dash", lang)}><Spinner /></Page>;
  const tl = d.timeline as any[];
  const W = 760, H = 220, P = 30;
  const x = (i: number) => P + (tl.length <= 1 ? 0 : (i / (tl.length - 1)) * (W - 2 * P));
  const y = (v: number) => H - P - (v / 100) * (H - 2 * P);
  const open = async (id: string) => { setSession(await api.session(id)); go("analysis"); };

  return (
    <Page title={t("nav_dash", lang)} lead={lang === "tr" ? "Zaman içindeki performansın, güçlü ve zayıf boyutların." : "Your performance over time, strengths and weaknesses."}>
      {d.sessions === 0 ? <div className="card muted">{lang === "tr" ? "Henüz tamamlanmış senaryo yok." : "No completed scenarios yet."}</div> : (<>
        <div className="grid" style={{ gridTemplateColumns: "300px 1fr 300px" }}>
          <div className="card metal">
            <div className="h2">{SCORE.total[lang === "tr" ? 0 : 1]}</div>
            <div className="bigscore">{d.averages.total}</div>
            <div className="muted">{d.sessions} {t("sessions", lang)} · {t("streak", lang)} {d.streak}</div>
            <Radar v={d.averages} />
          </div>
          <div className="card">
            <div className="row between"><div className="h2">{lang === "tr" ? "Zaman serisi" : "Timeline"}</div>
              <div className="row wrap" style={{ gap: 4 }}>{["total", ...DIMS].map((k) => <span key={k} className={`chip ${series.includes(k) ? "on" : ""}`} style={{ fontSize: 11 }}
                onClick={() => setSeries(series.includes(k) ? series.filter((s) => s !== k) : [...series, k])}>{SCORE[k][lang === "tr" ? 0 : 1]}</span>)}</div></div>
            <svg width={W} height={H}>
              {[0, 25, 50, 75, 100].map((v) => <g key={v}><line x1={P} x2={W - P} y1={y(v)} y2={y(v)} stroke="#1f242b" /><text x={4} y={y(v) + 4} fill="#5d6573" fontSize={10}>{v}</text></g>)}
              {series.map((k) => <polyline key={k} fill="none" stroke={COL[k]} strokeWidth={k === "total" ? 2.5 : 1.5} points={tl.map((p, i) => `${x(i)},${y(p[k] ?? 0)}`).join(" ")} />)}
              {tl.map((p, i) => <circle key={i} cx={x(i)} cy={y(p.total)} r={3} fill="#e2c98f"><title>{p.category} · {p.total}</title></circle>)}
            </svg>
          </div>
          <div className="card">
            <div className="h2">{lang === "tr" ? "Boyut ortalamaları" : "Dimension averages"}</div>
            {DIMS.map((k) => <div key={k} className="score" style={{ gridTemplateColumns: "120px 1fr 34px" }}><span className="muted" style={{ fontSize: 12 }}>{SCORE[k][lang === "tr" ? 0 : 1]}</span><Bar v={d.averages[k]} kind="gold" /><span className="mono">{d.averages[k]}</span></div>)}
            <div className="h2" style={{ marginTop: 12 }}>{lang === "tr" ? "Kategoriler" : "Categories"}</div>
            {Object.entries(d.by_category).map(([c, v]: any) => <div key={c} className="score" style={{ gridTemplateColumns: "120px 1fr 34px" }}><span className="muted" style={{ fontSize: 12 }}>{c} · {L(vocab?.categories?.[c], lang).slice(0, 14)}</span><Bar v={v} /><span className="mono">{v}</span></div>)}
          </div>
        </div>
        <div className="card" style={{ marginTop: 14 }}>
          <div className="h2">{lang === "tr" ? "Son oturumlar" : "Recent sessions"}</div>
          <table className="mtable"><thead><tr><th>{lang === "tr" ? "Senaryo" : "Scenario"}</th><th>{t("category", lang)}</th><th>{t("outcome", lang)}</th>
            {DIMS.map((k) => <th key={k}>{SCORE[k][lang === "tr" ? 0 : 1].slice(0, 10)}</th>)}<th>{SCORE.total[lang === "tr" ? 0 : 1]}</th><th /></tr></thead>
            <tbody>{d.recent.map((r: any) => (
              <tr key={r.id}><td>{L(r.title, lang)}</td><td>{r.category}</td><td>{OUTCOME[r.outcome?.type]?.[lang === "tr" ? 0 : 1] || r.outcome?.type}</td>
                {DIMS.map((k) => <td key={k} className="mono">{r.scores[k]}</td>)}<td className="mono" style={{ color: "var(--gold2)" }}>{r.scores.total}</td>
                <td><button className="btn sm" onClick={() => open(r.id)}>{t("open", lang)}</button></td></tr>
            ))}</tbody></table>
        </div>
      </>)}
    </Page>
  );
}
