"""Eray's existing Higgsfield assets (Soul V2 stills, generated Nov 2026), catalogued for the simulator.
Descriptions are taken from the original generation prompts. Images stream from the Higgsfield CDN and are cached
locally by the /api/hf proxy, so after first view they also work offline.
User edits (names, roles, video clips per expression) are stored in the settings table and merged on top."""
import copy
import json
import urllib.parse
import os

import db

CDN = "https://d8j0ntlcm91z4.cloudfront.net/user_3M3iX8JKoTXoTQUAk4aPovDgiLl/"


def C(id, file, name, gender, age, desc_tr, desc_en, look, roles):
    return {"id": id, "image": CDN + file, "name": name, "gender": gender, "age": age,
            "desc": {"tr": desc_tr, "en": desc_en}, "look": look, "roles": roles, "clips": {}}


CAST = [
    C("hf_2e38bb52", "hf_20261115_020559_2e38bb52-6d58-4a9c-af05-871717a9032f.png", "Leyla", "f", 48,
      "48 yaşlarında, uzun koyu saçlı, bordo kruvaze elbiseli şık kadın", "Elegant woman around 48, long dark hair, burgundy wrap dress",
      {"skin": "#d9a98a", "hair": "#1d1410", "outfit": "#6b1f2a"}, ["yatırımcı", "yönetim kurulu üyesi", "restoran sahibi"]),
    C("hf_83c816fe", "hf_20261115_020559_83c816fe-0d71-47d4-bb47-36eb42a0efeb.png", "Deniz", "f", 37,
      "Otuzlarının sonunda, zeytin tenli, dalgalı kestane saçlı; beyaz ipek bluz, kot", "Late-30s woman, olive skin, wavy chestnut hair, white silk blouse, jeans",
      {"skin": "#d2a07c", "hair": "#5a3520", "outfit": "#efece6"}, ["girişimci", "komşu", "danışan"]),
    C("hf_fe32bb4c", "hf_20261115_020559_fe32bb4c-73f3-431d-9d79-3d892f820cbd.png", "Nevin", "f", 52,
      "Elli yaşlarının başında, gümüş kısa küt saçlı; lacivert triko, camel pantolon", "Early-50s woman, chic silver bob, navy knit, camel trousers",
      {"skin": "#e4bea2", "hair": "#c9c9c9", "outfit": "#1f2a44"}, ["CFO", "hakim/arabulucu", "kurum müdürü"]),
    C("hf_6d27ad02", "hf_20261115_020549_6d27ad02-27e5-48bf-b837-a7d396afb901.png", "Murat", "m", 61,
      "Altmışlarının başında, gri saçlı ve kısa gri sakallı; kahverengi tüvit ceket", "Early-60s man, grey hair, short grey beard, brown tweed blazer",
      {"skin": "#d8a988", "hair": "#9a9a9a", "outfit": "#5a4330"}, ["CFO", "aile şirketi patronu", "profesör"]),
    C("hf_d23f34d1", "hf_20261115_020549_d23f34d1-029f-446d-85f6-dd20eaf14d08.png", "Sophie", "f", 55,
      "Ellilerinde, omuz boyu kül sarısı saçlı; lacivert trençkot", "Woman in her 50s, shoulder-length ash-blonde hair, navy trench coat",
      {"skin": "#ecc9b0", "hair": "#b9a37e", "outfit": "#1d2a42"}, ["yabancı banka müdürü", "denetçi", "diplomat"]),
    C("hf_f37e55fb", "hf_20261115_020549_f37e55fb-dada-4a2d-9f0d-55e83b6aa9b6.png", "Kerem", "m", 24,
      "Yirmilerinin başında, kısa kıvırcık saçlı genç adam; beyaz kapüşonlu, kot", "Young man in his early 20s, short curly hair, white hoodie, jeans",
      {"skin": "#6b4430", "hair": "#141010", "outfit": "#efefef"}, ["komşu", "stajyer", "sokakta tanımadık biri"]),
    C("hf_3d711261", "hf_20261115_020548_3d711261-6c6e-43c8-9ae1-bcc17a9059a9.png", "Selin", "f", 44,
      "Kırklarında, koyu dalgalı saçları toplu; gri takım elbise, beyaz bluz", "Woman in her 40s, dark wavy hair tied back, tailored grey suit",
      {"skin": "#d6a27e", "hair": "#20140e", "outfit": "#4b4f56"}, ["kıdemli portföy yöneticisi", "avukat", "İK direktörü"]),
    C("hf_569b10cb", "hf_20261115_020548_569b10cb-83c6-4233-b409-ede8b19e9631.png", "Amara", "f", 34,
      "Otuzlarında, doğal kıvırcık saçlı; diz boyu kırmızı elbise", "Woman in her 30s, natural curly hair, knee-length red dress",
      {"skin": "#5e3b2a", "hair": "#120c0a", "outfit": "#a3242a"}, ["networking etkinliğinde yatırımcı", "gazeteci", "rakip"]),
    C("hf_faa2a689", "hf_20261115_020548_faa2a689-4ff0-468e-9000-11a1e4c48dce.png", "Hakan", "m", 54,
      "Ellilerinde, iri yapılı, saçları seyrek; koyu gri yelek, lacivert kravat", "Heavy-set man in his 50s, thinning hair, dark grey waistcoat, navy tie",
      {"skin": "#d9a58a", "hair": "#5c4a3c", "outfit": "#3a3d42"}, ["aracı kurum genel müdürü", "zor müşteri", "ev sahibi"]),
    C("hf_1dd8f4e5", "hf_20261115_020548_1dd8f4e5-7436-4bc1-830f-79496aa6081e.png", "Mei", "f", 25,
      "Yirmilerinin ortasında, uzun düz siyah saçlı; krem triko", "Woman in her mid-20s, long straight black hair, cream knit sweater",
      {"skin": "#ecc8a8", "hair": "#0e0c0c", "outfit": "#e9e1d0"}, ["analist", "yeni tanışılan biri", "öğrenci"]),
    C("hf_e6fe009a", "hf_20261115_020548_e6fe009a-df85-47e9-8da7-5798523725a0.png", "Marco", "m", 36,
      "Otuzlarında, kısa koyu saçlı ve hafif sakallı; kolları kıvrılmış beyaz gömlek", "Mediterranean man in his 30s, short dark hair, light stubble, white shirt with rolled sleeves",
      {"skin": "#d2a07e", "hair": "#1a1410", "outfit": "#f0eeea"}, ["blok trader", "girişimci", "rakip satıcı"]),
    C("hf_14c650f9", "hf_20261115_020547_14c650f9-a73b-4c80-b4f9-91b511bc8fcc.png", "Ece", "f", 28,
      "Yirmilerinin sonunda, uzun koyu kahve saçlı; şık siyah elbise", "Woman in her late 20s, long dark-brown hair, elegant black dress",
      {"skin": "#e4b796", "hair": "#2a1810", "outfit": "#121214"}, ["davette tanışılan biri", "PR yöneticisi", "partner"]),
    C("hf_381e2773", "hf_20261115_020547_381e2773-49e9-46a1-b6dd-b8fd47ed3326.png", "Elena", "f", 45,
      "Kırklarının ortasında, omuz boyu sarı saçlı; bej blazer", "Woman in her mid-40s, shoulder-length blonde hair, beige blazer",
      {"skin": "#f0d0b8", "hair": "#d6b46e", "outfit": "#cdb89a"}, ["hedge fon PM", "yatırım komitesi üyesi", "yönetici"]),
    C("hf_9ae206ab", "hf_20261115_020547_9ae206ab-73dd-49dc-a6b2-f4bf339069f7.png", "Burak", "m", 41,
      "Kırklarında, düzgün koyu sakallı; bordo polo yaka", "Man in his 40s, neat dark beard, burgundy polo shirt",
      {"skin": "#b07a58", "hair": "#120e0c", "outfit": "#6a1e2c"}, ["ekip arkadaşı", "tedarikçi", "komşu"]),
    C("hf_5bf4e0f0", "hf_20261115_020547_5bf4e0f0-2cda-44c5-9843-7f1f10e5d256.png", "Ela", "f", 22,
      "Yirmilerinin başında, uzun kızıl saçlı; yeşil eşofman", "Woman in her early 20s, long red hair, green tracksuit",
      {"skin": "#f2d2bc", "hair": "#a0391c", "outfit": "#2f6b3e"}, ["spor salonunda tanışılan biri", "öğrenci", "yeni komşu"]),
    C("hf_e4495554", "hf_20261114_044101_e4495554-91d2-4c9a-bf76-f5295c6fff9d.png", "Zeynep", "f", 27,
      "27 yaşında grafik tasarımcı; Kadıköy'de bir kafede tek başına kitap okuyor", "27-year-old graphic designer reading alone in a Kadıköy café",
      {"skin": "#e2b594", "hair": "#3a2416", "outfit": "#8a7a68"}, ["kafede tanışılan biri"]),
]

PLACES = [
    {"id": "pl_797e7728", "image": CDN + "hf_20261115_012911_797e7728-fc7c-4354-b4bd-3abfd6e0fc10.png", "env": "restaurant",
     "name": {"tr": "Levent — kahve barı (iç mekân)", "en": "Levent — specialty coffee bar (interior)"},
     "desc": {"tr": "Turkuaz tezgâh, terrazzo, sıcak sarkıt lambalar, brunch yapan müşteriler", "en": "Turquoise counter, terrazzo, warm pendants, brunch crowd"}},
    {"id": "pl_14268381", "image": CDN + "hf_20261115_012910_14268381-dc44-4aa0-9b6e-ade5270881d6.png", "env": "street",
     "name": {"tr": "Levent — kahve dükkânı terası (sokak)", "en": "Levent — coffee shop terrace (street)"},
     "desc": {"tr": "Ağaçlı sakin ara sokak, koyu taş cephe, beyaz terasa sandalyeleri", "en": "Quiet tree-lined side street, dark stone facade, white terrace chairs"}},
    {"id": "pl_16f187ef", "image": CDN + "hf_20261114_045429_16f187ef-281f-4a88-a4e4-a6577fe03e0c.png", "env": "social",
     "name": {"tr": "Moda — kahve kuyruğu (birinci şahıs)", "en": "Moda — coffee queue (first person)"},
     "desc": {"tr": "Cumartesi sabahı; önünde sırada sırt çantalı, trençkotlu bir kadın", "en": "Saturday morning; a woman in a trench coat queues in front of you"}},
    {"id": "pl_e4495554", "image": CDN + "hf_20261114_044101_e4495554-91d2-4c9a-bf76-f5295c6fff9d.png", "env": "restaurant",
     "name": {"tr": "Kadıköy — kafe penceresi", "en": "Kadıköy — café window table"},
     "desc": {"tr": "Öğleden sonra ışığı, ahşap masa, kitap ve kahve", "en": "Afternoon light, wooden table, book and coffee"}},
]

# default casting of the seed scenarios
SEED_CAST = {"A1_neighbor": "hf_f37e55fb", "B1_credit": "hf_3d711261", "C1_fee": "hf_6d27ad02", "D1_yesbut": "hf_9ae206ab",
             "E1_pretext": "hf_83c816fe", "F1_parking": "hf_faa2a689", "G1_block": "hf_e6fe009a", "H1_networking": "hf_381e2773",
             "I1_moda_queue": "hf_83c816fe", "I2_kadikoy_book": "hf_e4495554", "I3_levent_counter": "hf_14c650f9",
             "I4_party": "hf_569b10cb", "I5_first_date": "hf_1dd8f4e5", "I6_gallery": "hf_83c816fe",
             "I7_terrace_daytime": "hf_5bf4e0f0", "I8_birthday_dinner": "hf_381e2773"}

ALLOWED_HOSTS = ("d8j0ntlcm91z4.cloudfront.net", "upload.higgsfield.ai", "cdn.higgsfield.ai")


def cast():
    edits = db.get_setting("cast_edits", {})
    extra = db.get_setting("cast_extra", [])
    out = []
    for c in copy.deepcopy(CAST) + extra:
        e = edits.get(c["id"], {})
        for k, v in e.items():
            c[k] = v
        out.append(c)
    return out


def places():
    return copy.deepcopy(PLACES) + db.get_setting("places_extra", [])


def get_cast(cid):
    return next((c for c in cast() if c["id"] == cid), None)


def get_place(pid):
    return next((p for p in places() if p["id"] == pid), None)


def edit_cast(cid, patch):
    edits = db.get_setting("cast_edits", {})
    cur = edits.get(cid, {})
    for k in ("name", "age", "gender", "roles", "clips", "desc"):
        if k in patch:
            cur[k] = patch[k]
    edits[cid] = cur
    db.set_setting("cast_edits", edits)
    return get_cast(cid)


def add_asset(kind, data):
    """kind: 'cast' or 'place'. Lets Eray add new Higgsfield images later by URL."""
    key = "cast_extra" if kind == "cast" else "places_extra"
    lst = db.get_setting(key, [])
    data["id"] = data.get("id") or f"{'hfx' if kind == 'cast' else 'plx'}_{len(lst)+1}"
    if kind == "cast":
        data.setdefault("look", {"skin": "#d9a98a", "hair": "#2a1d14", "outfit": "#2a2f38"})
        data.setdefault("clips", {})
        data.setdefault("roles", [])
    lst.append(data)
    db.set_setting(key, lst)
    return data


def apply_to_scenario(sc, cast_id=None, place_id=None):
    """Bind a cast member / place to a scenario: name, age, gender, look and media."""
    sc = copy.deepcopy(sc)
    cid = cast_id or sc.get("cast_id") or SEED_CAST.get(sc["id"].split("~")[0])
    c = get_cast(cid) if cid else None
    if c:
        sc["cast_id"] = c["id"]
        npc = sc["npc"]
        if not cast_id and sc["id"].split("~")[0] in SEED_CAST:
            npc["age"] = c["age"]                     # seed scenarios keep their character name
        else:
            npc.update({"name": c["name"], "age": c["age"]})
        npc["gender"] = c["gender"]
        npc["look"] = c["look"]
        npc["appearance"] = c["desc"]
    pid = place_id or sc.get("place_id")
    p = get_place(pid) if pid else None
    if p:
        sc["place_id"] = p["id"]
    sc["media"] = {"portrait": c["image"] if c else None, "clips": (c or {}).get("clips", {}),
                   "place_image": p["image"] if p else None, "place_name": p["name"] if p else None,
                   "scene_videos": scene_videos(sc["id"].split("~")[0])}
    return sc


# ---------------------------------------------------------------- scene videos (Bandersnatch-style)
# Per-scenario clips made in Higgsfield for one character in one place. Keys are "beats" the simulation picks from the
# character's state each turn: default, neutral, listening, talking, smile, laugh, thinking, closed, back_to_book, yes.
SCENE_BEATS = ["default", "neutral", "listening", "talking", "smile", "laugh", "thinking", "closed", "back_to_book", "yes",
               "talking_2", "listening_2", "smile_2", "closed_2"]   # *_2 = alternate takes, alternated by the player
_SV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene_videos.json")


def _scene_video_table():
    out = {}
    try:
        with open(_SV_FILE, encoding="utf-8") as f:
            out.update(json.load(f))
    except Exception:
        pass
    try:
        for k, v in (db.get_setting("scene_videos", {}) or {}).items():   # clips added from the app override the bundled list
            out.setdefault(k, {}).update(v)
    except Exception:
        pass
    return out


def scene_videos(scenario_id):
    return {k: v for k, v in (_scene_video_table().get(scenario_id) or {}).items() if k in SCENE_BEATS and v}


def set_scene_video(scenario_id, beat, url):
    if beat not in SCENE_BEATS:
        raise ValueError("unknown beat")
    url = (url or "").strip()
    if url and not (url.startswith("/media/") or (url.startswith("https://") and urllib.parse.urlparse(url).hostname in ALLOWED_HOSTS)):
        raise ValueError("scene video must be a local /media/ file or a Higgsfield CDN https link")
    t = db.get_setting("scene_videos", {}) or {}
    if url:
        t.setdefault(scenario_id, {})[beat] = url
    else:
        t.get(scenario_id, {}).pop(beat, None)
    db.set_setting("scene_videos", t)
    return scene_videos(scenario_id)
