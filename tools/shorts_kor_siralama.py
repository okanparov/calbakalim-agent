#!/usr/bin/env python3
""""Kör sıralama" Shorts'u: şarkılar tek tek gelir, izleyici sonrakini görmeden her birine 1–5 arası bir sıra verir
(1 = en eski, 5 = en yeni). Sonda zaman tüneli doğru sırayla, gerçek kartlar ve yıllarla dolar.

Trend: "kör sıralama" (blind ranking) Shorts'ları (plans/arastirma-2026-12-15.md). Oyunun zaman tüneli mekaniğinin videosu.

Kullanım:
  python3 tools/shorts_kor_siralama.py --ad kor01 --sezon 1 --kartlar 053,020,115,151,188 --baslik "TÜRKÇE ROCK"
Kartlar gösterim sırasıyla verilir (A, B, C…). Çıktı: out/<ad>/<ad>.mp4 (+ kareler/)
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cairocffi as cairo  # noqa: E402
import shorts_anim as A  # noqa: E402
import shorts_kare as K  # noqa: E402
import shorts_seri as S  # noqa: E402

GERI = 3
HARF = "ABCDEFG"
SATIR_Y, SATIR_H, SATIR_ARA = 900, 150, 22


def rozet(c, harf, cx, cy, r=46, dolu=True):
    c.new_path()
    c.arc(cx, cy, r, 0, 2 * math.pi)
    c.set_source_rgb(*K.rgb(K.GOLD if dolu else K.PANEL))
    c.fill()
    K.text_c(c, harf, cx, cy + r * 0.42, K.BG if dolu else K.GOLD, "Black", r * 1.15)


def satirlar(c, dolu, kartlar=None):
    """dolu: {sıra(0..n-1): (harf, satır, kart_yüzeyi)}; boş satırlar numarayla çizilir."""
    n = len(kartlar) if kartlar else 5
    for i in range(n):
        y = SATIR_Y + i * (SATIR_H + SATIR_ARA)
        K.rrect(c, 90, y, K.W - 180, SATIR_H, 28)
        c.set_source_rgb(*K.rgb(K.PANEL))
        c.fill()
        K.text_c(c, str(i + 1), 150, y + 98, K.CYAN, "Black", 70)
        if i in dolu:
            harf, r, img = dolu[i]
            rozet(c, harf, 260, y + SATIR_H / 2, 40)
            K.text_c(c, K.tr_upper(r["sanatci"]), 560, y + 65, K.GOLD, "Black", 40, maxw=470)
            K.text_c(c, r["sarki"], 560, y + 120, K.WHITE, "Bold", 40, maxw=470)
            A.kart_ciz(c, img, K.W - 175, y + SATIR_H / 2, 128, angle=-4)
        else:
            etiket = "EN ESKİ" if i == 0 else "EN YENİ" if i == n - 1 else ""
            if etiket:
                K.text_c(c, etiket, 560, y + 96, "#4A5370", "Black", 46)


def adim(path, r, harf, i, n, kalan, gorulen, baslik):
    s, c = A.yeni_kare()
    K.logo(c, K.W / 2, 200, 80)
    K.serit_ciz(c, f"KÖR SIRALAMA · {baslik}" if i == 1 else f"ŞARKI {i}/{n}", y=380)
    K.text_c(c, "Her şarkıya HEMEN 1–5 arası sıra ver!", K.W / 2, 500, K.CYAN, "Bold", 40)
    K.rrect(c, 90, 540, K.W - 180, 230, 36)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.fill()
    rozet(c, harf, 190, 655, 58)
    K.text_c(c, K.tr_upper(r["sanatci"]), K.W / 2 + 60, 635, K.GOLD, "Black", 58, maxw=K.W - 420)
    K.text_c(c, r["sarki"], K.W / 2 + 60, 715, K.WHITE, "Bold", 62, maxw=K.W - 420)
    # geri sayım (sağ üst)
    c.new_path()
    c.set_line_width(9)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.arc(K.W - 130, 200, 56, 0, 2 * math.pi)
    c.stroke()
    renk = K.CYAN if kalan > 1 else K.ORANGE
    c.new_path()
    c.set_source_rgb(*K.rgb(renk))
    c.arc(K.W - 130, 200, 56, -math.pi / 2, -math.pi / 2 + 2 * math.pi * kalan / GERI)
    c.stroke()
    K.text_c(c, str(kalan), K.W - 130, 224, renk, "Black", 64)
    satirlar(c, {}, [None] * n)
    if gorulen:
        K.text_c(c, "Gördüklerin: " + " ".join(gorulen), K.W / 2, 1790, "#8A93B0", "Bold", 40)
    K.text_c(c, "Sıralamanı yorumlara yaz: ör. C-A-E-B-D", K.W / 2, 1850, K.WHITE, "SemiBold", 36)
    s.write_to_png(str(path))


def acilis(path, dolu, n, son=False):
    s, c = A.yeni_kare()
    K.logo(c, K.W / 2, 200, 80)
    K.serit_ciz(c, "DOĞRU SIRA", y=380)
    K.text_c(c, "Eskiden yeniye", K.W / 2, 520, K.WHITE, "Black", 72)
    K.text_c(c, "Kartları çeviriyoruz…" if not son else "Kaç tanesini doğru koydun?", K.W / 2, 640,
             K.CYAN if not son else K.GOLD, "Black", 56)
    satirlar(c, dolu, [None] * n)
    K.text_c(c, "Çal Bakalım çok yakında! · calbakalim.com", K.W / 2, 1830, K.CYAN, "Bold", 36)
    s.write_to_png(str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sezon", type=int, default=1)
    ap.add_argument("--kartlar", required=True, help="gösterim sırasıyla, ör. 053,020,115,151,188")
    ap.add_argument("--baslik", default="Eskiden yeniye diz!")
    a = ap.parse_args()
    out = K.ROOT / "out" / a.ad
    kr = out / "kareler"
    kr.mkdir(parents=True, exist_ok=True)
    nolar = [f"{int(k):03d}" for k in a.kartlar.split(",")]
    rows = [A.satir(a.sezon, no) for no in nolar]
    n = len(rows)
    seq, olay, t = [], [], 0.0
    for i, r in enumerate(rows, 1):
        for kalan in range(GERI, 0, -1):
            p = kr / f"a{i}_{kalan}.png"
            adim(p, r, HARF[i - 1], i, n, kalan, list(HARF[:i - 1]), a.baslik)
            seq.append((p, 1.0))
            olay.append(("tik", t))
            t += 1.0
    # açılış: doğru sıraya göre satırlar tek tek dolar
    sira = sorted(range(n), key=lambda k: (rows[k]["yil"], k))
    dolu = {}
    p = kr / "r0.png"
    acilis(p, dolu, n)
    seq.append((p, 0.6))
    t += 0.6
    for pos, k in enumerate(sira):
        on, _ = A.kart_yuzleri(nolar[k], rows[k]["yil"])
        dolu[pos] = (HARF[k], rows[k], on)
        p = kr / f"r{pos + 1}.png"
        acilis(p, dict(dolu), n, son=(pos == n - 1))
        olay.append(("ding" if pos == n - 1 else "whoosh", t))
        d = 1.1
        seq.append((p, d))
        t += d
    seq.append((kr / f"r{n}.png", 2.6))
    p = kr / "kapanis.png"
    S.outro(p)
    seq.append((p, 3.0))
    print(A.mp4(seq, olay, out / f"{a.ad}.mp4"))
    print("Doğru sıra:", "-".join(HARF[k] for k in sira),
          "|", ", ".join(f"{HARF[k]}={rows[k]['sanatci']} ({rows[k]['yil']})" for k in sira))


if __name__ == "__main__":
    main()
