// Ctrl+K command palette: navigation, actions and every scenario by name.
import { useEffect, useMemo, useRef, useState } from "react";
import { api, L } from "../api";
import { useApp, type Screen } from "../App";
import { ACTION_LABEL, loadKeys, type Action } from "./shortcuts";

export type Cmd = { id: string; group: string; label: string; run: () => void; keys?: string; hint?: string };

export default function CommandPalette({ open, onClose, extra }: { open: boolean; onClose: () => void; extra: Cmd[] }) {
  const { lang, go, setSession } = useApp();
  const tr = lang === "tr";
  const [q, setQ] = useState("");
  const [sel, setSel] = useState(0);
  const [scs, setScs] = useState<any[]>([]);
  const inp = useRef<HTMLInputElement>(null);
  useEffect(() => { if (open) { setQ(""); setSel(0); setTimeout(() => inp.current?.focus(), 10); api.scenarios(lang).then((d) => setScs([...(d.generated || []), ...(d.seeds || [])])).catch(() => {}); } }, [open]);
  const nav: [Screen, string, string][] = [
    ["home", "Başla", "Start"], ["dating", "Sosyal Zekâ & Tanışma", "Social Intelligence & Connection"], ["business", "İş & Pazarlık", "Business & Negotiation"],
    ["studio", "Senaryo Stüdyosu", "Scenario Studio"], ["characters", "Karakter Kütüphanesi", "Character Library"], ["sim", "Canlı Simülasyon", "Live Simulation"],
    ["academy", "Strateji Akademisi", "Strategy Academy"], ["analysis", "Analiz", "Analysis"], ["tree", "Karar Ağacı", "Decision Tree"], ["library", "Strateji Kütüphanesi", "Strategy Library"],
    ["daily", "Günlük Antrenman", "Daily Training"], ["dash", "Performans", "Performance"], ["kb", "EPUB Bilgi Bankası", "EPUB Knowledge Base"], ["assets", "Higgsfield Varlıkları", "Higgsfield Assets"],
    ["voice", "Ses Laboratuvarı", "Voice Lab"], ["diag", "Teşhis", "Diagnostics"], ["settings", "Ayarlar", "Settings"],
  ];
  const keys = loadKeys();
  const items: Cmd[] = useMemo(() => [
    ...extra,
    ...nav.map(([s, a, b]) => ({ id: "nav-" + s, group: tr ? "Git" : "Go to", label: tr ? a : b, run: () => go(s) })),
    ...scs.map((s) => ({ id: "sc-" + s.id, group: tr ? "Senaryo" : "Scenario", label: L(s.title, lang), hint: `${s.category} · ${s.npc?.name || ""}`,
      run: async () => { const ss = await api.start(s.id, lang); setSession(ss); go("sim"); } })),
  ], [extra, scs, lang]);
  const norm = (s: string) => s.toLocaleLowerCase("tr").normalize("NFKD").replace(/[̀-ͯ]/g, "").replace(/ı/g, "i");
  const shown = useMemo(() => {
    const n = norm(q.trim());
    if (!n) return items.slice(0, 40);
    return items.filter((i) => n.split(/\s+/).every((w) => norm(i.label + " " + (i.hint || "") + " " + i.group).includes(w))).slice(0, 60);
  }, [q, items]);
  if (!open) return null;
  const exec = (c?: Cmd) => { if (!c) return; onClose(); setTimeout(() => c.run(), 0); };
  return (
    <div className="palette" onMouseDown={onClose} role="dialog" aria-modal="true" aria-label={tr ? "Komut paleti" : "Command palette"}>
      <div className="box" onMouseDown={(e) => e.stopPropagation()}>
        <input ref={inp} value={q} placeholder={tr ? "Komut, ekran ya da senaryo ara…" : "Search commands, screens, scenarios…"}
          onChange={(e) => { setQ(e.target.value); setSel(0); }}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") { e.preventDefault(); setSel((s) => Math.min(shown.length - 1, s + 1)); }
            else if (e.key === "ArrowUp") { e.preventDefault(); setSel((s) => Math.max(0, s - 1)); }
            else if (e.key === "Enter") { e.preventDefault(); exec(shown[sel]); }
            else if (e.key === "Escape") { e.preventDefault(); onClose(); }
          }} aria-activedescendant={shown[sel]?.id} />
        <div className="list" role="listbox">
          {shown.map((c, i) => (
            <div key={c.id} id={c.id} role="option" aria-selected={i === sel} className={`it ${i === sel ? "sel" : ""}`} onMouseEnter={() => setSel(i)} onClick={() => exec(c)}>
              <span className="g">{c.group}</span><span>{c.label}{c.hint && <span className="note"> · {c.hint}</span>}</span>
              {c.keys && <span className="sc">{c.keys.split("+").map((k) => <kbd key={k} style={{ marginLeft: 3 }}>{k}</kbd>)}</span>}
            </div>
          ))}
          {shown.length === 0 && <div className="it">{tr ? "Sonuç yok" : "No results"}</div>}
        </div>
        <div className="foot2"><span><kbd>↑</kbd><kbd>↓</kbd> {tr ? "seç" : "select"}</span><span><kbd>Enter</kbd> {tr ? "çalıştır" : "run"}</span><span><kbd>Esc</kbd> {tr ? "kapat" : "close"}</span>
          <span style={{ marginLeft: "auto" }}>{ACTION_LABEL.help[tr ? 0 : 1]}: <kbd>{keys.help}</kbd></span></div>
      </div>
    </div>
  );
}

export function ShortcutHelp({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { lang } = useApp();
  const tr = lang === "tr";
  if (!open) return null;
  const keys = loadKeys();
  return (
    <div className="palette" onMouseDown={onClose} role="dialog" aria-modal="true">
      <div className="box" onMouseDown={(e) => e.stopPropagation()} style={{ padding: "14px 18px 18px" }}>
        <div className="row between"><div className="h3">{tr ? "Klavye kısayolları" : "Keyboard shortcuts"}</div><button className="btn sm ghost" onClick={onClose}>Esc</button></div>
        <table className="kb-table"><tbody>
          {(Object.keys(keys) as Action[]).map((a) => <tr key={a}><td>{ACTION_LABEL[a][tr ? 0 : 1]}</td><td>{keys[a].split("+").map((k) => <kbd key={k} style={{ marginLeft: 3 }}>{k}</kbd>)}</td></tr>)}
        </tbody></table>
        <div className="note" style={{ marginTop: 10 }}>{tr ? "Tek harfli kısayollar yazı yazarken çalışmaz. Ayarlar → Kısayollar'dan değiştirebilirsin." : "Single-key shortcuts don't fire while typing. Change them in Settings → Shortcuts."}</div>
      </div>
    </div>
  );
}
