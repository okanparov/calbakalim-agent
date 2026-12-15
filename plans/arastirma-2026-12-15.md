# YouTube Analytics > Araştırma: öne çıkan Shorts (15 Aralık 2026, kullanıcının paylaştığı liste)
"kat" = kanalın kendi ortalamasına göre kaç kat izlendiği (sıra dışı başarı ölçüsü).

## Bizim alana en yakın sıra dışılar
| Video | Kanal | Kat | Görüntüleme | Ders |
|---|---|---|---|---|
| 2026 Yılında Çıkmış En Çok Dinlenen 10 Türkçe Şarkı! | Adem Şimşek (36 B) | >100 | 4,7 Mn (12 gün) | Yıl sonu + "yıl" teması patlıyor (Wrapped dönemi) |
| Pandemide Herkesin Dinlediği Şarkılar! | Toz Digital (29 B) | 12 | 1,6 Mn | Ortak bir anıya bağlı dönem = nostalji |
| 3 Manifest Şarkısı: Kaçını Bildin? | ManifestGirlsEdit | 8 | 889 B | Sayı + "Kaçını bildin?" + genç kitlenin grubu |
| GERÇEK Sahneyi Bulabilir Misin? Manifest Quiz | QUIZ TRPOP GAMES (40 B) | 19 | 2,2 Mn | manifest hayran kitlesi quiz'e çok açık |
| Siz kaç tane şarkıyı bildiniz? | Ömer Nalkıran / Büşra Parla | 16 / 3 | 3,5 Mn / 2,5 Mn | Skor başlığı en yaygın kazanan kalıp |
| Biz Bize öncesi Joker'in 10 parçasında kör sıralama | Fonetik | 6 | 24 B | "Kör sıralama" = bizim zaman tüneli mekaniği |
| en çok dinlenen 10 rapçiyi say, 1000₺ kazan | Burak Aktürk | 59 | 1,6 Mn | Meydan okuma + ödül |
| Gökhan Tepe 5 saniyede şarkıları tanıyabilecek mi? | Ahmet Kamil Taşkın | 25 | 254 B | Ünlü/kişi + süre baskısı (kutu gelince oyuncu çekimi) |

## Uygulanamayanlar
- Şarkının sesini çalan tahmin videoları (Intro 5, sözleri tamamla, tersten ünlü): telif kuralımız gereği ses yok.
- Futbolcu/dizi quizleri: alan dışı, ama quiz formatının genel gücünü gösteriyor.

## Fikirler (öneri, kullanıcı onayı bekliyor)
1. **Yıl sonu özel: "Bunlardan hangisi 2026'da çıktı?"** – Tek soru tipi: "2026 mı, daha eski mi?" (hızlı okunur).
   Kullanılmamış kartlar: 2026: 066 manifest & Ajda Pekkan – Hileli, 162 manifest – Toz Pembe, 247 Motive – YIN YANG ·
   2025: 153 Era7capone & Poizi & SN – Sonbahar, 193 BLOK3 & Ati242 – Keşke · 2024: 081, 166, 173, 183, 234.
   Zaman: 21–31 Aralık (Wrapped/yıl sonu dalgası).
2. **"Kör sıralama"** – Şarkılar tek tek gelir, izleyici her birini görmeden 1–5 arası yıla göre bir yere koymak zorunda; sonda gerçek sıra.
   Oyunun zaman tüneli mekaniğinin birebir videosu. Yeni araç gerekir (tools/shorts_kor_siralama.py).
3. **Ortak anıya bağlı dönem** – "Pandemi yılının şarkıları hangi yıl?", "Sertab Eurovision'u kazandığında (2003) hangi şarkılar çıkmıştı?"
4. Başlık kalıbı: sayı + "Kaçını bildin?" başlıkta (ör. "4 şarkı, 4 yıl: Kaçını bildin? 🤔").

## Uygulama (15 Aralık, kullanıcı: "ikisini de yap")
- `tools/shorts_2026.py` → **yil2026_01**: manifest – Toz Pembe (2026) · BLOK3 & Ati242 – Keşke (2025) · Motive – YIN YANG (2026) ·
  Semicenk – Sen Kaldın (2024) · manifest & Ajda Pekkan – Hileli (2026). 32 sn. Öneri: Pzt 21 Ara 19:00 TR.
- `tools/shorts_kor_siralama.py` → **kor01** "Türkçe rock kör sıralama": A Duman – Köprüaltı (1999) · B Mor ve Ötesi – Küçük Sevgilim (2006) ·
  C Bulutsuzluk Özlemi – Sözlerimi Geri Alamam (1989) · D Mazhar Alanson – Ah Bu Ben (2002) · E Kargo – Şairin Elinde (1997).
  Doğru sıra C-E-A-D-B. 29 sn. Öneri: Çar 23 Ara 19:00 TR.
- Ortak parçalar: `tools/shorts_anim.py` (kart çevirme, sesli MP4).

## Güncelleme (16 Aralık)
- "2026'da mı çıktı?" formatı onaylandı ("daha eski formatı ok").
- Kör sıralama reddedildi (5 şarkı akılda tutulamaz). Yerine kullanıcının tasarımı: **zaman tüneli** (`tools/shorts_zaman_tuneli.py`).
  **tunel01**: Tur 1 başlangıç Yıldız Tilbe – Aşk Yok Olmaktır (1996): A Bendeniz – Günahlar (1998), B Ahmet Kaya – Kum Gibi (1994) ·
  Tur 2 Yalın – Zalim (2004): A Duman – Her Şeyi Yak (2002), B Emre Aydın – Afili Yalnızlık (2006) ·
  Tur 3 Sena Şener – Sevmemeliyiz (2017): A Emir Can İğrek – Nalan (2019), B Adamlar – Koca Yaşlı Şişko Dünya (2014). 29 sn.

- **degil01** "Hangisi bu yılda çıkmadı?" (kullanıcı fikri, 16 Ara; `tools/shorts_hangisi_degil.py`, Sezon 1+2 karışık):
  1997: Rafet El Roman – Affetmem, Haluk Levent – Vefasız, *Gülşen – Be Adam (1996)* · 2004: *Duman – Seni Kendime Sakladım (2005)*,
  Mustafa Sandal – İsyankar, mor ve ötesi – Uyan · 2020: Güneş & UZI – Dua, *Ezhel – Felaket (2019)*, Can Bonomo – Yine Karşılaşırsak. 29 sn.
