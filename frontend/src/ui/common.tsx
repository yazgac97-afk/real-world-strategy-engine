import type { ReactNode } from "react";
import type { Lang, Metrics } from "../api";
import { t } from "../i18n";

export function Bar({ v, max = 100, kind = "" }: { v: number; max?: number; kind?: "" | "gold" | "red" | "green" }) {
  return <div className={`bar ${kind}`}><i style={{ width: `${Math.max(0, Math.min(100, (v / max) * 100))}%` }} /></div>;
}

export function Page({ title, lead, children, right }: { title: string; lead?: string; children: ReactNode; right?: ReactNode }) {
  return (
    <div className="page">
      <div className="row between" style={{ alignItems: "flex-start" }}>
        <div><h1 className="h1">{title}</h1>{lead && <p className="lead">{lead}</p>}</div>
        {right}
      </div>
      {children}
    </div>
  );
}

export const ENV_ART: Record<string, string> = {
  boardroom: "linear-gradient(135deg,#1c2230,#0d0f14 60%,#2b2416)", trading_floor: "linear-gradient(135deg,#0c1a14,#07090c 55%,#1e2a3a)",
  restaurant: "linear-gradient(135deg,#3a2414,#120b07 60%,#2a1a10)", social: "linear-gradient(135deg,#2a1c2c,#0e0b10 60%,#3a2c18)",
  meeting: "linear-gradient(135deg,#1e232b,#0b0c0f 60%,#262b33)", negotiation: "linear-gradient(135deg,#2b2017,#0d0b09 60%,#1c2128)",
  public: "linear-gradient(135deg,#1b2028,#08090b 60%,#2a2e36)", workplace: "linear-gradient(135deg,#202630,#0c0e11 60%,#2a3038)",
  networking: "linear-gradient(135deg,#2c2134,#0d0b10 60%,#3a3020)", decision_room: "linear-gradient(135deg,#1a0f10,#08090b 55%,#10202a)",
  street: "linear-gradient(135deg,#0d1422,#050608 60%,#2a2216)", home: "linear-gradient(135deg,#2d2116,#0e0b08 60%,#3a2a18)",
};

export function MetricsTable({ rows, lang, onPick, highlight }: { rows: Metrics[]; lang: Lang; onPick?: (m: Metrics) => void; highlight?: string }) {
  const name = (m: string) => (window as any).__vocab?.moves?.[m]?.[lang] || (m === "accept_offer" ? t("acceptOffer", lang) : m);
  return (
    <table className="mtable">
      <thead><tr><th>{lang === "tr" ? "Hamle" : "Move"}</th><th title={t("utility", lang)}>U</th><th title={t("benefit", lang)}>B</th>
        <th title={t("risk", lang)}>R</th><th title={t("escalation", lang)}>P(esc)</th><th title={t("infoGain", lang)}>IG</th><th title={t("trust", lang)}>ΔT</th></tr></thead>
      <tbody>
        {rows.map((m) => (
          <tr key={m.move + m.tone} style={{ cursor: onPick ? "pointer" : undefined, color: highlight === m.move ? "var(--gold2)" : undefined }} onClick={() => onPick?.(m)}>
            <td>{name(m.move)}</td><td className="mono">{m.utility}</td><td className="mono">{m.benefit}</td><td className="mono">{m.risk}</td>
            <td className="mono">{Math.round(m.p_escalation * 100)}%</td><td className="mono">{m.info_gain.toFixed(2)}</td>
            <td className="mono">{m.trust_impact > 0 ? "+" : ""}{m.trust_impact}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function Spinner() { return <span className="spinner" />; }
