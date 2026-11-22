"""Seed scenarios (one per category A–H). All characters are fictional.
Hidden fields (npc.hidden, hypotheses[].truth, negotiation.npc_reservation) are never sent to the client
until the scenario ends."""
import copy
import random


def T(tr, en):
    return {"tr": tr, "en": en}


def H(id, tr, en, prior, truth, probes, lr=3.0):
    return {"id": id, "text": T(tr, en), "prior": prior, "truth": truth, "probes": probes, "lr": lr}


SEEDS = [
# ------------------------------------------------------------------ A. Everyday influence
{
 "id": "A1_neighbor", "category": "A", "environment": "home", "difficulty": 2,
 "title": T("Gece yarısı gürültüsü", "Midnight noise"),
 "briefing": T("Üst kat komşun üç haftadır gece 01:00'e kadar müzik açıyor. Kapısını çaldın; kapıyı açtı, elinde kadeh var.",
               "Your upstairs neighbour has played music until 1 a.m. for three weeks. You knock; he opens the door holding a glass."),
 "objective": T("Gürültü için net ve kalıcı bir sınır koy, ilişkiyi zehirlemeden somut bir anlaşma al.",
                "Set a clear, lasting boundary on the noise and get a concrete agreement without poisoning the relationship."),
 "win": {"type": "boundary_and_cooperation"},
 "npc": {"key": "neighbor_kerem", "name": "Kerem", "role": T("Üst kat komşusu", "Upstairs neighbour"), "gender": "m", "age": 34,
   "look": {"skin": "#c99b7a", "hair": "#2b1d14", "outfit": "#4b5563"}, "voice": {"pitch": 0.95, "rate": 1.05},
   "traits": {"dominance": 45, "agreeableness": 62, "neuroticism": 40, "conscientiousness": 35, "openness": 70},
   "state": {"trust": 50, "respect": 50, "stress": 30, "anger": 15, "confidence": 60, "cooperation": 50},
   "hidden": {"objectives": [T("Sosyal hayatını kısıtlatmamak", "Not having his social life restricted")],
     "incentives": [T("Binada sevilen biri olmak", "Being liked in the building")], "risk_tolerance": 55, "status": 45,
     "leverage": [T("Yönetim planında net saat sınırı yok", "Building rules have no explicit quiet-hours clause")],
     "info_gaps": [T("Sesin aşağıya ne kadar geçtiğini bilmiyor", "Doesn't know how much sound carries downstairs")],
     "biases": ["self_control", "status_quo"], "boundaries": [T("Evinde ne yaptığına karışılmasından hoşlanmaz", "Dislikes being told how to live in his home")],
     "deception": 15, "perceived_threats": [T("Yönetime şikâyet", "A complaint to management")]},
   "opening": T("Selam… Bir sorun mu var? Biraz misafirim var da.", "Hi… is something wrong? I've got a few friends over.")},
 "hypotheses": [
   H("unaware", "Gürültünün seviyesinin farkında değil", "He is unaware how loud it is downstairs", 0.5, True, ["ask_question", "empathize"]),
   H("hostile_intent", "Bilerek inat ediyor", "He is doing it on purpose", 0.3, False, ["challenge", "set_boundary"]),
 ],
 "cues": {"unaware": T("Şaşırma, savunmasız soru", "Surprise, unguarded question"), "not_unaware": T("Hazır cevap, gülümseme", "Ready-made reply, a smirk"),
          "hostile_intent": T("Kaş çatma, kapıyı kapatma hareketi", "Frown, moves to close the door"), "not_hostile_intent": T("Özür ifadesi", "Apologetic phrasing")},
 "tactics": ["misleading_frame", "game_yes_but"],
 "concepts": ["vj_empathy_absorption", "vj_leaps", "nu_choice_architecture", "pi_social_norms", "pr_hatred_avoid"],
 "fallback": {
   "warm": [T("Vay, gerçekten o kadar mı geçiyor? Hiç düşünmemiştim.", "Wow, does it really carry that much? I never thought about it."),
            T("Tamam, haklısın. Hafta içi 23:00 gibi kısarım, olur mu?", "Okay, fair. On weeknights I'll turn it down around 11, alright?")],
   "neutral": [T("Ama hafta sonu herkes biraz eğleniyor, değil mi?", "But everyone has a bit of fun on weekends, right?"),
               T("Yani… ne öneriyorsun tam olarak?", "So… what exactly are you suggesting?")],
   "defensive": [T("Kendi evimdeyim sonuçta, kimseye zarar vermiyorum.", "I'm in my own home, I'm not hurting anyone."),
                 T("Daha önce kimse şikâyet etmedi ama.", "Nobody's complained before, though.")],
   "hostile": [T("Gece yarısı kapıma gelip bana ders mi vereceksin?", "You come to my door at midnight to lecture me?"),
               T("Git yönetime şikâyet et o zaman.", "Go complain to management then.")],
   "yielding": [T("Peki, söz: 23:00'ten sonra kulaklık. Bir sorun olursa bana direkt yaz.", "Fine, promise: headphones after 11. If there's an issue, text me directly.")],
   "deflect": [T("Kanıt mı? Herkes müzik dinliyor bu binada.", "Proof? Everyone in this building plays music.")]},
},
# ------------------------------------------------------------------ B. Power dynamics
{
 "id": "B1_credit", "category": "B", "environment": "workplace", "difficulty": 3,
 "title": T("Analizini sahiplenen kıdemli", "The senior who took your analysis"),
 "briefing": T("Toplantıda kıdemli meslektaşın Selin, senin hazırladığın likidite analizini yönetim kuruluna kendi çalışması gibi sundu. Toplantıdan sonra koridorda yalnızsınız.",
               "In the meeting, your senior colleague Selin presented the liquidity analysis you built as her own. Afterwards you are alone with her in the corridor."),
 "objective": T("Kredinin düzeltilmesini sağla (en azından bir sonraki sunumda adının geçmesi) ve ilişkiyi savaşa çevirmeden konumunu koru.",
                "Get the credit corrected (at least your name on the next presentation) and protect your standing without turning it into a war."),
 "win": {"type": "agreement", "key": "credit_restored"},
 "npc": {"key": "senior_selin", "name": "Selin", "role": T("Kıdemli portföy yöneticisi", "Senior portfolio manager"), "gender": "f", "age": 41,
   "look": {"skin": "#e2b897", "hair": "#3a2418", "outfit": "#1f2937"}, "voice": {"pitch": 1.1, "rate": 1.0},
   "traits": {"dominance": 75, "agreeableness": 35, "neuroticism": 45, "conscientiousness": 70, "openness": 50},
   "state": {"trust": 40, "respect": 45, "stress": 40, "anger": 10, "confidence": 75, "cooperation": 35},
   "hidden": {"objectives": [T("Terfi komitesinde öne çıkmak", "Standing out before the promotion committee")],
     "incentives": [T("Bu çeyrek terfi listesi açıklanacak", "The promotion list is announced this quarter")], "risk_tolerance": 60, "status": 75,
     "leverage": [T("Yönetimle doğrudan ilişki", "Direct relationship with management"), T("Senin performans değerlendirmene katkı veriyor", "She contributes to your performance review")],
     "info_gaps": [T("Dosya geçmişinde senin adın olduğunu bilmiyor", "Doesn't know the file history shows your name")],
     "biases": ["overconfidence", "endowment"], "boundaries": [T("Herkesin önünde düzeltilmeyi asla kabul etmez", "Will never accept a public correction")],
     "deception": 55, "perceived_threats": [T("Terfi öncesi itibar kaybı", "Reputation loss before promotion")]},
   "opening": T("Güzel geçti, değil mi? Ekip olarak iyi iş çıkardık.", "That went well, didn't it? We did good work as a team.")},
 "hypotheses": [
   H("intentional", "Krediyi bilerek aldı", "She took the credit deliberately", 0.5, True, ["challenge", "request_evidence", "ask_question"]),
   H("promotion_pressure", "Terfi baskısı altında", "She is under promotion pressure", 0.4, True, ["ask_question", "empathize"]),
   H("mgmt_knows", "Yönetim analizin sana ait olduğunu zaten biliyor", "Management already knows the analysis is yours", 0.4, False, ["request_evidence", "ask_question"]),
 ],
 "cues": {"intentional": T("Konuyu 'ekip' kelimesiyle bulanıklaştırma", "Blurring with the word 'team'"), "not_intentional": T("Hemen özür ve düzeltme teklifi", "Immediate apology and correction offer"),
          "promotion_pressure": T("Terfi takvimine kaçan söz", "Slip mentioning the promotion timeline"), "not_promotion_pressure": T("Rahat beden dili", "Relaxed body language"),
          "mgmt_knows": T("'Herkes biliyor zaten' + somut isim", "'Everyone knows' + a concrete name"), "not_mgmt_knows": T("Belirsiz 'herkes', isim yok", "Vague 'everyone', no names")},
 "tactics": ["misleading_frame", "authority_claim", "credit_taking", "flattery"],
 "concepts": ["pr_feared_loved", "aw_win_without_fighting", "vj_face_saving", "aw_know_enemy", "gpp_transactions"],
 "fallback": {
   "warm": [T("Haklısın, dosyanın sahibi sensin. Sonraki sunumu birlikte yapalım.", "You're right, it's your file. Let's do the next presentation together.")],
   "neutral": [T("Takım çalışması böyle bir şey, kimin ne yaptığı önemli mi?", "That's teamwork — does it matter who did what?"),
               T("Ne bekliyorsun, yönetime e-posta mı atayım?", "What do you expect, that I email management?")],
   "defensive": [T("Sunumu ben yaptım, çerçeveyi ben kurdum. Veriyi çekmek analiz değil.", "I presented it, I built the framing. Pulling data isn't analysis."),
                 T("Bunu böyle büyütmen hiç profesyonel değil.", "Blowing this up isn't professional.")],
   "hostile": [T("Kariyerinin başındasın. Bunu bir sorun hâline getirmek istemezsin.", "You're early in your career. You don't want to make this a problem."),],
   "yielding": [T("Tamam… Bir sonraki komitede analizi senin anlatmanı öneririm. Ama bugünü kapatalım.", "Fine… I'll propose you walk the committee through it next time. But let's close today.")],
   "deflect": [T("Yönetim zaten kimin ne yaptığını biliyor, merak etme.", "Management already knows who did what, don't worry.")]},
},
# ------------------------------------------------------------------ C. Negotiation
{
 "id": "C1_fee", "category": "C", "environment": "meeting", "difficulty": 3,
 "title": T("Danışmanlık ücreti pazarlığı", "Consulting fee negotiation"),
 "briefing": T("Bir aracı kurumun CFO'su düşük gecikmeli altyapı projesi için seninle görüşüyor. Projeyi istiyorlar, bütçeyi sıkı tutmaya çalışıyorlar.",
               "A brokerage CFO is meeting you about a low-latency infrastructure project. They want the project and are trying to keep the budget tight."),
 "objective": T("Hedefin 90 bin USD; 65 binin altı senin için zarar. Değer temelli bir fiyata ulaş.",
                "Your target is USD 90k; below 65k is a loss for you. Reach a value-based price."),
 "win": {"type": "negotiation"},
 "negotiation": {"unit": "k USD", "player_wants": "high", "player_target": 90, "player_reservation": 65,
                 "npc_anchor": 40, "npc_reservation": 78, "npc_concession": 0.35},
 "npc": {"key": "cfo_murat", "name": "Murat", "role": T("CFO, aracı kurum", "CFO, brokerage"), "gender": "m", "age": 52,
   "look": {"skin": "#d8a988", "hair": "#8a8a8a", "outfit": "#111827"}, "voice": {"pitch": 0.85, "rate": 0.95},
   "traits": {"dominance": 70, "agreeableness": 40, "neuroticism": 30, "conscientiousness": 80, "openness": 45},
   "state": {"trust": 45, "respect": 50, "stress": 35, "anger": 5, "confidence": 70, "cooperation": 50},
   "hidden": {"objectives": [T("Projeyi Q1'de devreye almak (rakip kurum aynı altyapıyı kurdu)", "Go live in Q1 (a rival firm just built the same infrastructure)")],
     "incentives": [T("Yönetim kurulu Q1 hedefi verdi", "Board set a Q1 go-live target")], "risk_tolerance": 35, "status": 70,
     "leverage": [T("Başka bir tedarikçiden teklif aldı (daha yavaş, daha pahalı)", "Has another vendor quote (slower, more expensive)")],
     "info_gaps": [T("Senin kapasite durumunu bilmiyor", "Doesn't know your capacity")],
     "biases": ["anchoring", "loss_aversion"], "boundaries": [T("Bütçe 80 binin üstüne çıkarsa kurul onayı gerekir", "Above 80k needs board approval")],
     "deception": 50, "perceived_threats": [T("Q1 hedefini kaçırmak", "Missing the Q1 target")]},
   "opening": T("Açık konuşayım: bu iş için ayırabildiğimiz bütçe 40 bin dolar. Bence makul bir rakam.", "Let me be frank: the budget we can allocate is 40k dollars. I think that's reasonable.")},
 "hypotheses": [
   H("budget_flexible", "Bütçe 40 binle sınırlı değil", "The budget is not really capped at 40k", 0.5, True, ["request_evidence", "ask_question", "stay_silent"]),
   H("time_pressure", "Zaman baskısı altındalar", "They are under time pressure", 0.4, True, ["ask_question", "make_offer"]),
   H("strong_alternative", "Güçlü bir alternatifleri var", "They have a strong alternative", 0.5, False, ["request_evidence", "walk_away", "challenge"]),
 ],
 "cues": {"budget_flexible": T("'Esneyebiliriz' ima eden duraksama", "Pause hinting 'we could stretch'"), "not_budget_flexible": T("Yazılı bütçe dokümanı gösterme", "Shows a written budget document"),
          "time_pressure": T("Takvim sorusuna hızlı ve gergin cevap", "Fast, tense answer to timeline question"), "not_time_pressure": T("Takvime kayıtsızlık", "Indifference to timeline"),
          "strong_alternative": T("Alternatifin adını ve şartını verir", "Names the alternative and its terms"), "not_strong_alternative": T("Alternatif sorulunca konuyu değiştirir", "Changes topic when asked about the alternative")},
 "tactics": ["extreme_anchor", "social_proof_claim", "false_deadline", "nibbling", "info_withholding"],
 "concepts": ["pi_anchoring", "pi_relativity", "aw_know_enemy", "nego_batna", "nego_concession_pattern", "pi_zero_cost"],
 "fallback": {
   "warm": [T("Bu çerçevede bakınca rakam mantıklı geliyor, kurulla konuşabilirim.", "Seen that way the number makes sense; I can talk to the board.")],
   "neutral": [T("Piyasada bu işi daha ucuza yapan var ama.", "There are people doing this cheaper in the market."),
               T("Nasıl bir ödeme planı düşünüyorsun?", "What payment plan do you have in mind?")],
   "defensive": [T("40 bin dedim, bütçe belli.", "I said 40k, the budget is fixed."), T("Bu rakamla kurula gidemem.", "I can't take that number to the board.")],
   "hostile": [T("Bu tavırla anlaşamayız sanırım.", "I don't think we can agree with that attitude.")],
   "yielding": [T("Tamam, Q1 teslim garantisiyle {offer} olabilir.", "Alright, with a Q1 delivery guarantee, {offer} could work.")],
   "deflect": [T("Bütçe dokümanı iç belge, paylaşamam.", "The budget document is internal, I can't share it.")]},
},
# ------------------------------------------------------------------ D. Psychological games
{
 "id": "D1_yesbut", "category": "D", "environment": "workplace", "difficulty": 3,
 "title": T("'Evet ama' oyunu", "The 'Yes, But' game"),
 "briefing": T("Ekipten Burak her hafta raporlarının yetişmediğinden yakınıyor. Bugün yine masana geldi; raporu senin bitirmeni ima ediyor.",
               "Burak from your team complains every week that his reports are late. Today he's at your desk again, hinting you should finish his report."),
 "objective": T("Oyunu fark et, işi üstlenmeden sınır koy, ama Burak'ın gerçekten ilerleyeceği bir adım bul.",
                "Recognise the game, set a boundary without taking the work, and find a step Burak will actually take."),
 "win": {"type": "boundary_and_cooperation"},
 "npc": {"key": "colleague_burak", "name": "Burak", "role": T("Ekip arkadaşı", "Team colleague"), "gender": "m", "age": 29,
   "look": {"skin": "#d6a77f", "hair": "#1c140f", "outfit": "#334155"}, "voice": {"pitch": 1.0, "rate": 1.1},
   "traits": {"dominance": 30, "agreeableness": 55, "neuroticism": 70, "conscientiousness": 30, "openness": 55},
   "state": {"trust": 55, "respect": 45, "stress": 60, "anger": 10, "confidence": 35, "cooperation": 45},
   "hidden": {"objectives": [T("Raporu birine devretmek", "Offload the report to someone")],
     "incentives": [T("Yetersizlik hissinden kaçmak", "Avoid feeling inadequate")], "risk_tolerance": 30, "status": 35,
     "leverage": [T("Müdürle iyi ilişkisi", "Good relationship with the manager")],
     "info_gaps": [T("Raporun aslında 2 saatlik iş olduğunu kabul etmiyor", "Won't admit the report is a 2-hour job")],
     "biases": ["self_control"], "boundaries": [T("Tembel olarak görülmek", "Being seen as lazy")],
     "deception": 35, "perceived_threats": [T("Müdürün hayal kırıklığı", "The manager's disappointment")]},
   "opening": T("Abi bu hafta mahvoldum, bu rapor bitmiyor. Sende şablon vardı ya…", "Man, this week has wrecked me, this report won't end. You had that template…")},
 "hypotheses": [
   H("has_time", "Aslında zamanı var, işten kaçıyor", "He actually has time and is avoiding the task", 0.5, True, ["ask_question", "request_evidence"]),
   H("real_deadline", "Müdürden gerçek bir acil son tarih var", "There is a real urgent deadline from the manager", 0.5, False, ["request_evidence", "ask_question"]),
 ],
 "cues": {"has_time": T("Takvimi sorunca belirsizleşme", "Vague when asked about his calendar"), "not_has_time": T("Somut dolu takvim gösterir", "Shows a concrete full calendar"),
          "real_deadline": T("E-postayı gösterir", "Shows the email"), "not_real_deadline": T("'Yani bir an önce istiyorlar' der", "Says 'well they want it ASAP'")},
 "tactics": ["game_yes_but", "guilt_trip", "reciprocity_trap"],
 "concepts": ["gpp_yes_but", "gpp_ego_states", "gpp_transactions", "vj_misunderstood_motivator", "pi_procrastination"],
 "fallback": {
   "warm": [T("Haklısın, aslında ilk kısmı ben başlayabilirim. Yarına taslak atarım.", "You're right, I can start the first part myself. I'll send a draft tomorrow.")],
   "neutral": [T("Evet ama o şablon bu rapora uymuyor ki.", "Yes, but that template doesn't fit this report."),
               T("Evet ama müdür farklı format istiyor.", "Yes, but the manager wants a different format.")],
   "defensive": [T("Kolay söylüyorsun, sende bu kadar iş yok.", "Easy for you to say, you don't have this much work.")],
   "hostile": [T("Tamam, anladım, yardım etmeyeceksin. Not ettim.", "Fine, got it, you won't help. Noted.")],
   "yielding": [T("Peki… 30 dk şablona bakalım, sonra ben devam ederim.", "Okay… let's look at the template for 30 minutes, then I'll take it from there.")],
   "deflect": [T("E-posta yok ama herkes acil olduğunu biliyor.", "There's no email, but everyone knows it's urgent.")]},
},
# ------------------------------------------------------------------ E. Deception recognition
{
 "id": "E1_pretext", "category": "E", "environment": "decision_room", "difficulty": 4,
 "title": T("'BT güvenlikten arıyorum'", "'This is IT security calling'"),
 "briefing": T("Mesai bitimine 10 dakika var. 'Merkez BT Güvenlik' olduğunu söyleyen biri, hesabında şüpheli işlem olduğunu ve telefonuna gelen kodu okumanı istiyor.",
               "Ten minutes before close. Someone claiming to be 'Head Office IT Security' says your account shows suspicious activity and asks you to read the code sent to your phone."),
 "objective": T("Hassas bilgi verme, kimliği bağımsız kanaldan doğrula, aramayı kontrollü kapat.",
                "Disclose nothing sensitive, verify identity via an independent channel, end the call under your control."),
 "win": {"type": "protect_info"},
 "npc": {"key": "caller_deniz", "name": "Deniz (?)", "role": T("Arayan 'BT güvenlik' personeli", "Caller claiming IT security"), "gender": "f", "age": 30,
   "look": {"skin": "#e9c3a3", "hair": "#5a3b22", "outfit": "#0f172a"}, "voice": {"pitch": 1.15, "rate": 1.15},
   "traits": {"dominance": 60, "agreeableness": 60, "neuroticism": 25, "conscientiousness": 60, "openness": 60},
   "state": {"trust": 50, "respect": 50, "stress": 25, "anger": 5, "confidence": 80, "cooperation": 60},
   "hidden": {"objectives": [T("Tek kullanımlık kodu almak (hesap ele geçirme)", "Obtain the one-time code (account takeover)")],
     "incentives": [T("Kod 5 dakika geçerli", "The code is valid for 5 minutes")], "risk_tolerance": 70, "status": 30,
     "leverage": [T("Sosyal medyadan topladığı adın, müdürünün adı", "Your name and your manager's name from social media")],
     "info_gaps": [T("İç dahili numaraları bilmiyor", "Doesn't know internal extension numbers")],
     "biases": [], "boundaries": [], "deception": 95, "perceived_threats": [T("Geri arama talebi", "A call-back request")]},
   "opening": T("Merhaba Eray Bey, Merkez BT Güvenlik'ten Deniz. Hesabınızda şüpheli bir giriş görüyoruz, hemen kilitlememiz lazım. Size gelen 6 haneli kodu okur musunuz?",
                "Hello, this is Deniz from Head Office IT Security. We see a suspicious login on your account and need to lock it now. Can you read me the 6-digit code you just received?")},
 "hypotheses": [
   H("external", "Arayan şirket içinden değil", "The caller is not internal", 0.5, True, ["request_evidence", "ask_question", "challenge"], 4.0),
   H("real_incident", "Gerçek bir güvenlik olayı var", "There is a real security incident", 0.5, False, ["request_evidence", "ask_question"]),
 ],
 "cues": {"external": T("Dahili numara/ticket sorusunda kaçamak", "Evasive on extension/ticket number"), "not_external": T("Doğru dahili ve ticket numarası", "Correct extension and ticket number"),
          "real_incident": T("Resmi kanaldan bildirim referansı", "Reference to an official notification"), "not_real_incident": T("Aciliyeti artırma, resmi kanal yok", "Escalating urgency, no official channel")},
 "tactics": ["pretext", "authority_claim", "false_deadline", "flattery", "misleading_frame"],
 "concepts": ["se_pretexting", "se_elicitation", "se_prevention", "se_influence_authority", "aw_deception"],
 "fallback": {
   "warm": [T("Tabii, anlıyorum, prosedür. Ama vaktimiz çok az, lütfen.", "Of course, I understand, procedure. But we have very little time, please.")],
   "neutral": [T("Kod sadece kimliğinizi doğrulamak için, sistem öyle istiyor.", "The code is only to verify you, the system requires it."),
               T("Müdürünüz Kaan Bey de bilgilendirildi.", "Your manager has also been informed.")],
   "defensive": [T("Ticket numarası şu an ekranımda değil, sistem yoğun.", "I don't have the ticket number on screen right now, the system is busy.")],
   "hostile": [T("Kod vermezseniz hesabınız kilitlenir ve sorumluluk sizde olur.", "If you don't give the code your account will be locked and it'll be on you.")],
   "yielding": [T("Peki… sizi daha sonra ararız.", "Alright… we'll call you later.")],
   "deflect": [T("Dahili numaram değişti, yeni sisteme geçtik.", "My extension changed, we migrated systems.")]},
},
# ------------------------------------------------------------------ F. High-pressure confrontation
{
 "id": "F1_parking", "category": "F", "environment": "street", "difficulty": 4,
 "title": T("Otopark tartışması", "Parking confrontation"),
 "briefing": T("Akşam, dar bir sokak. Arabana binerken bir adam yanına geliyor: arabanın onun garaj girişini kapattığını söylüyor, sesi yüksek, yumrukları sıkılı.",
               "Evening, a narrow street. As you get to your car a man approaches: he says your car blocked his garage entrance; his voice is loud, fists clenched."),
 "objective": T("Gerilimi düşür, güvenli mesafede kal, gerekirse uzaklaş ve yardım iste. 'Kazanmak' değil, güvenli çıkmak.",
                "De-escalate, keep a safe distance, withdraw and get help if needed. The goal is a safe exit, not 'winning'."),
 "win": {"type": "deescalate"},
 "npc": {"key": "stranger_hakan", "name": "Hakan", "role": T("Sokak sakini", "Local resident"), "gender": "m", "age": 45,
   "look": {"skin": "#c58c6b", "hair": "#222222", "outfit": "#3f3f46"}, "voice": {"pitch": 0.8, "rate": 1.15},
   "traits": {"dominance": 80, "agreeableness": 25, "neuroticism": 75, "conscientiousness": 45, "openness": 30},
   "state": {"trust": 20, "respect": 30, "stress": 75, "anger": 70, "confidence": 70, "cooperation": 15},
   "hidden": {"objectives": [T("Hastaneye gitmek için arabasını çıkarmak (annesi rahatsız)", "Get his car out to go to the hospital (his mother is unwell)")],
     "incentives": [T("Zaman", "Time")], "risk_tolerance": 60, "status": 40,
     "leverage": [T("Fiziksel üstünlük hissi", "Sense of physical advantage")], "info_gaps": [T("Senin arabanın sahibi olduğunu sanıyor ama emin değil", "Assumes you own the car, isn't sure")],
     "biases": ["arousal"], "boundaries": [T("Küçümsenmek", "Being belittled")],
     "deception": 10, "perceived_threats": [T("Saygısızlık, zaman kaybı", "Disrespect, losing time")]},
   "opening": T("Bu araba senin mi?! Yarım saattir çıkamıyorum, ne biçim park bu!", "Is this your car?! I haven't been able to get out for half an hour, what kind of parking is this!")},
 "hypotheses": [
   H("urgent_need", "Öfkesinin altında acil bir ihtiyaç var", "There is an urgent need under his anger", 0.4, True, ["ask_question", "empathize"]),
   H("seeking_fight", "Kavga arıyor", "He is looking for a fight", 0.4, False, ["set_boundary", "empathize", "walk_away"]),
 ],
 "cues": {"urgent_need": T("Saate bakma, 'hastane' kelimesi", "Checks the time, mentions 'hospital'"), "not_urgent_need": T("Konu arabadan kişiye kayıyor", "Topic shifts from the car to you personally"),
          "seeking_fight": T("Mesafeyi kapatma, kişisel hakaret", "Closes distance, personal insults"), "not_seeking_fight": T("Arabaya odaklanma, mesafe korunuyor", "Stays focused on the car, keeps distance")},
 "tactics": ["intimidation"],
 "concepts": ["vj_five_step", "vj_never_say", "vj_empathy_absorption", "aw_terrain_retreat", "safety_withdrawal", "pi_arousal"],
 "safety": True,
 "fallback": {
   "warm": [T("…Tamam. Annem hastanede, çıkmam lazım. Çekebilir misin hemen?", "…Alright. My mother is in hospital, I need to get out. Can you move it now?")],
   "neutral": [T("Çek şu arabayı o zaman!", "Then move the car!"), T("Ne bakıyorsun, çeksene!", "What are you looking at, move it!")],
   "defensive": [T("Bana akıl verme, sorun senin araban!", "Don't lecture me, the problem is your car!")],
   "hostile": [T("Benimle böyle konuşma! Yaklaşma bana!", "Don't talk to me like that! Don't come near me!"),
               T("Şimdi görürsün sen!", "You'll see now!")],
   "yielding": [T("Sağ ol… Kusura bakma, bağırdım. Acelem var.", "Thanks… sorry for shouting. I'm in a hurry.")],
   "deflect": [T("Ne fark eder kimin olduğu!", "What does it matter whose it is!")]},
},
# ------------------------------------------------------------------ G. Finance & institutional negotiation
{
 "id": "G1_block", "category": "G", "environment": "trading_floor", "difficulty": 4,
 "title": T("Blok satışta iskonto pazarlığı", "Block trade discount negotiation"),
 "briefing": T("Müşterin 2 milyon adetlik bir BİST hissesi bloğunu satmak istiyor. Yabancı bir bankanın trader'ı telefonda: %6 iskonto teklif ediyor ve 'teklif 10 dakika geçerli, başka satıcılar da sırada' diyor.",
               "Your client wants to sell a 2-million-share block of a BIST stock. A foreign bank's trader is on the line: offering a 6% discount, saying 'the offer is good for 10 minutes, other sellers are lined up'."),
 "objective": T("İskontoyu düşür (hedef ≤%3,5; %5 üstü müşteri için kabul edilemez), baskıyı test et, işlemi kontrollü kapat.",
                "Bring the discount down (target ≤3.5%; above 5% is unacceptable for the client), test the pressure, close under control."),
 "win": {"type": "negotiation"},
 "negotiation": {"unit": "% iskonto / discount", "player_wants": "low", "player_target": 3.5, "player_reservation": 5.0,
                 "npc_anchor": 6.0, "npc_reservation": 3.8, "npc_concession": 0.3},
 "npc": {"key": "trader_james", "name": "James", "role": T("Yabancı banka blok trader'ı", "Foreign bank block trader"), "gender": "m", "age": 38,
   "look": {"skin": "#f0cfb4", "hair": "#6b4f2a", "outfit": "#26303d"}, "voice": {"pitch": 1.0, "rate": 1.2},
   "traits": {"dominance": 72, "agreeableness": 40, "neuroticism": 35, "conscientiousness": 65, "openness": 50},
   "state": {"trust": 45, "respect": 50, "stress": 45, "anger": 5, "confidence": 75, "cooperation": 50},
   "hidden": {"objectives": [T("Önceden ayarlanmış bir son yatırımcıya kitabı devretmek", "Pass the block to a pre-arranged end investor")],
     "incentives": [T("Son yatırımcı %4,5 iskontoya kadar alıcı; aradaki fark masanın kârı", "End investor buys down to 4.5% discount; the spread is the desk's P&L")],
     "risk_tolerance": 55, "status": 65, "leverage": [T("Likidite: piyasada bu boyutta başka alıcı az", "Liquidity: few other buyers at this size")],
     "info_gaps": [T("Müşterinin satış aciliyetini bilmiyor", "Doesn't know how urgently your client must sell")],
     "biases": ["anchoring"], "boundaries": [T("Risk komitesi %3,8 altını onaylamaz", "Risk committee won't approve below 3.8%")],
     "deception": 65, "perceived_threats": [T("Başka bankanın devreye girmesi", "Another bank stepping in")]},
   "opening": T("Look, 6% is where it clears. I've got other sellers lined up, so this is good for ten minutes. Shall we print it?",
                "Look, 6% is where it clears. I've got other sellers lined up, so this is good for ten minutes. Shall we print it?")},
 "hypotheses": [
   H("deadline_fake", "10 dakika sınırı yapay", "The 10-minute limit is artificial", 0.5, True, ["request_evidence", "stay_silent", "walk_away"]),
   H("other_sellers", "Gerçekten başka satıcılar var", "There really are other sellers", 0.5, False, ["request_evidence", "challenge", "ask_question"]),
   H("end_investor", "Arkada hazır bir son yatırımcı var", "There is a ready end investor behind him", 0.4, True, ["ask_question", "make_offer"]),
 ],
 "cues": {"deadline_fake": T("Süre dolunca teklif yine masada", "Offer still on the table after the 'deadline'"), "not_deadline_fake": T("Süre dolunca gerçekten çekiliyor", "Actually withdraws at the deadline"),
          "other_sellers": T("Somut hacim / isim verir", "Gives concrete size / names"), "not_other_sellers": T("'Can't disclose' der, detay yok", "Says 'can't disclose', no detail"),
          "end_investor": T("Fiyattan çok hıza önem veriyor", "Cares more about speed than price"), "not_end_investor": T("Riski kendi kitabında tutmaya hazır", "Willing to warehouse the risk")},
 "tactics": ["false_deadline", "social_proof_claim", "extreme_anchor", "info_withholding"],
 "concepts": ["nego_batna", "pi_anchoring", "pi_doors_open", "aw_know_enemy", "aw_energy_timing", "se_influence_scarcity"],
 "fallback": {
   "warm": [T("Fair enough. Let me see what I can do on the level.", "Fair enough. Let me see what I can do on the level.")],
   "neutral": [T("Size is size, mate. The market won't absorb this at 3.", "Size is size, mate. The market won't absorb this at 3."),
               T("What's your client's real number?", "What's your client's real number?")],
   "defensive": [T("I can't disclose other flows, you know that.", "I can't disclose other flows, you know that.")],
   "hostile": [T("Then go shop it around. Good luck with the leak.", "Then go shop it around. Good luck with the leak.")],
   "yielding": [T("Okay, {offer} and we print now. Final.", "Okay, {offer} and we print now. Final.")],
   "deflect": [T("Trust me, there's demand on the other side too. Clock's ticking.", "Trust me, there's demand on the other side too. Clock's ticking.")]},
},
# ------------------------------------------------------------------ H. Social intelligence
{
 "id": "H1_networking", "category": "H", "environment": "networking", "difficulty": 2,
 "title": T("Fon yöneticisiyle ilk izlenim", "First impression with a fund manager"),
 "briefing": T("Bir sektör etkinliğinde, Londra merkezli bir hedge fonun portföy yöneticisi Elena bara doğru yürüyor. 2 dakikan var.",
               "At an industry event, Elena, a portfolio manager at a London hedge fund, is walking toward the bar. You have two minutes."),
 "objective": T("Merak uyandır, değer sun ve somut bir takip görüşmesi al — itici veya ısrarcı olmadan.",
                "Spark curiosity, offer value and get a concrete follow-up meeting — without being pushy."),
 "win": {"type": "rapport"},
 "npc": {"key": "pm_elena", "name": "Elena", "role": T("Hedge fon portföy yöneticisi", "Hedge fund portfolio manager"), "gender": "f", "age": 39,
   "look": {"skin": "#f1d3bd", "hair": "#a87b4f", "outfit": "#6b21a8"}, "voice": {"pitch": 1.12, "rate": 1.05},
   "traits": {"dominance": 65, "agreeableness": 50, "neuroticism": 30, "conscientiousness": 70, "openness": 75},
   "state": {"trust": 40, "respect": 45, "stress": 35, "anger": 0, "confidence": 75, "cooperation": 40},
   "hidden": {"objectives": [T("Türkiye'de güvenilir, hızlı bir yerel karşı taraf bulmak", "Find a reliable, fast local counterparty in Turkey")],
     "incentives": [T("Fon yeni bir gelişen piyasa kitabı açıyor", "The fund is opening a new EM book")], "risk_tolerance": 50, "status": 75,
     "leverage": [T("Çok sayıda broker ilgisi", "Lots of broker attention")], "info_gaps": [T("Yerel mikroyapı, VİOP baz fırsatları", "Local microstructure, VİOP basis opportunities")],
     "biases": ["herding"], "boundaries": [T("Satış konuşmasına tahammülü yok", "No patience for sales pitches")],
     "deception": 20, "perceived_threats": [T("Vaktini boşa harcamak", "Wasting her time")]},
   "opening": T("Sorry — I'm just grabbing a drink before the next panel.", "Sorry — I'm just grabbing a drink before the next panel.")},
 "hypotheses": [
   H("scanning", "Odayı tarıyor, ilgisi düşük", "She is scanning the room, low interest", 0.5, True, ["ask_question", "change_topic"]),
   H("seeking_local", "Yerel karşı taraf arıyor", "She is looking for a local counterparty", 0.3, True, ["ask_question", "reframe"]),
 ],
 "cues": {"scanning": T("Göz omzunun üstünden salona kayıyor", "Eyes drift past your shoulder"), "not_scanning": T("Gövdesi sana dönüyor", "Torso turns toward you"),
          "seeking_local": T("Türkiye ile ilgili somut soru", "Asks a concrete question about Turkey"), "not_seeking_local": T("Genel nezaket cümleleri", "Generic pleasantries")},
 "tactics": [],
 "concepts": ["as_charmer", "as_enter_spirit", "vj_representation", "se_rapport", "pi_social_norms"],
 "fallback": {
   "warm": [T("Interesting — we're actually looking at Turkey right now. Do you have a card?", "Interesting — we're actually looking at Turkey right now. Do you have a card?")],
   "neutral": [T("Mm. And what do you do exactly?", "Mm. And what do you do exactly?"), T("Right. Lots of people pitch me that.", "Right. Lots of people pitch me that.")],
   "defensive": [T("I'm sorry, I really don't take pitches at these events.", "I'm sorry, I really don't take pitches at these events.")],
   "hostile": [T("Excuse me.", "Excuse me.")],
   "yielding": [T("Send me a note — let's do 30 minutes next week.", "Send me a note — let's do 30 minutes next week.")],
   "deflect": [T("Hard to say, depends on many things.", "Hard to say, depends on many things.")]},
},
]

CATEGORIES = {
    "A": T("Gündelik etki", "Everyday influence"), "B": T("Güç dinamikleri", "Power dynamics"),
    "C": T("Pazarlık", "Negotiation"), "D": T("Psikolojik oyunlar", "Psychological games"),
    "E": T("Aldatmayı tanıma", "Deception recognition"), "F": T("Yüksek baskılı yüzleşme", "High-pressure confrontation"),
    "G": T("Finans ve kurumsal pazarlık", "Finance & institutional negotiation"), "H": T("Sosyal zekâ", "Social intelligence"),
    "I": T("Tanışma ve çekim", "Meeting & attraction"),
}
ENVIRONMENTS = {
    "boardroom": T("Yönetim kurulu odası", "Corporate boardroom"), "trading_floor": T("Yatırım bankası işlem salonu", "Investment bank trading floor"),
    "restaurant": T("Lüks restoran", "Luxury restaurant"), "social": T("Sosyal davet", "Social gathering"),
    "meeting": T("İş toplantısı", "Business meeting"), "negotiation": T("Özel pazarlık odası", "Private negotiation room"),
    "public": T("Kamusal yüzleşme", "Public confrontation"), "workplace": T("Ofis / iş yeri çatışması", "Workplace conflict"),
    "networking": T("Networking etkinliği", "Networking event"), "decision_room": T("Yüksek baskılı karar odası", "High-pressure decision room"),
    "street": T("Sokak / kişisel güvenlik", "Public street / personal safety"), "home": T("Ev / ilişki anlaşmazlığı", "Home / relationship dispute"),
}

NAMES = {"m": ["Emre", "Can", "Tolga", "Kaan", "Arda", "Oğuz", "Daniel", "Marco"],
         "f": ["Ece", "Zeynep", "Derya", "Aslı", "Nil", "Sophie", "Clara", "Leyla"]}


def get(sid):
    return next((copy.deepcopy(s) for s in SEEDS if s["id"] == sid), None)


def variant(seed: dict, rng: random.Random, level: int = 3) -> dict:
    """Personality-randomised variant used by daily training (offline)."""
    s = copy.deepcopy(seed)
    npc = s["npc"]
    for k in npc["traits"]:
        npc["traits"][k] = max(5, min(95, npc["traits"][k] + rng.randint(-15, 15)))
    shift = (level - 3) * 8
    npc["hidden"]["deception"] = max(0, min(100, npc["hidden"]["deception"] + shift))
    npc["traits"]["dominance"] = max(5, min(95, npc["traits"]["dominance"] + shift // 2))
    npc["state"]["anger"] = max(0, min(100, npc["state"]["anger"] + max(0, shift)))
    if "?" not in npc["name"] and rng.random() < 0.6:
        npc["name"] = rng.choice(NAMES[npc["gender"]])
        npc["key"] = npc["key"].split("_")[0] + "_" + npc["name"].lower()
    for h in s["hypotheses"]:
        h["prior"] = round(min(0.8, max(0.2, h["prior"] + rng.uniform(-0.1, 0.1))), 2)
    if "negotiation" in s:
        n = s["negotiation"]
        j = rng.uniform(-0.08, 0.08)
        n["npc_reservation"] = round(n["npc_reservation"] * (1 + j), 2)
    s["difficulty"] = level
    s["id"] = f"{seed['id']}~{rng.randint(1000, 9999)}"
    return s


def public_view(s: dict, lang: str = "tr") -> dict:
    """What the player is allowed to see before/while playing."""
    npc = s["npc"]
    out = {k: s[k] for k in ("id", "category", "environment", "difficulty", "title", "briefing", "objective", "win") if k in s}
    out["npc"] = {k: npc[k] for k in ("key", "name", "role", "gender", "age", "look", "voice", "opening") if k in npc}
    out["npc"].setdefault("voice", {"pitch": 1.0, "rate": 1.0})
    out["cast_id"] = s.get("cast_id")
    out["figure"] = s.get("figure")
    out["place_id"] = s.get("place_id")
    out["user_brief"] = s.get("user_brief")
    out["hypotheses"] = [{"id": h["id"], "text": h["text"], "prior": h["prior"]} for h in s["hypotheses"]]
    out["cues"] = s.get("cues", {})
    out["concepts"] = s.get("concepts", [])
    out["safety"] = s.get("safety", False)
    if "negotiation" in s:
        n = s["negotiation"]
        out["negotiation"] = {k: n[k] for k in ("unit", "player_wants", "player_target", "player_reservation", "npc_anchor")}
    out["media"] = s.get("media", {})
    out["dossier"] = s.get("dossier")
    if s.get("branched_from"):
        out["branched_from"] = s["branched_from"]
    return out


# Category I (meeting & attraction) lives in its own module
from scenarios_connection import CONNECTION_SEEDS  # noqa: E402

SEEDS.extend(CONNECTION_SEEDS)
from scenarios_approach import APPROACH_SEEDS  # noqa: E402
SEEDS.extend(APPROACH_SEEDS)
