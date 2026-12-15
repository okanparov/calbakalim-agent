#!/usr/bin/env python3
"""Zaman tüneli Shorts'u (oyunun mekaniği): ortada yılı açık bir başlangıç kartı, yanına yılı gizli iki şarkı.
Biri önce, biri sonra çıkmış: izleyici hangisinin ÖNCE, hangisinin SONRA olduğunu tahmin eder; sonra kartlar dönüp
doğru yerlerine oturur. (15 Aralık: kör sıralama yerine kullanıcının tasarımı; 5 şarkıyı akılda tutmak zordu.)

Kullanım:
  python3 tools/shorts_zaman_tuneli.py --ad tunel01 --sezon 1 --turlar "074:103,124;018:003,091;023:129,044"
Her tur "başlangıç:A,B" (A ve B ekranda bu harflerle; biri başlangıçtan eski, biri yeni olmalı).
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

GERI = 5
SLOT_Y = 860
SLOT_X = (200, 540, 880)
KART = 270


def rozet(c, harf, cx, cy, r=44):
    c.new_path()
    c.arc(cx, cy, r, 0, 2 * math.pi)
    c.set_source_rgb(*K.rgb(K.GOLD))
    c.fill()
    K.text_c(c, harf, cx, cy + r * 0.42, K.BG, "Black", r * 1.15)


def bos_slot(c, cx, etiket):
    K.rrect(c, cx - KART / 2, SLOT_Y - KART / 2, KART, KART, 22)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.fill_preserve()
    c.set_source_rgb(*K.rgb(K.CYAN))
    c.set_line_width(5)
    c.set_dash([18, 12])
    c.stroke()
    c.set_dash([])
    K.text_c(c, "?", cx, SLOT_Y + 45, K.CYAN, "Black", 130)
    K.text_c(c, etiket, cx, SLOT_Y - KART / 2 - 28, K.CYAN, "Black", 40)


def cizgi(c):
    c.set_source_rgb(*K.rgb(K.GOLD))
    c.set_line_width(8)
    c.move_to(60, SLOT_Y)
    c.line_to(K.W - 60, SLOT_Y)
    c.stroke()


def panel(c, harf, r, y, vurgu=None):
    K.rrect(c, 90, y, K.W - 180, 190, 32)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.fill()
    rozet(c, harf, 175, y + 95)
    K.text_c(c, K.tr_upper(r["sanatci"]), K.W / 2 + 50, y + 82, K.GOLD, "Black", 50, maxw=K.W - 420)
    K.text_c(c, r["sarki"], K.W / 2 + 50, y + 150, K.WHITE, "Bold", 54, maxw=K.W - 420)
    if vurgu:
        K.rrect(c, 90, y, K.W - 180, 190, 32)
        c.set_source_rgb(*K.rgb(K.GOLD))
        c.set_line_width(7)
        c.stroke()
        K.text_c(c, vurgu, K.W - 175, y + 112, K.GOLD, "Black", 40)


def ust(c, tur, n):
    K.logo(c, K.W / 2, 200, 80)
    K.serit_ciz(c, f"ZAMAN TÜNELİ · {n} TUR" if tur == 1 else f"TUR {tur}/{n}", y=380)


def baslangic(c, r, img):
    A.kart_ciz(c, img, SLOT_X[1], SLOT_Y, KART, angle=0)
    K.text_c(c, "BAŞLANGIÇ", SLOT_X[1], SLOT_Y - KART / 2 - 28, K.GOLD, "Black", 40)
    K.text_c(c, f"{K.tr_upper(r['sanatci'])} · {r['sarki']}", K.W / 2, SLOT_Y + KART / 2 + 70, K.WHITE, "Bold", 44,
             maxw=K.W - 120)


def soru(path, tur, n, kalan, bas, bas_img, a, b):
    s, c = A.yeni_kare()
    ust(c, tur, n)
    K.text_c(c, "Hangisi ÖNCE, hangisi SONRA?", K.W / 2, 530, K.WHITE, "Black", 58, maxw=K.W - 100)
    cizgi(c)
    bos_slot(c, SLOT_X[0], "ÖNCE")
    bos_slot(c, SLOT_X[2], "SONRA")
    baslangic(c, bas, bas_img)
    panel(c, "A", a, 1130)
    panel(c, "B", b, 1345)
    c.new_path()
    c.set_line_width(10)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.arc(K.W / 2, 1650, 62, 0, 2 * math.pi)
    c.stroke()
    renk = K.CYAN if kalan > 2 else K.ORANGE
    c.new_path()
    c.set_source_rgb(*K.rgb(renk))
    c.arc(K.W / 2, 1650, 62, -math.pi / 2, -math.pi / 2 + 2 * math.pi * kalan / GERI)
    c.stroke()
    K.text_c(c, str(kalan), K.W / 2, 1676, renk, "Black", 72)
    K.text_c(c, "Yorumlara yaz: A önce mi, B önce mi?", K.W / 2, 1810, K.WHITE, "SemiBold", 38)
    s.write_to_png(str(path))


def cevap(path, tur, n, t, bas, bas_img, a, b, yuz):
    """yuz: {'A': (on, arka), 'B': (on, arka)}; önce olan sola, sonra olan sağa döner."""
    s, c = A.yeni_kare()
    ust(c, tur, n)
    K.text_c(c, "Kartları çeviriyoruz…" if t < 0.55 else "Bildin mi?", K.W / 2, 530,
             K.CYAN if t < 0.55 else K.GOLD, "Black", 58)
    cizgi(c)
    once, sonra = ("A", "B") if a["yil"] < b["yil"] else ("B", "A")
    acik = False
    for harf, x in ((once, SLOT_X[0]), (sonra, SLOT_X[2])):
        on, arka = yuz[harf]
        acik = A.cevir(c, on, arka, t, x, SLOT_Y, KART)
        if acik:
            rozet(c, harf, x - KART / 2 + 10, SLOT_Y + KART / 2 - 10, 38)
    baslangic(c, bas, bas_img)
    for harf, r, y in (("A", a, 1130), ("B", b, 1345)):
        panel(c, harf, r, y)
        if acik:
            K.rrect(c, 90, y, K.W - 180, 190, 32)
            c.set_source_rgb(*K.rgb(K.GOLD))
            c.set_line_width(7)
            c.stroke()
    if acik:
        K.text_c(c, f"Önce {once} ({(a if once == 'A' else b)['yil']}) · Sonra {sonra} ({(a if sonra == 'A' else b)['yil']})",
                 K.W / 2, 1640, K.GOLD, "Black", 52, maxw=K.W - 100)
    K.text_c(c, "Çal Bakalım çok yakında! · calbakalim.com", K.W / 2, 1810, K.CYAN, "Bold", 36)
    s.write_to_png(str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sezon", type=int, default=1)
    ap.add_argument("--turlar", required=True, help='"başlangıç:A,B;..." ör. "074:103,124;018:003,091"')
    a_ = ap.parse_args()
    out = K.ROOT / "out" / a_.ad
    kr = out / "kareler"
    kr.mkdir(parents=True, exist_ok=True)
    turlar = []
    for parca in a_.turlar.split(";"):
        bas, ab = parca.split(":")
        x, y = ab.split(",")
        turlar.append(tuple(f"{int(k):03d}" for k in (bas, x, y)))
    n = len(turlar)
    seq, olay, t = [], [], 0.0
    for i, (bno, ano, bno2) in enumerate(turlar, 1):
        bas, a, b = (A.satir(a_.sezon, k) for k in (bno, ano, bno2))
        if not (min(a["yil"], b["yil"]) < bas["yil"] < max(a["yil"], b["yil"])):
            raise SystemExit(f"Tur {i}: başlangıç ({bas['yil']}) A ({a['yil']}) ile B ({b['yil']}) arasında olmalı.")
        bas_on, _ = A.kart_yuzleri(bno, bas["yil"])
        yuz = {"A": A.kart_yuzleri(ano, a["yil"]), "B": A.kart_yuzleri(bno2, b["yil"])}
        for kalan in range(GERI, 0, -1):
            p = kr / f"t{i}_{kalan}.png"
            soru(p, i, n, kalan, bas, bas_on, a, b)
            seq.append((p, 1.0))
            olay.append(("tik", t))
            t += 1.0
        olay += [("whoosh", t), ("ding", t + 0.45)]
        for f in range(A.FPS):
            p = kr / f"c{i}_{f:02d}.png"
            cevap(p, i, n, f / (A.FPS - 1), bas, bas_on, a, b, yuz)
            seq.append((p, 1 / A.FPS))
        seq.append((kr / f"c{i}_{A.FPS - 1:02d}.png", 2.0))
        t += 3.0
    p = kr / "kapanis.png"
    S.outro(p)
    seq.append((p, 3.0))
    print(A.mp4(seq, olay, out / f"{a_.ad}.mp4"))


if __name__ == "__main__":
    main()
