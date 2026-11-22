export type Lang = "tr" | "en";
export type LText = { tr: string; en: string };
export const L = (t: LText | string | undefined, lang: Lang) =>
  !t ? "" : typeof t === "string" ? t : t[lang] || t.en || t.tr || "";

export type NonVerbal = { expression: string; posture: string; gaze: string; gesture: string };
export type Turn = { role: "npc" | "player"; text: string; nonverbal?: NonVerbal; move?: string; tone?: string; value?: number; turn: number; coach_note?: LText; auto?: boolean; style?: string };
export type GenFail = { failed: true; kind: string; error: string; detail?: string; offline_available?: boolean };
export type ClipItem = { id: string; url: string; fig: number | null; title: string; key: string; frame?: string; tags: string[]; classes: string[]; usable: boolean; source?: string; edited?: boolean };
export type CastMember = { id: string; image: string; name: string; gender: "m" | "f"; age: number; desc: LText; look: any; roles: string[]; clips: Record<string, string> };
export type Place = { id: string; image: string; env: string; name: LText; desc: LText };
export const hf = (url?: string | null) => (!url ? "" : url.startsWith("/") ? url : `/api/hf?u=${encodeURIComponent(url)}`);
export type Metrics = {
  move: string; tone: string; benefit: number; risk: number; p_escalation: number; trust_impact: number;
  reputation_impact: number; reversibility: number; info_gain: number; long_term: number; utility: number;
};
export type Belief = { id: string; text: LText; prior: number; engine: number; player: number };
export type TreeNode = {
  turn: number; chosen: Metrics; alternatives: Metrics[]; npc: string; player: string; mode?: string;
  cues: { id: string; label: LText }[]; tactics: string[]; beliefs_after: Record<string, number>;
  counterfactuals: Record<string, Counterfactual>; coach?: any;
};
export type Counterfactual = { turn: number; move: string; tone: string; npc_reply: string; metrics: Metrics; mode: string; note: LText };
export type ScenarioView = {
  id: string; category: string; environment: string; difficulty: number; title: LText; briefing: LText; objective: LText;
  win: { type: string }; safety?: boolean; concepts: string[];
  npc: { key: string; name: string; role: LText; gender: "m" | "f"; age: number; look: { skin: string; hair: string; outfit: string };
         voice: { pitch: number; rate: number }; opening: LText };
  hypotheses: { id: string; text: LText; prior: number }[]; cues: Record<string, LText>;
  media?: { portrait?: string | null; clips?: Record<string, string>; place_image?: string | null; place_name?: LText | null; scene_videos?: Record<string, string> };
  cast_id?: string; place_id?: string; user_brief?: string; figure?: number | null;
  negotiation?: { unit: string; player_wants: "high" | "low"; player_target: number; player_reservation: number; npc_anchor: number };
};
export type Clip = { id: string; url: string; tags: string[]; title: string; frame?: string; classes?: string[] };
export type Figure = { id: number; label: string; name: string; gender: "m" | "f" | null; enabled: boolean; count: number; usable: number;
  tags: Record<string, number>; thumb: string; coverage: number };
export type ClipOverview = { figures: Figure[]; total: number; usable: number; hits: { file: string; clips: number }[]; dirs: string[];
  scanned_files: number; at?: string; pins: Record<string, number>; chosen_dirs: string[] };
// Figure labels and clip titles come from the Sherlock Gym catalogue in Turkish. In English the label is
// translated word by word and a clip is named by its movement class (e.g. CROSSING_ARMS → "Crossing arms").
const FIG_WORDS: [RegExp, string][] = [[/kadın/gi, "Woman"], [/erkek/gi, "Man"], [/açık mavi/gi, "light blue"], [/deve tüyü/gi, "camel"],
  [/lacivert/gi, "navy"], [/çiçekli/gi, "floral"], [/takım/gi, "suit"], [/bluz/gi, "blouse"], [/kot/gi, "denim"], [/ceket/gi, "jacket"],
  [/yeşil/gi, "green"], [/kazak/gi, "sweater"], [/palto/gi, "coat"], [/gri/gi, "grey"], [/tişört/gi, "T-shirt"], [/gömlek/gi, "shirt"],
  [/siyah/gi, "black"], [/bordo/gi, "burgundy"], [/elbise/gi, "dress"], [/beyaz/gi, "white"], [/kırmızı/gi, "red"], [/mavi/gi, "blue"],
  [/kahverengi/gi, "brown"], [/bej/gi, "beige"], [/pembe/gi, "pink"], [/sarı/gi, "yellow"], [/mor/gi, "purple"], [/turuncu/gi, "orange"],
  [/etek/gi, "skirt"], [/pantolon/gi, "trousers"], [/figür/gi, "Figure"]];
export function figLabel(label: string | undefined | null, lang: Lang) {
  if (!label || lang === "tr") return label || "";
  let out = label;
  for (const [re, en] of FIG_WORDS) out = out.replace(re, en);
  return out;
}
const humanClass = (k: string) => k.charAt(0) + k.slice(1).toLowerCase().replace(/_/g, " ");
export function clipName(c: { title?: string; classes?: string[]; tags?: string[]; key?: string } | null | undefined, lang: Lang) {
  if (!c) return "";
  if (lang === "tr") return c.title || (c.tags || []).join(", ") || c.key || "";
  if (c.classes && c.classes.length) return c.classes.slice(0, 2).map(humanClass).join(" · ");
  if (c.tags && c.tags.length) return c.tags.slice(0, 2).map((t) => humanClass(t.toUpperCase())).join(" · ");
  return c.title || c.key || "";
}

export type Section = { key: string; title: string; body: string };
export type Passage = { chunk_id: number; book: string; chapter: string; evidence_type: string; excerpt: string };
export type Scores = Record<"objective" | "composure" | "relationship" | "calibration" | "information" | "manipulation_resistance" | "total", number>;
export type Session = {
  id: string; status: "active" | "ended"; lang: Lang; scenario: ScenarioView; transcript: Turn[]; beliefs: Belief[];
  tree: TreeNode[]; options: Metrics[]; mood: { tension: string; hostility: string; engagement: string; note: LText };
  llm: boolean; npc_offer?: number; history?: { sessions: number };
  outcome?: { type: string; deal?: number; turn: number };
  analysis?: { sections: Section[]; passages: Passage[]; mode: string; key_lesson?: string; note?: string };
  scores?: Scores;
  reveal?: { hidden: any; traits: Record<string, number>; final_state: Record<string, number>; start_state: Record<string, number>;
             truths: Record<string, boolean>; negotiation?: any };
  last?: { npc_text: string; nonverbal: NonVerbal; cues: { id: string; label: LText }[]; tactics: string[]; mode: string; npc_offer?: number };
};

async function req<T>(method: string, url: string, body?: unknown, raw?: { data: Blob | ArrayBuffer; name: string }): Promise<T> {
  const opt: RequestInit = { method, headers: {} };
  if (raw) {
    opt.body = raw.data as BodyInit;
    (opt.headers as Record<string, string>)["Content-Type"] = "application/octet-stream";
    (opt.headers as Record<string, string>)["X-Filename"] = encodeURIComponent(raw.name);
  } else if (body !== undefined) {
    opt.body = JSON.stringify(body);
    (opt.headers as Record<string, string>)["Content-Type"] = "application/json";
  }
  const r = await fetch(url, opt);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error((j as any).error || r.statusText);
  return j as T;
}

export const api = {
  status: () => req<any>("GET", "/api/status"),
  vocab: () => req<any>("GET", "/api/vocab"),
  scenarios: (lang: Lang) => req<{ seeds: ScenarioView[]; generated: ScenarioView[] }>("GET", `/api/scenarios?lang=${lang}`),
  generate: (b: { category: string; environment?: string; difficulty: number; lang: Lang; brief?: string; offline?: boolean }) => req<ScenarioView | GenFail>("POST", "/api/scenarios/generate", b),
  start: (scenario_id: string, lang: Lang, cast_id?: string, place_id?: string) => req<Session>("POST", "/api/session/start", { scenario_id, lang, cast_id, place_id }),
  cast: () => req<{ cast: CastMember[]; places: Place[] }>("GET", "/api/cast"),
  castEdit: (id: string, patch: any) => req<CastMember>("POST", `/api/cast/${id}`, patch),
  castAdd: (b: any) => req<any>("POST", "/api/cast/add", b),
  studioSuggest: (b: { lang: Lang; cast_id?: string; place_id?: string; category?: string; hint?: string }) => req<{ suggestions: any[]; mode: string; warning?: string }>("POST", "/api/studio/suggest", b),
  studioBuild: (b: { lang: Lang; text?: string; suggestion?: any; cast_id?: string; place_id?: string; category?: string; difficulty?: number; offline?: boolean }) => req<ScenarioView | GenFail>("POST", "/api/studio/build", b),
  compose: (b: { text: string; lang: Lang; offline?: boolean; category?: string; difficulty?: number }) => req<(ScenarioView & { plan?: any }) | GenFail>("POST", "/api/scenarios/compose", b),
  diagnostics: (lang: Lang = "tr") => req<any>("GET", `/api/diagnostics?lang=${lang}`),
  genStart: (b: any) => req<{ id: string; stages: string[] }>("POST", "/api/gen/start", b),
  genJob: (id: string) => req<any>("GET", `/api/gen/job/${id}`),
  branch: (sid: string, turn: number) => req<Session>("POST", `/api/session/${sid}/branch`, { turn }),
  dossier: (sid: string) => req<any>("GET", `/api/session/${sid}/dossier`),
  practice: (cid: string, lang: Lang) => req<{ scenario_id: string | null; title?: string; concept?: string; category?: string; brief?: string }>("GET", `/api/practice/${cid}?lang=${lang}`),
  sceneVideos: () => req<{ beats: string[]; videos: Record<string, Record<string, string>> }>("GET", "/api/scene-videos"),
  sceneVideoSet: (scenario_id: string, beat: string, url: string) => req<any>("POST", "/api/scene-videos", { scenario_id, beat, url }),
  characters: () => req<{ characters: any[] }>("GET", "/api/characters"),
  phone: () => req<{ enabled: boolean; port: number; addresses: string[]; code: string | null }>("GET", "/api/phone"),
  phoneReset: () => req<{ enabled: boolean; port: number; addresses: string[]; code: string | null }>("POST", "/api/phone/reset", {}),
  characterVoice: (b: { id: string; provider?: string; voice?: string; style?: string }) => req<any>("POST", "/api/characters/voice", b),
  ttsConfig: () => req<any>("GET", "/api/tts/config"),
  ttsSave: (b: any) => req<any>("POST", "/api/tts/config", b),
  ttsPrepare: (text: string, lang: Lang) => req<{ text: string; sentences: string[]; warnings: string[] }>("POST", "/api/tts/prepare", { text, lang }),
  clipsAll: (p: { q?: string; fig?: number | null; cls?: string }) => req<{ clips: ClipItem[]; total: number; classes: Record<string, string> }>("GET",
    `/api/clips/all?q=${encodeURIComponent(p.q || "")}${p.fig ? `&fig=${p.fig}` : ""}${p.cls ? `&cls=${p.cls}` : ""}`),
  clipEdit: (id: string, b: { fig?: number | null; title?: string; usable?: boolean; classes?: string[]; tags?: string[] }) => req<any>("POST", `/api/clips/clip/${id}`, b),
  autoplay: (id: string) => req<Session & { autoplay?: { coach_note: LText; move: string } }>("POST", `/api/session/${id}/autoplay`, {}),
  session: (id: string) => req<Session>("GET", `/api/session/${id}`),
  turn: (id: string, b: { move?: string; tone?: string; text?: string; value?: number | null }) => req<Session>("POST", `/api/session/${id}/turn`, b),
  belief: (id: string, hid: string, p: number) => req<Belief[]>("POST", `/api/session/${id}/belief`, { hid, p }),
  end: (id: string) => req<Session>("POST", `/api/session/${id}/end`, {}),
  counterfactual: (id: string, turn: number, move: string, tone = "calm") => req<Counterfactual>("POST", `/api/session/${id}/counterfactual`, { turn, move, tone }),
  sessions: () => req<any[]>("GET", "/api/sessions"),
  dashboard: () => req<any>("GET", "/api/dashboard"),
  daily: (lang: Lang) => req<any>("GET", `/api/daily?lang=${lang}`),
  dailyStart: (date: string, slot: string, lang: Lang) => req<Session>("POST", "/api/daily/start", { date, slot, lang }),
  adviser: (message: string, lang: Lang, session_id?: string) => req<any>("POST", "/api/adviser", { message, lang, session_id }),
  adviserHistory: () => req<any[]>("GET", "/api/adviser"),
  books: () => req<any[]>("GET", "/api/books"),
  uploadBook: (f: File) => req<any>("POST", "/api/books/upload", undefined, { data: f, name: f.name }),
  deleteBook: (id: number) => req<any>("DELETE", `/api/books/${id}`, {}),
  chapters: (bid: number) => req<any[]>("GET", `/api/books/${bid}/chapters`),
  chapter: (cid: number) => req<any>("GET", `/api/chapters/${cid}`),
  chunk: (id: number) => req<any>("GET", `/api/chunk/${id}`),
  search: (q: string) => req<Passage[]>("GET", `/api/search?q=${encodeURIComponent(q)}&k=12`),
  knowledge: (lang: Lang) => req<any>("GET", `/api/knowledge?lang=${lang}`),
  extract: (book_id?: number) => req<any>("POST", "/api/knowledge/extract", { book_id }),
  extractStatus: () => req<any>("GET", "/api/knowledge/status"),
  media: () => req<any>("GET", "/api/media"),
  uploadMedia: (f: File) => req<any>("POST", "/api/media/upload", undefined, { data: f, name: f.name }),
  saveManifest: (m: any) => req<any>("POST", "/api/media/manifest", m),
  config: (b: { api_key?: string; model?: string; azure_key?: string; azure_region?: string; elevenlabs_key?: string; openai_key?: string; google_key?: string }) => req<any>("POST", "/api/config", b),
  testConfig: () => req<any>("POST", "/api/config/test", {}),
  logs: () => req<{ text: string; path: string }>("GET", "/api/logs"),
  logsClear: () => req<any>("POST", "/api/logs/clear", {}),
  clips: () => req<ClipOverview>("GET", "/api/clips"),
  clipsScan: (dir?: string) => req<ClipOverview>("POST", "/api/clips/scan", { dir }),
  figureClips: (id: number) => req<{ id: number; clips: Clip[] }>("GET", `/api/clips/figure/${id}`),
  figureEdit: (id: number, b: { name?: string; gender?: string; enabled?: boolean }) => req<ClipOverview>("POST", `/api/clips/figure/${id}`, b),
  figurePin: (key: string, figure: number | null) => req<ClipOverview>("POST", "/api/clips/pin", { key, figure }),
  clipsManual: (items: { url: string; fig: number; title: string }[]) => req<ClipOverview>("POST", "/api/clips/manual", { items }),
  sessionFigure: (sid: string, figure: number | null) => req<Session>("POST", `/api/session/${sid}/figure`, { figure }),
};
