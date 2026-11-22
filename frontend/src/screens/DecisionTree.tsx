import { useState } from "react";
import { api, L, type Counterfactual, type Metrics, type TreeNode } from "../api";
import { useApp } from "../App";
import { t } from "../i18n";
import { MetricsTable, Page, Spinner } from "../ui/common";

export default function DecisionTree() {
  const { lang, session: s, setSession, vocab, go } = useApp();
  const [brErr, setBrErr] = useState("");
  const [sel, setSel] = useState<number | null>(null);
  const [cf, setCf] = useState<Counterfactual | null>(null);
  const [busy, setBusy] = useState("");
  if (!s) return <div className="empty">{t("noSession", lang)}</div>;
  const mv = (m: string) => vocab?.moves?.[m]?.[lang] || m;
  const node = s.tree.find((n) => n.turn === sel) || s.tree[s.tree.length - 1];

  const simulate = async (n: TreeNode, m: Metrics) => {
    setBusy(m.move); setCf(null);
    try { setCf(await api.counterfactual(s.id, n.turn, m.move, m.tone)); setSession(await api.session(s.id)); } finally { setBusy(""); }
  };

  // SVG layout
  const W = 1100, rowH = 118, top = 30;
  const H = top + Math.max(1, s.tree.length) * rowH + 20;
  const hyps = s.beliefs.map((b) => b.id);
  const colors = ["#e2c98f", "#7fa6d9", "#6fbf93", "#c49a8a"];

  return (
    <Page title={t("nav_tree", lang)} lead={lang === "tr"
      ? "Her tur: seçtiğin hamle (altın) ve o anda mevcut alternatifler. Bir alternatife tıkla → o dalı simüle et. Tüm metrikler simülasyon varsayımıdır."
      : "Each turn: your move (gold) and the alternatives available at that moment. Click an alternative to simulate that branch. All metrics are simulation assumptions."}>
      {s.tree.length === 0 ? <div className="card muted">{lang === "tr" ? "Henüz hamle yok." : "No moves yet."}</div> : (
        <div className="grid" style={{ gridTemplateColumns: "1.5fr 1fr" }}>
          <div className="card" style={{ overflow: "auto" }}>
            <svg width={W} height={H} style={{ display: "block" }}>
              {s.tree.map((n, i) => {
                const y = top + i * rowH;
                const alts = n.alternatives.filter((a) => a.move !== n.chosen.move).slice(0, 5);
                const cx = 120;
                return (
                  <g key={n.turn} onClick={() => setSel(n.turn)} style={{ cursor: "pointer" }}>
                    {i > 0 && <line x1={cx} y1={y - rowH + 22} x2={cx} y2={y - 8} stroke="#c8a96a" strokeWidth={2} />}
                    <text x={10} y={y + 5} fill="#5d6573" fontFamily="JetBrains Mono" fontSize={11}>T{n.turn}</text>
                    <rect x={cx - 80} y={y - 14} width={160} height={30} rx={7} fill={sel === n.turn ? "#2b2416" : "#1d1a13"} stroke="#c8a96a" />
                    <text x={cx} y={y + 5} fill="#e2c98f" fontSize={12.5} textAnchor="middle">{mv(n.chosen.move)} · U{Math.round(n.chosen.utility)}</text>
                    {alts.map((a, j) => {
                      const ax = 330 + j * 150, ay = y + 2;
                      const better = a.utility > n.chosen.utility + 5;
                      return (
                        <g key={a.move} onClick={(e) => { e.stopPropagation(); setSel(n.turn); simulate(n, a); }}>
                          <path d={`M ${cx + 80} ${y} C ${cx + 140} ${y}, ${ax - 70} ${ay}, ${ax - 64} ${ay}`} stroke={better ? "#6fbf93" : "#323844"} fill="none" strokeDasharray="4 4" />
                          <rect x={ax - 64} y={ay - 13} width={128} height={26} rx={6} fill="#14171c" stroke={better ? "#3f6f55" : "#323844"} />
                          <text x={ax} y={ay + 4} fill={better ? "#9fd8b6" : "#8b93a1"} fontSize={11.5} textAnchor="middle">{busy === a.move ? "…" : `${mv(a.move)} · U${Math.round(a.utility)}`}</text>
                        </g>
                      );
                    })}
                    <text x={cx - 78} y={y + 40} fill="#8b93a1" fontSize={11.5}>{(n.npc || "").slice(0, 120)}{(n.npc || "").length > 120 ? "…" : ""}</text>
                    {hyps.map((h, k) => (
                      <g key={h}>
                        <rect x={cx - 78 + k * 60} y={y + 52} width={52} height={5} fill="#20242b" rx={2} />
                        <rect x={cx - 78 + k * 60} y={y + 52} width={52 * (n.beliefs_after?.[h] ?? 0.5)} height={5} fill={colors[k % 4]} rx={2} />
                      </g>
                    ))}
                  </g>
                );
              })}
            </svg>
            <div className="row wrap" style={{ marginTop: 8, gap: 14 }}>
              {s.beliefs.map((b, k) => <span key={b.id} style={{ fontSize: 12 }}><span style={{ display: "inline-block", width: 10, height: 10, background: colors[k % 4], borderRadius: 2, marginRight: 6 }} />{L(b.text, lang)}</span>)}
            </div>
            <div className="note" style={{ marginTop: 6 }}>{lang === "tr" ? "Çubuklar: her turdan sonra kanıt-temelli (Bayes) olasılık." : "Bars: evidence-based (Bayesian) probability after each turn."}</div>
          </div>
          <div className="col">
            {node && (
              <div className="card">
                <div className="h2">T{node.turn} — {t("chosen", lang)}: {mv(node.chosen.move)}</div>
                <div style={{ fontSize: 13, marginBottom: 8 }}><span className="dim">{lang === "tr" ? "Sen" : "You"}:</span> {node.player || "—"}</div>
                <div style={{ fontSize: 13, marginBottom: 10 }}><span className="dim">NPC:</span> {node.npc}</div>
                <MetricsTable rows={[node.chosen, ...node.alternatives.filter((a) => a.move !== node.chosen.move)]} lang={lang} highlight={node.chosen.move} onPick={(m) => m.move !== node.chosen.move && simulate(node, m)} />
                <div className="note" style={{ marginTop: 6 }}>{t("simAssumption", lang)}</div>
                <div className="row" style={{ marginTop: 10 }}>
                  <button className="btn primary" disabled={!!busy} onClick={async () => { setBusy("branch"); setBrErr(""); try { setSession(await api.branch(s.id, node.turn)); go("sim"); } catch (e: any) { setBrErr(e.message); } finally { setBusy(""); } }}>
                    {lang === "tr" ? `T${node.turn}'den farklı oyna (sahnede)` : `Replay from T${node.turn} (in scene)`}</button>
                  <span className="note">{lang === "tr" ? "Bu karardan hemen önceki ana döner; orijinal oturum korunur." : "Returns to just before this decision; the original session is kept."}</span>
                </div>
                {brErr && <div className="err" style={{ marginTop: 8 }}>{brErr}</div>}
              </div>
            )}
            {(busy || cf) && (
              <div className="card metal">
                <div className="h2">{t("counterfactual", lang)}</div>
                {busy ? <Spinner /> : cf && (<>
                  <div style={{ fontSize: 13, marginBottom: 6 }}>T{cf.turn} · {mv(cf.move)} ({vocab?.tones?.[cf.tone]?.[lang]})</div>
                  <div style={{ fontSize: 15, lineHeight: 1.5, marginBottom: 8 }}>“{cf.npc_reply}”</div>
                  <div className="kv">
                    <span className="k">{t("benefit", lang)}</span><span className="mono">{cf.metrics.benefit}</span>
                    <span className="k">{t("risk", lang)}</span><span className="mono">{cf.metrics.risk}</span>
                    <span className="k">{t("escalation", lang)}</span><span className="mono">{Math.round(cf.metrics.p_escalation * 100)}%</span>
                    <span className="k">{t("infoGain", lang)}</span><span className="mono">{cf.metrics.info_gain} bit</span>
                    <span className="k">{t("trust", lang)}</span><span className="mono">{cf.metrics.trust_impact}</span>
                    <span className="k">{t("reversibility", lang)}</span><span className="mono">{cf.metrics.reversibility}</span>
                  </div>
                  <div className="note" style={{ marginTop: 6 }}>{L(cf.note, lang)} ({cf.mode})</div>
                </>)}
              </div>
            )}
            {node && Object.values(node.counterfactuals || {}).length > 0 && (
              <div className="card">
                <div className="h2">{lang === "tr" ? "Bu turda simüle edilen dallar" : "Branches simulated at this turn"}</div>
                {Object.values(node.counterfactuals).map((c) => <div key={c.move + c.tone} style={{ fontSize: 13, marginBottom: 6 }}><b>{mv(c.move)}</b>: “{c.npc_reply}”</div>)}
              </div>
            )}
          </div>
        </div>
      )}
    </Page>
  );
}
