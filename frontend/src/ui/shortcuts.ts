// Global keyboard shortcuts — configurable, never fire while the user is typing.
import { useEffect, useRef } from "react";

export type Action = "palette" | "search" | "newScenario" | "submit" | "pause" | "back" | "cinematic" | "tactical" | "analyst" | "mic" | "replay" | "help" | "adviser" | "transcript" | "choices";

export const DEFAULT_KEYS: Record<Action, string> = {
  palette: "Ctrl+K", search: "Ctrl+F", newScenario: "Ctrl+N", submit: "Ctrl+Enter", pause: "Space", back: "Escape",
  cinematic: "C", tactical: "T", analyst: "A", mic: "M", replay: "R", help: "?", adviser: "Ctrl+J", transcript: "H", choices: "O",
};
export const ACTION_LABEL: Record<Action, [string, string]> = {
  palette: ["Komut paleti", "Command palette"], search: ["Ara", "Search"], newScenario: ["Yeni senaryo", "New scenario"],
  submit: ["Üret / gönder", "Generate / submit"], pause: ["Duraklat / sürdür", "Pause / resume"], back: ["Kapat / geri", "Close / back"],
  cinematic: ["Sinematik mod", "Cinematic mode"], tactical: ["Taktik mod", "Tactical mode"], analyst: ["Analist modu", "Analyst mode"],
  mic: ["Mikrofon", "Microphone"], replay: ["Son repliği tekrarla", "Replay last line"], help: ["Kısayollar", "Keyboard shortcuts"],
  adviser: ["AI danışman", "AI adviser"], transcript: ["Konuşma geçmişi", "Transcript"], choices: ["Hazır hamleler", "Suggested moves"],
};
// these keep working inside text fields
const WORKS_WHILE_TYPING: Action[] = ["palette", "submit", "back", "adviser", "search", "newScenario"];

export function loadKeys(): Record<Action, string> {
  try { return { ...DEFAULT_KEYS, ...(JSON.parse(localStorage.getItem("rwse.keys") || "{}")) }; } catch { return { ...DEFAULT_KEYS }; }
}
export function saveKeys(k: Partial<Record<Action, string>>) { try { localStorage.setItem("rwse.keys", JSON.stringify(k)); } catch { /* */ } }

export function comboOf(e: KeyboardEvent): string {
  const parts: string[] = [];
  if (e.ctrlKey || e.metaKey) parts.push("Ctrl");
  if (e.altKey) parts.push("Alt");
  let k = e.key;
  if (k === " ") k = "Space";
  if (k.length === 1) k = k.toUpperCase();
  if (e.shiftKey && k.length > 1 && k !== "Shift") parts.push("Shift");
  if (!["Control", "Meta", "Alt", "Shift"].includes(e.key)) parts.push(k);
  return parts.join("+");
}

export function isTyping(e: KeyboardEvent) {
  const el = e.target as HTMLElement | null;
  if (!el) return false;
  const tag = el.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || el.isContentEditable;
}

/** Register handlers for actions; the latest handlers are always used (no stale closures). */
export function useShortcuts(handlers: Partial<Record<Action, (e: KeyboardEvent) => void>>, enabled = true) {
  const ref = useRef(handlers);
  ref.current = handlers;
  useEffect(() => {
    if (!enabled) return;
    const onKey = (e: KeyboardEvent) => {
      const keys = loadKeys();
      const c = comboOf(e);
      const typing = isTyping(e);
      for (const [act, combo] of Object.entries(keys) as [Action, string][]) {
        if (combo.toLowerCase() !== c.toLowerCase()) continue;
        if (typing && !WORKS_WHILE_TYPING.includes(act)) continue;
        if (c === "Space" && (e.target as HTMLElement | null)?.tagName === "BUTTON") continue; // keep native button activation
        const h = ref.current[act];
        if (h) { e.preventDefault(); h(e); return; }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [enabled]);
}
