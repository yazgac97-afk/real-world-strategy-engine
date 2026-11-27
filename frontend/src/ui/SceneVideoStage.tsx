// Scenario-specific video beats (made in Higgsfield for one character in one place).
// The simulation picks a beat from the character's state every turn — Bandersnatch-style branching on pre-rendered clips.
// Clips cross-fade; each loops until the next beat. They carry no lip-sync: the line is voiced by the app.
import { useEffect, useRef, useState } from "react";
import { hf, type NonVerbal } from "../api";
import type { Phase } from "./RealStage";

export type Beat = "default" | "neutral" | "listening" | "talking" | "smile" | "laugh" | "thinking" | "closed" | "back_to_book" | "yes";

const FALLBACK: Record<Beat, Beat[]> = {
  default: ["neutral", "listening"],
  neutral: ["listening", "default"],
  listening: ["neutral", "default"],
  talking: ["listening", "neutral", "default"],
  smile: ["laugh", "listening", "neutral"],
  laugh: ["smile", "listening"],
  thinking: ["listening", "neutral"],
  closed: ["back_to_book", "neutral", "listening"],
  back_to_book: ["closed", "default"],
  yes: ["smile", "laugh", "listening"],
};

export function resolveBeat(want: Beat, have: Record<string, string>): Beat | null {
  if (have[want]) return want;
  for (const b of FALLBACK[want]) if (have[b]) return b;
  const any = Object.keys(have)[0] as Beat | undefined;
  return any || null;
}

/** Which beat fits the character right now. */
export function pickBeat(o: { phase: Phase; nonverbal: NonVerbal; engagement?: string; turns: number; ended: boolean; outcome?: string;
  lastTone?: string; fresh: boolean }): Beat {
  const nv = o.nonverbal;
  if (o.ended) return o.outcome === "agreement" ? "yes" : o.outcome === "npc_left" ? "back_to_book" : "listening";
  const cold = ["closed", "arms_crossed", "turn_away", "lean_back"].includes(nv.posture) || ["avert", "scan"].includes(nv.gaze)
    || ["frown", "contempt", "anger"].includes(nv.expression) || o.engagement === "low" || nv.gesture === "wave_off";
  const warm = ["smile", "smirk"].includes(nv.expression) || o.engagement === "high" || nv.posture === "lean_in";
  if (o.phase === "speaking") return "talking";
  if (o.phase === "processing") return cold ? "closed" : "thinking";
  if (o.phase === "listening") return cold ? "closed" : "listening";
  if (o.turns === 0) return "default";
  if (cold) return "closed";
  if (warm) return o.fresh && (o.lastTone === "playful" || nv.expression === "smile") ? "laugh" : "smile";
  if (nv.gesture === "shrug" || nv.expression === "surprise") return "thinking";
  return o.turns <= 1 ? "neutral" : "listening";
}

export default function SceneVideoStage({ videos, beat, placeImage, label, lang }: {
  videos: Record<string, string>; beat: Beat; placeImage?: string | null; label?: boolean; lang: "tr" | "en";
}) {
  const [slots, setSlots] = useState<[string, string]>(["", ""]);
  const [front, setFront] = useState(0);
  const cur = useRef<string>("");
  const refs = [useRef<HTMLVideoElement>(null), useRef<HTMLVideoElement>(null)];
  const shown = resolveBeat(beat, videos);
  // alternate takes: each time a beat comes back, swap to its "_2" clip if the scenario has one
  const takes = useRef<Record<string, number>>({});
  const lastBeat = useRef<string | null>(null);
  if (shown && shown !== lastBeat.current) { takes.current[shown] = (takes.current[shown] ?? -1) + 1; lastBeat.current = shown; }
  const alt = shown && videos[shown + "_2"] && (takes.current[shown] ?? 0) % 2 === 1 ? shown + "_2" : shown;
  const url = alt ? hf(videos[alt]) : "";

  // warm the local cache so switching beats doesn't wait for a download (the app caches Higgsfield clips on first fetch)
  const allKey = Object.values(videos).join("|");
  useEffect(() => {
    Object.values(videos).forEach((u, i) => setTimeout(() => fetch(hf(u), { headers: { Range: "bytes=0-1" } }).catch(() => {}), 400 * i));
  }, [allKey]);

  useEffect(() => {
    if (!url || url === cur.current) return;
    cur.current = url;
    const back = 1 - front;
    setSlots((s) => { const n: [string, string] = [...s] as any; n[back] = url; return n; });
  }, [url]);

  const onReady = (i: number) => {
    if (slots[i] !== cur.current || i === front) return;
    const v = refs[i].current;
    if (v) { v.currentTime = 0; v.play().catch(() => {}); }
    setFront(i);
  };

  return (
    <div className="scene-video">
      {placeImage && <div className="sv-bg" style={{ backgroundImage: `url(${hf(placeImage)})` }} />}
      {slots.map((src, i) => src ? (
        <video key={i} ref={refs[i]} src={src} className={i === front ? "on" : ""} muted loop playsInline autoPlay preload="auto"
          onCanPlay={() => onReady(i)} onLoadedData={() => onReady(i)} />
      ) : null)}
      {label && shown && <div className="sv-tag">{lang === "tr" ? "SAHNE VİDEOSU" : "SCENE VIDEO"} · {shown.replace(/_/g, " ")}{shown !== beat ? ` (${beat})` : ""}</div>}
    </div>
  );
}
