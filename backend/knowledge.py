"""Unified knowledge graph.

Seed layer: curated concepts written for this app (paraphrased, never copied), each with book/chapter
references that resolve against the ingested chapters, an evidence-type label and defensive use.
Deep layer: `extract_all()` runs Claude over every ingested chapter (book text only) and stores every
principle/technique/finding/countermeasure it finds, so nothing in a book is skipped.
"""
import json
import threading

import db
import llm
import retrieval
from vocab import BIASES, BOOK_KEYS, BOOK_NAMES, TACTICS

EVIDENCE_LABELS = {
    "historical_strategy": {"tr": "Tarihsel strateji", "en": "Historical strategy"},
    "theoretical_framework": {"tr": "Kuramsal çerçeve", "en": "Theoretical framework"},
    "empirical_findings": {"tr": "Deneysel bulgu", "en": "Empirical finding"},
    "practitioner_technique": {"tr": "Uygulayıcı tekniği", "en": "Practitioner technique"},
    "speculative_interpretation": {"tr": "Spekülatif yorum", "en": "Speculative interpretation"},
    "narrative_fiction": {"tr": "Kurgu (roman)", "en": "Narrative fiction"},
    "external_framework": {"tr": "Kitaplar dışı çerçeve", "en": "External framework (not in the uploaded books)"},
}

EVIDENCE_NOTES = {
    "PI": {"tr": "Ariely'nin bu kitaptan sonraki bir makalesi (2012, PNAS, dürüstlük beyanı) 2021'de veri sorunları nedeniyle geri çekildi. Bu kitaptaki deneyler doğrudan o makale değil; yine de tekil bulguları replikasyon literatürüyle kontrol et.",
           "en": "A later Ariely paper (2012 PNAS honesty-pledge study) was retracted in 2021 over fabricated data. The experiments in this book are not that paper, but check individual findings against replication evidence.",
           "sources": ["https://retractionwatch.com/2021/09/14/highly-criticized-paper-on-dishonesty-retracted",
                       "https://pmc.ncbi.nlm.nih.gov/articles/PMC8463784"]},
    "SE": {"tr": "Kitabın NLP bölümü bilimsel olarak zayıf desteklenen bir alana dayanır (sistematik derlemeler sağlam etki kanıtı bulamamıştır).",
           "en": "The book's NLP section draws on a field with weak empirical support (systematic reviews find little robust evidence).",
           "sources": ["https://pmc.ncbi.nlm.nih.gov/articles/PMC3481516"]},
    "AS": {"tr": "Greene tarihsel anekdotları yorumlar; iddialar deneysel değil, yorumsal niteliktedir. Uygulamada savunma (tanıma) amaçlı kullan.",
           "en": "Greene interprets historical anecdotes; claims are interpretive, not experimental. Use defensively (recognition)."},
    "AD": {"tr": "Bu bir roman: kavram kaynağı değil, kurgusal vaka malzemesi.", "en": "This is a novel: fictional case material, not a source of tested concepts."},
}


def C(id, ev, refs, en, tr, kw=(), links=()):
    return {"id": id, "evidence": ev, "refs": list(refs), "keywords": list(kw), "links": list(links),
            "en": {"name": en[0], "summary": en[1], "use": en[2]}, "tr": {"name": tr[0], "summary": tr[1], "use": tr[2]}}


SEED = [
# --- Art of War
C("aw_five_factors", "historical_strategy", [("AW", "Laying Plans")],
  ("Five constant factors", "Assess any contest by moral law (alignment), heaven (timing/conditions), earth (terrain), command and method/discipline before acting.", "Run a five-factor check before a negotiation or confrontation."),
  ("Beş sabit etken", "Her mücadeleyi harekete geçmeden önce ahlaki birlik, zaman/koşullar, arazi, komuta ve yöntem/disiplin üzerinden değerlendir.", "Pazarlık ya da yüzleşme öncesi beş etken kontrolü yap."), ["plans", "assessment"], ["aw_know_enemy"]),
C("aw_deception", "historical_strategy", [("AW", "Laying Plans")],
  ("All warfare is based on deception", "Appear weak when strong, near when far; the adversary's picture of you is a battlefield.", "Assume counterparts may manage your perception; test appearances."),
  ("Tüm savaş aldatmaya dayanır", "Güçlüyken zayıf, uzaktayken yakın görün; rakibin senin hakkındaki resmi bir savaş alanıdır.", "Karşı tarafın algını yönetebileceğini varsay; görüntüyü test et."), ["deception", "appear"], ["aw_know_enemy", "se_pretexting"]),
C("aw_win_without_fighting", "historical_strategy", [("AW", "Attack by Strategem")],
  ("Winning without fighting", "The highest skill is to break resistance without battle — by strategy, alliances and positioning rather than head-on clash.", "Prefer outcomes that leave the other side intact and cooperative."),
  ("Savaşmadan kazanmak", "En yüksek beceri, direnişi çatışmadan kırmaktır: doğrudan çatışma yerine strateji, ittifak ve konumlanma.", "Karşı tarafı ayakta ve işbirliğine açık bırakan sonuçları tercih et."), ["stratagem", "without fighting"], ["vj_face_saving"]),
C("aw_know_enemy", "historical_strategy", [("AW", "Attack by Strategem"), ("AW", "The Use of Spies")],
  ("Know the other side and yourself", "Outcomes follow from relative knowledge; ignorance of either side multiplies risk. Foreknowledge comes from people and information, not guesses.", "Map incentives, constraints and your own reservation point before you speak."),
  ("Karşı tarafı ve kendini tanı", "Sonuç göreli bilgiden doğar; iki taraftan birini bilmemek riski katlar. Öngörü tahminden değil, insanlardan ve bilgiden gelir.", "Konuşmadan önce teşvikleri, kısıtları ve kendi çekilme noktanı haritala."), ["know", "spies", "information"], ["nego_batna", "se_elicitation"]),
C("aw_invincible_first", "historical_strategy", [("AW", "Tactical Disposiitons")],
  ("Make yourself invulnerable first", "Securing against defeat lies in your own hands; the opportunity to win is supplied by the other side's errors.", "Fix your own weak points (information leaks, deadlines) before looking for leverage."),
  ("Önce kendini yenilmez kıl", "Yenilgiye karşı güvence senin elindedir; kazanma fırsatını ise rakibin hataları sağlar.", "Kaldıraç aramadan önce kendi zaaflarını (bilgi sızıntısı, son tarih) kapat."), ["invincible", "dispositions"], ["aw_know_enemy"]),
C("aw_energy_timing", "historical_strategy", [("AW", "Energy")],
  ("Direct and indirect force; timing", "Combine the expected (direct) with the unexpected (indirect); energy is released at the right moment like a drawn crossbow.", "Hold your strongest argument until it can decide the moment."),
  ("Doğrudan/dolaylı güç ve zamanlama", "Beklenen (doğrudan) ile beklenmeyeni (dolaylı) birleştir; enerji gerilmiş yay gibi doğru anda bırakılır.", "En güçlü argümanını belirleyici an gelene kadar sakla."), ["energy", "indirect", "momentum"], ["aw_weak_strong"]),
C("aw_weak_strong", "historical_strategy", [("AW", "Weak Points and Strong")],
  ("Weak points and strong", "Be where the other side is unprepared; impose your timing rather than reacting to theirs.", "Don't fight on the counterpart's chosen ground (their deadline, their frame)."),
  ("Zayıf ve güçlü noktalar", "Karşı tarafın hazırlıksız olduğu yerde ol; onların zamanlamasına tepki verme, kendi zamanlamanı dayat.", "Karşı tarafın seçtiği zeminde (son tarihi, çerçevesi) savaşma."), ["weak", "strong", "initiative"], ["aw_energy_timing", "tac_false_deadline"]),
C("aw_variations", "historical_strategy", [("AW", "Variations in Tactics")],
  ("Five dangerous faults of a leader", "Recklessness, cowardice, a hasty temper, a delicate sense of honour and over-solicitude can all be exploited.", "Notice which of your own faults the counterpart is provoking."),
  ("Liderin beş tehlikeli kusuru", "Pervasızlık, korkaklık, çabuk öfkelenme, aşırı onur hassasiyeti ve aşırı kaygı istismar edilebilir.", "Karşı tarafın senin hangi kusurunu kışkırttığını fark et."), ["faults", "temper", "honour"], ["vj_five_step", "pi_arousal"]),
C("aw_terrain_retreat", "historical_strategy", [("AW", "Terrain"), ("AW", "The Nine Situations")],
  ("Read the terrain; withdrawal is a valid move", "Some ground favours neither side; retreating from bad ground is not defeat.", "In unsafe confrontations, choosing distance is strategy, not weakness."),
  ("Araziyi oku; geri çekilmek geçerli hamledir", "Bazı zeminler kimseye yaramaz; kötü zeminden çekilmek yenilgi değildir.", "Güvensiz yüzleşmede mesafe seçmek zayıflık değil strateji."), ["terrain", "retreat", "ground"], ["safety_withdrawal"]),
C("aw_spies", "historical_strategy", [("AW", "The Use of Spies")],
  ("Five kinds of spies", "Local, inward, converted, doomed and surviving spies; information networks decide outcomes before the clash.", "Ask who in the room has information you lack — and who is feeding you."),
  ("Beş tür casus", "Yerel, içeriden, devşirilmiş, gözden çıkarılan ve geri dönen casus; bilgi ağları sonucu çatışmadan önce belirler.", "Odada senden fazla bilgisi olan kim, sana kim bilgi taşıyor — sor."), ["spies", "intelligence"], ["aw_know_enemy"]),
# --- The Prince
C("pr_feared_loved", "historical_strategy", [("PR", "Concerning Cruelty And Clemency")],
  ("Better feared than loved? — but never hated", "If one cannot be both, being feared is safer than loved, provided one avoids hatred (property and dignity of others untouched).", "Firmness earns respect; contempt for people's dignity turns it into hatred."),
  ("Sevilmek mi korkulmak mı? — ama asla nefret edilmemek", "İkisi birden olmuyorsa korkulmak daha güvenlidir, yeter ki nefret uyandırılmasın (başkalarının malı ve onuru korunur).", "Kararlılık saygı getirir; insanların onurunu hiçe saymak onu nefrete çevirir."), ["feared", "loved", "hatred"], ["pr_hatred_avoid"]),
C("pr_fox_lion", "historical_strategy", [("PR", "Concerning The Way In Which Princes Should Keep Faith")],
  ("The fox and the lion", "A ruler needs the fox to recognise traps and the lion to frighten wolves; Machiavelli argues promises are kept when interest allows.", "Expect counterparts to keep commitments only while incentives hold; build enforceable terms."),
  ("Tilki ve aslan", "Yöneticiye tuzakları tanımak için tilki, kurtları korkutmak için aslan gerekir; Machiavelli sözün çıkar el verdikçe tutulduğunu savunur.", "Karşı tarafın sözünü teşvikler sürdükçe tutacağını varsay; uygulanabilir şartlar kur."), ["fox", "lion", "faith", "promises"], ["nego_credible_commitment"]),
C("pr_hatred_avoid", "historical_strategy", [("PR", "That One Should Avoid Being Despised And Hated")],
  ("Avoid contempt and hatred", "Being seen as changeable, frivolous or irresolute invites contempt; respected resolve protects against conspiracies.", "Be consistent; inconsistency invites testing."),
  ("Hor görülmekten ve nefretten kaçın", "Dönek, hafif ya da kararsız görünmek hor görülmeyi davet eder; saygın kararlılık komplolara karşı korur.", "Tutarlı ol; tutarsızlık sınanmayı davet eder."), ["despised", "hated", "resolute"], ["pr_feared_loved"]),
C("pr_flatterers", "historical_strategy", [("PR", "How Flatterers Should Be Avoided")],
  ("Guarding against flatterers", "Choose wise advisers, invite candour only when you ask, and decide yourself.", "Separate compliments from decisions."),
  ("Dalkavuklardan korunmak", "Bilge danışmanlar seç, açık sözlülüğü sen istediğinde davet et, kararı kendin ver.", "İltifatı karardan ayır."), ["flatterers", "advisers"], ["tac_flattery"]),
C("pr_fortune", "historical_strategy", [("PR", "What Fortune Can Effect In Human Affairs")],
  ("Fortune and virtù", "Fortune governs perhaps half of our actions; preparation (dykes before the flood) and adaptability govern the rest.", "Plan for the variance you can't control."),
  ("Talih ve virtù", "Talih eylemlerimizin belki yarısını yönetir; geri kalanını hazırlık (selden önce set) ve uyum sağlar.", "Kontrol edemediğin varyans için plan yap."), ["fortune", "virtue", "adapt"], []),
C("pr_liberality", "historical_strategy", [("PR", "Concerning Liberality And Meanness")],
  ("Liberality and meanness", "Generosity used to gain a reputation can exhaust resources and later force harshness.", "Don't set concession precedents you can't sustain."),
  ("Cömertlik ve cimrilik", "Ün kazanmak için kullanılan cömertlik kaynakları tüketip sonra sertliğe zorlayabilir.", "Sürdüremeyeceğin taviz emsalleri koyma."), ["liberality", "generosity"], ["nego_concession_pattern"]),
# --- Games People Play
C("gpp_ego_states", "theoretical_framework", [("GPP", "Structural Analysis")],
  ("Parent, Adult, Child ego states", "Berne models behaviour as shifting between Parent (taught), Adult (data-processing) and Child (felt) states.", "Answer from Adult when someone tries to hook your Parent or Child."),
  ("Ebeveyn, Yetişkin, Çocuk ego durumları", "Berne davranışı Ebeveyn (öğretilmiş), Yetişkin (veri işleyen) ve Çocuk (hissedilen) durumlar arasında geçiş olarak modeller.", "Biri Ebeveyn ya da Çocuğunu yakalamaya çalıştığında Yetişkin'den cevap ver."), ["ego state", "parent", "adult", "child"], ["gpp_transactions"]),
C("gpp_transactions", "theoretical_framework", [("GPP", "Transactional Analysis")],
  ("Complementary and crossed transactions", "Communication flows smoothly while transactions are complementary; a crossed transaction breaks it — sometimes usefully.", "Deliberately cross a manipulative transaction by replying Adult-to-Adult."),
  ("Tamamlayıcı ve çapraz işlemler", "İşlemler tamamlayıcı oldukça iletişim akar; çapraz işlem onu keser — bazen faydalı biçimde.", "Manipülatif bir işlemi Yetişkin'den Yetişkin'e cevapla bilinçli olarak çaprazla."), ["transaction", "crossed"], ["gpp_ego_states", "gpp_games_def"]),
C("gpp_games_def", "theoretical_framework", [("GPP", "5 Games")],
  ("What a 'game' is", "A recurring set of transactions with an ulterior motive leading to a predictable payoff — a con plus a gimmick.", "Spot the repetition and the hidden payoff; refuse your scripted role."),
  ("'Oyun' nedir", "Gizli bir amaçla öngörülebilir bir kazanca giden tekrarlayan işlemler dizisi.", "Tekrarı ve gizli kazancı yakala; senaryodaki rolünü reddet."), ["game", "ulterior", "payoff"], ["gpp_yes_but", "gpp_kick_me"]),
C("gpp_yes_but", "theoretical_framework", [("GPP", "Why Don’t You – Yes But")],
  ("Why Don't You — Yes But", "One person presents a problem, others offer solutions, each is rejected with 'yes, but'; the payoff is proving no one can help.", "Stop supplying solutions; ask what they intend to do."),
  ("Neden Şunu Yapmıyorsun — Evet Ama", "Biri sorun sunar, diğerleri çözüm önerir, her biri 'evet ama' ile reddedilir; kazanç kimsenin yardım edemeyeceğini kanıtlamaktır.", "Çözüm üretmeyi bırak; ne yapmayı düşündüğünü sor."), ["yes but", "why don't you"], ["tac_game_yes_but"]),
C("gpp_kick_me", "theoretical_framework", [("GPP", "Kick Me")],
  ("Kick Me", "A player provokes rejection or punishment, then laments 'why does this always happen to me'.", "Describe behaviour neutrally; don't take the punisher role."),
  ("Tekmele Beni", "Oyuncu reddedilmeyi ya da cezayı kışkırtır, sonra 'hep neden bana oluyor' diye yakınır.", "Davranışı nötr tarif et; cezalandırıcı rolüne girme."), ["kick me"], []),
C("gpp_nigysob", "theoretical_framework", [("GPP", "Now I’ve Got You")],
  ("Now I've Got You", "A player waits for a small error to justify disproportionate anger.", "Own small errors fast and calmly; don't defend into the trap."),
  ("Yakaladım Seni", "Oyuncu orantısız öfkeyi haklı göstermek için küçük bir hata bekler.", "Küçük hatayı hızlı ve sakin kabul et; tuzağa savunmayla girme."), ["got you"], []),
C("gpp_look_how_hard", "theoretical_framework", [("GPP", "Look How Hard I’ve Tried")],
  ("Look How Hard I've Tried", "A player demonstrates effort to escape responsibility for the result and to induce guilt.", "Acknowledge effort, keep the focus on outcomes."),
  ("Bak Ne Kadar Uğraştım", "Oyuncu sonucun sorumluluğundan kaçmak ve suçluluk uyandırmak için çabasını sergiler.", "Çabayı kabul et, odağı sonuçta tut."), ["tried", "guilt"], ["tac_guilt_trip"]),
C("gpp_autonomy", "theoretical_framework", [("GPP", "Autonomy")],
  ("Autonomy: awareness, spontaneity, intimacy", "Berne's alternative to games: seeing clearly, choosing freely and relating honestly.", "Measure success by choices made from awareness, not by 'winning' the game."),
  ("Özerklik: farkındalık, kendiliğindenlik, yakınlık", "Berne'ün oyunlara alternatifi: açık görmek, özgürce seçmek, dürüst ilişki kurmak.", "Başarıyı oyunu 'kazanmakla' değil, farkındalıkla yapılan seçimlerle ölç."), ["autonomy", "awareness", "intimacy"], ["gpp_games_def"]),
# --- Verbal Judo
C("vj_empathy_absorption", "practitioner_technique", [("VJ", "Taking Crap with Dignity"), ("VJ", "The Nice, the Difficult")],
  ("Empathy and deflection (strip phrases)", "See through the other person's eyes; short calm deflectors absorb insults so you respond rather than react.", "Use a short acknowledgement, then redirect to the issue."),
  ("Empati ve saptırma ('strip phrase')", "Karşındakinin gözünden bak; kısa, sakin saptırıcı cümleler hakareti emer, böylece tepki değil yanıt verirsin.", "Kısa bir kabulle başla, sonra konuya yönlendir."), ["empathy", "deflector", "strip phrase"], ["vj_leaps"]),
C("vj_leaps", "practitioner_technique", [("VJ", "Take the Giant LEAPS"), ("VJ", "Applying LEAPS")],
  ("LEAPS", "Listen, Empathize, Ask, Paraphrase, Summarize — a sequence for calming and understanding difficult people.", "Paraphrase before you argue; it lowers heat and surfaces the real need."),
  ("LEAPS", "Dinle, Empati kur, Sor, Kendi sözlerinle tekrar et, Özetle — zor insanları sakinleştirme ve anlama dizisi.", "Tartışmadan önce yeniden ifade et; ısıyı düşürür, gerçek ihtiyacı ortaya çıkarır."), ["listen", "paraphrase", "summarize"], ["vj_empathy_absorption"]),
C("vj_five_step", "practitioner_technique", [("VJ", "The Five-Step Hard Style")],
  ("Five-Step Hard Style", "Ask; set context (explain why); present options in the other's interest; confirm; act.", "When a boundary must hold, move through the steps instead of escalating."),
  ("Beş Adımlı Sert Stil", "Sor; bağlamı kur (nedenini anlat); karşı tarafın çıkarına seçenekler sun; teyit et; harekete geç.", "Sınırın korunması gerektiğinde tırmandırmak yerine adımları izle."), ["ask", "context", "options", "confirm", "act"], ["vj_leaps"]),
C("vj_never_say", "practitioner_technique", [("VJ", "Eleven Things Never to Say")],
  ("Phrases that inflame", "Certain stock phrases trigger resistance by disrespecting or commanding; Thompson lists them with alternatives.", "Audit your own trigger phrases under stress."),
  ("Alevlendiren ifadeler", "Bazı kalıp cümleler küçümseyerek ya da emrederek direnci tetikler; Thompson bunları alternatifleriyle sıralar.", "Stres altında kendi tetikleyici cümlelerini denetle."), ["never say"], ["vj_empathy_absorption"]),
C("vj_judo_vs_karate", "practitioner_technique", [("VJ", "Verbal Judo Versus Verbal Karate")],
  ("Verbal judo vs verbal karate", "Use the other person's energy to redirect, instead of striking back with words.", "Redirect force toward a shared goal rather than trading blows."),
  ("Sözlü judo ve sözlü karate", "Kelimelerle karşılık vurmak yerine karşı tarafın enerjisini yönlendir.", "Gücü karşılık vermek yerine ortak hedefe yönlendir."), ["judo", "karate", "redirect"], []),
C("vj_representation", "practitioner_technique", [("VJ", "Representation"), ("VJ", "Translation"), ("VJ", "Mediation")],
  ("Representation, translation, mediation", "Represent yourself professionally, translate your goals into the other's language and mediate by presenting options.", "Translate your ask into their incentives."),
  ("Temsil, çeviri, arabuluculuk", "Kendini profesyonel temsil et, hedefini karşı tarafın diline çevir, seçenek sunarak arabuluculuk yap.", "Talebini onların teşviklerine çevir."), ["representation", "translation", "mediation"], ["vj_five_step"]),
C("vj_face_saving", "practitioner_technique", [("VJ", "You Can Punish Without Drawing Blood"), ("VJ", "Persuasion for Fun and Profit")],
  ("Correct without humiliating", "Hold people accountable while preserving dignity; humiliation creates enemies who wait.", "Offer a face-saving path to the outcome you need."),
  ("Aşağılamadan düzelt", "İnsanları onurlarını koruyarak hesap verebilir kıl; aşağılama bekleyen düşmanlar yaratır.", "İstediğin sonuca yüz kurtarıcı bir yol sun."), ["dignity", "face", "punish"], ["pr_hatred_avoid", "aw_win_without_fighting"]),
C("vj_misunderstood_motivator", "practitioner_technique", [("VJ", "The Misunderstood Motivator")],
  ("Motivating the difficult", "Persuasion generates voluntary compliance; people move when they see their own interest in the option.", "Frame the next step as their choice and benefit."),
  ("Zorları motive etmek", "İkna gönüllü uyum üretir; insanlar seçenekte kendi çıkarlarını gördüklerinde hareket eder.", "Sonraki adımı onların seçimi ve faydası olarak çerçevele."), ["motivate", "voluntary compliance"], ["vj_five_step"]),
# --- Predictably Irrational
C("pi_relativity", "empirical_findings", [("PI", "The Truth about Relativity")],
  ("Relativity and decoys", "We judge options relative to nearby alternatives; an inferior decoy can make a target option look better.", "Ask what comparison set you are being shown — and add your own."),
  ("Görecelik ve yem seçenekler", "Seçenekleri yakın alternatiflere göre yargılarız; daha kötü bir yem, hedef seçeneği daha iyi gösterebilir.", "Sana hangi kıyas kümesinin gösterildiğini sor — ve kendininkini ekle."), ["relativity", "decoy", "comparison"], ["pi_anchoring"]),
C("pi_anchoring", "empirical_findings", [("PI", "The Fallacy of Supply and Demand")],
  ("Anchoring and arbitrary coherence", "Initial arbitrary numbers shape later valuations, and people stay coherent with their first anchor.", "Anchor first with a reasoned number, or explicitly reject theirs."),
  ("Çıpalama ve keyfi tutarlılık", "İlk keyfi rakamlar sonraki değerlemeleri şekillendirir; insanlar ilk çıpalarıyla tutarlı kalır.", "Gerekçeli bir rakamla önce sen çıpala ya da onlarınkini açıkça reddet."), ["anchor", "arbitrary coherence"], ["tac_extreme_anchor", "nego_batna"]),
C("pi_zero_cost", "empirical_findings", [("PI", "The Cost of Zero Cost")],
  ("The zero-price effect", "'Free' distorts choice disproportionately versus a small positive price.", "Price 'free' extras explicitly in deals."),
  ("Sıfır fiyat etkisi", "'Bedava', küçük pozitif bir fiyata kıyasla seçimi orantısız biçimde çarpıtır.", "Anlaşmalardaki 'bedava' ekleri açıkça fiyatla."), ["free", "zero"], []),
C("pi_social_norms", "empirical_findings", [("PI", "The Cost of Social Norms"), ("PI", "The Power of a Free Cookie")],
  ("Social norms vs market norms", "Introducing money into a social relationship can switch people to market norms and erode goodwill.", "Decide deliberately which norm a request lives in."),
  ("Sosyal normlar ve piyasa normları", "Sosyal bir ilişkiye para sokmak insanları piyasa normlarına geçirip iyi niyeti aşındırabilir.", "Bir talebin hangi normda yaşadığına bilinçli karar ver."), ["social norms", "market norms"], []),
C("pi_arousal", "empirical_findings", [("PI", "The Influence of Arousal")],
  ("Hot states", "People predict their behaviour poorly while calm for situations when they will be emotionally aroused.", "Pre-commit to rules before heated encounters; don't decide hot."),
  ("Sıcak durumlar", "İnsanlar sakinken, duygusal olarak uyarılmış olacakları anlardaki davranışlarını kötü tahmin eder.", "Gergin karşılaşmalardan önce kurallara bağlan; sıcakken karar verme."), ["arousal", "emotion", "hot"], ["aw_variations"]),
C("pi_procrastination", "empirical_findings", [("PI", "The Problem of Procrastination")],
  ("Procrastination and self-control", "People often benefit from externally or self-imposed deadlines.", "Agree concrete, small deadlines rather than vague promises."),
  ("Erteleme ve öz-denetim", "İnsanlar çoğu zaman dışarıdan ya da kendi koydukları son tarihlerden fayda görür.", "Belirsiz söz yerine somut, küçük son tarihlerde anlaş."), ["deadline", "procrastination"], ["gpp_yes_but"]),
C("pi_ownership", "empirical_findings", [("PI", "The High Price of Ownership")],
  ("The endowment effect", "Owners value what they have more than buyers do; they focus on what they will lose.", "Expect sellers to overvalue — and yourself when you 'own' a position."),
  ("Sahiplik etkisi", "Sahipler sahip olduklarına alıcılardan fazla değer biçer; kaybedeceklerine odaklanırlar.", "Satıcının fazla değer biçeceğini — ve bir pozisyona 'sahip' olduğunda senin de — bekle."), ["ownership", "endowment"], []),
C("pi_doors_open", "empirical_findings", [("PI", "Keeping Doors Open")],
  ("Keeping doors open", "People pay costs to keep options alive even when those options are not worth it.", "Counter fake scarcity by asking what closing the door actually costs."),
  ("Kapıları açık tutmak", "İnsanlar değmediği hâlde seçenekleri canlı tutmak için bedel öder.", "Sahte kıtlığa karşı kapı kapanırsa gerçekte neye mal olacağını sor."), ["options", "doors", "scarcity"], ["tac_false_deadline"]),
C("pi_expectations", "empirical_findings", [("PI", "The Effect of Expectations"), ("PI", "The Power of Price")],
  ("Expectations and price shape experience", "What we expect — including from price — changes how we experience things.", "Separate the label from the substance in an offer."),
  ("Beklenti ve fiyat deneyimi şekillendirir", "Beklediğimiz şey — fiyattan gelen beklenti dahil — deneyimimizi değiştirir.", "Teklifte etiketi özden ayır."), ["expectations", "placebo", "price"], []),
C("pi_distrust", "empirical_findings", [("PI", "The Cycle of Distrust")],
  ("The cycle of distrust", "Once trust is abused, people discount even honest messages.", "Protect long-term credibility; it is an asset that is slow to rebuild."),
  ("Güvensizlik döngüsü", "Güven bir kez kötüye kullanılınca insanlar dürüst mesajları da iskontolar.", "Uzun vadeli güvenilirliği koru; yeniden inşası yavaş bir varlıktır."), ["trust", "distrust"], []),
C("pi_honesty", "empirical_findings", [("PI", "The Context of Our Character")],
  ("Context and honesty", "Ariely reports that small contextual cues (reminders of ethics, distance from cash) shift dishonest behaviour.", "Design contexts that make honesty the easy path."),
  ("Bağlam ve dürüstlük", "Ariely, küçük bağlamsal ipuçlarının (etik hatırlatıcılar, nakitten uzaklık) sahtekârlığı değiştirdiğini aktarır.", "Dürüstlüğü kolay yol yapan bağlamlar tasarla."), ["honesty", "cheating"], []),
# --- Nudge
C("nu_humans_econs", "empirical_findings", [("NU", "Biases and Blunders")],
  ("Humans, not Econs", "Real decision makers use heuristics — anchoring, availability, representativeness — and show optimism, loss aversion, status-quo bias and framing effects.", "Assume your counterpart (and you) are Humans."),
  ("Econ değil, insan", "Gerçek karar vericiler sezgisel kısayollar kullanır ve iyimserlik, kayıptan kaçınma, statüko ve çerçeveleme etkileri gösterir.", "Karşındakinin (ve senin) 'insan' olduğunu varsay."), ["heuristics", "availability", "framing", "loss aversion"], ["pi_anchoring"]),
C("nu_temptation", "empirical_findings", [("NU", "Resisting Temptation")],
  ("Temptation and mindless choosing", "Hot-cold empathy gaps and mindless defaults drive many choices.", "Pre-commit and simplify when you'll be tempted."),
  ("Ayartma ve düşünmeden seçim", "Sıcak-soğuk empati açıkları ve düşünmeden kabul edilen varsayılanlar birçok seçimi yönlendirir.", "Ayartılacağın anlar için önceden bağlan ve sadeleştir."), ["temptation", "self-control"], ["pi_arousal"]),
C("nu_herd", "empirical_findings", [("NU", "Following the Herd")],
  ("Social influence", "Information and peer pressure make people conform, even to arbitrary group judgements.", "Ask for the actual data behind 'everyone is doing it'."),
  ("Sosyal etki", "Bilgi ve akran baskısı insanları keyfi grup yargılarına bile uydurur.", "'Herkes yapıyor'un arkasındaki gerçek veriyi iste."), ["herd", "conformity", "social proof"], ["tac_social_proof_claim"]),
C("nu_choice_architecture", "empirical_findings", [("NU", "Choice Architecture")],
  ("Choice architecture", "Defaults, expecting error, feedback, mappings, structuring complex choices and incentives shape decisions without forbidding options.", "Shape the default of the agreement you want — transparently."),
  ("Seçim mimarisi", "Varsayılanlar, hatayı beklemek, geri bildirim, eşleştirme, karmaşık seçimleri yapılandırma ve teşvikler seçenekleri yasaklamadan kararı şekillendirir.", "İstediğin anlaşmanın varsayılanını şeffaf biçimde kur."), ["default", "feedback", "choice architecture"], ["nu_libertarian_paternalism"]),
C("nu_libertarian_paternalism", "empirical_findings", [("NU", "Objections"), ("NU", "The Real Third Way")],
  ("Libertarian paternalism and its limits", "Nudges should preserve freedom of choice; the authors discuss objections such as slippery slopes and bad architects.", "Influence only in ways you'd be comfortable disclosing."),
  ("Liberter paternalizm ve sınırları", "Dürtmeler seçim özgürlüğünü korumalı; yazarlar kaygan zemin ve kötü mimar gibi itirazları tartışır.", "Yalnızca açıklamaktan rahatsız olmayacağın yollarla etkile."), ["paternalism", "publicity"], ["nu_choice_architecture"]),
C("nu_save_more_tomorrow", "empirical_findings", [("NU", "Save More Tomorrow")],
  ("Commit future increases", "Asking people to commit future (not current) resources overcomes loss aversion and inertia.", "Ask for commitments that start later and scale."),
  ("Gelecekteki artışlara bağlanma", "İnsanlardan bugünkü değil gelecekteki kaynaklarını taahhüt etmelerini istemek kayıptan kaçınmayı ve ataleti aşar.", "Daha sonra başlayan ve kademeli artan taahhütler iste."), ["commitment", "future"], ["nego_concession_pattern"]),
# --- Social Engineering
C("se_info_gathering", "practitioner_technique", [("SE", "Information Gathering")],
  ("Information gathering and communication modelling", "Attacks are prepared by collecting public information and modelling how a message will be received.", "Assume what you publish can be used to build a pretext against you."),
  ("Bilgi toplama ve iletişim modelleme", "Saldırılar kamuya açık bilgi toplanıp mesajın nasıl alınacağı modellenerek hazırlanır.", "Yayınladığın her şeyin sana karşı bir senaryo kurmak için kullanılabileceğini varsay."), ["osint", "information gathering"], ["se_pretexting"]),
C("se_elicitation", "practitioner_technique", [("SE", "Elicitation")],
  ("Elicitation", "Drawing information out through natural conversation, flattery, deliberate false statements and assumed knowledge.", "Notice when a conversation is quietly extracting data."),
  ("Bilgi sızdırma (elicitation)", "Doğal sohbet, iltifat, kasıtlı yanlış ifadeler ve bilindiği varsayılan bilgi yoluyla bilgi çekmek.", "Bir sohbetin sessizce veri çektiğini fark et."), ["elicitation"], ["aw_know_enemy"]),
C("se_pretexting", "practitioner_technique", [("SE", "Pretexting")],
  ("Pretexting", "Creating an invented scenario and identity to obtain information or access.", "Verify identity through an independent channel, never through the caller's details."),
  ("Sahte senaryo (pretexting)", "Bilgi ya da erişim elde etmek için uydurma bir senaryo ve kimlik yaratmak.", "Kimliği arayanın verdiği bilgilerle değil, bağımsız kanalla doğrula."), ["pretext", "impersonation"], ["tac_pretext", "se_prevention"]),
C("se_mind_tricks", "practitioner_technique", [("SE", "Mind Tricks")],
  ("Mind tricks: microexpressions, rapport, interview", "Hadnagy surveys microexpressions, interviewing, rapport building and 'human buffer overflow'; parts (e.g. NLP) have weak scientific support.", "Treat single cues as weak evidence; look for clusters and baselines."),
  ("Zihin oyunları: mikro ifadeler, uyum, görüşme", "Hadnagy mikro ifadeleri, görüşme tekniklerini, uyum kurmayı ve 'insan arabellek taşması'nı inceler; bazı kısımlar (ör. NLP) bilimsel olarak zayıf desteklidir.", "Tekil işaretleri zayıf kanıt say; küme ve taban çizgisine bak."), ["microexpressions", "rapport", "nlp"], ["se_rapport"]),
C("se_rapport", "practitioner_technique", [("SE", "Building Instant Rapport"), ("SE", "Mind Tricks")],
  ("Building rapport", "Genuine interest, listening and matching pace build quick rapport — also used by attackers.", "Enjoy rapport, but keep decisions separate from it."),
  ("Uyum kurmak", "Gerçek ilgi, dinleme ve tempo eşleme hızlı uyum yaratır — saldırganlar da kullanır.", "Uyumdan keyif al ama kararları ondan ayrı tut."), ["rapport", "listening"], ["vj_leaps"]),
C("se_influence_authority", "practitioner_technique", [("SE", "Influence Tactics")],
  ("Influence principles", "Reciprocity, obligation, concession, scarcity, authority, commitment & consistency, liking and social proof.", "Name the principle being used on you; it loses force when named."),
  ("Etki ilkeleri", "Karşılıklılık, yükümlülük, taviz, kıtlık, otorite, bağlılık ve tutarlılık, sevme ve sosyal kanıt.", "Sana uygulanan ilkeyi adlandır; adı konunca gücünü kaybeder."), ["reciprocity", "authority", "scarcity", "liking", "consistency"], ["se_influence_scarcity"]),
C("se_influence_scarcity", "practitioner_technique", [("SE", "Influence Tactics")],
  ("Scarcity plus authority = urgency", "Combining time scarcity with an unreachable authority manufactures urgency that short-circuits checks.", "Urgency is a reason to slow down and verify."),
  ("Kıtlık + otorite = aciliyet", "Zaman kıtlığını ulaşılamayan bir otoriteyle birleştirmek kontrolleri atlatan yapay aciliyet üretir.", "Aciliyet, yavaşlayıp doğrulamak için bir sebeptir."), ["scarcity", "urgency"], ["tac_false_deadline", "pi_doors_open"]),
C("se_framing", "practitioner_technique", [("SE", "Altering Reality: Framing")],
  ("Framing", "The frame chosen for information changes how it is interpreted and acted upon.", "Restate the offer in the opposite frame before deciding."),
  ("Çerçeveleme", "Bilgi için seçilen çerçeve nasıl yorumlanıp uygulandığını değiştirir.", "Karar vermeden teklifi ters çerçevede yeniden söyle."), ["framing"], ["nu_humans_econs"]),
C("se_manipulation", "practitioner_technique", [("SE", "Manipulation")],
  ("Manipulation vs influence", "Hadnagy distinguishes manipulative control (isolation, pressure, conditioning) from influence.", "Watch for isolation, pressure and moving goalposts."),
  ("Manipülasyon ve etki", "Hadnagy manipülatif kontrolü (yalıtma, baskı, koşullandırma) etkiden ayırır.", "Yalıtma, baskı ve kaydırılan hedeflere dikkat et."), ["manipulation", "control"], ["as_red_flags"]),
C("se_prevention", "practitioner_technique", [("SE", "Prevention and Mitigation")],
  ("Prevention and mitigation", "Learn to identify attacks, build a personal security culture, value the information asked for, and develop scripts.", "Have a verification script ready before the call comes."),
  ("Önleme ve azaltma", "Saldırıları tanımayı öğren, kişisel güvenlik kültürü kur, istenen bilginin değerini bil, senaryolar hazırla.", "Arama gelmeden doğrulama senaryon hazır olsun."), ["prevention", "awareness", "scripts"], ["se_pretexting"]),
# --- Art of Seduction (used defensively)
C("as_types", "speculative_interpretation", [("AS", "The Siren"), ("AS", "The Rake"), ("AS", "The Charismatic"), ("AS", "The Star")],
  ("Seducer archetypes", "Greene sketches nine types (Siren, Rake, Ideal Lover, Dandy, Natural, Coquette, Charmer, Charismatic, Star) and the Anti-Seducer.", "Recognise which archetype someone is performing for you."),
  ("Baştan çıkarıcı arketipler", "Greene dokuz tip (Siren, Çapkın, İdeal Âşık, Dandy, Doğal, Cilveli, Büyüleyici, Karizmatik, Yıldız) ve Anti-Baştan Çıkarıcı'yı çizer.", "Birinin sana hangi arketipi oynadığını tanı."), ["siren", "rake", "charismatic", "star"], ["as_charmer"]),
C("as_charmer", "speculative_interpretation", [("AS", "The Charmer")],
  ("The Charmer", "Focuses attention on the other person, mirrors, avoids conflict and makes them feel better about themselves.", "Enjoy charm, then ask what decision it is preparing."),
  ("Büyüleyici", "İlgiyi karşısındakine verir, aynalar, çatışmadan kaçınır ve kişiyi kendisi hakkında iyi hissettirir.", "Cazibenin tadını çıkar, sonra hangi karara hazırladığını sor."), ["charm", "attention"], ["tac_flattery", "se_rapport"]),
C("as_enter_spirit", "speculative_interpretation", [("AS", "Enter Their Spirit")],
  ("Enter their spirit", "Adapt to the other person's moods and world to lower defences.", "Deep mirroring can be rapport — or a technique; look at consistency over time."),
  ("Onların ruhuna gir", "Savunmayı düşürmek için karşındakinin ruh hâline ve dünyasına uyum sağla.", "Derin aynalama uyum da olabilir teknik de; zaman içindeki tutarlılığa bak."), ["mirroring"], ["se_rapport"]),
C("as_red_flags", "speculative_interpretation", [("AS", "Isolate the Victim"), ("AS", "Mix Pleasure with Pain"), ("AS", "Send Mixed Signals"), ("AS", "Create a Need")],
  ("Red flags from the seductive process", "Isolation, alternating warmth and coldness, manufactured need and mixed signals appear in Greene's process — and are warning signs when used on you.", "Treat isolation and hot-cold cycles as reasons to step back."),
  ("Baştan çıkarma sürecinden kırmızı bayraklar", "Yalıtma, sıcaklık-soğukluk döngüsü, yapay ihtiyaç ve karışık sinyaller Greene'in sürecinde yer alır — sana uygulandığında uyarı işaretidir.", "Yalıtma ve sıcak-soğuk döngülerini geri çekilme sebebi say."), ["isolate", "mixed signals", "pleasure pain"], ["se_manipulation"]),
C("as_soft_seduction", "speculative_interpretation", [("AS", "Appendix B")],
  ("Soft seduction (mass persuasion)", "Greene's appendix on selling to the masses through spectacle, novelty and indirect messaging.", "Strip the spectacle from an offer before evaluating it."),
  ("Yumuşak baştan çıkarma (kitlesel ikna)", "Greene'in gösteri, yenilik ve dolaylı mesajla kitlelere satış üzerine eki.", "Bir teklifi değerlendirmeden önce gösteriyi ayıkla."), ["mass", "spectacle"], ["se_framing"]),
C("as_anti_seducer", "speculative_interpretation", [("AS", "The Anti-Seducer")],
  ("The Anti-Seducer", "Traits that repel: insecurity, self-absorption, pushiness, lack of attention to others.", "In networking, the cheapest win is avoiding these traits."),
  ("Anti-Baştan Çıkarıcı", "İten özellikler: güvensizlik, kendine odaklılık, ısrarcılık, başkalarına dikkat etmemek.", "Networking'de en ucuz kazanç bu özelliklerden kaçınmak."), ["repel", "insecure"], ["as_charmer"]),
# --- Art of Deception (novel)
C("ad_narrative", "narrative_fiction", [("AD", "CHAPTER ONE")],
  ("Fictional deception cases", "Patrick Gooch's novel — usable only as fictional case material. Run Deep Extraction for chapter-level scenes.", "Use scenes as practice prompts, not as evidence."),
  ("Kurgusal aldatma vakaları", "Patrick Gooch'un romanı — yalnızca kurgusal vaka malzemesi. Bölüm sahneleri için Derin Çıkarım'ı çalıştır.", "Sahneleri kanıt değil, alıştırma tetikleyicisi olarak kullan."), ["novel", "fiction"], ["aw_deception"]),
# --- Meeting & attraction (practice concepts built from the books' rapport/listening/anti-seducer material)
C("conn_calibration", "practitioner_technique", [("VJ", "Take the Giant LEAPS"), ("SE", "Mind Tricks"), ("AS", "The Anti-Seducer")],
  ("Calibration when meeting someone", "Continuously read interest and comfort signals and adjust: deepen when she opens up, slow down or exit when she closes.", "Never push past closed signals; let her set the pace."),
  ("Tanışmada kalibrasyon", "İlgi ve rahatlık sinyallerini sürekli okuyup ayarlamak: açıldıkça derinleş, kapandıkça yavaşla ya da çekil.", "Kapalı sinyallerin üstüne asla gitme; temposunu o belirlesin."), ["calibration", "interest", "signals"], ["vj_leaps", "se_rapport", "as_anti_seducer"]),
C("conn_rejection", "practitioner_technique", [("VJ", "Taking Crap with Dignity"), ("PR", "That One Should Avoid Being Despised And Hated")],
  ("Handling a no with grace", "A warm, brief exit after a no protects her comfort, your self-respect and your reputation in shared circles.", "Thank her, wish her a good day, leave — no bargaining."),
  ("Reddi zarafetle karşılamak", "Bir 'hayır'dan sonra kısa ve sıcak bir çıkış; onun rahatlığını, senin özsaygını ve ortak çevredeki itibarını korur.", "Teşekkür et, iyi günler dile, ayrıl; pazarlık yok."), ["rejection", "exit", "grace"], ["conn_calibration", "pi_distrust"]),
# --- External frameworks referenced by the prompt (clearly labelled)
C("nego_batna", "external_framework", [],
  ("BATNA", "Best Alternative To a Negotiated Agreement — your walk-away power. (Fisher & Ury; not one of the uploaded books.)", "Know your BATNA and estimate theirs before anchoring."),
  ("BATNA", "Müzakere edilmiş anlaşmaya en iyi alternatif — masadan kalkma gücün. (Fisher & Ury; yüklenen kitaplardan değil.)", "Çıpalamadan önce kendi BATNA'nı bil, onlarınkini tahmin et."), ["batna", "alternative", "walk away"], ["aw_know_enemy", "pi_anchoring"]),
C("nego_concession_pattern", "external_framework", [],
  ("Concession patterns", "Decreasing, reciprocal concessions signal a limit; large or unilateral ones invite more demands. (General negotiation practice.)", "Trade every concession for something; shrink step sizes."),
  ("Taviz kalıpları", "Azalan ve karşılıklı tavizler bir sınıra işaret eder; büyük ya da tek taraflı tavizler daha fazla talebi davet eder. (Genel müzakere pratiği.)", "Her tavizi bir şeyle takas et; adımları küçült."), ["concession"], ["pr_liberality"]),
C("nego_credible_commitment", "external_framework", [],
  ("Credible commitments", "A commitment changes behaviour only if it is costly to break or enforceable.", "Turn verbal promises into enforceable terms."),
  ("İnanılır taahhütler", "Bir taahhüt ancak bozulması maliyetliyse ya da uygulanabilirse davranışı değiştirir.", "Sözlü vaatleri uygulanabilir şartlara çevir."), ["commitment"], ["pr_fox_lion"]),
C("safety_withdrawal", "external_framework", [("VJ", "The Crucible of the Street")],
  ("Safe withdrawal and help-seeking", "In a potentially violent encounter the objective is safety: distance, exit routes, calm voice, and calling for help (e.g. 112 in Turkey).", "Leaving is a successful outcome."),
  ("Güvenli geri çekilme ve yardım isteme", "Şiddet ihtimali olan karşılaşmada amaç güvenliktir: mesafe, çıkış yolu, sakin ses ve yardım çağırmak (Türkiye'de 112).", "Uzaklaşmak başarılı bir sonuçtur."), ["safety", "withdraw", "help"], ["aw_terrain_retreat", "vj_five_step"]),
]

# tactics and biases become graph nodes as well
for tid, t in TACTICS.items():
    SEED.append(C("tac_" + tid, "practitioner_technique", t["refs"], (t["en"], "Adversarial tactic to recognise.", t["counter_en"]),
                  (t["tr"], "Tanınması gereken karşı taktik.", t["counter_tr"]), [t["en"].lower()], []))
for bid, b in BIASES.items():
    SEED.append(C("bias_" + bid, "empirical_findings", b["refs"], (b["en"], "Cognitive bias.", "Check whether this bias is steering you or them."),
                  (b["tr"], "Bilişsel yanlılık.", "Bu yanlılığın seni mi onu mu yönlendirdiğini kontrol et."), [b["en"].lower()], []))

_BY_ID = {c["id"]: c for c in SEED}


def get(cid):
    if cid in _BY_ID:
        return _BY_ID[cid]
    r = db.q("SELECT data FROM concepts WHERE id=?", (cid,), one=True)
    return db.L(r["data"]) if r else None


def _resolve_refs(c, chapters):
    out = []
    for bk, ch in c["refs"]:
        rx = BOOK_KEYS.get(bk)
        hit = None
        if rx:
            import re
            for row in chapters:
                if re.search(rx, row["book"], re.I) and ch.lower().replace("’", "'") in row["title"].lower().replace("’", "'"):
                    hit = row
                    break
        out.append({"book_key": bk, "book": BOOK_NAMES.get(bk, bk), "chapter": ch,
                    "chapter_id": hit["id"] if hit else None, "book_id": hit["book_id"] if hit else None})
    return out


def graph(lang="tr"):
    chapters = db.q("SELECT ch.id, ch.title, ch.book_id, b.title AS book FROM chapters ch JOIN books b ON b.id=ch.book_id")
    nodes, links = [], []
    extracted = [db.L(r["data"]) for r in db.q("SELECT data FROM concepts WHERE source='extracted'")]
    for c in SEED + extracted:
        nodes.append({"id": c["id"], "evidence": c["evidence"], "name": c[lang]["name"], "summary": c[lang]["summary"],
                      "use": c[lang].get("use", ""), "refs": _resolve_refs(c, chapters) if c.get("refs") and isinstance(c["refs"][0], (list, tuple)) else c.get("refs_resolved", []),
                      "source": c.get("source", "seed"), "group": (c["refs"][0][0] if c.get("refs") and isinstance(c["refs"][0], (list, tuple)) else c.get("book_key", "EXT"))})
        for l in c.get("links", []):
            links.append({"source": c["id"], "target": l})
    ids = {n["id"] for n in nodes}
    links = [l for l in links if l["target"] in ids]
    return {"nodes": nodes, "links": links, "evidence_labels": EVIDENCE_LABELS, "evidence_notes": EVIDENCE_NOTES,
            "book_names": BOOK_NAMES}


# ------------------------------------------------------------------ deep extraction (LLM, per chapter)
EXTRACT_SYS = """You index a book chapter for a strategy & human-behaviour training app. From the chapter text ONLY, list every
distinct principle, technique, empirical finding, observation, game/pattern, case and countermeasure — do not skip any point.
Paraphrase (no quotes longer than 10 words). Mark evidence type honestly. For manipulative techniques, phrase the "use" field
defensively (how to recognise and counter it).
JSON: {"items":[{"name_en","name_tr","kind": "principle|technique|finding|observation|pattern|case|countermeasure",
"evidence_type": "historical_strategy|theoretical_framework|empirical_findings|practitioner_technique|speculative_interpretation|narrative_fiction",
"summary_en","summary_tr","use_en","use_tr","keywords":[...]}]}"""

_job = {"running": False, "done": 0, "total": 0, "errors": 0, "current": ""}


def job_status():
    return dict(_job)


def _book_key(title):
    import re
    return next((k for k, rx in BOOK_KEYS.items() if re.search(rx, title, re.I)), "EXT")


def extract_all(book_id=None):
    if _job["running"]:
        return job_status()
    if not llm.available():
        raise RuntimeError("ANTHROPIC_API_KEY required for deep extraction")
    sql = "SELECT ch.id, ch.title, ch.book_id, b.title AS book, b.evidence_type FROM chapters ch JOIN books b ON b.id=ch.book_id WHERE ch.extracted=0"
    args = ()
    if book_id:
        sql += " AND ch.book_id=?"
        args = (book_id,)
    rows = db.q(sql + " ORDER BY ch.book_id, ch.idx", args)
    _job.update(running=True, done=0, total=len(rows), errors=0, current="")

    def run():
        for r in rows:
            _job["current"] = f"{r['book']} — {r['title']}"
            text = retrieval.chapter_text(r["id"])
            parts = [text[i:i + 45000] for i in range(0, len(text), 45000)] or [""]
            try:
                for pi, part in enumerate(parts):
                    res = llm.complete_json(EXTRACT_SYS, [{"role": "user", "content":
                        f"BOOK: {r['book']}\nCHAPTER: {r['title']} (part {pi+1}/{len(parts)})\n\n{part}"}], max_tokens=4000, temperature=0.2)
                    for j, it in enumerate(res.get("items", [])):
                        cid = f"x{r['id']}_{pi}_{j}"
                        data = {"id": cid, "evidence": it.get("evidence_type", r["evidence_type"]), "source": "extracted",
                                "book_key": _book_key(r["book"]), "keywords": it.get("keywords", []), "links": [], "kind": it.get("kind"),
                                "refs_resolved": [{"book_key": _book_key(r["book"]), "book": r["book"], "chapter": r["title"],
                                                   "chapter_id": r["id"], "book_id": r["book_id"]}],
                                "en": {"name": it.get("name_en", ""), "summary": it.get("summary_en", ""), "use": it.get("use_en", "")},
                                "tr": {"name": it.get("name_tr", ""), "summary": it.get("summary_tr", ""), "use": it.get("use_tr", "")}}
                        db.x("INSERT OR REPLACE INTO concepts(id,data,source) VALUES(?,?,?)", (cid, json.dumps(data, ensure_ascii=False), "extracted"))
                db.x("UPDATE chapters SET extracted=1 WHERE id=?", (r["id"],))
            except Exception:
                _job["errors"] += 1
            _job["done"] += 1
        _job["running"] = False
        _job["current"] = ""

    threading.Thread(target=run, daemon=True).start()
    return job_status()
