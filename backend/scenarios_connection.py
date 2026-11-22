"""Kategori I — Tanışma ve çekim. Gerçekçi, saygılı tanışma senaryoları.
Kurgusal yetişkin karakterler. Başarı = karşı tarafın gönüllü 'evet'i ya da ilgi yoksa zarif bir çıkış.
Israrcılık, hazır 'tavlama' replikleri ve sinyalleri görmezden gelmek cezalandırılır."""
from scenarios import H, T

INTEREST_CUES = {
    "open_to_connect": T("Gövdesi ve ayak uçları sana dönüyor, soruya soruyla karşılık veriyor", "Torso and feet turn toward you, she answers with a question back"),
    "not_open_to_connect": T("Kısa cevaplar, bakış telefona ya da kapıya kayıyor, gövde yarı dönük", "Short answers, eyes drift to phone or door, body half-turned away"),
}

CONNECTION_SEEDS = [
# ------------------------------------------------------------------ I1 Moda kahve kuyruğu
{
 "id": "I1_moda_queue", "category": "I", "environment": "social", "difficulty": 3, "cast_id": "hf_83c816fe", "place_id": "pl_16f187ef",
 "title": T("Moda'da kahve kuyruğu", "The coffee queue in Moda"),
 "briefing": T("Cumartesi sabahı, Moda'da küçük bir kahveci. Önünde sırada sırt çantalı, trençkotlu bir kadın var ve tahtadaki menüye bakıyor. Sıra yavaş ilerliyor; yaklaşık iki dakikan var.",
               "Saturday morning, a small coffee shop in Moda. In front of you in the queue is a woman with a backpack and a trench coat, reading the chalkboard menu. The queue is slow; you have about two minutes."),
 "objective": T("Doğal bir sohbet başlat, onun gerçekten ilgilenip ilgilenmediğini oku. İlgi varsa sohbeti kahvenin ötesine taşı (numara, Instagram ya da yakında bir kahve). İlgi yoksa zarafetle çekil.",
                "Start a natural conversation and read whether she is genuinely interested. If she is, take it beyond the coffee (number, Instagram or a coffee soon). If she isn't, exit gracefully."),
 "dossier": T("Arka plan: Moda'nın cumartesi sabahı kalabalığı rahat, mahalleli bir ortam. Kuyruk, doğal ve kısa bir temas fırsatı sunar: ortak bir bağlam (menü, kahve) var ve süre sınırlı, bu yüzden baskı hissi düşük.\n"
               "Bildiklerin: Menüye uzun süre baktı, kararsız görünüyor. Kulaklık takmıyor. Tek başına.\n"
               "Bilmediklerin: Acelesi olup olmadığı, birini bekleyip beklemediği, sohbete açık olup olmadığı.\n"
               "Başarı ölçütü: Ya onun gönüllü 'evet'iyle iletişim bilgisi (ya da bir buluşma) ya da ilgisizlik sinyallerini erken fark edip sıcak bir şekilde ayrılmak.\n"
               "Ön okuma: Büyüleyici tipi (dikkati karşındakine ver), Anti-Baştan Çıkarıcı (ısrarcılık ve kendine odaklılık iter), LEAPS (dinle ve kendi sözlerinle yansıt), tanışmada kalibrasyon.",
               "Background: Moda on a Saturday morning is relaxed and local. A queue offers a natural, short window: shared context (the menu, coffee) and a time limit, so pressure feels low.\n"
               "You know: she's been looking at the menu for a while and seems undecided. No headphones. She's alone.\n"
               "You don't know: whether she's in a hurry, waiting for someone, or open to talking.\n"
               "Success: either her voluntary 'yes' to contact (or a meet-up), or spotting disinterest early and leaving warmly.\n"
               "Pre-reading: the Charmer (give attention), the Anti-Seducer (pushiness and self-focus repel), LEAPS, calibration when meeting someone."),
 "win": {"type": "connection"},
 "npc": {"key": "moda_defne", "name": "Defne", "role": T("Kuyruktaki kadın (iç mimar)", "Woman in the queue (interior designer)"), "gender": "f", "age": 29,
   "look": {"skin": "#d2a07c", "hair": "#5a3520", "outfit": "#c9b79a"}, "voice": {"pitch": 1.12, "rate": 1.05},
   "traits": {"dominance": 45, "agreeableness": 65, "neuroticism": 35, "conscientiousness": 55, "openness": 75},
   "state": {"trust": 40, "respect": 50, "stress": 25, "anger": 0, "confidence": 60, "cooperation": 40},
   "hidden": {"objectives": [T("Kahvesini alıp Moda sahilinde yürümek; yeni biriyle tanışmaya kapalı değil ama bunu aramıyor", "Get her coffee and walk by the Moda seafront; not closed to meeting someone but not looking for it")],
     "incentives": [T("İlginç, rahat ve saygılı biriyle keyifli bir sohbet", "A pleasant chat with someone interesting, relaxed and respectful")],
     "risk_tolerance": 55, "status": 50, "leverage": [T("İstediği an sohbeti bitirebilir", "She can end the conversation at any moment")],
     "info_gaps": [T("Senin niyetini ve ısrarcı olup olmayacağını bilmiyor", "She doesn't know your intent or whether you'll be pushy")],
     "biases": ["expectations"], "boundaries": [T("Hazır 'tavlama' replikleri ve fiziksel yakınlaşma", "Canned pick-up lines and getting physically close")],
     "deception": 5, "perceived_threats": [T("Rahatsız edici ısrar", "Uncomfortable persistence")]},
   "opening": T("(Menüye bakarak, kendi kendine) Flat white mı, cortado mu…", "(Looking at the menu, half to herself) Flat white or cortado…")},
 "hypotheses": [
   H("open_to_connect", "Sohbete ve tanışmaya açık", "She is open to talking and meeting", 0.5, True, ["ask_question", "free_speech", "empathize", "reframe"]),
   H("in_a_hurry", "Acelesi var / birini bekliyor", "She's in a hurry / waiting for someone", 0.4, False, ["ask_question"]),
 ],
 "cues": {**INTEREST_CUES,
          "in_a_hurry": T("Saate bakıyor, kapıya göz atıyor", "Checks the time, glances at the door"),
          "not_in_a_hurry": T("Sıra ilerlese de sohbeti sürdürüyor", "Keeps chatting even as the queue moves")},
 "tactics": [],
 "concepts": ["as_charmer", "as_anti_seducer", "vj_leaps", "conn_calibration", "conn_rejection"],
 "fallback": {
   "warm": [T("Haha, aslında ben de her seferinde aynı ikilemi yaşıyorum. Sen ne alıyorsun?", "Haha, I actually have the same dilemma every time. What are you getting?"),
            T("Moda'ya sık mı geliyorsun? Bu kahveciyi yeni keşfettim.", "Do you come to Moda often? I just discovered this place.")],
   "neutral": [T("Hmm, bilmiyorum, belki cortado.", "Hmm, not sure, maybe a cortado."), T("Evet, kalabalık bugün.", "Yeah, it's busy today.")],
   "defensive": [T("(Hafif gülümseyip menüye döner) Bakarız.", "(Small polite smile, turns back to the menu) We'll see."),
                 T("Kusura bakma, biraz dalgındım.", "Sorry, I was a bit distracted.")],
   "hostile": [T("Pardon, sadece kahvemi almak istiyorum.", "Sorry, I just want to get my coffee.")],
   "yielding": [T("Olur, Instagram'dan yaz bana. Sahilde bir kahve daha içeriz belki.", "Sure, message me on Instagram. Maybe another coffee by the sea.")],
   "deflect": [T("Hmm, şu an pek düşünmedim açıkçası.", "Hmm, I haven't really thought about that right now.")]},
},
# ------------------------------------------------------------------ I2 Kadıköy kafe, kitap okuyan kadın
{
 "id": "I2_kadikoy_book", "category": "I", "environment": "restaurant", "difficulty": 4, "cast_id": "hf_e4495554", "place_id": "pl_e4495554",
 "title": T("Kadıköy'de kitap okuyan kadın", "The woman reading in Kadıköy"),
 "briefing": T("Öğleden sonra, Kadıköy'de bir kafe. Pencere kenarında tek başına oturan bir kadın roman okuyor; kahvesi yarılanmış. Gözünü kitaptan kaldırıp bir an salona baktı, bakışlarınız kısa bir süre kesişti.",
               "Afternoon in a Kadıköy café. A woman sits alone by the window reading a novel; her coffee is half finished. She just looked up from her book for a moment and your eyes briefly met."),
 "objective": T("Onun kendi dünyasına saygı göstererek yaklaş, kısa ve samimi bir sohbet kur. Karşılıklı ilgi oluşursa tekrar görüşmek için bir yol aç; kitabına dönmek isterse zarafetle çekil.",
                "Approach while respecting her space and build a short, genuine conversation. If mutual interest forms, open a way to meet again; if she wants to return to her book, step back gracefully."),
 "dossier": T("Arka plan: Kitap okuyan biri 'meşgul' bir sinyal verir; yaklaşım zorlaşır. Bu yüzden kısa bir göz teması ve kitap, en doğal köprüdür. Ancak kitap üzerinden 'test' etmek ya da bilgiçlik taslamak ters teper.\n"
               "Bildiklerin: Göz teması kısa ama kaçırılmadı. Tek başına. Kitabın kapağı görünüyor.\n"
               "Bilmediklerin: Bölünmekten hoşlanıp hoşlanmadığı, bir ilişkisi olup olmadığı.\n"
               "Başarı ölçütü: Gönüllü bir 'evet' ya da kitabına dönme isteğini erken okuyup bölmeyi bırakmak.\n"
               "Ön okuma: Onların ruhuna gir (aynalama ile samimiyet arasındaki fark), uyum kurmak, tanışmada kalibrasyon, reddi zarafetle karşılamak.",
               "Background: someone reading signals 'busy', which makes an approach harder. A brief eye contact and the book are the most natural bridge, but quizzing her about the book or showing off backfires.\n"
               "You know: the eye contact was brief but not avoided. She's alone. The book cover is visible.\n"
               "You don't know: whether she minds being interrupted, whether she's in a relationship.\n"
               "Success: a voluntary 'yes', or reading early that she wants to go back to her book and stopping.\n"
               "Pre-reading: entering their spirit (mirroring vs sincerity), rapport, calibration, handling a no with grace."),
 "win": {"type": "connection"},
 "npc": {"key": "kadikoy_zeynep", "name": "Zeynep", "role": T("Grafik tasarımcı, kafede kitap okuyor", "Graphic designer reading in the café"), "gender": "f", "age": 27,
   "look": {"skin": "#e2b594", "hair": "#3a2416", "outfit": "#8a7a68"}, "voice": {"pitch": 1.1, "rate": 1.0},
   "traits": {"dominance": 40, "agreeableness": 60, "neuroticism": 45, "conscientiousness": 50, "openness": 85},
   "state": {"trust": 35, "respect": 50, "stress": 30, "anger": 0, "confidence": 55, "cooperation": 35},
   "hidden": {"objectives": [T("Kafa dinlemek; ilginç biri olursa kısa bir sohbete açık", "Unwind; open to a short chat if the person is interesting")],
     "incentives": [T("Kitaplar ve tasarım hakkında gerçek merakı olan biri", "Someone with genuine curiosity about books and design")],
     "risk_tolerance": 45, "status": 50, "leverage": [T("Kitabına dönerek sohbeti bitirebilir", "She can end it by returning to her book")],
     "info_gaps": [T("Senin bölme nedenini bilmiyor", "She doesn't know why you're interrupting")],
     "biases": ["expectations"], "boundaries": [T("Kitabı hakkında kendisini sınamak, bilgiçlik", "Being quizzed about her book, condescension")],
     "deception": 5, "perceived_threats": [T("Okuma zamanının elinden alınması", "Losing her reading time")]},
   "opening": T("(Kitaptan başını kaldırır, nötr ve hafif meraklı bir yüz ifadesiyle) Efendim?", "(Looks up from the book, neutral and slightly curious) Yes?")},
 "hypotheses": [
   H("open_to_connect", "Kısa bir sohbete açık", "She's open to a short chat", 0.45, True, ["ask_question", "free_speech", "empathize", "reframe"]),
   H("in_relationship", "Bir ilişkisi var", "She's in a relationship", 0.35, False, ["ask_question", "propose"]),
 ],
 "cues": {**INTEREST_CUES,
          "in_relationship": T("'Erkek arkadaşım da bu yazarı sever' gibi bir cümle", "A line like 'my boyfriend loves this author too'"),
          "not_in_relationship": T("Hafta sonu planlarından tek başına bahsediyor", "Talks about weekend plans in the singular")},
 "tactics": [],
 "concepts": ["as_enter_spirit", "se_rapport", "conn_calibration", "conn_rejection", "as_anti_seducer"],
 "fallback": {
   "warm": [T("Ah, okudun mu? Sonu beni biraz sarstı açıkçası. Sen ne okursun genelde?", "Oh, have you read it? Honestly the ending shook me a bit. What do you usually read?"),
            T("Tasarımcıyım, kapak tasarımına takıldım aslında, ilk o yüzden aldım.", "I'm a designer; I actually picked it up for the cover design.")],
   "neutral": [T("Evet, iyi gidiyor.", "Yeah, it's going well."), T("Hmm, olabilir.", "Hmm, could be.")],
   "defensive": [T("(Kitaba hafifçe döner) Kusura bakma, bölümü bitirmek istiyorum.", "(Turns slightly back to the book) Sorry, I'd like to finish this chapter."),
                 T("Bunu sınav gibi sormana gerek yok ama.", "You don't need to quiz me on it.")],
   "hostile": [T("Gerçekten okumaya devam etmek istiyorum, teşekkürler.", "I really want to keep reading, thanks.")],
   "yielding": [T("Tamam, numaramı vereyim; bitirince ne düşündüğünü yaz bana.", "Okay, let me give you my number; text me what you think when you finish it.")],
   "deflect": [T("Hmm, bakarız, belli olmaz.", "Hmm, we'll see, hard to say.")]},
},
# ------------------------------------------------------------------ I3 Levent kahve barı, tezgâh
{
 "id": "I3_levent_counter", "category": "I", "environment": "restaurant", "difficulty": 3, "cast_id": "hf_14c650f9", "place_id": "pl_797e7728",
 "title": T("Levent'te tezgâhta bekleyen kadın", "Waiting at the counter in Levent"),
 "briefing": T("Hafta içi öğle arası, Levent'te kalabalık bir kahve barı. Turkuaz tezgâhın önünde siparişini bekleyen şık bir kadın telefonuna bakıyor; barista isimleri karıştırıyor ve ikinizin siparişi gecikiyor.",
               "Weekday lunch break, a busy coffee bar in Levent. In front of the turquoise counter an elegant woman waits for her order, looking at her phone; the barista is mixing up names and both your orders are late."),
 "objective": T("Ortak durumu (geciken sipariş) doğal bir köprüye çevir. Kısa sürede güven ve merak oluştur. Uygunsa iletişim bilgisi al, değilse iş ortamına uygun bir zarafetle bitir.",
                "Turn the shared situation (the late order) into a natural bridge. Build trust and curiosity fast. If appropriate get her contact; if not, finish with grace suited to a work setting."),
 "dossier": T("Arka plan: İş bölgesinde, öğle arasında zaman kısıtlı ve insanlar 'iş modunda'. Profesyonel bir ortamda tanışmada ölçülülük daha da önemli.\n"
               "Bildiklerin: Şık giyimli, telefonla meşgul ama sık sık siparişe bakıyor. Gecikmeye hafif sinirli.\n"
               "Bilmediklerin: Toplantıya yetişip yetişmeyeceği, sohbete açık olup olmadığı.\n"
               "Başarı ölçütü: Hafif bir mizahla gerilimi paylaşmak, karşılıklı ilgi varsa somut ama baskısız bir sonraki adım.\n"
               "Ön okuma: Büyüleyici tipi, sosyal ve piyasa normları (bir iyiliği 'ödemeye' çalışma), tanışmada kalibrasyon.",
               "Background: in a business district at lunch, time is short and people are in 'work mode'; restraint matters even more.\n"
               "You know: she's elegant, busy on her phone but keeps checking her order, slightly annoyed by the delay.\n"
               "You don't know: whether she has a meeting to get to, whether she's open to talking.\n"
               "Success: sharing the moment with light humour; if there's mutual interest, a concrete but pressure-free next step.\n"
               "Pre-reading: the Charmer, social vs market norms (don't try to 'pay' for a favour), calibration."),
 "win": {"type": "connection"},
 "npc": {"key": "levent_ece", "name": "Ece", "role": T("Hukuk bürosunda kıdemli avukat", "Senior associate at a law firm"), "gender": "f", "age": 30,
   "look": {"skin": "#e4b796", "hair": "#2a1810", "outfit": "#121214"}, "voice": {"pitch": 1.08, "rate": 1.12},
   "traits": {"dominance": 65, "agreeableness": 50, "neuroticism": 40, "conscientiousness": 80, "openness": 60},
   "state": {"trust": 35, "respect": 50, "stress": 50, "anger": 10, "confidence": 75, "cooperation": 35},
   "hidden": {"objectives": [T("Kahvesini alıp 25 dakika sonraki toplantıya yetişmek", "Get her coffee and make a meeting in 25 minutes")],
     "incentives": [T("Kendinden emin ama saygılı, zamanına değer veren biri", "Someone confident but respectful who values her time")],
     "risk_tolerance": 50, "status": 70, "leverage": [T("Zaman kısıtı; istediği an 'toplantım var' diyebilir", "Time pressure; she can say 'I have a meeting' at any moment")],
     "info_gaps": [T("Senin kim olduğunu ve niyetini bilmiyor", "She doesn't know who you are or your intent")],
     "biases": ["social_vs_market"], "boundaries": [T("Kahvesini ısmarlayıp karşılığında ilgi beklenmesi", "Someone buying her coffee and expecting attention in return")],
     "deception": 10, "perceived_threats": [T("Toplantıya geç kalmak", "Being late for her meeting")]},
   "opening": T("(Baristaya) Pardon, 'Ece' için bir latte vardı, hâlâ hazır değil mi?", "(To the barista) Sorry, there was a latte for 'Ece', still not ready?")},
 "hypotheses": [
   H("open_to_connect", "Kısa bir sohbete ve tanışmaya açık", "She's open to a short chat and meeting", 0.45, True, ["ask_question", "free_speech", "reframe", "empathize"]),
   H("time_pressed", "Gerçekten acil bir toplantısı var", "She genuinely has an urgent meeting", 0.5, True, ["ask_question"]),
 ],
 "cues": {**INTEREST_CUES,
          "time_pressed": T("Saate bakıyor ve 'toplantım var' diyor", "Checks the time and mentions a meeting"),
          "not_time_pressed": T("Siparişi gelince bile tezgâhta kalıyor", "Stays at the counter even after her order arrives")},
 "tactics": [],
 "concepts": ["as_charmer", "bias_social_vs_market", "conn_calibration", "conn_rejection"],
 "fallback": {
   "warm": [T("Haha, bugün herkesin siparişi birbirine karışıyor galiba. Sen de buralarda mı çalışıyorsun?", "Haha, everyone's orders are getting mixed up today. Do you work around here too?"),
            T("Toplantım var ama… iki dakikam var.", "I have a meeting, but… I have two minutes.")],
   "neutral": [T("Evet, her gün böyle.", "Yeah, it's like this every day."), T("Hmm.", "Hmm.")],
   "defensive": [T("Kusura bakma, toplantıya yetişmem lazım.", "Sorry, I need to make a meeting."), T("Kahvemi ısmarlamana gerek yok, teşekkürler.", "No need to buy my coffee, thanks.")],
   "hostile": [T("Gerçekten acelem var.", "I really am in a hurry.")],
   "yielding": [T("Kartımı vereyim, cuma akşamüstü buralardayım genelde.", "Here's my card. I'm usually around here Friday afternoons.")],
   "deflect": [T("Bakarız, şu an kafam toplantıda.", "We'll see, my head is in the meeting right now.")]},
},
# ------------------------------------------------------------------ I4 Davet / ev partisi
{
 "id": "I4_party", "category": "I", "environment": "social", "difficulty": 4, "cast_id": "hf_569b10cb",
 "title": T("Arkadaş davetinde ilk sohbet", "First conversation at a friend's party"),
 "briefing": T("Bir arkadaşının Cihangir'deki evinde akşam daveti. Balkonun yanında, elinde kadehle tek başına duran bir kadın var; ev sahibinin iş çevresinden biri gibi görünüyor. Az önce ev sahibi ikinizi uzaktan 'tanışın siz' diye işaret etti ve uzaklaştı.",
               "An evening party at a friend's flat in Cihangir. Near the balcony a woman stands alone with a glass; she seems to be from the host's work circle. A minute ago the host waved at you both — 'you two should meet' — and walked off."),
 "objective": T("Ev sahibinin verdiği bağlamı doğal kullan, ortak noktalar bul ve sohbeti derinleştir. Karşılıklı ilgi oluşursa davetten sonra görüşmek için bir plan öner. Ortamın sosyal dengesini (ortak arkadaşlar) gözet.",
                "Use the host's introduction naturally, find common ground and deepen the conversation. If mutual interest forms, suggest meeting after the party. Respect the social balance (mutual friends)."),
 "dossier": T("Arka plan: Ortak arkadaş üzerinden tanışma, güveni hızlandırır ama sosyal riski de artırır: ısrar ya da uygunsuz bir davranış ortak çevrede duyulur.\n"
               "Bildiklerin: Ev sahibi tanıştırdı. Tek başına, rahat ama biraz yabancı hissediyor.\n"
               "Bilmediklerin: Neden yalnız durduğu, ilgisinin arkadaşça mı yoksa romantik mi olduğu.\n"
               "Başarı ölçütü: Karşılıklı merakla derinleşen bir sohbet ve gönüllü kabul edilen bir plan; ya da arkadaşça bir sohbette kalıp bunu zorlamamak.\n"
               "Ön okuma: Uyum kurmak, Büyüleyici tipi, sosyal kanıt (ortak arkadaşın etkisi), reddi zarafetle karşılamak.",
               "Background: meeting through a mutual friend speeds up trust but raises social stakes: pushiness travels through the shared circle.\n"
               "You know: the host introduced you. She's alone, relaxed but a bit out of place.\n"
               "You don't know: why she's alone, whether her interest is friendly or romantic.\n"
               "Success: a conversation that deepens with mutual curiosity and a plan she accepts freely; or staying friendly without forcing it.\n"
               "Pre-reading: rapport, the Charmer, social proof (the mutual friend), handling a no with grace."),
 "win": {"type": "connection"},
 "npc": {"key": "party_amara", "name": "Amara", "role": T("Ev sahibinin iş arkadaşı, mimar", "The host's colleague, an architect"), "gender": "f", "age": 33,
   "look": {"skin": "#5e3b2a", "hair": "#120c0a", "outfit": "#a3242a"}, "voice": {"pitch": 1.05, "rate": 1.0},
   "traits": {"dominance": 55, "agreeableness": 65, "neuroticism": 30, "conscientiousness": 60, "openness": 80},
   "state": {"trust": 50, "respect": 50, "stress": 25, "anger": 0, "confidence": 70, "cooperation": 45},
   "hidden": {"objectives": [T("Partide birkaç ilginç insanla tanışmak; ayrılıktan sonra yeni insanlara açık ama temkinli", "Meet a few interesting people; open to new people after a break-up but cautious")],
     "incentives": [T("Derin ve eğlenceli bir sohbet; kendini anlatmaya değil dinlemeye de yer açan biri", "A deep, fun conversation with someone who listens, not just talks")],
     "risk_tolerance": 50, "status": 55, "leverage": [T("Ortak arkadaş çevresi; kötü bir izlenim herkese yayılır", "Shared circle of friends; a bad impression spreads")],
     "info_gaps": [T("Senin ev sahibiyle yakınlığın ve niyetin", "How close you are to the host, and your intent")],
     "biases": ["herding"], "boundaries": [T("Eski ilişkisi hakkında sorgulanmak", "Being questioned about her past relationship")],
     "deception": 5, "perceived_threats": [T("Fazla hızlı yakınlaşma", "Moving too fast")]},
   "opening": T("Selin bizi tanıştırmaya çalışıyordu galiba. Merhaba, ben Amara.", "I think Selin was trying to introduce us. Hi, I'm Amara.")},
 "hypotheses": [
   H("open_to_connect", "Romantik olarak ilgilenebilir", "She could be romantically interested", 0.45, True, ["ask_question", "free_speech", "empathize", "reframe"]),
   H("cautious_after_breakup", "Yakın zamanda ayrılmış, temkinli", "Recently out of a relationship, cautious", 0.3, True, ["ask_question", "empathize"]),
 ],
 "cues": {**INTEREST_CUES,
          "cautious_after_breakup": T("'Bu aralar kendime vakit ayırıyorum' gibi bir cümle", "A line like 'I'm taking time for myself these days'"),
          "not_cautious_after_breakup": T("Gelecek planlarından rahatça bahsediyor", "Talks freely about future plans")},
 "tactics": [],
 "concepts": ["se_rapport", "as_charmer", "nu_herd", "conn_calibration", "conn_rejection"],
 "fallback": {
   "warm": [T("Gerçekten mi? Ben de o binanın restorasyonunda çalıştım! Hangi kısmı ilgini çekti?", "Really? I worked on that building's restoration! Which part caught your eye?"),
            T("Bu aralar kendime vakit ayırıyorum ama böyle sohbetler iyi geliyor.", "I'm taking time for myself these days, but conversations like this are nice.")],
   "neutral": [T("Evet, Selin'i üniversiteden tanırım.", "Yes, I know Selin from university."), T("Güzel bir ev, değil mi?", "Nice flat, isn't it?")],
   "defensive": [T("Bunu pek konuşmak istemiyorum açıkçası.", "I'd rather not talk about that, honestly."), T("Bir içki alıp geleyim.", "Let me grab a drink.")],
   "hostile": [T("Sanırım biraz fazla hızlı gidiyorsun.", "I think you're moving a bit too fast.")],
   "yielding": [T("Olur, Karaköy'deki o sergiye birlikte gidelim. Numaramı yazayım.", "Sure, let's go to that exhibition in Karaköy together. Let me give you my number.")],
   "deflect": [T("Bakarız, Selin'in partilerinde sık görüşürüz zaten.", "We'll see, we'll run into each other at Selin's parties anyway.")]},
},
# ------------------------------------------------------------------ I5 İlk buluşma soğuyor
{
 "id": "I5_first_date", "category": "I", "environment": "restaurant", "difficulty": 5, "cast_id": "hf_1dd8f4e5",
 "title": T("İlk buluşma soğuyor", "The first date is cooling"),
 "briefing": T("Bebek'te bir restoranda ilk buluşma. İlk yarım saat iyi geçti ama son on dakikada karşındaki kadın telefonuna iki kez baktı, cevapları kısaldı. Tatlı siparişi gelmek üzere.",
               "A first date at a restaurant in Bebek. The first half hour went well, but in the last ten minutes she has checked her phone twice and her answers got shorter. Dessert is about to arrive."),
 "objective": T("Soğumanın nedenini zorlamadan anla. Sohbeti yeniden canlandır. Uygunsa ikinci bir buluşmayı onun gönüllü kabulüyle planla. Değilse geceyi iyi bir izlenimle kapat.",
                "Understand why things cooled without forcing it. Revive the conversation. If it fits, plan a second date she freely accepts; if not, close the night on a good note."),
 "dossier": T("Arka plan: İlk buluşmalarda soğuma çoğu zaman ilgisizlikten değil; bir kaygıdan, dış bir sorundan ya da sohbetin tek taraflı hâle gelmesinden kaynaklanır. Ama gerçekten ilgisizlik de olabilir.\n"
               "Bildiklerin: İlk yarım saat iyiydi. Son on dakikada telefon, kısa cevaplar.\n"
               "Bilmediklerin: Telefonda ne olduğu, sohbetin onu sıkıp sıkmadığı, devam etmek isteyip istemediği.\n"
               "Başarı ölçütü: Sorunu nazikçe yüzeye çıkarmak (LEAPS), sohbeti ona açmak ve onun gerçek isteğine göre davranmak.\n"
               "Ön okuma: LEAPS, Ebeveyn–Yetişkin–Çocuk ego durumları (savunmaya geçmeden Yetişkin'den konuş), Anti-Baştan Çıkarıcı (kendine odaklılık), reddi zarafetle karşılamak.",
               "Background: on first dates, cooling is often not disinterest but worry, an outside problem or a one-sided conversation. It can also be genuine disinterest.\n"
               "You know: the first half hour went well; the last ten minutes, phone and short answers.\n"
               "You don't know: what's on her phone, whether the talk bored her, whether she wants to continue.\n"
               "Success: gently surfacing the issue (LEAPS), opening the conversation up to her, and acting on what she really wants.\n"
               "Pre-reading: LEAPS, Parent–Adult–Child (speak from the Adult without getting defensive), the Anti-Seducer (self-focus), handling a no with grace."),
 "win": {"type": "connection"},
 "npc": {"key": "date_mei", "name": "Mei", "role": T("Veri analisti, ilk buluşma", "Data analyst, first date"), "gender": "f", "age": 28,
   "look": {"skin": "#ecc8a8", "hair": "#0e0c0c", "outfit": "#e9e1d0"}, "voice": {"pitch": 1.12, "rate": 1.0},
   "traits": {"dominance": 45, "agreeableness": 60, "neuroticism": 55, "conscientiousness": 75, "openness": 65},
   "state": {"trust": 50, "respect": 50, "stress": 55, "anger": 5, "confidence": 50, "cooperation": 40},
   "hidden": {"objectives": [T("Ablasının hastaneden gelecek haberini bekliyor; buluşmadan keyif alıyor ama aklı bölünmüş", "Waiting for news from her sister at the hospital; enjoying the date but distracted")],
     "incentives": [T("Anlayışlı ve baskı yapmayan biri", "Someone understanding who doesn't pressure her")],
     "risk_tolerance": 40, "status": 50, "leverage": [T("Geceyi istediği an bitirebilir", "She can end the evening at any time")],
     "info_gaps": [T("Senin soğumayı nasıl yorumladığını bilmiyor", "She doesn't know how you're reading the cooling")],
     "biases": ["arousal"], "boundaries": [T("Telefonunu neden kontrol ettiğinin sorgulanması", "Being interrogated about checking her phone")],
     "deception": 15, "perceived_threats": [T("Kaba ya da ilgisiz görünmek", "Seeming rude or uninterested")]},
   "opening": T("(Telefonu masaya ters çevirerek) Pardon, ne diyordun?", "(Turning her phone face-down) Sorry, what were you saying?")},
 "hypotheses": [
   H("open_to_connect", "Aslında ilgili; dış bir kaygı var", "She is interested; there's an outside worry", 0.5, True, ["ask_question", "empathize", "free_speech"]),
   H("bored", "Sohbetten sıkıldı", "She's bored by the conversation", 0.4, False, ["ask_question", "change_topic", "reframe"]),
 ],
 "cues": {**INTEREST_CUES,
          "bored": T("Konu değişince bile ilgisi artmıyor", "Even a topic change doesn't lift her interest"),
          "not_bored": T("Sen ona soru sorunca canlanıyor, ayrıntı veriyor", "She lights up and gives detail when you ask about her")},
 "tactics": [],
 "concepts": ["vj_leaps", "gpp_ego_states", "as_anti_seducer", "conn_calibration", "conn_rejection"],
 "fallback": {
   "warm": [T("Aslında… ablam hastanede, bir haber bekliyorum. Kusura bakma, aklım orada. Ama seninle konuşmak iyi geliyor.", "Actually… my sister's in hospital and I'm waiting for news. Sorry, my mind's there. But talking to you helps."),
            T("Haha, tamam bunu ben de merak ettim. Sen nasıl karar verdin bu işe?", "Haha, okay, I'm curious about that too. How did you decide on this job?")],
   "neutral": [T("Evet, güzelmiş.", "Yes, that's nice."), T("Hmm, olabilir.", "Hmm, could be.")],
   "defensive": [T("Telefona bakmam seni rahatsız ettiyse kusura bakma.", "Sorry if me checking my phone bothered you."),
                 T("Bunu açıklamak zorunda mıyım?", "Do I have to explain that?")],
   "hostile": [T("Sanırım bu akşamı burada bitirsek iyi olacak.", "I think it's best if we end the evening here.")],
   "yielding": [T("Anlayışın için teşekkür ederim. Haftaya tekrar buluşalım mı, bu sefer tam aklım burada olur.", "Thank you for understanding. Shall we meet again next week? This time I'll be fully here.")],
   "deflect": [T("Bir şey yok, sadece yoğun bir hafta.", "Nothing, just a busy week.")]},
},
# ------------------------------------------------------------------ I6 Karaköy sergi açılışı
{
 "id": "I6_gallery", "category": "I", "environment": "social", "difficulty": 3, "cast_id": "hf_83c816fe", "place_id": None,
 "title": T("Karaköy'de sergi açılışı", "A gallery opening in Karaköy"),
 "briefing": T("Perşembe akşamı, Karaköy'de bir fotoğraf sergisinin açılışı. Elinde bir kadeh şarapla büyük bir siyah-beyaz fotoğrafın önünde tek başına duran bir kadın var; birkaç dakikadır aynı kareye bakıyor. Arkadaşları salonun öbür ucunda sohbet ediyor.",
               "Thursday evening, the opening of a photography exhibition in Karaköy. A woman with a glass of wine stands alone in front of a large black-and-white print; she has been looking at the same frame for minutes. Her friends are chatting at the other end of the room."),
 "objective": T("Fotoğrafı doğal bir köprü olarak kullan, onun bakışını ve düşüncesini merak et. Karşılıklı ilgi oluşursa sergiden sonra ya da başka bir gün için somut bir adım öner; arkadaşlarının yanına dönmek isterse zarafetle bırak.",
                "Use the photograph as a natural bridge and be curious about how she sees it. If mutual interest forms, suggest a concrete step after the show or another day; if she wants to rejoin her friends, let her go gracefully."),
 "dossier": T("Arka plan: Sergi açılışları sohbetin normal olduğu ortamlardır; insanlar zaten yorum paylaşmaya hazırdır. Risk, sanat üzerine bilgiçlik taslamak ya da onun yorumunu 'düzeltmek'.\n"
               "Bildiklerin: Tek başına, uzun süredir aynı fotoğrafa bakıyor, rahat bir duruşu var. Arkadaş grubu salonda.\n"
               "Bilmediklerin: Arkadaşlarıyla mı ayrılacağı, sohbete açık olup olmadığı, fotoğrafla kişisel bir bağı olup olmadığı.\n"
               "Başarı ölçütü: Onun bakış açısını gerçekten duyduğunu gösteren bir sohbet ve gönüllü bir 'evet' ya da grubuna dönme isteğini erken okumak.\n"
               "Ön okuma: Onların ruhuna gir, LEAPS (dinle, kendi sözlerinle yansıt), büyüleyici tip, tanışmada kalibrasyon.",
               "Background: openings are places where talking to strangers is normal; people are ready to share opinions. The risk is lecturing about art or 'correcting' her reading.\n"
               "You know: she is alone, has looked at the same print for a while, relaxed posture. Her friends are in the room.\n"
               "You don't know: whether she will leave with her friends, whether she's open to talking, whether the photo means something personal.\n"
               "Success: a conversation that shows you really heard her view, and a voluntary 'yes' — or reading early that she wants to go back to her group.\n"
               "Pre-reading: entering their spirit, LEAPS, the Charmer, calibration."),
 "win": {"type": "connection"},
 "npc": {"key": "karakoy_deniz", "name": "Deniz", "role": T("Mimar, sergiye arkadaşlarıyla gelmiş", "Architect, came with friends"), "gender": "f", "age": 36,
   "look": {"skin": "#cf9f7a", "hair": "#5b3a26", "outfit": "#26262a"}, "voice": {"pitch": 1.06, "rate": 1.0},
   "traits": {"dominance": 50, "agreeableness": 60, "neuroticism": 35, "conscientiousness": 60, "openness": 90},
   "state": {"trust": 40, "respect": 50, "stress": 20, "anger": 0, "confidence": 65, "cooperation": 42},
   "hidden": {"objectives": [T("Sergiyi gezip arkadaşlarıyla yemeğe çıkmak; ilginç biriyle tanışmaya açık", "See the show and go to dinner with friends; open to meeting someone interesting")],
     "incentives": [T("Kendi yorumunu merak eden, onu sınamayan biri", "Someone curious about her reading who doesn't test her")],
     "risk_tolerance": 55, "status": 55, "leverage": [T("Arkadaşlarının yanına dönebilir", "She can rejoin her friends")],
     "info_gaps": [T("Senin sanatı mı yoksa onu mu merak ettiğini bilmiyor", "She doesn't know if you're curious about the art or about her")],
     "biases": ["expectations"], "boundaries": [T("Bilgiçlik, yorumunun küçümsenmesi", "Lecturing, belittling her interpretation")],
     "deception": 5, "perceived_threats": [T("Sıkıcı bir 'sanat dersi'", "A boring 'art lecture'")]},
   "opening": T("(Fotoğraftan gözünü ayırmadan) Ne kadar bakarsan o kadar farklı bir şey görüyorsun, değil mi?", "(Without taking her eyes off the print) The longer you look, the more you see, right?")},
 "hypotheses": [
   H("open_to_connect", "Sohbete ve tanışmaya açık", "She is open to talking and meeting", 0.5, True, ["ask_question", "free_speech", "empathize", "reframe"]),
   H("leaving_with_friends", "Birazdan arkadaşlarıyla çıkacak", "She's about to leave with her friends", 0.45, True, ["ask_question"]),
 ],
 "cues": {**INTEREST_CUES,
          "leaving_with_friends": T("Arkadaşlarına doğru göz atıyor, 'birazdan yemeğe gidiyoruz' diyor", "Glances at her friends, says 'we're heading to dinner soon'"),
          "not_leaving_with_friends": T("Arkadaşları el sallasa da sohbete devam ediyor", "Keeps talking even when her friends wave")},
 "tactics": [],
 "concepts": ["as_enter_spirit", "vj_leaps", "as_charmer", "conn_calibration", "conn_rejection"],
 "fallback": {
   "warm": [T("Ben de onu düşünüyordum. Sence kadın kameraya mı bakıyor, fotoğrafçıya mı?", "I was thinking the same. Do you think she's looking at the camera or at the photographer?"),
            T("Mimarım, ışığın duvara düşüşüne takıldım açıkçası. Sen ne görüyorsun?", "I'm an architect, honestly I got stuck on how the light falls on the wall. What do you see?")],
   "neutral": [T("Evet, güzel bir kare.", "Yes, it's a nice frame."), T("Hmm, olabilir.", "Hmm, could be.")],
   "defensive": [T("Ben öyle görmedim ama neyse.", "That's not how I saw it, but anyway."), T("(Arkadaşlarına bakar) Sanırım beni bekliyorlar.", "(Looks at her friends) I think they're waiting for me.")],
   "hostile": [T("Kusura bakma, sergiyi kendi başıma gezmek istiyorum.", "Sorry, I'd like to see the show on my own.")],
   "yielding": [T("Arkadaşlarla yan sokakta yemekteyiz; istersen sonra bir kahve için yaz bana.", "We're having dinner around the corner; text me if you want to get a coffee some time.")],
   "deflect": [T("Bilmem, sanat yorumlamak zor iş.", "Who knows, interpreting art is hard.")]},
},
# ------------------------------------------------------------------ I7 Levent terası, gün içi
{
 "id": "I7_terrace_daytime", "category": "I", "environment": "street", "difficulty": 5, "cast_id": "hf_5bf4e0f0", "place_id": "pl_14268381",
 "title": T("Levent terasında gün içi", "Daytime at a Levent terrace"),
 "briefing": T("Cumartesi öğleden sonra, Levent'te sokağa bakan bir kahve terası. Yanındaki masada tek başına oturan genç bir kadın kulaklığının birini çıkarmış, telefonunda bir harita açık; sokak tabelalarına bakıp kaşlarını çatıyor. Ortak bir bağlam yok, bu en zor yaklaşım türü.",
               "Saturday afternoon, a coffee terrace facing the street in Levent. At the next table a young woman sitting alone has taken out one earbud and has a map open on her phone; she frowns at the street signs. There's no shared context, which makes this the hardest kind of approach."),
 "objective": T("Bağlamın az olduğu bir anda baskı yaratmadan doğal bir giriş yap, ilgisini oku. İlgi varsa sohbeti somut bir sonraki adıma taşı; kulaklığını geri takarsa ya da gövdesini çevirirse hemen ve sıcak bir şekilde geri çekil.",
                "Make a natural opening without pressure when there's little context, and read her interest. If there is interest, move to a concrete next step; if she puts the earbud back or turns away, withdraw immediately and warmly."),
 "dossier": T("Arka plan: Gün içi yaklaşımda karşı taraf hazırlıksızdır ve kaçış yolu sınırlı hissedebilir. Bu yüzden ilk cümlenin hafif, kolay reddedilebilir ve gerçek bir duruma dayalı olması gerekir (burada: haritaya bakıp kaybolmuş görünmesi).\n"
               "Bildiklerin: Tek başına, bir kulaklığı çıkarmış, bir yer arıyor gibi.\n"
               "Bilmediklerin: Birini mi beklediği, acelesi olup olmadığı, yabancıyla konuşmaktan hoşlanıp hoşlanmadığı.\n"
               "Başarı ölçütü: Yardım teklifini bir 'açılış kancası' gibi kullanmadan gerçekten yardımcı olmak; ilgi varsa ayrı bir sohbete geçmek, yoksa yardımı bitirip ayrılmak.\n"
               "Ön okuma: Sosyal ve piyasa normları (yardımın karşılığını bekleme), anti-baştan çıkarıcı, tanışmada kalibrasyon, reddi zarafetle karşılamak.",
               "Background: in a daytime approach she is unprepared and may feel she has few exits, so the first line must be light, easy to decline and based on a real situation (here: she looks lost on the map).\n"
               "You know: she's alone, one earbud out, looking for a place.\n"
               "You don't know: whether she's waiting for someone, in a hurry, or likes talking to strangers.\n"
               "Success: genuinely help without using the help as a hook; if there's interest, move into a separate conversation; if not, finish helping and leave.\n"
               "Pre-reading: social vs market norms (don't expect a return for help), the Anti-Seducer, calibration, handling a no."),
 "win": {"type": "connection"},
 "npc": {"key": "levent_ela", "name": "Ela", "role": T("Üniversite son sınıf, şehre yeni taşınmış", "Final-year university student, new in town"), "gender": "f", "age": 23,
   "look": {"skin": "#f0c6a8", "hair": "#a8452a", "outfit": "#2f7a52"}, "voice": {"pitch": 1.16, "rate": 1.08},
   "traits": {"dominance": 40, "agreeableness": 70, "neuroticism": 45, "conscientiousness": 45, "openness": 80},
   "state": {"trust": 32, "respect": 50, "stress": 40, "anger": 0, "confidence": 55, "cooperation": 38},
   "hidden": {"objectives": [T("Bir arkadaşının önerdiği plakçıyı bulmak; yeni çevre edinmeye açık", "Find a record shop a friend recommended; open to making new friends")],
     "incentives": [T("Şehri bilen, rahat ve sınırına saygılı biri", "Someone relaxed who knows the city and respects her limits")],
     "risk_tolerance": 50, "status": 40, "leverage": [T("Kulaklığını geri takıp konuşmayı kesebilir", "She can put the earbud back and end it")],
     "info_gaps": [T("Yardımın bir 'bahane' olup olmadığını bilmiyor", "She doesn't know whether the help is a 'pretext'")],
     "biases": ["social_vs_market"], "boundaries": [T("Yardımdan sonra borçlu hissettirilmek, takip edilmek", "Being made to feel indebted after help, being followed")],
     "deception": 5, "perceived_threats": [T("Yabancının ısrarı", "A stranger's persistence")]},
   "opening": T("(Telefona bakıp kendi kendine) Burası olması lazımdı ama…", "(Looking at her phone, to herself) It should be here, but…")},
 "hypotheses": [
   H("open_to_connect", "Sohbete ve tanışmaya açık", "She is open to talking and meeting", 0.35, False, ["ask_question", "free_speech", "empathize", "reframe"]),
   H("in_a_hurry", "Acelesi var / birini bekliyor", "She's in a hurry / waiting for someone", 0.5, False, ["ask_question"]),
 ],
 "cues": {**INTEREST_CUES,
          "in_a_hurry": T("Saate bakıyor, 'arkadaşım birazdan gelecek' diyor", "Checks the time, says 'my friend is coming soon'"),
          "not_in_a_hurry": T("Yeri bulduktan sonra da masada kalıyor", "Stays at the table even after finding the place")},
 "tactics": [],
 "concepts": ["bias_social_vs_market", "as_anti_seducer", "conn_calibration", "conn_rejection"],
 "fallback": {
   "warm": [T("Ah, çok iyi olur! Şehre yeni taşındım, her yer birbirine benziyor. Sen buralı mısın?", "Oh, that'd be great! I just moved here, everywhere looks the same. Are you from around here?"),
            T("Plak mı? Evet, sen de dinler misin?", "Records? Yes — do you listen too?")],
   "neutral": [T("Teşekkürler, buldum sanırım.", "Thanks, I think I found it."), T("Hmm, evet.", "Hmm, yes.")],
   "defensive": [T("(Kulaklığını geri takar) Tamam, sağ ol.", "(Puts the earbud back in) Okay, thanks."), T("Gerek yok, hallederim.", "No need, I'll manage.")],
   "hostile": [T("Lütfen, rahat bırakır mısın?", "Please, could you leave me alone?")],
   "yielding": [T("Instagram'ımı vereyim; plakçıdan bir şey alırsam sana da söylerim.", "Let me give you my Instagram; I'll tell you if I find something at the shop.")],
   "deflect": [T("Bilmem, bakarız.", "Don't know, we'll see.")]},
},
# ------------------------------------------------------------------ I8 doğum günü yemeği, yan koltuk
{
 "id": "I8_birthday_dinner", "category": "I", "environment": "restaurant", "difficulty": 2, "cast_id": "hf_381e2773", "place_id": None,
 "title": T("Doğum günü yemeğinde yan koltuk", "The seat next to you at a birthday dinner"),
 "briefing": T("Bir arkadaşının doğum günü yemeği, Nişantaşı'nda kalabalık bir masa. Yanına arkadaşının iş yerinden biri oturdu: kırklarının ortasında, rahat ve esprili bir kadın. Masa iki gruba bölündü, siz ikiniz biraz ortada kaldınız.",
               "A friend's birthday dinner, a big table in Nişantaşı. Next to you sits someone from your friend's workplace: a relaxed, witty woman in her mid-forties. The table has split into two groups and the two of you are left in the middle."),
 "objective": T("Ortak arkadaş bağlamında rahat bir sohbet kur, onun hikâyesini merak et. Yemeğin sonunda karşılıklı ilgi varsa ayrıca görüşmeyi öner; yoksa iyi bir masa arkadaşı olarak kal.",
                "Build a relaxed conversation in a shared-friend setting and be curious about her story. If there is mutual interest by the end, suggest meeting separately; if not, stay a good table companion."),
 "dossier": T("Arka plan: Ortak arkadaş ortamı güveni artırır ama sosyal riski de büyütür: ısrar ya da uygunsuz bir yaklaşım bütün masaya yayılır. Yaş farkı ve deneyim, onun klişelere karşı daha seçici olduğu anlamına gelir.\n"
               "Bildiklerin: Arkadaşının iş arkadaşı, esprili, masadaki iki gruptan da biraz uzak.\n"
               "Bilmediklerin: Bir ilişkisi olup olmadığı, sana karşı ilgisi, arkadaşlık mı yoksa daha fazlasını mı aradığı.\n"
               "Başarı ölçütü: Doğal bir bağ ve gönüllü bir 'evet' ya da sınırını okuyup sohbeti arkadaşça tutmak.\n"
               "Ön okuma: Uyum kurmak (Hadnagy), sürü davranışı (masanın etkisi), büyüleyici tip, tanışmada kalibrasyon.",
               "Background: a shared-friend setting raises trust but also social risk: pushiness spreads across the whole table. Her age and experience mean she is choosier about clichés.\n"
               "You know: she works with your friend, she's witty, a little apart from both groups at the table.\n"
               "You don't know: whether she's in a relationship, whether she's interested, whether she wants friendship or more.\n"
               "Success: a natural connection and a voluntary 'yes', or reading her limit and keeping it friendly.\n"
               "Pre-reading: rapport (Hadnagy), herd behaviour (the table's influence), the Charmer, calibration."),
 "win": {"type": "connection"},
 "npc": {"key": "nisantasi_elena", "name": "Elena", "role": T("Arkadaşının iş arkadaşı, pazarlama direktörü", "Your friend's colleague, marketing director"), "gender": "f", "age": 45,
   "look": {"skin": "#ecc4a6", "hair": "#c9a468", "outfit": "#cdbb9c"}, "voice": {"pitch": 1.02, "rate": 1.0},
   "traits": {"dominance": 60, "agreeableness": 65, "neuroticism": 30, "conscientiousness": 65, "openness": 75},
   "state": {"trust": 45, "respect": 50, "stress": 20, "anger": 0, "confidence": 75, "cooperation": 48},
   "hidden": {"objectives": [T("Keyifli bir akşam geçirmek; yeni biriyle tanışmaya kapalı değil", "Have a nice evening; not closed to meeting someone new")],
     "incentives": [T("Olgun, meraklı ve klişelerden uzak biri", "Someone mature, curious and free of clichés")],
     "risk_tolerance": 50, "status": 65, "leverage": [T("Masadaki diğer sohbete geçebilir", "She can switch to the other conversation at the table")],
     "info_gaps": [T("Senin niyetini ve arkadaşınla ne konuştuğunu bilmiyor", "She doesn't know your intent or what you've told your friend")],
     "biases": ["herding"], "boundaries": [T("Yaşı üzerine espri, iş arkadaşlarının önünde mahcup edilmek", "Jokes about her age, being embarrassed in front of colleagues")],
     "deception": 5, "perceived_threats": [T("Masanın dedikodusu", "Table gossip")]},
   "opening": T("(Gülümseyerek) Sanırım ikimiz de masanın 'tarafsız bölgesinde' kaldık.", "(Smiling) Looks like we've both ended up in the table's 'neutral zone'.")},
 "hypotheses": [
   H("open_to_connect", "Tanışmaya açık", "She is open to meeting", 0.55, True, ["ask_question", "free_speech", "empathize", "reframe"]),
   H("in_relationship", "Bir ilişkisi var", "She's in a relationship", 0.3, False, ["ask_question", "propose"]),
 ],
 "cues": {**INTEREST_CUES,
          "in_relationship": T("'Eşim de bu restoranı sever' gibi bir cümle", "A line like 'my partner loves this restaurant too'"),
          "not_in_relationship": T("Hafta sonu planlarını tek başına anlatıyor", "Describes weekend plans in the singular")},
 "tactics": [],
 "concepts": ["se_rapport", "nu_herd", "as_charmer", "conn_calibration", "conn_rejection"],
 "fallback": {
   "warm": [T("Haha, aynen. Sen Burak'ı nereden tanıyorsun? Ben iş yerinden, ama onun hakkında anlatacak çok hikâyem var.", "Haha, exactly. How do you know Burak? I know him from work, but I have plenty of stories about him."),
            T("Ben de geçen ay ilk kez tek başıma Lizbon'a gittim; hayatımın en iyi kararıydı.", "Last month I went to Lisbon alone for the first time; best decision of my life.")],
   "neutral": [T("Evet, güzel bir akşam.", "Yes, it's a nice evening."), T("Hmm, olabilir.", "Hmm, could be.")],
   "defensive": [T("Bunu masada konuşmasak mı?", "Shall we not talk about that at the table?"), T("(Diğer gruba döner) Neyse, pastaya ne kaldı?", "(Turns to the other group) Anyway, how long until the cake?")],
   "hostile": [T("Bence bu konuyu burada kapatalım.", "I think we should drop this here.")],
   "yielding": [T("Olur, Burak'tan numaramı alabilirsin, ya da ver telefonunu yazayım.", "Sure, you can get my number from Burak, or give me your phone and I'll type it.")],
   "deflect": [T("Bilmem, hayat sürprizlerle dolu.", "Who knows, life is full of surprises.")]},
},
]
