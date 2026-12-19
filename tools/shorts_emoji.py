#!/usr/bin/env python3
"""Tek şarkılık emoji bulmacası (20 Aralık 2026): "Emojiden şarkıyı bul, sonra yılını tahmin et". ~13 sn.

Soru ilk karede; giriş ve ayrı kapanış yok. Akış: emojiler + harf ipucu → şarkı → 3 yıl şıkkı → kart döner.
Emojiler brand/emoji/*.svg (Noto Emoji, Apache 2.0). Şarkı kaydı yok, efektler telifsiz (shorts_anim.py).

Kullanım:
  python3 tools/shorts_emoji.py --ad emoji01 --sezon 1 --kart 087 --emoji telephone-receiver,cross-mark,bell \
      --secenekler 2012,2016,2020 --son "Tam 10 yıl olmuş!"
Çıktı: out/<ad>/<ad>.mp4 (+ kareler/)
"""
import argparse
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cairocffi as cairo  # noqa: E402
import shorts_anim as A  # noqa: E402
import shorts_kare as K  # noqa: E402

BUL, AC, YIL, CEVIR, SON = 5.0, 1.3, 3.0, 1.0, 2.7  # bölüm süreleri (sn)
IPUCU = 2.0  # harf ipucunun göründüğü an


def emoji_yukle(ad, px=420):
    p = Path(tempfile.mkdtemp()) / "e.png"
    subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px), str(K.ROOT / "brand" / "emoji" / f"{ad}.svg"),
                    "-o", str(p)], check=True)
    return cairo.ImageSurface.create_from_png(str(p))


def emojiler(c, imgs, y, boy, t=None):
    """Emojiler yan yana; t verilirse sırayla hafifçe zıplar (ilk karede hepsi görünür)."""
    ara = boy * 1.12
    x0 = K.W / 2 - ara * (len(imgs) - 1) / 2
    for i, im in enumerate(imgs):
        z = 0
        if t is not None:
            u = (t - i * 0.18) % 1.7
            z = math.sin(u / 0.45 * math.pi) if 0 <= u < 0.45 else 0
        s = boy * (1 + 0.13 * z) / im.get_width()
        c.save()
        c.translate(x0 + i * ara, y - 26 * z)
        c.scale(s, s)
        c.set_source_surface(im, -im.get_width() / 2, -im.get_height() / 2)
        c.get_source().set_filter(cairo.FILTER_BEST)
        c.paint()
        c.restore()


def satirlar(sarki):
    """Şarkı adını en fazla 2 dengeli satıra böler."""
    k = sarki.split()
    if len(k) < 2:
        return [sarki]
    i = min(range(1, len(k)), key=lambda i: abs(len(" ".join(k[:i])) - len(" ".join(k[i:]))))
    return [" ".join(k[:i]), " ".join(k[i:])]


def ipucu(c, sarki, y, acik):
    """Harf sayısı kadar çizgi; acik ise her kelimenin ilk harfi görünür."""
    for k, satir in enumerate(satirlar(sarki)):
        harf = K.tr_upper(satir)
        adim = min(92, (K.W - 160) / len(harf))
        x = K.W / 2 - adim * (len(harf) - 1) / 2
        yy = y + k * 135
        for i, h in enumerate(harf):
            if h == " ":
                continue
            if not h.isalnum():
                K.text_c(c, h, x + i * adim, yy, K.CYAN, "Black", adim * 0.85)
                continue
            c.new_path()
            c.set_line_width(8)
            c.set_source_rgb(*K.rgb(K.CYAN))
            c.move_to(x + i * adim - adim * 0.36, yy + 18)
            c.line_to(x + i * adim + adim * 0.36, yy + 18)
            c.stroke()
            if acik and (i == 0 or harf[i - 1] == " "):
                K.text_c(c, h, x + i * adim, yy, K.GOLD, "Black", adim * 0.85)


def sure_cubugu(c, oran, y):
    K.rrect(c, 140, y, K.W - 280, 26, 13)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.fill()
    if oran > 0.035:
        K.rrect(c, 140, y, (K.W - 280) * oran, 26, 13)
        c.set_source_rgb(*K.rgb(K.CYAN if oran > 0.35 else K.ORANGE))
        c.fill()


def kare(t, r, imgs, opts, on, arka, son):
    s, c = A.yeni_kare()
    if t < BUL:
        K.text_c(c, "BU HANGİ", K.W / 2, 330, K.WHITE, "Black", 124)
        K.text_c(c, "ŞARKI?", K.W / 2, 465, K.GOLD, "Black", 150)
        emojiler(c, imgs, 745, 285, t)
        ipucu(c, r["sarki"], 1080, t >= IPUCU)
        sure_cubugu(c, 1 - t / BUL, 1340)
    else:
        t -= BUL
        ad = t < AC
        emojiler(c, imgs, 330, 170)
        u = min(t / 0.25, 1) if ad else 1
        c.save()
        c.translate(K.W / 2, 560)
        c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u)
        c.translate(-K.W / 2, -560)
        K.song_panel(c, r["sanatci"], r["sarki"], 440)
        c.restore()
        if AC <= t < AC + YIL:
            K.text_c(c, "PEKİ HANGİ YIL?", K.W / 2, 880, K.WHITE, "Black", 100)
            K.options(c, opts, 980)
            sure_cubugu(c, 1 - (t - AC) / YIL, 1220)
        elif t >= AC + YIL:
            acik = A.cevir(c, on, arka, min((t - AC - YIL) / CEVIR, 1), K.W / 2, 990, 500)
            if acik:
                K.text_c(c, son, K.W / 2, 1375, K.GOLD, "Black", 72, maxw=K.W - 160)
                K.text_c(c, "Sen kaç dedin? Yorumlara yaz", K.W / 2, 1460, K.WHITE, "Bold", 46)
    K.text_c(c, "ÇAL BAKALIM · çok yakında", K.W / 2, 1560, K.CYAN, "Bold", 36)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sezon", type=int, default=1)
    ap.add_argument("--kart", required=True)
    ap.add_argument("--emoji", required=True)
    ap.add_argument("--secenekler", required=True)
    ap.add_argument("--son", default="Bildin mi?")
    a = ap.parse_args()
    no = f"{int(a.kart):03d}"
    r = A.satir(a.sezon, no)
    opts = [int(x) for x in a.secenekler.split(",")]
    assert r["yil"] in opts, f"Doğru yıl ({r['yil']}) şıklarda yok"
    imgs = [emoji_yukle(e) for e in a.emoji.split(",")]
    on, arka = A.kart_yuzleri(no, r["yil"])
    kr = K.ROOT / "out" / a.ad / "kareler"
    kr.mkdir(parents=True, exist_ok=True)
    top = BUL + AC + YIL + CEVIR + SON
    seq = []
    for f in range(round(top * A.FPS)):
        p = kr / f"{f:04d}.png"
        kare(f / A.FPS, r, imgs, opts, on, arka, a.son).write_to_png(str(p))
        seq.append((p, 1 / A.FPS))
    g = BUL + AC + YIL
    olay = [("tik", float(i)) for i in range(int(BUL))] + [("bip", IPUCU), ("ding", BUL)]
    olay += [("tik", BUL + AC + i) for i in range(int(YIL))] + [("whoosh", g), ("ding", g + 0.55)]
    print(A.mp4(seq, olay, K.ROOT / "out" / a.ad / f"{a.ad}.mp4"))


if __name__ == "__main__":
    main()
