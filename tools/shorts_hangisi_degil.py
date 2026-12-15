#!/usr/bin/env python3
""""Hangisi bu yılda çıkmadı?" Shorts'u (16 Aralık, kullanıcının fikri): üstte yıl kartı, altta 3 şarkı.
İkisi o yıl çıktı, biri çıkmadı. Sezon 1 ve 2 karışık kullanılabilir. 5 sn düşünme → çıkmayan turuncu, diğerleri altın.

Kullanım:
  python3 tools/shorts_hangisi_degil.py --ad degil01 --turlar "1997:S1-118,S2-025,S1-261;2004:S2-079,S1-021,S2-100"
Her tur "yıl:A,B,C" (S<sezon>-<kart no>). Tam olarak biri o yıla ait olmamalı.
Çıktı: out/<ad>/<ad>.mp4 (+ kareler/)
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shorts_anim as A  # noqa: E402
import shorts_kare as K  # noqa: E402
import shorts_seri as S  # noqa: E402

GERI = 5
PANEL_Y = (950, 1160, 1370)
PANEL_H = 185


def kart_no_for_year(yil):
    idx = json.loads((K.ROOT / "brand" / "kartlar" / "kart_yillari.json").read_text())
    return next(no for no, v in sorted(idx.items()) if v["yil"] == yil)


def panel(c, harf, r, y, durum=None, hedef=None):
    """durum: None (soru), 'dogru' (o yıl çıktı), 'degil' (çıkmadı)."""
    K.rrect(c, 90, y, K.W - 180, PANEL_H, 32)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.fill()
    if durum:
        renk = K.GOLD if durum == "dogru" else K.ORANGE
        K.rrect(c, 90, y, K.W - 180, PANEL_H, 32)
        c.set_source_rgb(*K.rgb(renk))
        c.set_line_width(8)
        c.stroke()
    c.new_path()
    c.arc(175, y + PANEL_H / 2, 44, 0, 2 * math.pi)
    c.set_source_rgb(*K.rgb(K.GOLD))
    c.fill()
    K.text_c(c, harf, 175, y + PANEL_H / 2 + 18, K.BG, "Black", 50)
    sag = 0 if not durum else 110
    K.text_c(c, K.tr_upper(r["sanatci"]), K.W / 2 + 40 - sag / 2, y + 80, K.GOLD, "Black", 46, maxw=K.W - 440 - sag)
    K.text_c(c, r["sarki"], K.W / 2 + 40 - sag / 2, y + 145, K.WHITE, "Bold", 52, maxw=K.W - 440 - sag)
    if durum:
        renk = K.GOLD if durum == "dogru" else K.ORANGE
        K.rrect(c, K.W - 300, y + 50, 180, 86, 22)
        c.set_source_rgb(*K.rgb(renk))
        c.fill()
        K.text_c(c, str(r["yil"]), K.W - 210, y + 116, K.BG, "Black", 58)


def ust(c, tur, n, kart, yil):
    K.logo(c, K.W / 2, 190, 76)
    K.serit_ciz(c, f"HANGİSİ DEĞİL? · {n} TUR" if tur == 1 else f"TUR {tur}/{n}", y=360)
    A.kart_ciz(c, kart, K.W / 2, 620, 300, angle=-4)
    K.text_c(c, "Hangisi bu yılda ÇIKMADI?", K.W / 2, 880, K.WHITE, "Black", 60, maxw=K.W - 100)


def soru(path, tur, n, kalan, kart, yil, rows):
    s, c = A.yeni_kare()
    ust(c, tur, n, kart, yil)
    for harf, r, y in zip("ABC", rows, PANEL_Y):
        panel(c, harf, r, y)
    c.new_path()
    c.set_line_width(10)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.arc(K.W / 2, 1665, 62, 0, 2 * math.pi)
    c.stroke()
    renk = K.CYAN if kalan > 2 else K.ORANGE
    c.new_path()
    c.set_source_rgb(*K.rgb(renk))
    c.arc(K.W / 2, 1665, 62, -math.pi / 2, -math.pi / 2 + 2 * math.pi * kalan / GERI)
    c.stroke()
    K.text_c(c, str(kalan), K.W / 2, 1690, renk, "Black", 72)
    K.text_c(c, "Yorumlara yaz: A mı, B mi, C mi?", K.W / 2, 1820, K.WHITE, "SemiBold", 38)
    s.write_to_png(str(path))


def cevap(path, tur, n, kart, yil, rows):
    s, c = A.yeni_kare()
    ust(c, tur, n, kart, yil)
    for harf, r, y in zip("ABC", rows, PANEL_Y):
        panel(c, harf, r, y, "dogru" if r["yil"] == yil else "degil")
    harf, r = next((h, r) for h, r in zip("ABC", rows) if r["yil"] != yil)
    K.text_c(c, f"Cevap {harf}! {r['sarki']}: {r['yil']}", K.W / 2, 1665, K.ORANGE, "Black", 54, maxw=K.W - 100)
    K.text_c(c, "Çal Bakalım çok yakında! · calbakalim.com", K.W / 2, 1820, K.CYAN, "Bold", 36)
    s.write_to_png(str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--turlar", required=True, help='"yıl:S1-118,S2-025,S1-261;..."')
    a = ap.parse_args()
    out = K.ROOT / "out" / a.ad
    kr = out / "kareler"
    kr.mkdir(parents=True, exist_ok=True)
    turlar = []
    for parca in a.turlar.split(";"):
        yil, ks = parca.split(":")
        rows = []
        for k in ks.split(","):
            sz, no = k.strip().upper().lstrip("S").split("-")
            rows.append(A.satir(int(sz), no))
        yil = int(yil)
        if sum(r["yil"] != yil for r in rows) != 1:
            raise SystemExit(f"{yil}: tam olarak bir şarkı bu yıla ait olmamalı ({[r['yil'] for r in rows]}).")
        turlar.append((yil, rows))
    n = len(turlar)
    seq, olay, t = [], [], 0.0
    for i, (yil, rows) in enumerate(turlar, 1):
        kno = kart_no_for_year(yil)
        kart, _ = A.kart_yuzleri(kno, yil)
        for kalan in range(GERI, 0, -1):
            p = kr / f"t{i}_{kalan}.png"
            soru(p, i, n, kalan, kart, yil, rows)
            seq.append((p, 1.0))
            olay.append(("tik", t))
            t += 1.0
        p = kr / f"c{i}.png"
        cevap(p, i, n, kart, yil, rows)
        seq.append((p, 2.8))
        olay.append(("ding", t))
        t += 2.8
    p = kr / "kapanis.png"
    S.outro(p)
    seq.append((p, 3.0))
    print(A.mp4(seq, olay, out / f"{a.ad}.mp4"))


if __name__ == "__main__":
    main()
