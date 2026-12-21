#!/usr/bin/env python3
"""Haftanın bulmaca videolarını tek pakette üretir.

Girdi: plans/<hafta>-videolar.json, örnek:
{
  "hafta": "2026-W52",
  "videolar": [
    {"ad": "video07", "tarih": "2026-12-23", "saat": "19:00", "sezon": 1,
     "kartlar": ["036", "162", "210", "247"],
     "baslik": "...", "aciklama": "...", "etiketler": ["...", "..."]}
  ]
}
"aciklama" alanına sadece videoya özel giriş yazılır; marka çağrısı (WhatsApp linki vb.) otomatik eklenir.

Kullanım:  python3 tools/haftalik_paket.py plans/2026-W52-videolar.json
Çıktı:     out/<hafta>/ (her video için MP4 + ekranlar) ve out/<hafta>.zip
           İçinde YUKLEME_REHBERI.txt: Studio'da zamanlayarak yüklemek için her şey.
Kullanılan kartlar data/kullanilan_sarkilar.json'a işlenir (tekrar engeli).
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USED = ROOT / "data" / "kullanilan_sarkilar.json"

CTA = """🎶 Çal Bakalım: 300 Türkçe şarkı, tek soru: hangi yıl? Çok yakında!
WhatsApp kanalımıza katıl: lansmanda ilk 100 kişiye %50 indirim 👉 https://whatsapp.com/channel/0029VbEUkmh5K3zLjm4cE22Z
Web: calbakalim.com
Instagram/TikTok @calbakalimoyun"""


CTA_SOSYAL = """🎶 Çal Bakalım: 300 Türkçe şarkı, tek soru: hangi yıl? Çok yakında!
WhatsApp kanalımıza katılan ilk 100 kişiye lansmanda %50 indirim! Link profilde 🔗"""

TT_SAAT = "22:00"  # TikTok'ta 19:00 TR kullanıcının plan videolarına ayrıldı

TAGS_IG = "#şarkıtahmin #müziktesti #nostalji #türkçepop #kutuoyunu #oyungecesi #çalbakalım"
TAGS_TT = "#şarkıtahmin #müzik #nostalji #türkçepop #fyp #keşfet #çalbakalım"


def kunye(rows):
    """YouTube açıklaması için sanatçı künyesi: resmi kanalı bilinen sanatçı @handle, bilinmeyen düz ad.
    Kanallar brand/sanatci_kanallari.json'da (scripts/sanatci_kanal.py adaylarından Claude seçer)."""
    import re
    harita_p = ROOT / "brand" / "sanatci_kanallari.json"
    harita = json.loads(harita_p.read_text(encoding="utf-8")) if harita_p.exists() else {}
    adlar = []
    for r in rows:
        for a in re.split(r"\s*(?:&|,| feat\.? | ft\.? )\s*", r["sanatci"]):
            a = a.strip()
            if a and a not in adlar:
                adlar.append(a)
    return "🎵 Bu videodaki şarkılar: " + " · ".join(harita.get(a) or a for a in adlar)


def social_text(v):
    """YouTube açıklamasındaki girişi alır, YouTube'a özel hashtag satırlarını atar."""
    intro = "\n".join(l for l in v["aciklama"].strip().splitlines() if not l.strip().startswith("#")).strip()
    return intro


def main():
    spec_path = Path(sys.argv[1])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    hafta = spec["hafta"]
    db = json.loads((ROOT / "brand" / "sarki_listesi.json").read_text(encoding="utf-8"))
    used = json.loads(USED.read_text(encoding="utf-8")) if USED.exists() else []
    # aynı paket yeniden üretiliyorsa bu videoların eski kayıtlarını düş (tekrar çalıştırılabilir)
    names = {v["ad"] for v in spec["videolar"]}
    used = [u for u in used if u.get("video") not in names]
    used_keys = {u["anahtar"] for u in used}
    used_names = {(u["sanatci"], u["sarki"]) for u in used}  # iki sezonda ortak 99 şarkı var: adla da kontrol et

    # tekrar kontrolü (aynı sezon + kart)
    for v in spec["videolar"]:
        for k in v["kartlar"]:
            key = f"S{v.get('sezon', 1)}-{int(k):03d}"
            if key in used_keys:
                raise SystemExit(f"{v['ad']}: {key} daha önce kullanıldı, başka kart seç.")
            r = next(x for x in db[str(v.get("sezon", 1))]["sarkilar"] if x["no"] == f"{int(k):03d}")
            if (r["sanatci"], r["sarki"]) in used_names:
                raise SystemExit(f"{v['ad']}: {r['sanatci']} – {r['sarki']} öbür sezonda kullanıldı, başka kart seç.")

    out = ROOT / "out" / hafta
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    lines = [f"ÇAL BAKALIM · {hafta} YÜKLEME REHBERİ", "=" * 48, "",
             "YouTube Studio → Oluştur → Video yükle. Her video için:",
             "  1) MP4'ü seç  2) Başlık/açıklama/etiketleri yapıştır",
             "  3) Kitle: 'Hayır, çocuklar için yapılmadı'  4) Kategori: Eğlence",
             "  5) Görünürlük → PLANLA → aşağıdaki tarih ve saati gir (Türkiye saati)", "",
             "YouTube'a <ad>.mp4 (köşede ABONE OL rozeti), Instagram Reels ve TikTok'a <ad>_sosyal.mp4 (TAKİP ET rozeti) yüklenir:",
             "  - Instagram: Reels olarak paylaş; uygulamada 'Planla' ile aynı saate ayarlayabilirsin.",
             f"  - TikTok: tiktok.com/tiktokstudio → Yükle → 'Planla' ile TikTok saatine ayarla (varsayılan {TT_SAAT} TR).",
             "    TikTok zamanlayıcısı bilgisayarın saat dilimini kullanır: İngiltere saati = Türkiye saati − 3.",
             "  - Ses: TikTok/Instagram'da telifli müzik ekleme; videodaki kendi seslerimiz yeterli.",
             "  - Profil bağlantısına (bio) WhatsApp kanal linkini koy, açıklamalar oraya yönlendiriyor.", ""]
    for v in spec["videolar"]:
        sezon = v.get("sezon", 1)
        kartlar = ",".join(f"{int(k):03d}" for k in v["kartlar"])
        subprocess.run([sys.executable, str(ROOT / "tools" / "shorts_seri.py"), "--ad", v["ad"],
                        "--sezon", str(sezon), "--kartlar", kartlar], check=True, capture_output=True)
        src = ROOT / "out" / v["ad"]
        shutil.move(str(src), str(out / v["ad"]))
        rows = [r for r in db[str(sezon)]["sarkilar"] if r["no"] in kartlar.split(",")]
        rows.sort(key=lambda r: kartlar.split(",").index(r["no"]))
        for r in rows:
            used.append({"anahtar": f"S{sezon}-{r['no']}", "sanatci": r["sanatci"], "sarki": r["sarki"],
                         "yil": r["yil"], "video": v["ad"], "hafta": hafta})
        lines += ["-" * 48,
                  f"{v['ad']}.mp4 (YouTube) · {v['ad']}_sosyal.mp4 (Instagram/TikTok)   →   {v['tarih']} saat {v['saat']}", "",
                  "BAŞLIK:", v["baslik"], "",
                  "AÇIKLAMA:", v["aciklama"].strip(), "", kunye(rows), "", CTA, "",
                  "ETİKETLER:", ", ".join(v["etiketler"]), "",
                  "INSTAGRAM REELS AÇIKLAMASI:", v.get("baslik_sosyal", v["baslik"]), "", social_text(v), "",
                  CTA_SOSYAL, "", v.get("ig_etiketler", TAGS_IG), "",
                  f"TIKTOK AÇIKLAMASI (TikTok'ta {v['tarih']} saat {v.get('tt_saat', TT_SAAT)} TR = {int(v.get('tt_saat', TT_SAAT)[:2]) - 3:02d}{v.get('tt_saat', TT_SAAT)[2:]} UK):", f"{v.get('baslik_sosyal', v['baslik'])} {social_text(v)}", "",
                  "Çok yakında! İlk 100 kişiye %50 indirim, link profilde 🔗 " + v.get("tt_etiketler", TAGS_TT), "",
                  "Sorulan şarkılar: " + "; ".join(f"{r['sanatci']} – {r['sarki']} ({r['yil']})" for r in rows), ""]
        # Köşe rozeti (22 Ara kullanıcı kararı): YouTube'a ABONE OL, Instagram/TikTok'a TAKİP ET; klasörün en üstüne
        ham = out / v["ad"] / f"{v['ad']}.mp4"
        subprocess.run([sys.executable, str(ROOT / "tools" / "rozet.py"), str(ham), "--cikti",
                        str(out / f"{v['ad']}_sosyal.mp4"), "--platform", "sosyal"], check=True, capture_output=True)
        subprocess.run([sys.executable, str(ROOT / "tools" / "rozet.py"), str(ham)], check=True, capture_output=True)
        shutil.copy(ham, out / f"{v['ad']}.mp4")
    (out / "YUKLEME_REHBERI.txt").write_text("\n".join(lines), encoding="utf-8")
    USED.write_text(json.dumps(used, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    z = shutil.make_archive(str(ROOT / "out" / hafta), "zip", ROOT / "out", hafta)
    print(z)


if __name__ == "__main__":
    main()
