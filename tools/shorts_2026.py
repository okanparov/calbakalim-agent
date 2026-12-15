#!/usr/bin/env python3
"""Yıl sonu özel Shorts: "2026'da mı çıktı?" (her soruda tek karar: 2026 mı, daha eski mi?).

Trend: Aralık'ta "bu yılın şarkıları" videoları patlıyor (plans/arastirma-2026-12-15.md).
Her soru: 3 sn geri sayım → kart QR yüzüyle gelir, döner, gerçek yıl görünür → doğru şık yanar.

Kullanım:
  python3 tools/shorts_2026.py --ad yil2026_01 --sezon 1 --kartlar 162,193,247,234,066 [--yil 2026]
Çıktı: out/<ad>/<ad>.mp4 (+ kareler/)
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shorts_anim as A  # noqa: E402
import shorts_kare as K  # noqa: E402
import shorts_seri as S  # noqa: E402

GERI = 3  # saniye


def butonlar(c, hedef, y, dogru=None):
    K.options(c, [str(hedef), "DAHA ESKİ"], y, correct=dogru)


def soru(path, r, i, n, kalan, hedef):
    s, c = A.yeni_kare()
    K.logo(c, K.W / 2, 230, 92)
    K.serit_ciz(c, f"YIL SONU ÖZEL · {n} ŞARKI" if i == 1 else f"SORU {i}/{n}")
    K.text_c(c, f"{hedef}'DA MI", K.W / 2, 560, K.WHITE, "Black", 104)
    K.text_c(c, "ÇIKTI?", K.W / 2, 675, K.WHITE, "Black", 104)
    K.song_panel(c, r["sanatci"], r["sarki"], 780)
    butonlar(c, hedef, 1110)
    c.new_path()
    c.set_line_width(12)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.arc(K.W / 2, 1450, 80, 0, 2 * math.pi)
    c.stroke()
    renk = K.CYAN if kalan > 1 else K.ORANGE
    c.new_path()
    c.set_source_rgb(*K.rgb(renk))
    c.arc(K.W / 2, 1450, 80, -math.pi / 2, -math.pi / 2 + 2 * math.pi * kalan / GERI)
    c.stroke()
    K.text_c(c, str(kalan), K.W / 2, 1482, renk, "Black", 90)
    K.footer(c, "Cevabını yorumlara yaz!", "Şarkıyı Dinle, Yılını Bil, Ritimle Yarış!")
    s.write_to_png(str(path))


def cevap(path, r, on, arka, t, hedef):
    s, c = A.yeni_kare()
    K.logo(c, K.W / 2, 230, 92)
    K.text_c(c, f"{K.tr_upper(r['sanatci'])} · {r['sarki']}", K.W / 2, 520, K.WHITE, "Bold", 54, maxw=K.W - 100)
    acik = A.cevir(c, on, arka, t, K.W / 2, 880, 520)
    dogru = str(hedef) if r["yil"] == hedef else "DAHA ESKİ"
    butonlar(c, hedef, 1250, dogru if acik else None)
    if acik:
        if r["yil"] == hedef:
            K.text_c(c, f"Evet, {hedef}!", K.W / 2, 1530, K.GOLD, "Black", 72)
        else:
            K.text_c(c, f"Hayır! Çıkış yılı: {r['yil']}", K.W / 2, 1530, K.GOLD, "Black", 66)
    else:
        K.text_c(c, "Kartı çeviriyoruz…", K.W / 2, 1530, K.CYAN, "Black", 60)
    K.footer(c, "Çal Bakalım çok yakında!", "WhatsApp kanalına katıl: ilk 100 kişiye %50 indirim!", "calbakalim.com")
    s.write_to_png(str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sezon", type=int, default=1)
    ap.add_argument("--kartlar", required=True)
    ap.add_argument("--yil", type=int, default=2026)
    a = ap.parse_args()
    out = K.ROOT / "out" / a.ad
    kr = out / "kareler"
    kr.mkdir(parents=True, exist_ok=True)
    nolar = [f"{int(k):03d}" for k in a.kartlar.split(",")]
    seq, olay, t = [], [], 0.0
    for i, no in enumerate(nolar, 1):
        r = A.satir(a.sezon, no)
        for kalan in range(GERI, 0, -1):
            p = kr / f"s{i}_{kalan}.png"
            soru(p, r, i, len(nolar), kalan, a.yil)
            seq.append((p, 1.0))
            olay.append(("tik", t))
            t += 1.0
        on, arka = A.kart_yuzleri(no, r["yil"])
        N = A.FPS
        olay += [("whoosh", t), ("ding", t + 0.45)]
        for f in range(N):
            p = kr / f"c{i}_{f:02d}.png"
            cevap(p, r, on, arka, f / (N - 1), a.yil)
            seq.append((p, 1 / A.FPS))
        seq.append((kr / f"c{i}_{N - 1:02d}.png", 1.6))
        t += 1.0 + 1.6
    p = kr / "kapanis.png"
    S.outro(p)
    seq.append((p, 3.0))
    print(A.mp4(seq, olay, out / f"{a.ad}.mp4"))


if __name__ == "__main__":
    main()
