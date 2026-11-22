// Social Intelligence & Connection hub (category I + related) and Business & Negotiation hub.
// Scenes are grouped into cinematic cards (location, character, premise, difficulty, objective) that launch immediately.
// Every group can also generate a fresh scene of that kind through the real generation job (stages, real errors).
import { useEffect, useState } from "react";
import { api, type ScenarioView } from "../api";
import { useApp } from "../App";
import ApiKeyBanner from "../ui/ApiKeyBanner";
import { Composer, GenError, GenProgress, useGeneration } from "../ui/GenFlow";
import SceneCard from "../ui/SceneCard";
import { Spinner } from "../ui/common";

type Group = { key: string; tr: string; en: string; ids: string[]; env: string; cat: string; brief: string; noteTr?: string };

const SOCIAL: Group[] = [
  { key: "first", tr: "İlk tanışmalar", en: "First meetings", ids: ["I3_levent_counter", "I7_terrace_daytime", "I10_ferry", "I19_rainy_awning"], env: "street", cat: "I", brief: "A first, unplanned meeting with a woman in daily life in Istanbul." },
  { key: "daily", tr: "Gündelik hayatta", en: "Everyday life", ids: ["I13_dog_park", "I14_market", "I15_airport_gate", "I18_cooking_class", "I26_dance_class"], env: "street", cat: "I", brief: "Meeting a woman during an everyday activity (park, market, class, travel) in Istanbul." },
  { key: "cafe", tr: "Kafeler", en: "Cafés", ids: ["I1_moda_queue"], env: "restaurant", cat: "I", brief: "Setting: a café in Istanbul. A natural opening while waiting or sitting nearby." },
  { key: "book", tr: "Kitapçılar", en: "Bookshops", ids: ["I2_kadikoy_book", "I9_bookshop_shelf"], env: "public", cat: "I", brief: "Setting: a bookshop or second-hand bookseller; both reach for books in the same section." },
  { key: "culture", tr: "Kültür etkinlikleri", en: "Cultural events", ids: ["I6_gallery", "I11_museum", "I16_concert_exit"], env: "social", cat: "I", brief: "Setting: a gallery opening, concert or theatre foyer in Istanbul." },
  { key: "invite", tr: "Davet ve ikna", en: "Invitations & persuasion", ids: ["I20_maybe_to_yes", "I21_plan_pitch", "I22_bad_first_impression", "I23_group_invite", "I25_old_friend"], env: "restaurant", cat: "I",
    brief: "Making a compelling, pressure-free invitation: turning a vague 'maybe' into a concrete plan she freely chooses, adapting the plan to her concerns, or recovering from a bad first impression." },
  { key: "network", tr: "Profesyonel networking", en: "Professional networking", ids: ["H1_networking"], env: "networking", cat: "H", brief: "Setting: a professional networking event; first impression with a senior person." },
  { key: "group", tr: "Grup sohbetleri", en: "Group conversations", ids: ["I4_party", "I8_birthday_dinner", "I17_wedding"], env: "social", cat: "I", brief: "Setting: a dinner or party with friends; she is part of a group conversation." },
  { key: "date", tr: "İlk buluşmalar", en: "First dates", ids: ["I5_first_date"], env: "restaurant", cat: "I", brief: "Setting: a first date that needs to be kept alive naturally." },
  { key: "signals", tr: "Sinyal okuma (zor)", en: "Reading signals (hard)", ids: ["I12_gym", "I24_has_boyfriend", "I2_kadikoy_book", "I5_first_date"], env: "public", cat: "I", brief: "A meeting where her signals are mixed; she may or may not be open. The skill is reading clusters of signals and either deepening or leaving gracefully." },
  { key: "hard", tr: "Zor konuşmalar", en: "Difficult conversations", ids: ["D1_yesbut", "B1_credit", "A1_neighbor"], env: "workplace", cat: "D", brief: "A difficult conversation that needs calm boundaries and listening." },
];
const BUSINESS: Group[] = [
  { key: "nego", tr: "Pazarlık", en: "Negotiation", ids: ["C1_fee", "G1_block"], env: "negotiation", cat: "C", brief: "A hard commercial negotiation with a sceptical, experienced counterparty." },
  { key: "inst", tr: "Kurumsal görüşmeler", en: "Institutional meetings", ids: ["H1_networking"], env: "boardroom", cat: "G", brief: "An investment bank or hedge fund meeting; information asymmetry and credibility matter." },
  { key: "work", tr: "İş yerinde", en: "At work", ids: ["B1_credit", "D1_yesbut"], env: "workplace", cat: "B", brief: "Disagreeing with a senior colleague without damaging the relationship." },
  { key: "pressure", tr: "Baskı ve manipülasyon", en: "Pressure & manipulation", ids: ["E1_pretext"], env: "decision_room", cat: "E", brief: "Someone uses urgency and authority to extract information or a commitment." },
];

export type HubKind = "connection" | "business";

export default function Dating({ kind = "connection" }: { kind?: HubKind }) {
  const isBiz = kind === "business";
  const GROUPS = isBiz ? BUSINESS : SOCIAL;
  const { lang, setSession, go } = useApp();
  const tr = lang === "tr";
  const [data, setData] = useState<{ seeds: ScenarioView[]; generated: ScenarioView[] } | null>(null);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [diff, setDiff] = useState(3);
  const [only, setOnly] = useState<string>("");
  const gen = useGeneration();
  useEffect(() => { api.scenarios(lang).then(setData).catch((e) => setErr(e.message)); }, [lang]);

  const start = async (id: string) => {
    setBusy(id); setErr("");
    try { const s = await api.start(id, lang); setSession(s); go("sim"); } catch (e: any) { setErr(e.message); } finally { setBusy(""); }
  };
  const generateFor = (g: Group) => gen.run({ mode: "generate", lang, category: g.cat, environment: g.env, difficulty: diff, brief: g.brief });

  const all = [...(data?.generated || []), ...(data?.seeds || [])];
  const byId = Object.fromEntries(all.map((s) => [s.id, s]));
  const mine = (data?.generated || []).filter((s) => (isBiz ? ["C", "G", "B", "E"] : ["I"]).includes(s.category)).slice(0, 6);
  const shown = GROUPS.filter((g) => !only || g.key === only);

  return (
    <div className="page wide">
      <div className="eyebrow">{isBiz ? (tr ? "Deneyim" : "Experience") : (tr ? "Deneyim" : "Experience")}</div>
      <h1 className="h1">{isBiz ? (tr ? "İş & Pazarlık" : "Business & Negotiation") : (tr ? "Sosyal Zekâ & Tanışma" : "Social Intelligence & Connection")}</h1>
      <p className="lead" style={{ maxWidth: 820 }}>{isBiz
        ? (tr ? "Yatırım bankası, broker ve fon görüşmeleri, zor karşı taraflar. BATNA, çıpalama, inandırıcı taahhüt ve taviz yönetimi; kısa vadeli taktik kazancın uzun vadeli itibar maliyeti analizde görünür." : "Investment bank, broker and fund conversations; BATNA, anchoring, credible commitment and concession management.")
        : (tr ? "Gerçek figürlerle canlandırılan tanışma sahneleri. Karşındaki kişinin gizli bir ruh hâli ve gerçek bir ilgi düzeyi var; beden dilinden okursun. Kazanmak = gönüllü bir 'evet' ya da ilgi yoksa zarif bir çıkış. Israr, kapalı sinyalleri görmezden gelmek ve hazır replikler kaybettirir."
          : "Meeting scenes played by real figures. She has a hidden mood and a real level of interest you read from body language. Winning = a voluntary yes, or a graceful exit if she isn't interested.")}</p>
      <ApiKeyBanner compact />
      {err && <div className="err" style={{ margin: "10px 0" }}>{err}</div>}
      {(gen.busy || gen.job) && !gen.fail && <GenProgress job={gen.job} starting={gen.starting} mode="generate" />}
      {gen.fail && <GenError fail={gen.fail} busy={gen.busy} onRetry={gen.retry} onOffline={gen.offline} />}

      <div className="hub-bar">
        <div className="row wrap" style={{ gap: 6 }} role="tablist">
          <button className={`chip ${!only ? "on" : ""}`} onClick={() => setOnly("")}>{tr ? "Tümü" : "All"}</button>
          {GROUPS.map((g) => <button key={g.key} className={`chip ${only === g.key ? "on" : ""}`} onClick={() => setOnly(g.key)}>{tr ? g.tr : g.en}</button>)}
        </div>
        <div className="row" style={{ gap: 6 }}><span className="note">{tr ? "Üretim zorluğu" : "Generation difficulty"}</span>
          {[1, 2, 3, 4, 5].map((d) => <button key={d} className={`chip ${diff === d ? "on" : ""}`} onClick={() => setDiff(d)} aria-pressed={diff === d}>{d}</button>)}</div>
      </div>

      {!data ? <Spinner /> : <>
        {mine.length > 0 && !only && <section className="hub-group">
          <div className="hub-head"><h2 className="h3">{tr ? "Senin ürettiklerin" : "Your generated scenes"}</h2></div>
          <div className="scene-grid">{mine.map((s) => <SceneCard key={s.id} s={s} onStart={start} busy={busy === s.id} />)}</div>
        </section>}
        {shown.map((g) => {
          const items = g.ids.map((id) => byId[id]).filter(Boolean) as ScenarioView[];
          return (
            <section key={g.key} className="hub-group">
              <div className="hub-head">
                <h2 className="h3">{tr ? g.tr : g.en}</h2>
                <button className="btn sm" onClick={() => generateFor(g)} disabled={gen.busy} title={tr ? "Bu türde yeni bir sahne üret ve oyna" : "Generate a new scene of this kind and play it"}>
                  {gen.busy ? <Spinner /> : "+"} {tr ? "Bu türde yeni sahne" : "New scene of this kind"}</button>
              </div>
              <div className="scene-grid">
                {items.map((s) => <SceneCard key={s.id} s={s} onStart={start} busy={busy === s.id} />)}
                {!items.length && <div className="note">{tr ? "Bu grupta hazır sahne yok; yukarıdaki düğmeyle üretebilirsin." : "No ready scene; generate one above."}</div>}
              </div>
            </section>
          );
        })}
      </>}

      <section className="hub-group">
        <div className="hub-head"><h2 className="h3">{tr ? "Kendi sahneni yaz" : "Write your own scene"}</h2></div>
        <Composer category={isBiz ? undefined : "I"} placeholder={isBiz ? (tr ? "Örn: Bir yatırım bankasında zor bir pazarlık. Karşı taraf zeki, şüpheci ve deneyimli." : "e.g. A difficult negotiation at an investment bank.")
          : (tr ? "Örn: Nişantaşı'nda bir kitapçıda aynı kitaba uzanıyoruz, o biraz aceleli." : "e.g. In a bookshop we reach for the same book; she's in a hurry.")} />
      </section>
    </div>
  );
}
