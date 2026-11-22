// Cinematic scenario card: location image, character, premise, difficulty, objective. Click = start immediately.
import { hf, L, type ScenarioView } from "../api";
import { useApp } from "../App";
import { ENV_ART } from "./common";

export function Diff({ n }: { n: number }) {
  return <span className="diff" aria-label={`difficulty ${n}/5`}>{[1, 2, 3, 4, 5].map((i) => <i key={i} className={i <= n ? "on" : ""} />)}</span>;
}

export default function SceneCard({ s, onStart, busy }: { s: ScenarioView; onStart: (id: string) => void; busy?: boolean }) {
  const { lang, vocab } = useApp();
  const tr = lang === "tr";
  const loc = s.media?.place_name ? L(s.media.place_name as any, lang) : (vocab?.environments?.[s.environment]?.[lang] || s.environment);
  const generated = s.id.includes("~") || s.id.startsWith("GEN");
  return (
    <div className="card click scene-card" role="button" tabIndex={0} aria-label={L(s.title, lang)}
      onClick={() => !busy && onStart(s.id)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onStart(s.id); } }}>
      <div className="art" style={{ background: ENV_ART[s.environment] || "var(--panel2)" }}>
        {s.media?.place_image && <div className="bgimg" style={{ backgroundImage: `url(${hf(s.media.place_image)})` }} />}
        <div className="shade" />
        {s.media?.portrait && <div className="face" data-initial={(s.npc?.name || "?").slice(0, 1)}><i style={{ backgroundImage: `url(${hf(s.media.portrait)})` }} /></div>}
        <div className="loc">{loc}</div>
      </div>
      <div className="body">
        <div className="row between" style={{ alignItems: "flex-start" }}>
          <div className="ttl">{L(s.title, lang)}</div>
          {busy && <span className="spinner" />}
        </div>
        <div className="meta"><span>{s.npc.name} · {L(s.npc.role, lang)}</span><span><Diff n={s.difficulty} /></span>{generated && <span style={{ color: "var(--gold)" }}>{tr ? "üretildi" : "generated"}</span>}</div>
        <div className="prem">{L(s.briefing, lang)}</div>
        {s.objective && <div className="note" style={{ borderTop: "1px solid var(--line)", paddingTop: 8, marginTop: 4 }}><span className="eyebrow" style={{ fontSize: 9.5 }}>{tr ? "Hedef" : "Objective"}</span> {L(s.objective, lang).slice(0, 140)}{L(s.objective, lang).length > 140 ? "…" : ""}</div>}
      </div>
    </div>
  );
}
