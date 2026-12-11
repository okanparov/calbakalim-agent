# Çal Bakalım – marka kiti

Renk kodları kutu ve kart tasarımlarından ölçüldü (ekran/RGB). Baskı için asıl CMYK değerleri baskı dosyalarındadır.

## Ana renkler
| Rol | Renk | Kullanım |
|---|---|---|
| Zemin | `#151520` | Tüm arka planlar |
| Dalga çizgileri | `#212B42` | Arka plandaki ses dalgası çubukları |
| Panel | `#1D2538` | Kutular, bilgi panelleri |
| Altın | `#FCCC12` | Logo, başlıklar, vurgular |
| Turuncu | `#F14624` | Logo gölgesi (1. katman), "300 akıllı kart" rozeti |
| Turkuaz | `#40C0D8` | Logo gölgesi (2. katman), slogan, ikonlar, web adresi |
| Beyaz | `#FFFFFF` | Gövde metni |

## Dönem kartı renkleri
| Dönem | Zemin | Vurgu |
|---|---|---|
| 70'ler | `#83162B` bordo, `#B62D39` halkalar | yıl altın, `#6E3424` kahve kutu |
| 80'ler | `#F14624` turuncu, `#F57D2E` halkalar | yıl beyaz, `#83162B` bordo kutu |
| 90'lar | `#58247F` mor | yıl beyaz + `#F24DAE` pembe gölge, `#FDDE34` kaset |
| 2000'ler | `#162750` lacivert | `#1D4E9E`, `#A6E2EE`, `#C5CCD4` CD halkaları, turkuaz dalga |
| 2010'lar | `#151520` ızgara | yıl beyaz + turkuaz gölge, yeşil ve turkuaz dalgalar |
| 2020'ler | `#151520` ızgara | yıl altın + pembe gölge, pembe ve turkuaz dalgalar |

## Yazı
- **Montserrat Black:** logo, yıllar, başlıklar
- **Montserrat Bold / SemiBold:** alt başlık, butonlar
- **Montserrat Medium:** gövde metni
- Fontlar `brand/fonts/` klasöründe (SIL OFL lisansı).

## Logo
- Altın "ÇAL BAKALIM" yazısının arkasında iki ofset katman var: önce turuncu, sonra turkuaz, ikisi de sağ-aşağı kaydırılmış.
- Kutu kapağında logo hafif eğik (yaklaşık −6°) ve iki satırlı.

## Slogan
**Şarkıyı Dinle, Yılını Bil, Ritimle Yarış!**

## Dosyalar
- `gorseller/`: kutu görselleri, jeton ve kart önizlemeleri
- `kartlar/kartlar_on_yuz.pdf`, `kartlar_arka_yuz.pdf`: 300 kartın güncel baskı dosyaları (vektör).
- `kartlar/kart_yillari.json`: hangi kart numarasının hangi yıla ait olduğu (58 farklı yıl, 1960'lar–2020'ler).
- `kartlar/kart_<dönem>.png`: her dönemden örnek kart (yedek).
- Shorts cevap karesi, sorulan yılın **gerçek kartını** PDF'ten çizer. Kutuda o yıl yoksa dönem örneğine düşer;
  bu yüzden bulmaca sorularında mümkünse `kart_yillari.json` içindeki yılları seç.
- Shorts kareleri üretmek için: `python3 tools/shorts_kare.py --sanatci ... --sarki ... --yil ... --secenekler ...`

## Şarkı listeleri
- `sezon_1_sarki_listesi.pdf`, `sezon_2_sarki_listesi.pdf` ve ikisinin birleşik hali `sarki_listesi.json`.
- Kart yılları iki sezonda da aynı (kart 001 her sezonda 1997). Bu yüzden bir kart her iki sezonda da kullanılabilir.
