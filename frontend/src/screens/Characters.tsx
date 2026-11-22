// Character Library: Higgsfield characters (stills) and animated figures (real-person clips), large previews,
// filters, and a cinematic preview to play movements, hear the assigned voice, edit metadata and assign to a scenario.
import { useEffect, useMemo, useRef, useState } from "react";
import { api, hf, L, type Clip, type ScenarioView, figLabel, clipName } from "../api";
import { useApp } from "../App";
import { browserVoices, speakNPC, stopSpeaking } from "../speech";

const CLIP_SLOTS = ["default", "talking", "neutral", "smile", "smirk", "frown", "anger", "fear", "contempt", "surprise", "sad", "nod", "shake", "arms_crossed", "lean_in", "turn_away"];
const TAG_TR: Record<string, string> = { neutral: "nötr", smile: "gülümseme", genuine_smile: "gerçek gülümseme", laugh: "gülme", frown: "kaş çatma", anger: "öfke", contempt: "küçümseme",
  surprise: "şaşkınlık", arms_crossed: "kol kavuşturma", lean_in: "öne eğilme", lean_back: "geri yaslanma", turn_away: "dönüp gitme", nod: "baş sallama",
  gaze_avert: "bakış kaçırma", gaze_direct: "göz teması", steeple: "çatı parmak", palm_up: "açık avuç", shrug: "omuz silkme", eyebrow_flash: "kaş flaşı",
  head_tilt: "baş eğme", hair_touch: "saçla oynama", face_touch: "yüze dokunma", nose_touch: "burna dokunma", neck_touch: "boyna dokunma", lip_compress: "dudak bastırma",
  self_touch: "kendine dokunma", check_watch: "saate bakma", fidget: "kıpırdanma", shy_glance: "utangaç bakış", fear: "korku", sad: "üzüntü", smirk: "yarım gülümseme" };

export default function Characters() {
  const { lang, go, status } = useApp();
  const tr = lang === "tr";
  const [chars, setChars] = useState<any[] | null>(null);
  const [f, setF] = useState({ q: "", kind: "", gender: "", video: "", voice: "", gesture: "" });
  const [sel, setSel] = useState<any | null>(null);
  const [err, setErr] = useState("");
  const load = () => api.characters().then((r) => setChars(r.characters)).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const gestures = useMemo(() => Array.from(new Set((chars || []).flatMap((c) => Object.keys(c.tags || {})))).sort(), [chars]);
  const list = useMemo(() => (chars || []).filter((c) => {
    if (f.kind && c.kind !== f.kind) return false;
    if (f.gender && c.gender !== f.gender) return false;
    if (f.video === "yes" && !c.clips) return false;
    if (f.video === "no" && c.clips) return false;
    if (f.voice === "yes" && !c.voice) return false;
    if (f.voice === "no" && c.voice) return false;
    if (f.gesture && !(c.tags || {})[f.gesture]) return false;
    const n = f.q.toLocaleLowerCase("tr");
    return !n || `${c.name} ${c.label || ""} ${L(c.desc || "", lang)}`.toLocaleLowerCase("tr").includes(n);
  }), [chars, f, lang]);
  const set = (p: any) => setF({ ...f, ...p });

  return (
    <div className="page">
      <div className="eyebrow">{tr ? "Higgsfield" : "Higgsfield"}</div>
      <h1 className="h1" style={{ margin: "4px 0 6px" }}>{tr ? "Karakter Kütüphanesi" : "Character Library"}</h1>
      <p className="lead">{tr
        ? "İki tür karakter var: Higgsfield görselleri (portre) ve Sherlock Gym'deki gerçek insan videolarıyla oynayan figürler. Sahnede hareket eden karakterleri figürler oynar."
        : "Two kinds: Higgsfield stills (portraits) and figures with real-person video clips. Moving characters in scenes are played by figures."}</p>
      {err && <div className="err">{err}</div>}
      <div className="row wrap" style={{ marginBottom: 16 }}>
        <input className="in" style={{ width: 240 }} placeholder={tr ? "Karakter ara…" : "Search characters…"} value={f.q} onChange={(e) => set({ q: e.target.value })} aria-label={tr ? "Ara" : "Search"} />
        <select className="in" style={{ width: 170 }} value={f.kind} onChange={(e) => set({ kind: e.target.value })} aria-label={tr ? "Tür" : "Kind"}>
          <option value="">{tr ? "Tüm türler" : "All kinds"}</option><option value="figure">{tr ? "Videolu figürler" : "Video figures"}</option><option value="still">{tr ? "Portre görselleri" : "Portrait stills"}</option></select>
        <select className="in" style={{ width: 130 }} value={f.gender} onChange={(e) => set({ gender: e.target.value })} aria-label={tr ? "Cinsiyet" : "Gender"}>
          <option value="">{tr ? "Cinsiyet" : "Gender"}</option><option value="f">{tr ? "Kadın" : "Woman"}</option><option value="m">{tr ? "Erkek" : "Man"}</option></select>
        <select className="in" style={{ width: 160 }} value={f.video} onChange={(e) => set({ video: e.target.value })}>
          <option value="">{tr ? "Video: hepsi" : "Video: all"}</option><option value="yes">{tr ? "Videosu var" : "Has video"}</option><option value="no">{tr ? "Videosu yok" : "No video"}</option></select>
        <select className="in" style={{ width: 160 }} value={f.voice} onChange={(e) => set({ voice: e.target.value })}>
          <option value="">{tr ? "Ses: hepsi" : "Voice: all"}</option><option value="yes">{tr ? "Ses atanmış" : "Voice assigned"}</option><option value="no">{tr ? "Ses atanmamış" : "No voice"}</option></select>
        <select className="in" style={{ width: 190 }} value={f.gesture} onChange={(e) => set({ gesture: e.target.value })}>
          <option value="">{tr ? "Hareket / ifade" : "Gesture / expression"}</option>{gestures.map((g) => <option key={g} value={g}>{tr ? TAG_TR[g] || g : g}</option>)}</select>
        <span className="note">{list.length} {tr ? "karakter" : "characters"}</span>
      </div>
      {!chars ? <span className="spinner" /> : (
        <div className="char-grid">
          {list.map((c) => <CharCard key={c.id} c={c} onOpen={() => setSel(c)} />)}
        </div>
      )}
      {chars && chars.filter((c) => c.kind === "figure").length === 0 && (
        <div className="alert" style={{ marginTop: 16 }}>{tr ? "Videolu figür bulunamadı. Higgsfield Varlıkları → Figürler'den Sherlock Gym klasörünü tara." : "No video figures found. Scan the Sherlock Gym folder in Higgsfield Assets."}
          <button className="btn sm" style={{ marginLeft: 10 }} onClick={() => go("assets")}>{tr ? "Varlıklar" : "Assets"}</button></div>
      )}
      <AddAsset onDone={load} />
      {sel && <Preview c={sel} onClose={() => { stopSpeaking(); setSel(null); load(); }} />}
      {!status && null}
    </div>
  );
}

function CharCard({ c, onOpen }: { c: any; onOpen: () => void }) {
  const { lang } = useApp();
  const tr = lang === "tr";
  const v = useRef<HTMLVideoElement>(null);
  return (
    <div className="card click char-card" role="button" tabIndex={0} onClick={onOpen} onKeyDown={(e) => e.key === "Enter" && onOpen()}
      onMouseEnter={() => v.current?.play().catch(() => {})} onMouseLeave={() => v.current?.pause()}>
      <div className="pv">
        <span className="monogram" aria-hidden>{(c.name || "?").slice(0, 1)}</span>
        {c.kind === "still" && c.portrait && <div className="img" style={{ backgroundImage: `url(${hf(c.portrait)})` }} />}
        {c.kind === "figure" && c.thumb && <video ref={v} src={hf(c.thumb) + "#t=1.5"} muted playsInline loop preload="metadata" />}
        <span className="badge tag" style={{ background: "rgba(10,10,11,.7)", color: "#e9e2d4" }}>{c.kind === "figure" ? (tr ? `video · ${c.clips} hareket` : `video · ${c.clips} moves`) : (tr ? "portre" : "still")}</span>
      </div>
      <div className="b">
        <div className="nm">{c.name}</div>
        <div className="note">{c.kind === "figure" ? figLabel(c.label, lang) : `${c.age} · ${L(c.desc, lang).slice(0, 60)}`}</div>
        <div className="note" style={{ marginTop: 6 }}>{c.voice ? `♪ ${c.voice.voice || c.voice.provider}` : (tr ? "ses atanmamış" : "no voice")}{c.scenes?.length ? ` · ${c.scenes.length} ${tr ? "senaryo" : "scenarios"}` : ""}</div>
      </div>
    </div>
  );
}

function Preview({ c, onClose }: { c: any; onClose: () => void }) {
  const { lang, go } = useApp();
  const tr = lang === "tr";
  const [clips, setClips] = useState<Clip[]>([]);
  const [cur, setCur] = useState<Clip | null>(null);
  const [tag, setTag] = useState("");
  const [voiceName, setVoiceName] = useState<string>(c.voice?.voice || "");
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [meta, setMeta] = useState({ name: c.kind === "figure" ? (c.name.startsWith("#") ? "" : c.name) : c.name, gender: c.gender || "", age: c.age || 30, enabled: c.enabled !== false });
  const [scs, setScs] = useState<ScenarioView[]>([]);
  const [assignTo, setAssignTo] = useState("");
  const [msg, setMsg] = useState("");
  const [slots, setSlots] = useState<Record<string, string>>({});
  useEffect(() => {
    if (c.kind === "figure") api.figureClips(c.fig).then((r) => { setClips(r.clips); setCur(r.clips[0] || null); });
    api.scenarios(lang).then((d) => setScs([...(d.generated || []), ...(d.seeds || [])]));
    if (c.kind === "still") api.cast().then((d: any) => setSlots((d.cast.find((x: any) => x.id === c.id) || {}).clips || {}));
    const upd = () => setVoices(browserVoices(lang)); upd(); window.speechSynthesis?.addEventListener?.("voiceschanged", upd);
    return () => window.speechSynthesis?.removeEventListener?.("voiceschanged", upd);
  }, [c.id]);
  const tags = useMemo(() => Array.from(new Set(clips.flatMap((x) => x.tags))).sort(), [clips]);
  const shown = tag ? clips.filter((x) => x.tags.includes(tag)) : clips;
  const listen = () => speakNPC(tr ? `Merhaba, ben ${meta.name || c.name}. Bu sahnede seninle konuşacak olan benim. Hazırsan başlayalım mı?` : `Hi, I'm ${meta.name || c.name}. Shall we begin?`,
    lang, { gender: (meta.gender as any) || "f", style: "warm" }, () => {}, () => {});
  const saveMeta = async () => {
    if (c.kind === "figure") await api.figureEdit(c.fig, { name: meta.name, gender: meta.gender || undefined, enabled: meta.enabled });
    else await api.castEdit(c.id, { name: meta.name, age: +meta.age, roles: c.roles || [], clips: slots });
    await api.characterVoice({ id: c.id, provider: "browser", voice: voiceName });
    setMsg(tr ? "Kaydedildi." : "Saved.");
  };
  const assign = async () => {
    if (!assignTo) return;
    if (c.kind === "figure") { await api.figurePin(assignTo.split("~")[0], c.fig); setMsg(tr ? "Bu figür artık bu senaryoda oynayacak." : "This figure will now play in that scenario."); }
    else {
      localStorage.setItem("rwse.studio.adv", JSON.stringify({ ...(JSON.parse(localStorage.getItem("rwse.studio.adv") || "{}")), cast_id: c.id }));
      go("studio", { tab: "custom" });
    }
  };
  return (
    <div className="modal-back" onMouseDown={onClose} role="dialog" aria-modal="true" aria-label={c.name}
      onKeyDown={(e) => { if (e.key === "Escape") onClose(); }}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="preview-layout">
          <div className="stagebox">
            {c.kind === "figure" ? (cur ? <video key={cur.id} src={hf(cur.url)} autoPlay controls muted playsInline loop /> : <span className="note">{tr ? "klip yok" : "no clips"}</span>)
              : <><span className="monogram big" aria-hidden>{(c.name || "?").slice(0, 1)}</span><img src={hf(c.portrait)} alt={c.name} style={{ position: "relative" }} onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }} /></>}
            {cur && <div className="real-tag" style={{ top: "auto", bottom: 14 }}>{cur.title}</div>}
          </div>
          <div className="side2">
            <div className="row between"><div><div className="eyebrow">{c.kind === "figure" ? (tr ? "Videolu figür" : "Video figure") : (tr ? "Portre karakter" : "Portrait character")}</div>
              <div className="h3" style={{ fontSize: 28, margin: "2px 0 0" }}>{meta.name || c.name}</div><div className="note">{c.kind === "figure" ? figLabel(c.label, lang) : L(c.desc, lang)}</div></div>
              <button className="btn sm ghost" onClick={onClose} aria-label={tr ? "Kapat" : "Close"}>✕</button></div>
            {c.kind === "figure" && (
              <div>
                <div className="h2">{tr ? `Hareketler (${clips.length})` : `Movements (${clips.length})`}</div>
                <div className="row wrap" style={{ gap: 4, marginBottom: 8 }}>
                  <span className={`cls ${!tag ? "on" : ""}`} onClick={() => setTag("")}>{tr ? "tümü" : "all"}</span>
                  {tags.map((t1) => <span key={t1} className={`cls ${tag === t1 ? "on" : ""}`} onClick={() => setTag(t1)}>{tr ? TAG_TR[t1] || t1 : t1}</span>)}
                </div>
                <div style={{ maxHeight: 170, overflow: "auto", border: "1px solid var(--line)", borderRadius: 4 }}>
                  {shown.map((x) => <div key={x.id} className={`palette it ${cur?.id === x.id ? "sel" : ""}`} style={{ position: "static", display: "flex", justifyContent: "flex-start", textAlign: "left", padding: "6px 10px", background: cur?.id === x.id ? "var(--panel3)" : "transparent", cursor: "pointer", fontSize: 12.5 }} onClick={() => setCur(x)}>▶ {clipName(x, lang)}</div>)}
                </div>
              </div>
            )}
            <div>
              <div className="h2">{tr ? "Profil" : "Profile"}</div>
              <div className="row wrap">
                <input className="in" style={{ flex: 1 }} value={meta.name} placeholder={tr ? "Ad" : "Name"} onChange={(e) => setMeta({ ...meta, name: e.target.value })} />
                <select className="in" style={{ width: 110 }} value={meta.gender} onChange={(e) => setMeta({ ...meta, gender: e.target.value })}><option value="">?</option><option value="f">{tr ? "Kadın" : "Woman"}</option><option value="m">{tr ? "Erkek" : "Man"}</option></select>
                {c.kind === "still" && <input className="in" style={{ width: 80 }} type="number" value={meta.age} onChange={(e) => setMeta({ ...meta, age: +e.target.value })} />}
                {c.kind === "figure" && <label className="note"><input type="checkbox" checked={meta.enabled} onChange={(e) => setMeta({ ...meta, enabled: e.target.checked })} /> {tr ? "sahnelerde oynasın" : "cast in scenes"}</label>}
              </div>
            </div>
            <div>
              <div className="h2">{tr ? "Ses" : "Voice"}</div>
              <div className="row">
                <select className="in" style={{ flex: 1 }} value={voiceName} onChange={(e) => setVoiceName(e.target.value)}>
                  <option value="">{tr ? "otomatik (Ses Laboratuvarı ayarı)" : "auto (Voice Lab setting)"}</option>{voices.map((v) => <option key={v.name} value={v.name}>{v.name}</option>)}</select>
                <button className="btn" onClick={listen}>♪ {tr ? "Dinle" : "Listen"}</button>
              </div>
            </div>
            {c.kind === "still" && (
              <details><summary className="note" style={{ cursor: "pointer" }}>{tr ? "Bu karaktere video klip linkleri ekle (isteğe bağlı)" : "Attach clip URLs (optional)"}</summary>
                <div className="grid" style={{ gridTemplateColumns: "100px 1fr", gap: 4, marginTop: 8 }}>
                  {CLIP_SLOTS.map((k) => [<span key={k + "l"} className="note">{k}</span>, <input key={k} className="in mono" style={{ fontSize: 11, padding: "5px 7px" }} value={slots[k] || ""} placeholder="https://…mp4" onChange={(e) => setSlots({ ...slots, [k]: e.target.value })} />])}
                </div></details>
            )}
            <div className="row"><button className="btn primary" onClick={saveMeta}>{tr ? "Kaydet" : "Save"}</button>{msg && <span className="ok" style={{ fontSize: 12.5 }}>{msg}</span>}</div>
            <div style={{ borderTop: "1px solid var(--line)", paddingTop: 12 }}>
              <div className="h2">{tr ? "Senaryoya ata" : "Assign to scenario"}</div>
              <div className="row">
                <select className="in" style={{ flex: 1 }} value={assignTo} onChange={(e) => setAssignTo(e.target.value)}>
                  <option value="">{c.kind === "figure" ? (tr ? "Senaryo seç…" : "Choose scenario…") : (tr ? "Yeni senaryoda kullan…" : "Use in a new scenario…")}</option>
                  {c.kind === "figure" ? scs.filter((s) => !c.gender || s.npc.gender === c.gender || !s.npc.gender).map((s) => <option key={s.id} value={s.id}>{L(s.title, lang)} · {s.npc.name}</option>)
                    : <option value="new">{tr ? "Stüdyoda bu karakterle sahne yaz" : "Write a scene with this character"}</option>}
                </select>
                <button className="btn" onClick={assign} disabled={!assignTo}>{tr ? "Ata" : "Assign"}</button>
              </div>
              {c.kind === "still" && <div className="note" style={{ marginTop: 6 }}>{tr ? "Portre karakterler sahnede hareket etmez; hareketi aynı cinsiyetten bir videolu figür oynar." : "Stills don't move on stage; a video figure of the same gender plays the motion."}</div>}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function AddAsset({ onDone }: { onDone: () => void }) {
  const { lang, vocab } = useApp();
  const tr = lang === "tr";
  const [a, setA] = useState({ kind: "cast", url: "", name: "", gender: "f", age: 30, env: "meeting" });
  const [ok, setOk] = useState("");
  const add = async () => {
    if (!a.url.startsWith("https://")) return;
    if (a.kind === "cast") await api.castAdd({ kind: "cast", image: a.url, name: a.name || "Yeni karakter", gender: a.gender, age: +a.age, desc: { tr: a.name, en: a.name } });
    else await api.castAdd({ kind: "place", image: a.url, env: a.env, name: { tr: a.name, en: a.name }, desc: { tr: "", en: "" } });
    setA({ ...a, url: "", name: "" }); setOk(tr ? "Eklendi." : "Added."); onDone();
  };
  return (
    <details className="adv" style={{ marginTop: 26 }}>
      <summary>{tr ? "Higgsfield'dan yeni karakter ya da mekân görseli ekle" : "Add a Higgsfield character or location image"}</summary>
      <div className="row wrap" style={{ marginTop: 10 }}>
        <select className="in" style={{ width: 130 }} value={a.kind} onChange={(e) => setA({ ...a, kind: e.target.value })}><option value="cast">{tr ? "Karakter" : "Character"}</option><option value="place">{tr ? "Mekân" : "Place"}</option></select>
        <input className="in mono" style={{ flex: 2, minWidth: 260 }} placeholder="https://d8j0ntlcm91z4.cloudfront.net/…png" value={a.url} onChange={(e) => setA({ ...a, url: e.target.value })} />
        <input className="in" style={{ width: 170 }} placeholder={tr ? "İsim" : "Name"} value={a.name} onChange={(e) => setA({ ...a, name: e.target.value })} />
        {a.kind === "cast" ? (<>
          <select className="in" style={{ width: 90 }} value={a.gender} onChange={(e) => setA({ ...a, gender: e.target.value })}><option value="f">{tr ? "Kadın" : "F"}</option><option value="m">{tr ? "Erkek" : "M"}</option></select>
          <input className="in" style={{ width: 80 }} type="number" value={a.age} onChange={(e) => setA({ ...a, age: +e.target.value })} /></>)
          : <select className="in" style={{ width: 200 }} value={a.env} onChange={(e) => setA({ ...a, env: e.target.value })}>{Object.entries(vocab?.environments || {}).map(([k, v]: any) => <option key={k} value={k}>{L(v, lang)}</option>)}</select>}
        <button className="btn" onClick={add}>{tr ? "Ekle" : "Add"}</button>{ok && <span className="ok note">{ok}</span>}
      </div>
    </details>
  );
}
