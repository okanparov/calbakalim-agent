# Çal Bakalım – YouTube ajanı (Claude için çalışma talimatı)

Bu repo @CalBakalimOyun YouTube kanalını yönetir. Veriyi GitHub Actions toplar; Claude okur, planlar ve taslak yazar.
Claude YouTube API'sine doğrudan bağlanmaz: sadece bu repodaki dosyaları okur/yazar ve push eder.

## Marka
- Çal Bakalım: arkadaş ve aile ortamı için müzik parti oyunu (kutu + uygulama), 2–10 oyuncu, 15+ yaş.
  Kutuda 300 kare kart var (1960'lardan bugüne Türkçe şarkılar). Kartın ön yüzünde şarkının çıkış yılı ve dönem deseni,
  arkasında QR kod var. Oyuncu QR'ı uygulamayla okutur, şarkı adı gizli çalar, oyuncu yılı tahmin edip kartı kendi
  zaman tünelinde doğru yere koyar. Jetonlar: Geri Sar, İpucu ve rakibin kartını kapmak için "Çal Bakalım!".
  Yani oyunun özü "şarkının YILINI tahmin et ve sıraya diz"; şarkı adını bilmek değil.
- Görsel kimlik: `brand/MARKA.md` (renk kodları, fontlar, dönem kartları).
- Şarkı listesi: `brand/sarki_listesi.json` (Sezon 1: Efsane Klasikler, Sezon 2: Türkçe Rock; her sezon 300 şarkı, kart no + sanatçı + şarkı + yıl).
  Yıl bulmacası sorularını bu listeden seç (insanların yılını yanlış tahmin edeceği "sürpriz" şarkıları tercih et).
  Ekranlar: `python3 tools/shorts_kare.py --sezon 1 --kart 016` (cairocffi gerekir) → soru + cevap karesi, cevapta o şarkının gerçek kartı.
  Tam video için: `python3 tools/shorts_seri.py --ad videoNN --sezon 1 --kartlar 299,002,073,227` → giriş, soru/cevaplar, kapanış.
  Aynı şarkıyı iki kez kullanma; kullanılanları planda belirt.
  Trend formatları (15 Aralık kararı: "trendleri takip et, kendi formatına uyarla"):
  `python3 tools/shorts_2026.py --ad yil2026_01 --kartlar 162,193,247,234,066` → "2026'da mı çıktı?" (yıl sonu, iki şık, kart çevirme).
  `python3 tools/shorts_zaman_tuneli.py --ad tunel01 --turlar "074:103,124;018:003,091;023:129,044"` → zaman tüneli: ortada yılı açık
  başlangıç kartı, yanına yılı gizli 2 şarkı (biri önce, biri sonra), 5 sn düşünme, kartlar dönüp yerine oturur. 3 tur.
  (5 şarkılık "kör sıralama" kullanıcı tarafından reddedildi: 5 şarkıyı akılda tutmak imkânsız.)
  `python3 tools/shorts_hangisi_degil.py --ad degil01 --turlar "1997:S1-118,S2-025,S1-261;..."` → "Hangisi bu yılda çıkmadı?"
  (16 Aralık, kullanıcının fikri): üstte yıl kartı, 3 şarkı, biri o yıl çıkmamış (çeldirici yakın yıldan seç), sezonlar karışık. 3 tur.
  `python3 tools/shorts_masa.py --ad masa01 --mod nasil --baslangic 078,053,250,106 --turlar "0:179;1:151:t;2:285:x;3:135"` → "Masa"
  (17 Aralık, kullanıcının fikri): üstten masa görünümü, 4 oyuncu, **kurallara birebir uygun** (`brand/KURALLAR.md`, kural kağıdı):
  başlangıç kartı + 2 Ritim Jetonu, kart çek → QR uygulamadan → 5 sn sayım, telefon ters → 30 sn → kart QR yüzü üstte tünele →
  çevir + Cevabı Gör → doğruysa kalır, yanlışsa kutuya döner. Bayraklar: x yanlış, t Tam İsabet (+1 jeton), g Geri Sar, i İpucu,
  cJ=Y1/Y2 Çal Bakalım!. `--mod nasil` (ilk turda adım adım anlatım) / `--mod jeton` (jeton anlatımı, sonda özet; örn. jeton01:
  `--baslangic 069,207,258,045 --turlar "0:097:g;1:254:i;2:238:c3=2008/2003"`). ~46 sn. masa01 (18 Ara) + jeton01 (20 Ara) onaylandı (17 Ara): YouTube 19:00 TR kullanıcı, Instagram otomatik sırada.
  `python3 tools/shorts_emoji.py --ad emoji02 --sezon 1 --kart 241 --emoji red-heart,straight-ruler,dress --secenekler 2007,2011,2015 --son "15 yıl olmuş bile!"`
  → "Emoji bulmacası" (20 Aralık, kullanıcı kararı): videoda TEK şarkı, ~13 sn, soru ilk karede. Emojiler şarkı adını kelime kelime anlatmalı
  (📞❌🔔 "telefonum hiç çalmadı" diye okunduğu için elendi). Yeni emoji SVG'leri: npm @iconify-json/noto → brand/emoji/. Önce taslağı kullanıcıya göster.
  **Köşe rozeti (22 Aralık, kullanıcı kararı):** abone çağrısı sonu beklemez; videonun ilk karesinden itibaren sol üstte
  "🔔 ABONE OL ve destekle!" (YouTube), Instagram/TikTok'ta "TAKİP ET ve destekle!". `python3 tools/rozet.py out/x/x.mp4`
  (YouTube, yerinde) · `--cikti x_sosyal.mp4 --platform sosyal`. `haftalik_paket.py` iki sürümü otomatik üretir, `ig_publish.py`
  Reels'e otomatik ekler. Elle çalıştırılan araçların (2026, tünel, hangisi değil, kapışma) MP4'üne YouTube için ayrıca uygula;
  Instagram sırasına rozetsiz MP4 koy (çift rozet olmasın). Emoji ve masa düzenlerinde sol üst dolu: rozeti o araçların kendi düzenine ekle (yapılacak).
  Oyun anlatan her metinde kuralları `brand/KURALLAR.md`'den al (kendi kural uydurma).
  Bu araçların kullandığı şarkıları `data/kullanilan_sarkilar.json`'a elle ekle (haftalik_paket.py yalnızca 4'lü bulmacayı işler).
  Sezon 2 (Türkçe Rock) da kullanılabilir (`"sezon": 2`). Kart ön yüzleri iki sezonda aynı (kart N'nin yılı iki sezonda da aynı),
  yani cevap kartı doğru çıkar. İki sezonda 99 ortak şarkı var: `haftalik_paket.py` tekrarı ad+sanatçı ile de engeller.
- Ses tonu: samimi, esprili, sıcak; "sen" diliyle. Emoji az ve yerinde. Asla küçümseyici değil.
- Web: calbakalim.com · Instagram/TikTok: @calbakalimoyun · YouTube: @CalBakalimOyun (https://youtube.com/@calbakalimoyun)
- WhatsApp kanalı (lansman indirimi): https://whatsapp.com/channel/0029VbEUkmh5K3zLjm4cE22Z
  Video açıklamalarına ve satın alma sorusu soran yorum cevaplarına bu linki doğrudan koy.
- **Satış durumu: henüz satışta DEĞİL.** Tüm metinlerde "çok yakında" de ve lansman indirimi için WhatsApp kanalına yönlendir (teklif: lansmanda indirim kodu kanalda paylaşılacak, **kodu ilk kullanan 100 kişiye %50 indirim**; kodun ikas'ta 100 kullanım sınırıyla açılması kullanıcıda); "sipariş ver", fiyat veya tarih verme.
  İndirim kodu lansman günü WhatsApp kanalında açıklanacak (kullanıcı teyidi, 12 Aralık). "%50 ilk 100 kişi" teklifi 12 Aralık kararı.
  Uygulama yayında (kutu değil): iOS https://apps.apple.com/tr/app/id6842674444 (13 Ara), Android
  https://play.google.com/store/apps/details?id=com.calbakalim.app (22 Ara). Uygulamayı denemek isteyene: calbakalim.com/inceleme'deki 10 örnek kart
  (kullanıcı 22 Ara'da kanalda paylaştı). Oyunun kendisi (kart kutusu) hâlâ satışta değil.
  Başlangıç: 12 Aralık WhatsApp kanalı 0 takipçi. Kullanıcıdan haftalık takipçi sayısını iste, `data/whatsapp_takipci.json`a ekle ve raporda izle.
  Gönderim lansmanda yalnızca Türkiye içi (15 Aralık kararı; yurt dışı gönderim yok). Yurt dışından satın alma soranlara
  "şimdilik yalnızca Türkiye'ye gönderim planlanıyor" de; tarih/söz verme. Avrupa'daki izleyici (TikTok) hedef kitle değil.
  **Takvim tahmini (kullanıcı, 23 Ara; söz değil, metinlerde tarih verme):** prototip en erken Ocak ortası kullanıcının elinde,
  kutu satışa en erken Ocak sonu hazır. Planları buna göre yap: Ocak ortasına kadar bulmacalar, prototip gelince gerçek çekim (kutu açılışı, oyun gecesi),
  satıştan önceki hafta geri sayım. Asıl ölçüt WhatsApp takipçisi (teklif "ilk 100 kişi"; 23 Ara: 7).
  (Kullanıcı satışın açıldığını söyleyince bu satırı güncelle.)
- Sanatçı künyesi (14 Aralık kararı): YouTube açıklamasına "🎵 Bu videodaki şarkılar: @handle · …" satırı `haftalik_paket.py` ile otomatik eklenir.
  Resmi kanallar `brand/sanatci_kanallari.json`'da (emin olunmayan null → düz ad). Yeni sanatçı gelince `sanatci_kanal.yml`'i
  Actions'tan çalıştır, `data/sanatci_kanal/adaylar.md`'den resmi kanalı seç. Sabit yoruma sanatçı linki koyma (tek çağrı: WhatsApp).
- Telif: videolarda şarkı kaydı duyulmaz; yıl bulmacalarında şarkı adı/sanatçı ekranda yazıyla verilir, oyun çekimlerinde müzik sesi kısılıp oyuncu tepkileri bırakılır.

## Dosyalar
- `data/reports/latest.md|json` – son kanal raporu
- `data/trends/latest.md|json` – Türkiye trendleri ve rakip aramaları
- `data/comments/pending.json` – cevaplanmamış yorumlar
- `data/comments/drafts.json` – Claude'un cevap taslakları (onay bekler)
- `data/comments/approved.json` – onaylanan cevaplar (push edilince otomatik gönderilir)
- `data/uploads/queue.json` – yükleme sırası (push edilince otomatik yüklenir). Videolar YouTube API denetimi geçene kadar "private" yüklenir; denetim başvurusu 13 Aralık 2026'da gönderildi. Google'dan cevap gelince kullanıcıya hatırlat; onaylanırsa config.yaml > upload.audited: true.
- `data/yayinlar.json` – yayınlanan videolar (elle yüklenenler dahil: video adı, YouTube ID, tarih, format, şarkılar).
  Kullanıcı yeni bir video linki paylaştığında buraya ekle; raporlarda videoları format bazında karşılaştırmak için kullan.
- `data/tanitimlar.json` – ücretli tanıtım denemeleri ve sonuçları (bütçe, izlenme, ülke oranı, takipçi).
  Not: TikTok organik dağıtımı kullanıcı İngiltere'den yüklediği için Avrupa ağırlıklı gidiyor (15 Ara bulmaca: Avusturya %31, Bulgaristan %16, Almanya %12, Türkiye yalnızca %12; ort. izleme 2,9 sn). Türkiye hedefli küçük tanıtım çok etkili. TikTok düşük öncelik: YouTube ve Instagram'a odaklan.
- `data/promo_comments.json` – yayındaki videolara otomatik yazılan WhatsApp linkli tanıtım yorumları (promo.yml, 19:30 ve 08:00 TR).
  Sabitleme API'de yok: yeni bir kayıt eklendiyse günlük özette kullanıcıya "şu videodaki yorumu sabitle" diye hatırlat.
- `data/olaylar.json` – verileri etkileyen dış olaylar (ör. arkadaş grubuna link paylaşımı). Rapor/plan yorumlarken bu tarihlerdeki
  artışları organik saymadan ayrı belirt.
- `data/kanal_ara/latest.md|json` – kutu oyunu tanıtımı yapan Türkçe YouTube kanalları (abone, son yükleme, herkese açık e-posta).
  `scripts/kanal_ara.py` değişip push edilince ya da Actions'tan elle çalıştırılınca yenilenir. Influencer aday tablosu:
  https://claude.ai/artifact/GM32uLSEbb6ZJqTFf4eyZq (iletişim e-postaları iletisim@calbakalim.com'dan gider).
- **Zamanlama (15 Aralık):** GitHub'ın kendi zamanlayıcısı saatlerce gecikiyor/atlıyor. cron-job.org (kullanıcının hesabı) iki işi
  workflow_dispatch ile tetikliyor: `ig_publish.yml` her saat :02, `daily.yml` her gün 08:00 TR. GitHub cron'ları yedek olarak duruyor.
  Tetikleyen GitHub fine-grained token'ı ("cron-job yayin 2", yalnızca bu depo, Actions: read/write) **~15 Mart 2027'de bitiyor**:
  1 Mart 2027'den itibaren günlük özette yenilemesini hatırlat. Actions'ta workflow_dispatch çalıştırmaları kesilirse ilk şüphe bu token (bitiş: 2027-03-15 10:45 UTC).
  cron-job başlığı X-GitHub-Api-Version: 2022-11-28; GitHub bu sürümü 10 Mart 2028'de kapatıyor, ondan önce güncellet.
- `data/studio/<tarih>.md` – kullanıcının paylaştığı YouTube Studio ekranlarından notlar (API'nin vermediği veya gecikmeli verdiği: kaydırma oranı, yaş, cihaz, ülke). Raporlarda kullan.
- `plans/` – haftalık/aylık içerik planları
- **Instagram (@calbakalimoyun, 13 Aralık'ta API bağlandı; token: IG_ACCESS_TOKEN = süresiz sistem kullanıcısı token'ı (graph.facebook.com), hesap kimliği config.yaml > instagram.user_id):**
  - `data/instagram/rapor_latest.md|json` – günlük Instagram raporu (son gönderiler, ort. izleme süresi, takipçi ülkeleri)
  - `data/comments/ig_pending.json` → taslaklar `ig_drafts.json` (aynı biçim) → kullanıcı onaylayınca `ig_approved.json` (push edilince gönderilir). `ig_approved.json`'a ASLA onaysız yazma.
  - `data/instagram/yayin_sirasi.json` – Instagram Reels yayın sırası (biçim: `scripts/ig_publish.py` başı). Saatlik iş zamanı gelen videoyu
    üretip yayınlar. YALNIZCA kendi sesi olan videolar (bulmaca, kapışma); kütüphane müziği gereken "Bu şarkı hangi yıl?" videolarını
    kullanıcı Business Suite planlayıcısından kendisi paylaşır. Sıraya video eklemeden önce kullanıcının onayını al ve Business Suite'te
    aynı videoyu planlamadığını sor (çift paylaşım olmasın).
  - `data/instagram/token.json` – token bitiş tarihi; `yeni_token_gerekli: true` ya da bitişe 10 günden az kaldıysa günlük özette uyar.

## Görevler
### Yorum taslakları (günlük)
`pending.json` içindeki her yorum için `drafts.json` listesine şu biçimde ekle:
`{"comment_id": "...", "reply_to_id": "...", "video_id": "...", "author": "...", "text": "...", "reply": "...", "note": "..."}`
(`comment_id` ve `reply_to_id` pending.json'dan aynen kopyalanır. `context` varsa konuşmanın öncesini okuyup ona göre cevap yaz.)
- Kısa (1–2 cümle), kişiye özel, yorumun içeriğine cevap ver. Kopyala-yapıştır cevap verme.
- Satın alma sorularında henüz satışta olmadığını, çok yakında geleceğini söyle; lansman indirimi için WhatsApp kanalına katılmalarını öner (linki ver). Fiyat, kargo, stok gibi bilgileri uydurma; emin değilsen `note` alanına "kullanıcıya sor" yaz.
- Hakaret, spam, siyaset, şikâyet/iade içeren yorumlara cevap yazma; `reply` boş bırak, `note` alanında nedenini yaz.
- `approved.json` dosyasına ASLA kendi başına yazma. Sadece kullanıcı onay verdiğinde taslakları oraya taşı.

### Haftalık plan (pazartesi)
`plans/<yıl>-W<hafta>.md` oluştur: geçen haftanın özeti (rapordan sayılarla), trendlerden 3 fikir,
7 günlük paylaşım takvimi (Shorts ağırlıklı), her içerik için başlık, açıklama, etiketler, çekim notu.
Özel günleri (yılbaşı, sevgililer günü, bayramlar, okul tatilleri) planlara dahil et.
**WhatsApp kanalı gönderileri (23 Aralık, kullanıcı kararı: "WhatsApp'ı canlı tutalım"):** planın sonuna o haftanın
videolarına göre 2–3 hazır WhatsApp kanal gönderisi yaz (gün + metin + varsa link): haftanın sorusu (o günkü YouTube videosu linkiyle),
önceki sorunun cevabı, kamera arkası/kutu/uygulama, özel gün. Kısa, samimi; teklif her zaman "ilk 100 kişiye %50, kod lansman günü kanalda".
Kanalı kullanıcı elle yönetir (API yok); takipçilerin kimliği görünmez, yalnızca sayı ve gönderi başı görüntülenme.
Günlük görevde: plandaki gönderilerden o gün atılacak olan varsa, 5 satırlık özetten AYRI bir SendUserMessage ile kopyala-yapıştır
hazır metin olarak gönder (kullanıcı 23 Ara: "senin mesajlarını bekleyeceğim"). Resmi kanal API'si yok; resmi olmayan ağ geçitleri
(bağlı cihaz) numarayı riske attığı için kullanılmaz.
Ayda bir (yalnızca) tek satırlık YouTube abone hatırlatması ekle, ayrı bir günde: "Her akşam 19:00'da YouTube'da yeni bulmaca… abone ol:
https://youtube.com/@calbakalimoyun 🔔". Kanal lansman/indirim kanalıdır; tanıtım gönderisiyle doldurma (23 Ara kararı).

### Haftalık video paketi (pazartesi, haftalık plandan hemen sonra)
1. Haftanın planındaki **yıl bulmacası** videoları için `plans/<yıl>-W<hafta>-videolar.json` yaz
   (biçim: `tools/haftalik_paket.py` başındaki açıklama; örnek: `plans/2026-W52-videolar.json`).
   - Her videoda 4 şarkı; `data/kullanilan_sarkilar.json` içindekileri tekrar kullanma.
   - Yayın saati varsayılan 19:00 (Türkiye). TikTok'ta bulmacalar 22:00 TR'de (19:00 TR kullanıcının elle çektiği
     plan videolarına ayrılmış; kullanıcı İngiltere saatiyle çalışıyor, UK = TR − 3). Aynı platformda 4–5 saatten yakın iki paylaşım koyma. Başlık merak uyandırsın; açıklamaya sadece videoya özel giriş + hashtag yaz,
     marka çağrısı otomatik eklenir.
2. Gerekirse `pip install --break-system-packages cairocffi pillow`, sonra `python3 tools/haftalik_paket.py plans/...-videolar.json`.
3. Oluşan `out/<hafta>.zip` dosyasını SendUserFile ile kullanıcıya gönder ve Studio'da tarih/saat vererek
   **zamanlanmış** yüklemesini hatırlat. Çekim gerektiren videolar için (grup tepkisi, kutu açılışı vb.)
   o hafta çekmesi gerekenleri kısa bir liste olarak ayrıca yaz.
4. `plans/*-videolar.json` ve `data/kullanilan_sarkilar.json` değişikliklerini commit et (MP4'ler repoya girmez, `out/` git dışı).

### Tanıtım önerisi (pazartesi raporunun sonunda)
- TikTok reklamı şimdilik yok: Promote konumu İngiltere'ye bağlı, Ads Manager VPN'le açılmıyor (12 Aralık kararı). TikTok'a sadece organik yükleme.
- Pazartesi raporunda YouTube ve Instagram'ı karşılaştır (izlenme, aktif izlenme oranı, abone/takipçi, Türkiye oranı) ve
  küçük bütçeli (≈30–50 TL) tanıtım için platform + video öner: Instagram'da Türkiye hedefli öne çıkarma ya da YouTube.
  Karar kullanıcıda; öneriyi gerekçesiyle ver, harcama yapma.

### Aylık değerlendirme (ayın ilk günü)
`plans/<yıl>-<ay>-aylik.md`: büyüme, en iyi/en kötü içerikler ve nedenleri, gelecek ay için 3 strateji değişikliği.

## Kurallar
- YouTube politikası: tekrar eden, seri üretim içerik üretme; her video özgün bir katkı taşısın.
- Yapay zekâyla üretilmiş gerçekçi görüntü/ses varsa yükleme kaydında `"synthetic": true` olsun.
- Rakiplerin içeriğini kopyalama; trendlerden fikir al, kendi formatına uyarla.
