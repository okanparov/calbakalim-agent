#!/usr/bin/env python3
""""X mi, Y mi?" kapışma Shorts'u: iki sanatçı, her turda bir yıl; "Bu yılda hangisi çıktı?" → 5'ten geri sayım → cevap.

Kullanım:
  python3 tools/shorts_kapisma.py --ad kapisma01 --sezon 1 --turlar "089:227@1996,001:228@1997,299:144@1998,048:021@2017"
  Her tur "solKart:sağKart@yıl". Sol hep 1. sanatçı, sağ hep 2. sanatçı olsun; yıl iki şarkıdan birinin yılı olmalı,
  iki şarkı aynı yıla denk gelmemeli (yoksa iki cevap da doğru olur — araç bunu reddeder).
Çıktı: out/<ad>/ (kareler + <ad>.mp4). Ses: shorts_seri ile aynı telifsiz tik/ding.

İlk kare kancadır: "TARKAN MI, MUSTAFA SANDAL MI?" başlığı, yıl ve iki seçenek 0. saniyeden ekranda (ayrı giriş yok).
"""
import argparse
import json
import math
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cairocffi as cairo  # noqa: E402
import shorts_kare as K  # noqa: E402
import shorts_seri as S  # noqa: E402


def soru_eki(ad):
    """Türkçe soru eki (ünlü uyumu): Tarkan MI, Gülşen Mİ, Barış Manço MU, MFÖ MÜ, BLOK3 MÜ."""
    istisna = {"UZI": "Mİ"}  # okunuşu "Uzi"
    if ad in istisna: return istisna[ad]
    son = ad.replace("I", "ı").replace("İ", "i").lower().replace("3", "üç")
    for ch in reversed(son):
        if ch in "aı": return "MI"
        if ch in "ei": return "Mİ"
        if ch in "ou": return "MU"
        if ch in "öü": return "MÜ"
    return "MI"


def song_lines(c, text, cx, y, color, maxw):
    """Şarkı adı sığmıyorsa ortadaki boşluktan iki satıra böl."""
    K.font(c, "Bold", 54)
    if K.ext(c, text).width <= maxw or " " not in text:
        K.text_c(c, text, cx, y, color, "Bold", 54, maxw=maxw)
        return
    words = text.split(); best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        K.font(c, "Bold", 46); w = max(K.ext(c, a).width, K.ext(c, b).width)
        if best is None or w < best[0]: best = (w, a, b)
    K.text_c(c, best[1], cx, y - 28, color, "Bold", 46, maxw=maxw)
    K.text_c(c, best[2], cx, y + 28, color, "Bold", 46, maxw=maxw)


def panels(c, left, right, y, correct=None):
    """İki seçenek paneli. correct: 0/1 (cevap karesi) ya da None (soru)."""
    gap = 36
    bw = (K.W - 180 - gap) / 2
    for i, r in enumerate((left, right)):
        x = 90 + i * (bw + gap)
        K.rrect(c, x, y, bw, 300, 34)
        if correct is None:
            c.set_source_rgb(*K.rgb(K.PANEL)); c.fill_preserve()
            c.set_source_rgb(*K.rgb(K.GOLD)); c.set_line_width(6); c.stroke()
            ca, cs = K.GOLD, K.WHITE
        elif i == correct:
            c.set_source_rgb(*K.rgb(K.GOLD)); c.fill()
            ca, cs = K.BG, K.BG
        else:
            c.set_source_rgb(*K.rgb(K.PANEL)); c.fill()
            ca, cs = "#4A5370", "#6A7390"
        K.text_c(c, K.tr_upper(r["sanatci"]), x + bw / 2, y + 85, ca, "Black", 40, maxw=bw - 40)
        song_lines(c, r["sarki"], x + bw / 2, y + 170, cs, bw - 40)
        if correct is not None:
            K.text_c(c, str(r["yil"]), x + bw / 2, y + 268, cs, "Black", 44)


def top(c, a1, a2, year, serit):
    K.background(c)
    K.logo(c, K.W / 2, 175, 70)
    K.serit_ciz(c, serit, y=330)
    K.text_c(c, f"{K.tr_upper(a1)} {soru_eki(a1)},", K.W / 2, 520, K.WHITE, "Black", 86, maxw=K.W - 120)
    K.text_c(c, f"{K.tr_upper(a2)} {soru_eki(a2)}?", K.W / 2, 625, K.WHITE, "Black", 86, maxw=K.W - 120)
    K.text_c(c, "Hangisi bu yılda çıktı?", K.W / 2, 745, K.CYAN, "Bold", 52)
    K.text_c(c, str(year), K.W / 2, 935, K.GOLD, "Black", 190)


def soru(path, l, r, year, a1, a2, serit, n):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, K.W, K.H); c = cairo.Context(s)
    top(c, a1, a2, year, serit)
    panels(c, l, r, 1010)
    c.new_path(); c.set_line_width(12); c.set_source_rgb(*K.rgb(K.PANEL))
    c.arc(K.W / 2, 1480, 80, 0, 2 * math.pi); c.stroke()
    col = K.CYAN if n > 2 else K.ORANGE
    c.new_path(); c.set_source_rgb(*K.rgb(col))
    c.arc(K.W / 2, 1480, 80, -math.pi / 2, -math.pi / 2 + 2 * math.pi * n / 5); c.stroke()
    K.text_c(c, str(n), K.W / 2, 1512, col, "Black", 90)
    K.text_c(c, "Cevabını yorumlara yaz!", K.W / 2, 1650, K.CYAN, "Bold", 44)
    s.write_to_png(str(path))


def cevap(path, l, r, year, a1, a2, serit, correct):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, K.W, K.H); c = cairo.Context(s)
    top(c, a1, a2, year, serit)
    panels(c, l, r, 1010, correct=correct)
    win = (l, r)[correct]
    K.card_image(c, K.card_for_year(win["yil"], no=win["no"]), K.W / 2, 1530, 250)
    K.text_c(c, "Bildin mi?", K.W / 2, 1745, K.GOLD, "Black", 60)
    s.write_to_png(str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sezon", type=int, default=1)
    ap.add_argument("--turlar", required=True)
    a = ap.parse_args()
    db = {x["no"]: x for x in json.loads((K.ROOT / "brand" / "sarki_listesi.json").read_text())[str(a.sezon)]["sarkilar"]}
    turlar = []
    for t in a.turlar.split(","):
        pair, yil = t.split("@")
        l, r = (db[f"{int(x):03d}"] for x in pair.split(":"))
        yil = int(yil)
        if l["yil"] == r["yil"]:
            raise SystemExit(f"{l['sarki']} ve {r['sarki']} aynı yıl ({yil}): iki cevap da doğru olur.")
        if yil not in (l["yil"], r["yil"]):
            raise SystemExit(f"{yil}, {l['sarki']} ({l['yil']}) ya da {r['sarki']} ({r['yil']}) yılı değil.")
        turlar.append((l, r, yil, 0 if l["yil"] == yil else 1))
    a1, a2 = turlar[0][0]["sanatci"], turlar[0][1]["sanatci"]
    out = K.ROOT / "out" / a.ad
    if out.exists():
        shutil.rmtree(out)
    (out / "geri_sayim").mkdir(parents=True)
    nq = len(turlar); i = 0; used = []
    for q, (l, r, yil, ok) in enumerate(turlar, 1):
        serit = f"{nq} TUR · Kaçını bilirsin?" if q == 1 else f"TUR {q}/{nq}"
        for n in range(5, 0, -1):
            soru(out / "geri_sayim" / f"soru{q}_{n}.png", l, r, yil, a1, a2, serit, n)
        i += 1; shutil.copy(out / "geri_sayim" / f"soru{q}_5.png", out / f"{i:02d}_soru{q}.png")
        i += 1; cevap(out / f"{i:02d}_cevap{q}.png", l, r, yil, a1, a2, serit, ok)
        used.append(f"{yil}: S{a.sezon}-{l['no']} {l['sarki']} ({l['yil']}) / S{a.sezon}-{r['no']} {r['sarki']} ({r['yil']}) → {(l, r)[ok]['sarki']}")
    i += 1
    S.outro(out / f"{i:02d}_kapanis.png")
    S.video(out, nq)
    print("\n".join(used)); print(out)


if __name__ == "__main__":
    main()
