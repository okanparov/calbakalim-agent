#!/usr/bin/env python3
"""Bir yıl bulmacası Shorts'u için tüm ekranları sırayla üretir (CapCut'a sürükle-bırak).

Kullanım:
  python3 tools/shorts_seri.py --ad video01 --sezon 1 --kartlar 299,002,073,227
Çıktı: out/<ad>/01_giris.png, 02_soru1.png, 03_cevap1.png, ..., NN_kapanis.png
"""
import argparse
import json
import random
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cairocffi as cairo  # noqa: E402
import shorts_kare as K  # noqa: E402


def frame():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, K.W, K.H)
    c = cairo.Context(s)
    K.background(c)
    return s, c


def intro(path, n):
    s, c = frame()
    K.logo(c, K.W / 2, 330, 120)
    K.text_c(c, f"{n} ŞARKI", K.W / 2, 820, K.WHITE, "Black", 120)
    K.text_c(c, f"{n} YIL", K.W / 2, 960, K.GOLD, "Black", 120)
    K.text_c(c, "Kaçını bilirsin?", K.W / 2, 1120, K.CYAN, "Bold", 72)
    K.text_c(c, "Şarkıyı bilmek yetmez, yılını bil!", K.W / 2, 1600, K.WHITE, "SemiBold", 42)
    s.write_to_png(str(path))


def outro(path):
    s, c = frame()
    K.logo(c, K.W / 2, 420, 150)
    K.text_c(c, "Kaç puan aldın?", K.W / 2, 900, K.WHITE, "Black", 84)
    K.text_c(c, "Yorumlara yaz!", K.W / 2, 1000, K.GOLD, "Black", 84)
    K.text_c(c, "Çal Bakalım çok yakında!", K.W / 2, 1330, K.CYAN, "Bold", 54)
    K.text_c(c, "WhatsApp kanalımıza katıl,", K.W / 2, 1430, K.WHITE, "SemiBold", 44)
    K.text_c(c, "lansmanda %10 indirim!", K.W / 2, 1495, K.WHITE, "SemiBold", 44)
    K.text_c(c, "Link açıklamada", K.W / 2, 1600, K.GOLD, "Bold", 44)
    K.text_c(c, "calbakalim.com", K.W / 2, 1760, K.CYAN, "SemiBold", 38)
    s.write_to_png(str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sezon", type=int, default=1)
    ap.add_argument("--kartlar", required=True)
    a = ap.parse_args()
    db = json.loads((K.ROOT / "brand" / "sarki_listesi.json").read_text())[str(a.sezon)]["sarkilar"]
    out = K.ROOT / "out" / a.ad
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    tmp = out / "_tmp"
    nos = [f"{int(x):03d}" for x in a.kartlar.split(",")]
    i = 1
    intro(out / f"{i:02d}_giris.png", len(nos))
    used = []
    for q, no in enumerate(nos, 1):
        r = next(x for x in db if x["no"] == no)
        rnd = random.Random(f"{r['sarki']}{r['yil']}")
        near = [y for y in range(r["yil"] - 7, r["yil"] + 8) if abs(y - r["yil"]) >= 2 and y <= 2026]
        opts = sorted([r["yil"]] + rnd.sample(near, 2))
        p_soru, p_cevap = K.build(r["sanatci"], r["sarki"], r["yil"], opts, tmp, no=no)
        i += 1
        shutil.move(p_soru, out / f"{i:02d}_soru{q}.png")
        i += 1
        shutil.move(p_cevap, out / f"{i:02d}_cevap{q}.png")
        used.append(f"S{a.sezon}-{no} {r['sanatci']} – {r['sarki']} ({r['yil']}), seçenekler {opts}")
    i += 1
    outro(out / f"{i:02d}_kapanis.png")
    shutil.rmtree(tmp)
    print("\n".join(used))
    print(out)


if __name__ == "__main__":
    main()
