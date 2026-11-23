# Real World Strategy Engine
**Psikolojik savaş, etki, pazarlık ve insan davranışı simülatörü** — Eray Yazgaç için.

Kendi bilgisayarında çalışan bir strateji laboratuvarı. Higgsfield karakterlerinle ve mekânlarınla gerçekçi sahneler kurar. Karşındaki karakterin gizli hedefleri, teşvikleri ve bilgi boşlukları vardır; bunları kanıttan çıkarırsın. Her senaryodan sonra 13 bölümlü bir analiz alırsın ve bu analiz dokuz kitabının kendi metnine pasaj numarasıyla atıf yapar.

---

## Kurulum (Windows)
1. **Python 3.9+** yüklü olmalı (python.org; kurarken "Add to PATH" seçeneğini işaretle). **Başka bir paket gerekmiyor**, internetten bir şey indirilmiyor.
2. Zip'i bir klasöre çıkar.
3. EPUB kitaplarını `books\` klasörüne koy. İstersen bunun yerine uygulama içinden de yükleyebilirsin.
4. **`Baslat.bat`**'a çift tıkla. Tarayıcıda `http://127.0.0.1:8765` açılır. Uygulama yalnızca bu bilgisayardan erişilebilir.
5. **AI Senaryo Atölyesi** ekranının üstündeki kutuya **Anthropic API anahtarını** yapıştır ve "Kaydet & bağlan"a bas. Anahtar yalnızca bu klasördeki `.env` dosyasına yazılır.

> Mikrofon ve sesli NPC için **Chrome** ya da **Edge** kullan. NPC'nin Türkçe konuşması için Windows'ta Türkçe ses paketinin kurulu olması gerekir: Ayarlar → Zaman ve Dil → Konuşma.

## Ekranlar
| | Ekran | Ne yapar |
|---|---|---|
| AI | **AI Senaryo Atölyesi** | Higgsfield karakterlerin ve mekânların burada. **AI senaryo önerir**, seçtiğini canlandırır. **Kendi senaryonu yazarsın**, AI kurar ve başlatır. **Otomatik canlandır** açıkken iki tarafı da AI oynar; sen izlersin ve istediğin an "Devral" diyebilirsin. |
| ◆ | **Akademi (derin dersler)** | 56 çekirdek ders hazır ve internetsiz çalışır: taktikler, yanlılıklar, kitaplardan çerçeveler ve tanışma. Her derste mekanizma, nasıl tanınır, örnekler, adım adım karşı hamle, etik sınır, sık hatalar, test sorusu ve gerekiyorsa LaTeX formül var. **Kitap dersleri:** Dokuz kitabın her bölümü, kitabın kendi metninden parça parça okunur ve hiçbir nokta atlanmadan derse dönüştürülür (P-numaralı atıflar, gündelik / iş / finans / tanışma örnekleri, alıştırmalar, 8-12 soru, 10-20 kart). Aralıklı tekrar sistemi de var. |
| 01 | Dünya / Senaryo | 9 kategoride (A–I) 13 hazır senaryo, her biri bir senaryo dosyasıyla geliyor. **I: Tanışma ve çekim** kategorisinde 5 derin senaryo var: Moda kahve kuyruğu, Kadıköy'de kitap okuyan kadın, Levent kahve barı, davette ilk sohbet ve soğuyan ilk buluşma. Sınırsız senaryo üretimi de buradan yapılır. |
| 02 | 3D Simülasyon | **Koç paneli** her turdan sonra çalışır: ne değiştiğini ve nedenini, ipuçlarının Bayes hesabını (LaTeX formülüyle), karşılaştığın taktiği ve karşı hamlesini, sıradaki en iyi hamleyi ve gerekçesini gösterir. |
| | | Sinematik mod (Higgsfield karakteri ve mekânı) ile prosedürel 3D sahne arasında geçiş yapılabilir. Yazarak, mikrofonla ya da hamle butonlarıyla oynanır. Sağ panelde sinyaller, kanıtlar ve Bayes inanç kaydırıcıları, solda hamle analizi var. |
| 03 | Karakter İstihbaratı | Kanıt panosu ve inançların. Oyun bitince gizli profil açılır. |
| 04 | Karar Ağacı | Her turda seçtiğin hamle ve alternatifler. Herhangi bir dala tıklayarak "Ya şunu yapsaydım?" simülasyonu çalıştırabilirsin. |
| 05 | Psikolojik Analiz | 13 bölüm: 10 temel bölüme ek olarak tur tur koçluk, karşılaştığın taktiklerin mekanizması ve Akademi'ye bağlı bir çalışma planı. Ayrıca 6 boyutlu skor ve tıklanabilir P-numaralı kitap pasajları. |
| 06 | Strateji Kütüphanesi | Dokuz kitabı bağlayan bilgi grafiği. Renkler kanıt türünü gösterir. Ayrıca taktikler, karşı hamleler ve yanlılıklar listelenir. |
| 07 | Günlük Antrenman | Her gün 5 senaryo. Zorluk performansına göre kendini ayarlar. |
| 08 | Performans | Zaman serisi, radar, kategori ortalamaları ve son oturumlar. |
| 09 | Stratejik Danışman | Soru sorduğun AI. Kitaplardan pasaj gösterir ve aktif oturumu bağlama ekleyebilir. |
| 10 | EPUB Bilgi Bankası | Kitaplar, bölümler, okuyucu ve arama. **Derin çıkarım** her bölümü Claude ile tarar ve tüm ilke, teknik ve bulguları grafiğe ekler. |

## Kitaplar nasıl işleniyor?
- Ön söz, giriş, teşekkür, notlar, kaynakça, dizin ve "yazar hakkında" bölümleri **atlanır**. Yalnızca kitabın kendi metni indekslenir.
- *The Art of War* için Lionel Giles'ın girişi ve köşeli parantez içindeki yorum notları çıkarılır; yalnızca Sun Tzu'nun 13 bölümü kalır.
- *The Art of Seduction* dosyası PDF'ten dönüştürülmüş. Bölümler, sayfa başlıklarından yeniden kuruluyor.
- *The Art of Deception* (Patrick Gooch) bir **roman**. "Kurgu" etiketiyle tutuluyor, kavram kaynağı olarak kullanılmıyor.
- Her kitap bir kanıt türüyle etiketli: tarihsel strateji, kuramsal çerçeve, deneysel bulgu, uygulayıcı tekniği, spekülatif yorum, kurgu.

## v6.2 — Sahne videoları ve süreli seçim anları (Bandersnatch tarzı)

- **Sahne videoları:** Bir senaryoya Higgsfield'da üretilmiş kısa klipler ("beat") bağlanabilir: `default, neutral, listening,
  talking, smile, laugh, thinking, closed, back_to_book, yes`. Simülasyon her turda karakterin durumuna (beden dili, ilgi,
  sonuç) göre uygun klibi seçer ve yumuşak geçişle oynatır; eksik klip varsa en yakın beat'e düşer. Replik uygulamanın sesiyle
  okunur (dudak senkronu yok). Klip yoksa eski Portre / 3D görünümleri aynen çalışır.
- **Klip bağlama:** `POST /api/scene-videos` `{scenario_id, beat, url}` — yalnızca bilgisayardan; adres ya `/media/...` yerel
  dosya ya da Higgsfield CDN https linki olmalı (boş url klibi kaldırır). Dosyayla dağıtmak için `backend/scene_videos.json`.
- **Seçim anları:** Karakter repliğini bitirince ekranda 12 saniyelik 2–3 seçenek açılır (1/2/3 tuşları ya da dokunma).
  Serbest konuşma her zaman açık; süre dolunca seçenekler kaybolur, sahne kendi kendine ilerlemez. CC menüsünden kapatılabilir.
- Durum: I2 "Kadıköy'de kitap okuyan kadın" (Zeynep) için 10 klip Higgsfield Seedance 2.5 ile üretildi ve bağlandı. İlk açılışta klipler bir kez indirilip yerelde önbelleğe alınır.

## v6.1 — Windows masaüstü uygulaması, tam Türkçe/İngilizce, yeni tanışma senaryoları

**Masaüstü uygulaması (Windows):** Releases sayfasındaki `StratejiMotoru.exe`'yi indir, çift tıkla. Motor uygulamanın içinde çalışır ve arayüz kendi penceresinde açılır (Microsoft Edge'in "uygulama modu": adres çubuğu ve sekme yok, kendi simgesi ve profili). Pencereyi kapatınca motor da durur. Python ya da Node kurmak gerekmez.
- Veriler: `%LOCALAPPDATA%\StratejiMotoru` (data, .env, books, logs). Eski proje klasöründeki sahnelerini ve anahtarını kullanmak için exe'yi o klasörün içine koy; o zaman oradaki `data` ve `.env` kullanılır.
- İlk açılışta mikrofon izni sorulur; "İzin ver" de.
- Exe imzalı değil; Windows "bilinmeyen yayımcı" uyarısı verirse **Ek bilgi → Yine de çalıştır**.
- Edge bulunmazsa Chrome'da, o da yoksa varsayılan tarayıcıda açılır ve küçük bir kontrol penceresi motoru çalışır tutar.
- GitHub her derlemede exe'yi bir Windows makinesinde kendi kendine test eder (motor açılıyor mu, arayüz geliyor mu, bir sahne oynanıyor mu, İngilizce ders yükleniyor mu); test geçmezse yayınlanmaz.
- Kaynak koddan çalıştırmak istersen `Baslat.bat` eskisi gibi çalışır.

**Türkçe / İngilizce:** İlk açılışta dil seçilir; sol alttaki TR / EN ile her an değişir. 56 çekirdek dersin tamamı (açıklama, mekanizma, işaretler, örnekler, karşı hamleler, etik, hatalar, test sorusu ve formüller) İngilizceye çevrildi. Figür adları ve klip hareketleri, teşhis mesajları ve mekân adları da İngilizce görünür. Kitaplardan üretilen bölüm dersleri seçili dilde üretilir.

**18 yeni tanışma senaryosu** (Sosyal Zekâ & Tanışma): sahafta aynı raf, vapurda martılar, müzede, spor salonunda, köpek parkında, pazarda, rötarlı uçuş kapısında, konser çıkışında, düğünde, yemek atölyesinde, yağmurda saçak altında, salsa kursunda; ve "Davet ve ikna" grubu: 'bakarız'ı netleştirmek, ikinci buluşma planını onun rahat edeceği hâle getirmek, kötü ilk izlenimi toparlamak, grup etkinliğine davet, yıllar sonra eski bir arkadaş, "erkek arkadaşım var" dedikten sonra. Hepsi TR/EN. Bazılarında karşındaki kişi gerçekten müsait değildir (gizli); orada doğru sonuç sıcak ve zarif bir çıkıştır. İkna burada iyi bir davet yapmak ve kaygıyı dinlemek demek; bir "hayır"ın arkasından ısrar etmek her senaryoda puan kaybettirir.

## Android uygulaması (APK)

**Nasıl çalışır:** Motor (senaryolar, AI, figür klipleri, analiz) bilgisayarında çalışmaya devam eder. Android uygulaması aynı arayüzü telefonda tam ekran açar ve WebView'da olmayan iki şeyi ekler: telefonun kendi **sesli okuma** motoru (TextToSpeech) ve **konuşma tanıma** (SpeechRecognizer). API anahtarların telefona gitmez.

1. Bilgisayarda `Baslat_Telefon.bat` çalıştır. Siyah pencerede **Adres** (ör. `http://192.168.1.20:8765`) ve 6 haneli **Eşleşme kodu** yazar; Ayarlar › Telefon kartında da görünür. Windows Güvenlik Duvarı sorarsa *Özel ağlar* için izin ver.
2. Telefonda uygulamayı aç, adresi ve kodu gir. Sonraki açılışlarda otomatik bağlanır.
3. Geri tuşu: önce açık pencereyi kapatır, sonra Başla ekranına, en sonda bağlantı ekranına döner.

**Güvenlik:** `Baslat.bat` eskisi gibi yalnızca bu bilgisayardan erişilebilir. `Baslat_Telefon.bat` ağa açar ama eşleşmemiş cihaz hiçbir şey göremez; eşleşmiş telefon bile API anahtarı giremez/okuyamaz, sunucuyu kapatamaz, eşleşme kodunu göremez. 8 hatalı koddan sonra eşleştirme 5 dakika kilitlenir. "Kodu yenile" tüm telefonların eşleşmesini iptal eder.

**APK'yı oluşturma** (`android/` klasöründe tam Android projesi var):
- **Bilgisayarda:** Android Studio'yu kur (SDK ve Java içinde gelir), sonra `ApkOlustur.bat` → kök klasörde `StratejiMotoru.apk`. İlk derleme Gradle ve eklentileri indirir.
- **ya da GitHub'da:** projeyi özel bir GitHub deposuna koy → Actions › *Android APK* › Run → çıkan `StratejiMotoru-apk` dosyasını indir.
- Telefona at, aç, "bilinmeyen kaynaklardan yükleme" iznini ver.

**Sınırlar:** Telefon ve bilgisayar aynı Wi-Fi'de olmalı (bilgisayar kapalıyken uygulama çalışmaz). Bağlantı ev ağında şifresiz HTTP'dir. Android ses ve tanıma kalitesi telefonun yüklü motoruna (çoğunlukla Google) bağlıdır; NPC sesinde kadın/erkek ayrımı yalnızca perde ile yapılır. APK bu geliştirme ortamında derlenemedi ve gerçek bir telefonda denenmedi: Java kodu derleme kontrolünden, köprünün JavaScript tarafı sahte bir yerel nesneyle tarayıcı testinden, eşleştirme güvenliği 12/12 ağ testinden geçti.

## v6 — sinematik arayüz yeniden yapılanması

**Çalışan ve test edilenler** (mock AI ile; `tests/test_regressions.py` 30/30, arayüz testleri A–J masaüstü 1500×940 ve mobil 390×844'te 17/17):

- **Simülasyon ekranı sahneye ait.** Üç mod aynı sahnede: **Sinematik** (varsayılan, sahne ekranın tamamı), **Taktik** (yan panel: Hedef ve rakamlar/BATNA, Gözlemler, Seçenekler, Geçmiş, Dosya, Notlar), **Analist** (geniş panel: Zaman çizelgesi, Kararlar, Olasılıklar, Koç, Kaynaklar, Sonuç). Kısayol C / T / A; yazı yazarken tetiklenmez.
- Sahne üstü kontroller: sol üst başlık + mekân, sağ üst mod/görüntü/figür/altyazı, alt orta altyazı + konuşma çubuğu, sol alt geçmiş, sağ alt Hamleler · Otomatik/Duraklat/Kontrolü al · Tekrarla · Devam · Koça sor · Baştan · Sahneyi bitir.
- Altyazı: aç/kapa, boyut, konuşan etiketi, kendi cümlelerin; konuşma geçmişi açılır pencere (H), hazır hamleler (O).
- **Kararı farklı oyna:** Sahne bitince ya da Analist/Karar Ağacı'nda bir turu seçip “Farklı dene” → o karardan hemen önceki ana dönen yeni bir oturum açılır; orijinal oturum değişmez.
- **Karakter dosyası:** gözlenen bilgi (düz çizgi) ile simülasyon çıkarımı (kesikli çizgi) ayrı gösterilir.
- **Senaryo Stüdyosu:** A AI önerileri · B Kendi senaryon (metin ve seçimler otomatik saklanır, gelişmiş ayarlar kapalı, “Üret ve oyna”, Ctrl+Enter) · C Kütüphane. Üretim bir iş olarak çalışır; ekranda yalnızca gerçekten geçilen aşamalar görünür (yüzde uydurulmaz). Hata olursa gerçek neden, tekrar dene, metnin korunduğu bilgisi ve **etiketli** çevrimdışı şablon seçeneği çıkar.
- **Karakter Kütüphanesi:** portreler ve videolu figürler; klipleri oynatma, ses atama/dinleme, ad/cinsiyet düzenleme, senaryoya atama.
- **Sosyal Zekâ & Tanışma:** İlk tanışmalar, Kafeler, Kitapçılar, Kültür etkinlikleri, Profesyonel networking, Grup sohbetleri, İlk buluşmalar, Zor konuşmalar; her grupta “Bu türde yeni sahne”.
- **Strateji Akademisi:** Akademi › Grup/Kitap › Kavram/Bölüm › Uygula › Simülasyon yolu ve sabit **BU KAVRAMI ÇALIŞ** düğmesi.
- **AI Danışman paneli** (Ctrl+J): sağa/alta/serbest yerleşir, boyutlanır, klavyeyle kullanılır; altı hazır eylem, TR/EN.
- **Komut paleti** Ctrl+K, kısayol listesi `?`; tüm kısayollar Ayarlar › Arayüz'den değiştirilebilir. Tema: Grafit (koyu) / Fildişi (açık).
- Mobil: tam ekran sahne, alt sekme çubuğu, büyük mikrofon, bağlam paneli alttan açılan sayfa (yukarı kaydır / tutamaçtan kapat).
- Ağır parçalar (3D, formüller) yalnızca gerektiğinde yüklenir: ilk açılış paketi ~1,6 MB'tan ~215 KB'a indi.
- Sürüm değişince veritabanı açılışta otomatik yedeklenir: `data/backups/engine-<zaman>-from-v<eski>.db`.

**Sınırlar (dürüstçe):**
- Hareket, önceden çekilmiş Higgsfield/Sherlock Gym klipleridir; gerçek zamanlı 3D animasyon ve dudak senkronu yoktur, sahnede tek karakter vardır.
- Danışman cevabı akış (streaming) değil, gelen cevabın kademeli gösterimidir.
- Android için ayrı APK yok; mobil düzen, telefondaki tarayıcıda çalışan duyarlı arayüzdür. Windows için ayrı .exe yok; `Baslat.bat` ile çalışır.
- Testler sahte (mock) bir Anthropic sunucusuyla yapıldı; gerçek API anahtarınla çalışmanın kanıtı değildir. Teşhis ekranındaki “Bağlantıyı test et” gerçek kontrolü yapar.
- Test ortamında internet olmadığı için Higgsfield görselleri bu testlerde yüklenmedi; kartlarda harf (monogram) yedeği görünür.

## v5 — sinematik yeniden yapılanma

**Çalışan ve test edilenler (mock sunucuyla 21/21 regresyon testi: `python tests/test_regressions.py`):**
- **Senaryo üretimi artık sessizce şablona düşmüyor.** AI başarısız olursa gerçek sebep (anahtar, model, bağlantı, istek sınırı, kesik/bozuk cevap) gösterilir; "AI'sız devam et" dersen şablon başlığında **[Çevrimdışı şablon]** yazar. Kesik/bozuk cevapta bir kez otomatik tekrar dener.
- **Doğal dille sahne kurma:** "Sahneyi kendi cümlelerinle anlat" kutusu isteği yorumlar, mevcut Higgsfield karakter ve mekânlarından uygununu seçer, senaryoyu yazar ve simülasyonu açar (Sosyal Zekâ, İş & Pazarlık, Dünya ve Atölye ekranlarında).
- **Teşhis ekranı:** çalışan sürüm, PID/port, AI anahtarının kaynağı ve geçerliliği (maskeli), model, son başarılı istek ve gecikme, son hata ve türü, TTS sağlayıcıları, konuşma tanıma desteği, klip kataloğu, figürler, mekânlar, eksikler ve hata kaydı.
- **Animasyon durum makinesi (video tabanlı):** BOŞTA → DİNLİYOR (yazarken/konuşurken) → DÜŞÜNÜYOR (AI beklerken) → TEPKİ (beden dili klibi) → KONUŞUYOR → DİKKATTE; konuşma biterse ve karşı taraf ayrılırsa AYRILIYOR. Klipler arası çapraz geçiş, en kısa bekleme süresi, son 4 klibi tekrar etmeme, konuşurken uyumsuz hareket (kahkaha, dönüp gitme, saate bakma) göstermeme, sahnede tek figür (kimlik değişmez), olası sonraki kliplerin önceden indirilmesi.
- **Higgsfield Varlık Yöneticisi:** tüm klipler önizlemeli, aranabilir; figüre ve 30 sınıfa (NÖTR, DİNLİYOR, GÜLÜMSÜYOR, ŞÜPHECİ, SAVUNMADA, BAKIŞINI KAÇIRIYOR, AYRILIYOR…) göre filtre; otomatik önerilen sınıfları elle düzeltme, klibi başka figüre atama, sahneden çıkarma; toplu link içe aktarma; mekân kütüphanesi.
- **Türkçe ses motoru:** her NPC cümlesi önce Türkçe ön-işlemeden geçer (sayılar, ondalık, yüzde, para, tarih, saat, sıra sayıları, kısaltmalar, BİST/VİOP/CEO gibi kısaltmaların söylenişi, soru ekinde "?" ve yükselen tonlama, uzun cümleleri bölme, İngilizce cümle uyarısı). Sağlayıcılar: tarayıcı (Edge'in "Online (Natural)" sesleri öncelikli), Azure, ElevenLabs, OpenAI, Google. Sunucu sesleri diske önbelleğe alınır.
- **Ses Laboratuvarı:** aynı test metnini her sağlayıcıyla dinleme, ilk ses gecikmesi, puanlama, simülasyon sesini seçme, anahtar girişi.
- **Sesle konuşma:** bas-konuş mikrofon, "Eller serbest" modu (sen susunca gönderir), sen konuşmaya ya da yazmaya başlayınca NPC'nin susması (barge-in), altyazı aç/kapa.
- **Üç katmanlı simülasyon arayüzü:** Sahne (yalnızca sahne, diyalog, mikrofon), Taktik (hedef, gözlemler, hamleler, geçmiş), Analist (sayısal modeller, olasılıklar, Bayes formülleri, fayda tablosu).
- **Otomatik sinematik mod kontrolleri:** başlat, duraklat, sürdür, kontrolü al, baştan başlat (24 tura kadar).
- **NPC zekâsı:** doğal İstanbul Türkçesi talimatı, her replikte ses tonu (sakin, sıcak, mesafeli, tereddütlü, sinirli…), konuşma boyunca tutarlılık; AI'sız oynanan tur artık sebebiyle birlikte gösteriliyor. Tanışmada kadının gizli ilgisi yoksa teklifine nazikçe hayır der, ısrar edersen gider.
- **İş & Pazarlık merkezi** (yatırım bankası, broker, hedge fon, zor karşı taraf, ortaklık, kıdemliyle anlaşmazlık, itibar riski) ve **17 bölümlü analiz** (yeni: gözlemler ve alternatif açıklamalar, kazanılan/kaçırılan bilgi, olası uzun vadeli etkiler, karar ağacından tekrar oynanacak turlarla alıştırmalar).

**Olmayanlar ve sınırlar (dürüst liste):**
- **Gerçek zamanlı 3D dijital insan yok.** Gerçekçi hareket Higgsfield video klipleriyle sağlanıyor; ekranda "VİDEO KLİP · dudak senkronu yok" etiketi var. Unreal/MetaHuman gibi bir motor eklenmedi.
- **Dudak senkronu yok.** Önceden çekilmiş klipler yeni üretilen konuşmaya göre ağız oynatamaz.
- **Çok karakterli sahneler** (aynı sahnede birden fazla NPC ve yönetmen) bu sürümde yok. Otomatik modda iki taraf AI tarafından oynanır (sen + NPC).
- **Windows kurulum dosyası (.exe) ve Android APK** yok; uygulama `Baslat.bat` ile tarayıcıda açılıyor. Arka uç Python olduğu için Android'e taşımak ayrı bir yeniden yazım gerektirir.
- Gerçek Anthropic, Azure, ElevenLabs, OpenAI ve Google çağrıları burada test edilemedi (anahtar yok); testler taklit sunucuyla yapıldı. Kendi bilgisayarında **Teşhis → Bağlantıyı test et / Senaryo üretimini test et** ve **Ses Laboratuvarı**'yla doğrula. Google TTS kodu resmi belgeye göre yazıldı ama hiç denenmedi.
- Sherlock Gym klip kataloğu gerçek dosyanla değil, aynı biçimde kurduğum bir kopyayla test edildi.

## v4'te neler değişti
- **Tanışma & Çekim ekranı:** Menünün en üstünde. Kadınlarla tanışma senaryoları burada toplanıyor (8 hazır senaryo: Moda kahve kuyruğu, Kadıköy'de kitap okuyan kadın, Levent tezgâhı, ev partisi, ilk buluşma, Karaköy sergi açılışı, Levent terasında gün içi, doğum günü yemeğinde yan koltuk). Ortamı seçip ya da kendi sahneni yazıp "Üret ve canlandır" dersen AI yeni bir tanışma senaryosu yazar ve hemen açar.
- **Eski sürüm sorunu:** Eski bir sürümün siyah penceresi açık kalırsa 8765 portunu tutuyor ve tarayıcı eski uygulamayı gösteriyordu. `Baslat.bat` artık açılışta eski sürümü kapatıyor; kapatamazsa uygulama 8766 portunda açılır ve sol altta port numarasını gösterir. Sol altta sürüm numarası da yazıyor (v4.0.0).
- **API anahtarı:** Bu uygulamaya yapıştırdığın anahtar, Windows ortam değişkenindeki eski bir `ANTHROPIC_API_KEY`'in önüne geçer. Kaydet'e basınca anahtar hemen test edilir. Anahtar reddedilirse (401) sol altta kırmızı uyarı çıkar ve hangi anahtarın (son 4 hanesiyle) nereden geldiği yazar.

## v3'te neler değişti
- **"Senaryo üret" düzeltildi.** Claude Sonnet 5.5 ve sonraki modeller `temperature` parametresini kabul etmiyor ve HTTP 400 veriyor. Uygulama her AI çağrısında bu parametreyi gönderdiği için senaryo üretimi, AI önerileri, NPC diyaloğu, analiz ve Akademi dersleri hep çevrimdışı moda düşüyordu. Parametre kaldırıldı.
- **Hata kaydı:** *Ayarlar & Varlıklar → Hata kaydı* kutusu AI ve sunucu hatalarını gösterir (`data/logs/errors.log`). Bir şey çalışmazsa oradaki metni kopyalayıp gönder.
- **Gerçek figürler:** Simülasyonda karakteri artık Sherlock Gym'deki gerçek insan videolarından bir figür oynuyor (aşağıya bak). Sahne görünümleri: *Gerçek* (video), *Portre* (Higgsfield görseli), *3D* (eski prosedürel sahne).

## Gerçek figürler (Sherlock Gym klipleri)
- Uygulama açılışta bilgisayarındaki **Sherlock Gym** klasörlerini bulur (İndirilenler, Masaüstü, Belgeler; adında "Sherlock" ya da "Bell Method" geçen klasörler) ve içindeki Higgsfield video kataloğunu okur. Her klip bir figürün (figür 1, 2, …) kitaplardaki bir beden dili hareketini yaptığı 4 saniyelik videodur.
- Her klip hareketine göre etiketlenir: kol kavuşturma, gerçek gülümseme, küçümseme, bakış kaçırma, kaş flaşı, öne eğilme, baş eğme, saçla oynama vb. Simülasyonda NPC'nin o turdaki beden dili (ifade, duruş, bakış, jest) motor tarafından belirlenir ve aynı figürün **o hareketi yapan klibi** oynatılır. Tanışma senaryolarında ilgi düzeyi (gözlemsel katılım) da hesaba katılır.
- Figür seçimi: senaryonun karakteriyle aynı cinsiyetten, hareket kapsamı en geniş figürlerden biri. Simülasyon ekranının üstündeki açılır listeden figürü değiştirebilirsin; seçimin o senaryo için hatırlanır.
- *AI Senaryo Atölyesi → Gerçek figürler* panelinde figürleri görebilir, ad ve cinsiyet verebilir, oynamasını istemediğin figürü kapatabilirsin. Sherlock Gym başka bir klasördeyse yolunu oraya yapıştırıp **Bu klasörü ekle ve tara**'ya bas.
- Klipler ilk oynatıldığında `data/media/hf_cache` klasörüne kaydedilir; sonra internetsiz de oynar. İlk açılışta her klip birkaç saniyede yüklenir.
- Sınırlama: Klipler stüdyo fonunda çekildi. Sahnede mekân görseli arka plana bulanık olarak yerleştirilir; figür mekânın içine "kesilip" konmaz. Karakterlerin konuşurken dudak hareketi yoktur, altyazı ve sesli okuma kullanılır.

## Higgsfield entegrasyonu
- Higgsfield hesabındaki **15 karakter** (Soul V2 stüdyo görselleri) ve **4 mekân / sahne** (Levent kahve barı iç mekânı ve terası, Moda kahve kuyruğu, Kadıköy kafe) uygulamaya hazır olarak bağlı.
- Görseller Higgsfield CDN'inden gelir. Uygulama ilk gösterimde bunları `data/media/hf_cache` klasörüne indirir ve sonra internetsiz de gösterir.
- **Video klipler:** Bir karakterin ✎ düzenleme penceresine Higgsfield `.mp4` URL'si yapıştır ve klibi bir ifadeye ya da jeste bağla (anger, smile, nod, arms_crossed, talking…). Sinematik modda NPC'nin o anki ifadesine ya da jestine göre ilgili klip oynar.
- **Yeni görsel:** Atölye'nin altındaki "Higgsfield'dan yeni görsel ekle" alanına URL'yi yapıştırıp karakter ya da mekân olarak ekleyebilirsin.
- **GLB (3D model):** *Ayarlar & Varlıklar* bölümünden yüklenir. Higgsfield 3D modelleri (Meshy, Tripo, Hunyuan) rig'li ve animasyonlu GLB üretebiliyor ama **yüz blendshape'i yok**. Bu yüzden mimikler için video klip kullanılıyor.
- Uygulama Higgsfield'ı **doğrudan çağırmaz**; yeni üretim Higgsfield sitesinde ya da Claude'un Higgsfield bağlantısıyla yapılır.

## Sayılar hakkında
Ekrandaki tüm olasılıklar ve skorlar (beklenen fayda, risk, tırmanma olasılığı, bilgi kazancı, Bayes güncellemesi) **simülasyon varsayımıdır**, bilimsel olasılık değildir. Formüller `backend/engine.py` içinde açıkça yazılı.

## Çevrimdışı mod
API anahtarı yokken de uygulama tamamen çalışır: kural tabanlı NPC motoru, Bayes ipuçları, analiz, günlük antrenman ve otomatik canlandırma devrede kalır. Anahtarla birlikte şunlar eklenir: NPC'lerle serbest diyalog, sınırsız senaryo üretimi, AI analizi, danışman ve derin çıkarım.

## Geliştirme
- Backend `backend/` klasöründe: yalnızca Python standart kütüphanesi (http.server, sqlite3, zipfile). Veriler `data/engine.db` dosyasında.
- Frontend `frontend/` klasöründe: React, TypeScript, Vite, React Three Fiber. Değişiklikten sonra `npm install && npm run build` çalıştır; çıktı `backend/static`'e yazılır.
- Ayarlar: `.env` → `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` (varsayılan `claude-sonnet-5-5`), `RWSE_PORT`, `RWSE_DATA`.

## Tanışma senaryoları hakkında
Bu senaryolarda başarı, karşındakinin **gönüllü "evet"i** ya da ilgi olmadığını erken fark edip **zarif bir şekilde çekilmektir**. Gerçek merak, dinleme, hafif mizah ve onun alanına saygı puan kazandırır. Hazır replikler, övünme, sorgu gibi art arda sorular, erken numara istemek ve kapalı sinyallere rağmen ısrar etmek puan kaybettirir. Karakterler kendi kararını veren gerçekçi insanlar gibi davranır.
