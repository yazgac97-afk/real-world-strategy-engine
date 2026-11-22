// Video-driven character stage with an explicit animation state machine.
//
// The NPC is played by one figure from the Sherlock Gym catalogue (pre-rendered Higgsfield Seedance clips of a real-looking
// person). This is VIDEO PLAYBACK, not real-time 3D: we can only show movements that exist as clips, and the mouth does not
// follow newly generated speech. The controller decides WHICH clip of the same figure plays and WHEN:
//
//   IDLE ──user types/speaks──▶ LISTENING ──send──▶ PROCESSING ──NPC reply──▶ REACTING ──clip ends──▶ SPEAKING
//     ▲                                                                                     │ speech ends
//     └──────────────── ATTENTIVE (holds last frame, breathing, rare micro-clip) ◀───────────┘
//   any ──conversation ends (she leaves)──▶ EXITING
//
// Rules: one figure per scene (identity never changes), a minimum dwell time between clips, no repeat of the last 4
// clips, speaking-compatible clips only while she talks, calm clips while listening, cross-fades between layers, and the
// next likely clips are prefetched (the backend caches them on disk).
import { useEffect, useMemo, useRef, useState } from "react";
import { api, hf, type Clip, type NonVerbal, clipName } from "../api";

export type Phase = "idle" | "listening" | "processing" | "reacting" | "speaking" | "attentive" | "exiting";

const NV_WANT: Record<string, Record<string, string[]>> = {
  expression: {
    neutral: ["neutral", "gaze_direct", "blink", "nod"], smile: ["genuine_smile", "smile", "laugh", "eyebrow_flash"],
    smirk: ["smirk", "contempt"], frown: ["frown", "lip_compress", "anger"], anger: ["anger", "frown", "stare", "lip_compress"],
    fear: ["fear", "self_touch", "neck_touch", "lip_compress"], contempt: ["contempt", "smirk"],
    surprise: ["surprise", "eyebrow_flash"], sad: ["sad", "gaze_avert", "self_touch"],
  },
  posture: {
    open: ["palm_up", "lean_in", "nod"], closed: ["arms_crossed", "barrier", "self_touch"], lean_in: ["lean_in", "head_tilt"],
    lean_back: ["lean_back", "steeple"], turn_away: ["turn_away", "gaze_avert"], arms_crossed: ["arms_crossed", "barrier"],
    hands_on_hips: ["hands_on_hips"],
  },
  gaze: { direct: ["gaze_direct"], avert: ["gaze_avert", "shy_glance"], scan: ["gaze_scan", "check_watch"], stare: ["stare", "gaze_direct"] },
  gesture: { none: [], nod: ["nod"], shake: ["shake"], point: ["point"], palm_up: ["palm_up"], shrug: ["shrug"], wave_off: ["wave_off"], steeple: ["steeple"] },
};
const CONNECTION_WANT: Record<string, string[]> = {
  interested: ["eyebrow_flash", "hair_touch", "head_tilt", "shy_glance", "genuine_smile", "laugh", "lean_in", "mirror", "lip_bite"],
  neutral: ["neutral", "smile", "gaze_direct", "nod"],
  cold: ["gaze_avert", "check_watch", "lip_compress", "arms_crossed", "turn_away", "lean_back", "fidget"],
};
const PHASE_WANT: Record<string, [string, number][]> = {
  listening: [["nod", 3], ["gaze_direct", 3], ["head_tilt", 2.5], ["neutral", 2]],
  processing: [["face_touch", 2.5], ["steeple", 2], ["gaze_avert", 1.5], ["neutral", 2], ["blink", 1]],
  speaking: [["gaze_direct", 3], ["palm_up", 2.5], ["nod", 2], ["neutral", 2], ["smile", 1]],
  attentive: [["neutral", 3], ["blink", 2.5], ["gaze_direct", 2], ["head_tilt", 1.5]],
  exiting: [["turn_away", 5], ["gaze_avert", 2], ["check_watch", 1.5]],
};
// movements that look wrong while she is talking or listening to you
const NOT_WHILE_SPEAKING = ["laugh", "turn_away", "check_watch", "fidget", "lip_bite", "lip_compress", "gaze_scan", "shake"];
const NOT_WHILE_LISTENING = ["turn_away", "laugh", "check_watch", "anger", "contempt"];
const MIN_DWELL_MS = 1300;

export function wantedTags(nv: NonVerbal, connection?: string | null): [string, number][] {
  const out: [string, number][] = [];
  ([["gesture", 5], ["posture", 4], ["expression", 3.5], ["gaze", 2]] as [keyof NonVerbal, number][]).forEach(([part, w]) => {
    (NV_WANT[part]?.[nv[part]] || []).forEach((tag, i) => out.push([tag, w / (1 + i * 0.6)]));
  });
  if (connection && CONNECTION_WANT[connection]) CONNECTION_WANT[connection].forEach((tag, i) => out.push([tag, 2.5 / (1 + i * 0.25)]));
  return out;
}

export function pickClip(clips: Clip[], want: [string, number][], recent: string[], bad: Set<string>, avoid: string[] = []): { clip: Clip | null; score: number } {
  const pool = clips.filter((c) => !bad.has(c.id) && !c.tags.some((t) => avoid.includes(t)));
  const base = pool.length ? pool : clips.filter((c) => !bad.has(c.id));
  if (!base.length) return { clip: null, score: 0 };
  let best: Clip | null = null, bestScore = -1e9;
  for (const c of base) {
    let sc = 0;
    const seen = new Set<string>();
    for (const [tag, w] of want) if (!seen.has(tag) && c.tags.includes(tag)) { sc += w; seen.add(tag); }
    if (c.frame === "face" || c.frame === "upper" || c.frame === "seated") sc += 0.35;
    const r = recent.indexOf(c.id);
    if (r >= 0) sc -= 4 - r;
    sc += Math.random() * 0.4;
    if (sc > bestScore) { bestScore = sc; best = c; }
  }
  return { clip: best, score: bestScore };
}

const cache: Record<number, Clip[]> = {};
const prefetched = new Set<string>();
function prefetch(urls: string[]) {
  urls.filter((u) => !prefetched.has(u)).slice(0, 3).forEach((u) => {
    prefetched.add(u);
    fetch(hf(u)).then((r) => r.blob()).catch(() => prefetched.delete(u));   // warms the backend's disk cache
  });
}

type Props = {
  figure: number; nonverbal: NonVerbal; turnKey: string; phase: Phase; placeImage?: string | null; npcName: string;
  connection?: string | null; showLabel?: boolean; lang: "tr" | "en"; onFail?: () => void; subtitle?: string;
};

export default function RealStage({ figure, nonverbal, turnKey, phase, placeImage, npcName, connection, showLabel, lang, onFail }: Props) {
  const [clips, setClips] = useState<Clip[] | null>(cache[figure] || null);
  const [layers, setLayers] = useState<[Clip | null, Clip | null]>([null, null]);
  const [front, setFront] = useState<0 | 1>(0);
  const [loading, setLoading] = useState(false);
  const [state, setState] = useState<string>("IDLE");
  const recent = useRef<string[]>([]);
  const bad = useRef<Set<string>>(new Set());
  const vids = [useRef<HTMLVideoElement>(null), useRef<HTMLVideoElement>(null)];
  const pending = useRef<0 | 1 | null>(null);
  const lastSwitch = useRef(0);
  const queued = useRef<ReturnType<typeof setTimeout> | null>(null);
  const reactionDone = useRef(true);
  const layersRef = useRef(layers); layersRef.current = layers;
  const frontRef = useRef(front); frontRef.current = front;

  useEffect(() => {
    if (cache[figure]) { setClips(cache[figure]); return; }
    setClips(null);
    api.figureClips(figure).then((r) => { cache[figure] = r.clips; setClips(r.clips); }).catch(() => setClips([]));
  }, [figure]);

  const reactWant = useMemo(() => wantedTags(nonverbal, connection), [nonverbal.expression, nonverbal.posture, nonverbal.gaze, nonverbal.gesture, connection]);

  const show = (c: Clip | null, label: string) => {
    if (!c) { onFail?.(); return; }
    const now = Date.now();
    const wait = MIN_DWELL_MS - (now - lastSwitch.current);
    if (wait > 0) {                                     // too soon after the last switch: queue the latest request only
      if (queued.current) clearTimeout(queued.current);
      queued.current = setTimeout(() => show(c, label), wait);
      return;
    }
    lastSwitch.current = now;
    setState(label);
    const f = frontRef.current, ls = layersRef.current;
    const back: 0 | 1 = f === 0 ? 1 : 0;
    recent.current = [c.id, ...recent.current.filter((x) => x !== c.id)].slice(0, 4);
    if (ls[f]?.url === c.url) {
      const v = vids[f].current;
      if (v) { v.currentTime = 0; v.play().catch(() => {}); }
      return;
    }
    pending.current = back;
    setLoading(true);
    const reuse = ls[back]?.url === c.url;
    setLayers((l) => { const n: [Clip | null, Clip | null] = [l[0], l[1]]; n[back] = c; return n; });
    if (reuse) setTimeout(() => onReady(back), 0);
  };

  const choose = (want: [string, number][], avoid: string[] = []) => clips ? pickClip(clips, want, recent.current, bad.current, avoid) : { clip: null, score: 0 };

  // REACTING: a new NPC turn -> the movement that matches her nonverbal state
  useEffect(() => {
    if (!clips) return;
    if (!clips.length) { onFail?.(); return; }
    reactionDone.current = false;
    const { clip, score } = choose(reactWant);
    if (score < 0.8) { const calm = choose(PHASE_WANT.attentive); show(calm.clip || clip, "REACTING"); } else show(clip, "REACTING");
    const ups = clips.map((c) => c.url);
    prefetch(ups.sort(() => Math.random() - 0.5));
  }, [turnKey, clips]);

  // phase changes coming from the dialogue loop
  useEffect(() => {
    if (!clips?.length) return;
    if (phase === "listening") show(choose(PHASE_WANT.listening, NOT_WHILE_LISTENING).clip, "LISTENING");
    else if (phase === "processing") show(choose(PHASE_WANT.processing, NOT_WHILE_LISTENING).clip, "PROCESSING");
    else if (phase === "exiting") show(choose(PHASE_WANT.exiting).clip, "EXITING");
    else if (phase === "speaking" && reactionDone.current) show(choose([...PHASE_WANT.speaking, ...reactWant.slice(0, 3)], NOT_WHILE_SPEAKING).clip, "SPEAKING");
    else if (phase === "attentive") setState("ATTENTIVE");
  }, [phase, clips]);

  // ATTENTIVE / IDLE: hold the last frame; every so often a small calm movement so she never looks frozen
  useEffect(() => {
    if (!clips?.length || (phase !== "attentive" && phase !== "idle")) return;
    const tm = setInterval(() => show(choose(PHASE_WANT.attentive, NOT_WHILE_LISTENING).clip, "IDLE"), 11000 + Math.random() * 5000);
    return () => clearInterval(tm);
  }, [phase, clips]);

  const onReady = (i: 0 | 1) => {
    if (pending.current !== i) return;
    const v = vids[i].current;
    if (v) { v.currentTime = 0; v.play().catch(() => {}); }
    pending.current = null;
    setFront(i);
    setLoading(false);
  };
  const onEnded = (i: 0 | 1) => {
    if (i !== frontRef.current) return;
    if (state === "REACTING") {
      reactionDone.current = true;
      if (phase === "speaking") show(choose([...PHASE_WANT.speaking, ...reactWant.slice(0, 3)], NOT_WHILE_SPEAKING).clip, "SPEAKING");
      else setState("ATTENTIVE");
    } else if (state !== "EXITING") setState("ATTENTIVE");
  };
  const onError = (i: 0 | 1) => {
    const c = layersRef.current[i];
    if (!c) return;
    bad.current.add(c.id);
    if (pending.current === i && clips) show(choose(reactWant).clip, state);
  };
  const cur = layers[front];
  const stateTr: Record<string, string> = { IDLE: "boşta", LISTENING: "dinliyor", PROCESSING: "düşünüyor", REACTING: "tepki", SPEAKING: "konuşuyor",
    ATTENTIVE: "dikkatte", EXITING: "ayrılıyor" };

  return (
    <div className={`real ${state === "EXITING" ? "exiting" : ""}`}>
      {placeImage && <div className="real-bg" style={{ backgroundImage: `url(${hf(placeImage)})` }} />}
      {cur && <video key={"blur" + cur.id} className="real-blur" src={hf(cur.url)} muted playsInline autoPlay />}
      <div className="real-frame breathe">
        {[0, 1].map((i) => (
          <video key={i} ref={vids[i]} className={`real-vid ${front === i && pending.current !== i ? "on" : ""}`}
            src={layers[i] ? hf(layers[i]!.url) : undefined} muted playsInline preload="auto"
            onCanPlay={() => onReady(i as 0 | 1)} onEnded={() => onEnded(i as 0 | 1)} onError={() => onError(i as 0 | 1)} />
        ))}
        <div className="real-grade" />
      </div>
      <div className="real-vignette" />
      <div className="real-grain" />
      <div className="letterbox top" /><div className="letterbox bottom" />
      {(clips === null || loading) && <div className="real-loading">{lang === "tr" ? "sahne yükleniyor…" : "loading scene…"}</div>}
      <div className="real-mode" title={lang === "tr" ? "Önceden çekilmiş Higgsfield video klipleri. Gerçek zamanlı 3D animasyon değildir; ağız yeni üretilen konuşmayı takip etmez." : "Pre-rendered Higgsfield clips. Not real-time 3D; the mouth does not follow newly generated speech."}>
        {lang === "tr" ? "VİDEO KLİP · dudak senkronu yok" : "VIDEO CLIP · no lip-sync"} · <span className="dim">{lang === "tr" ? stateTr[state] || state : state.toLowerCase()}</span>
      </div>
      {showLabel && cur && (
        <div className="real-tag">
          <span className="dim">{lang === "tr" ? "Gözlenen hareket" : "Observed movement"}:</span> {clipName(cur, lang as any)}
        </div>
      )}
      <div className="real-name">{npcName}</div>
    </div>
  );
}
