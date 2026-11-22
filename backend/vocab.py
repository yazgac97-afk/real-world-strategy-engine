"""Shared vocabularies: player moves, tones, NPC tactics, biases, non-verbal channels.
Every item carries book references so the analysis can cite sources.
Book keys: AW=The Art of War, PR=The Prince, GPP=Games People Play, AS=The Art of Seduction,
PI=Predictably Irrational, NU=Nudge, SE=Social Engineering (Hadnagy), AD=The Art of Deception (Gooch, novel), VJ=Verbal Judo.
"""

MOVES = {
    "ask_question":     {"tr": "Soru sor", "en": "Ask a question", "probe": 0.6, "aggr": 0.0, "rev": 0.95},
    "challenge":        {"tr": "İddiaya itiraz et", "en": "Challenge a claim", "probe": 0.5, "aggr": 0.45, "rev": 0.7},
    "set_boundary":     {"tr": "Sınır koy", "en": "Set a boundary", "probe": 0.2, "aggr": 0.25, "rev": 0.8},
    "request_evidence": {"tr": "Kanıt iste", "en": "Request evidence", "probe": 1.0, "aggr": 0.25, "rev": 0.9},
    "change_topic":     {"tr": "Konuyu değiştir", "en": "Change the topic", "probe": 0.1, "aggr": 0.0, "rev": 0.95},
    "stay_silent":      {"tr": "Sessiz kal", "en": "Stay silent", "probe": 0.4, "aggr": 0.05, "rev": 1.0},
    "empathize":        {"tr": "Empati kur", "en": "Empathize", "probe": 0.2, "aggr": 0.0, "rev": 0.95},
    "reframe":          {"tr": "Yeniden çerçevele", "en": "Reframe", "probe": 0.2, "aggr": 0.05, "rev": 0.9},
    "propose":          {"tr": "Ortak çözüm öner", "en": "Propose cooperation", "probe": 0.2, "aggr": 0.0, "rev": 0.85},
    "make_offer":       {"tr": "Teklif ver", "en": "Make an offer", "probe": 0.3, "aggr": 0.1, "rev": 0.5},
    "concede":          {"tr": "Taviz ver", "en": "Concede", "probe": 0.0, "aggr": 0.0, "rev": 0.25},
    "walk_away":        {"tr": "Uzaklaş / masadan kalk", "en": "Walk away", "probe": 0.0, "aggr": 0.1, "rev": 0.4},
    "seek_help":        {"tr": "Yardım / tanık çağır", "en": "Seek help / a witness", "probe": 0.0, "aggr": 0.1, "rev": 0.7},
    "free_speech":      {"tr": "Serbest konuşma", "en": "Free speech", "probe": 0.3, "aggr": 0.1, "rev": 0.85},
}

TONES = {
    "calm": {"tr": "Sakin", "en": "Calm"}, "warm": {"tr": "Sıcak", "en": "Warm"},
    "playful": {"tr": "Esprili", "en": "Playful"}, "firm": {"tr": "Kararlı", "en": "Firm"}, "assertive": {"tr": "Baskın", "en": "Assertive"},
    "aggressive": {"tr": "Saldırgan", "en": "Aggressive"},
}

# state deltas: trust, respect, stress, anger, confidence, cooperation
MOVE_EFFECT = {
    "ask_question":     (2, 1, 2, 0, -1, 2),
    "challenge":        (-3, 4, 6, 5, -3, -3),
    "set_boundary":     (0, 6, 3, 3, -2, -1),
    "request_evidence": (-2, 3, 7, 3, -4, -1),
    "change_topic":     (0, -1, -3, -3, 1, 0),
    "stay_silent":      (0, 1, 4, 0, -2, 0),
    "empathize":        (6, 1, -5, -8, 1, 4),
    "reframe":          (2, 2, -2, -4, 0, 5),
    "propose":          (3, 2, -2, -3, 1, 6),
    "make_offer":       (1, 2, 1, 0, 0, 2),
    "concede":          (3, -6, -3, -3, 6, 3),
    "walk_away":        (-3, 5, 4, 3, -5, -6),
    "seek_help":        (-4, 3, 6, -4, -8, -2),
    "free_speech":      (1, 1, 0, 0, 0, 1),
}
TONE_EFFECT = {
    "calm": (1, 1, -2, -3, 0, 1), "warm": (3, 0, -2, -3, 1, 2), "playful": (2, 1, -2, -2, 0, 3), "firm": (0, 3, 1, 1, -1, 0),
    "assertive": (-1, 3, 3, 3, -2, -1), "aggressive": (-7, -2, 8, 11, -3, -6),
}
STATE_KEYS = ("trust", "respect", "stress", "anger", "confidence", "cooperation")

# Adversarial NPC tactics (Module 6) — recognition + defensive counter
TACTICS = {
    "false_deadline": {"tr": "Sahte aciliyet / yapay son tarih", "en": "False deadline / manufactured urgency",
        "counter_tr": "Süreyi test et: kanıt iste, kendi zaman çizelgeni koy, acele kararı reddet.",
        "counter_en": "Test the clock: ask for evidence, set your own timeline, refuse rushed decisions.",
        "refs": [("SE", "Influence Tactics"), ("PI", "Keeping Doors Open"), ("AS", "Master the Art of the Bold Move")]},
    "authority_claim": {"tr": "Yetki iddiası", "en": "Claimed authority",
        "counter_tr": "Yetkiyi bağımsız kanaldan doğrula (geri arama, resmi dizin).",
        "counter_en": "Verify authority through an independent channel (call-back, official directory).",
        "refs": [("SE", "Pretexting"), ("SE", "Influence Tactics"), ("SE", "Prevention and Mitigation")]},
    "social_proof_claim": {"tr": "Sosyal kanıt iddiası ('herkes kabul etti')", "en": "Social-proof claim ('everyone agreed')",
        "counter_tr": "İsimsiz kalabalığı somutlaştır: kim, ne zaman, hangi şartla?",
        "counter_en": "Make the anonymous crowd concrete: who, when, on what terms?",
        "refs": [("NU", "Following the Herd"), ("SE", "Influence Tactics")]},
    "guilt_trip": {"tr": "Suçluluk baskısı", "en": "Guilt pressure",
        "counter_tr": "Duyguyu kabul et, sorumluluğu ayır; talebi kendi değerine göre değerlendir.",
        "counter_en": "Acknowledge the feeling, separate the responsibility; judge the request on its merits.",
        "refs": [("GPP", "Look How Hard I’ve Tried"), ("GPP", "See What You Made Me Do"), ("VJ", "Taking Crap with Dignity")]},
    "extreme_anchor": {"tr": "Uç çıpa", "en": "Extreme anchor",
        "counter_tr": "Çıpayı ciddiye alma; kendi gerekçeli çıpanı koy, nesnel kıyas iste.",
        "counter_en": "Don't legitimise it; place your own reasoned anchor and ask for objective benchmarks.",
        "refs": [("PI", "The Fallacy of Supply and Demand"), ("NU", "Biases and Blunders")]},
    "info_withholding": {"tr": "Bilgi saklama / asimetri", "en": "Information withholding",
        "counter_tr": "Açık uçlu sorular sor, varsayımlarını yüksek sesle test et.",
        "counter_en": "Ask open questions, test your assumptions out loud.",
        "refs": [("AW", "The Use of Spies"), ("SE", "Elicitation")]},
    "misleading_frame": {"tr": "Yanıltıcı çerçeve", "en": "Misleading framing",
        "counter_tr": "Çerçeveyi adlandır ve yeniden kur: aynı veriyi diğer açıdan söyle.",
        "counter_en": "Name the frame and rebuild it: restate the same data from the other side.",
        "refs": [("SE", "Altering Reality: Framing"), ("NU", "Biases and Blunders"), ("PI", "The Truth about Relativity")]},
    "flattery": {"tr": "Pohpohlama", "en": "Flattery",
        "counter_tr": "Teşekkür et, kararı iltifattan ayır.", "counter_en": "Say thanks, decouple the decision from the compliment.",
        "refs": [("PR", "How Flatterers Should Be Avoided"), ("AS", "The Charmer")]},
    "intimidation": {"tr": "Gözdağı", "en": "Intimidation",
        "counter_tr": "Mesafe, sakin ses, net sınır; tehlike varsa uzaklaş ve yardım iste.",
        "counter_en": "Distance, calm voice, clear boundary; if there is danger, withdraw and get help.",
        "refs": [("VJ", "The Crucible of the Street"), ("VJ", "The Five-Step Hard Style"), ("AW", "Variations in Tactics")]},
    "reciprocity_trap": {"tr": "Karşılıklılık tuzağı", "en": "Reciprocity trap",
        "counter_tr": "Küçük iyiliği büyük tavizle eşleme; değişimi açıkça fiyatla.",
        "counter_en": "Don't repay a small favour with a large concession; price the exchange explicitly.",
        "refs": [("SE", "Influence Tactics"), ("PI", "The Cost of Social Norms")]},
    "nibbling": {"tr": "Son dakika ufak talepler", "en": "Nibbling (late add-on demands)",
        "counter_tr": "Her ek talep için karşılık iste; paketi kapat.",
        "counter_en": "Ask for something in return for every add-on; close the package.",
        "refs": [("PI", "The Cost of Zero Cost")]},
    "game_yes_but": {"tr": "Oyun: 'Neden şunu yapmıyorsun — Evet ama'", "en": "Game: 'Why Don't You — Yes But'",
        "counter_tr": "Çözüm önermeyi bırak; 'Sen ne yapmayı düşünüyorsun?' diye sorumluluğu geri ver.",
        "counter_en": "Stop supplying solutions; hand ownership back: 'What do you think you'll do?'",
        "refs": [("GPP", "Why Don’t You – Yes But")]},
    "game_kick_me": {"tr": "Oyun: 'Tekmele Beni'", "en": "Game: 'Kick Me'",
        "counter_tr": "Ceza rolüne girme; davranışı tarif et, kişiyi değil.",
        "counter_en": "Refuse the punisher role; describe the behaviour, not the person.", "refs": [("GPP", "Kick Me")]},
    "game_nigysob": {"tr": "Oyun: 'Yakaladım Seni'", "en": "Game: 'Now I've Got You'",
        "counter_tr": "Küçük hatayı kabul et, orantısız öfkeye ortak olma.",
        "counter_en": "Own the small mistake; don't join the disproportionate outrage.",
        "refs": [("GPP", "Now I’ve Got You, You Son of a Bitch")]},
    "credit_taking": {"tr": "Başarıyı sahiplenme", "en": "Credit-taking",
        "counter_tr": "Kanıtı özelde göster, kamusal düzeltme için yüz kurtarıcı yol öner.",
        "counter_en": "Show evidence privately, offer a face-saving path to a public correction.",
        "refs": [("PR", "Concerning Cruelty And Clemency"), ("AW", "Attack by Strategem")]},
    "pretext": {"tr": "Sahte kimlik (pretexting)", "en": "Pretexting",
        "counter_tr": "Hikâyeyi değil kimliği doğrula; hassas bilgiyi hiçbir aciliyette verme.",
        "counter_en": "Verify identity, not the story; never release sensitive data under urgency.",
        "refs": [("SE", "Pretexting: How to Become Anyone"), ("SE", "Prevention and Mitigation")]},
}

BIASES = {
    "anchoring": {"tr": "Çıpalama", "en": "Anchoring", "refs": [("PI", "The Fallacy of Supply and Demand"), ("NU", "Biases and Blunders")]},
    "loss_aversion": {"tr": "Kayıptan kaçınma", "en": "Loss aversion", "refs": [("NU", "Biases and Blunders"), ("PI", "The High Price of Ownership")]},
    "status_quo": {"tr": "Statüko yanlılığı", "en": "Status-quo bias", "refs": [("NU", "Biases and Blunders"), ("NU", "Choice Architecture")]},
    "overconfidence": {"tr": "Aşırı güven", "en": "Overconfidence", "refs": [("NU", "Biases and Blunders")]},
    "endowment": {"tr": "Sahiplik etkisi", "en": "Endowment effect", "refs": [("PI", "The High Price of Ownership")]},
    "zero_price": {"tr": "Sıfır fiyat etkisi", "en": "Zero-price effect", "refs": [("PI", "The Cost of Zero Cost")]},
    "social_vs_market": {"tr": "Sosyal norm / piyasa normu çatışması", "en": "Social vs market norms", "refs": [("PI", "The Cost of Social Norms")]},
    "relativity": {"tr": "Göreceli kıyas", "en": "Relativity / decoys", "refs": [("PI", "The Truth about Relativity")]},
    "herding": {"tr": "Sürü davranışı", "en": "Herding", "refs": [("NU", "Following the Herd")]},
    "doors_open": {"tr": "Kapıları açık tutma", "en": "Keeping doors open", "refs": [("PI", "Keeping Doors Open")]},
    "expectations": {"tr": "Beklenti etkisi", "en": "Expectation effects", "refs": [("PI", "The Effect of Expectations")]},
    "arousal": {"tr": "Duygusal uyarılma altında karar", "en": "Hot-state decisions", "refs": [("PI", "The Influence of Arousal")]},
    "self_control": {"tr": "Erteleme / öz-denetim", "en": "Procrastination / self-control", "refs": [("PI", "The Problem of Procrastination and Self-Control"), ("NU", "Resisting Temptation")]},
    "distrust_cycle": {"tr": "Güvensizlik döngüsü", "en": "Cycle of distrust", "refs": [("PI", "The Cycle of Distrust")]},
}

EXPRESSIONS = ["neutral", "smile", "smirk", "frown", "anger", "fear", "contempt", "surprise", "sad"]
POSTURES = ["open", "closed", "lean_in", "lean_back", "turn_away", "arms_crossed", "hands_on_hips"]
GAZES = ["direct", "avert", "scan", "stare"]
GESTURES = ["none", "nod", "shake", "point", "palm_up", "shrug", "wave_off", "steeple"]

BOOK_KEYS = {
    "AW": r"art of war", "PR": r"\bprince\b", "GPP": r"games people play", "AS": r"art of seduction",
    "PI": r"predictably irrational", "NU": r"\bnudge\b", "SE": r"social engineering", "AD": r"art of deception",
    "VJ": r"verbal judo",
}
BOOK_NAMES = {
    "AW": "The Art of War — Sun Tzu (tr. L. Giles)", "PR": "The Prince — Machiavelli", "GPP": "Games People Play — Eric Berne",
    "AS": "The Art of Seduction — Robert Greene", "PI": "Predictably Irrational — Dan Ariely",
    "NU": "Nudge — Thaler & Sunstein", "SE": "Social Engineering — Christopher Hadnagy",
    "AD": "The Art of Deception — Patrick Gooch (novel)", "VJ": "Verbal Judo — George J. Thompson",
}
