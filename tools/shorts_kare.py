#!/usr/bin/env python3
"""Çal Bakalım Shorts ekranları (1080×1920), marka kimliğinde.

"Bu şarkı hangi yıl çıktı?" bulmacası için soru ve cevap kareleri üretir.
Kullanım:
  python3 tools/shorts_kare.py --sanatci "Tarkan" --sarki "Şımarık" --yil 1997 --secenekler 1994,1997,2001
Çıktı: out/shorts/<yil>_<sarki>_soru.png ve _cevap.png
Cevap karesinde, yılın dönemine ait gerçek kart tasarımı (brand/kartlar/) kullanılır.
"""
import argparse
import math
import random
import re
from pathlib import Path

import cairocffi as cairo

ROOT = Path(__file__).resolve().parent.parent


def _ensure_fonts():
    """Temiz bir oturumda Montserrat'ı kullanıcı font klasörüne kurar."""
    import shutil
    import subprocess
    dest = Path.home() / ".fonts"
    dest.mkdir(exist_ok=True)
    new = False
    for f in (ROOT / "brand" / "fonts").glob("*.ttf"):
        if not (dest / f.name).exists():
            shutil.copy(f, dest / f.name)
            new = True
    if new:
        subprocess.run(["fc-cache", "-f"], check=False)


_ensure_fonts()
W, H = 1080, 1920

# Marka renkleri (kutu ve kart tasarımlarından)
BG = "#151520"
WAVE = "#212B42"
GOLD = "#FCCC12"
ORANGE = "#F14624"
CYAN = "#40C0D8"
WHITE = "#FFFFFF"
PANEL = "#1D2538"


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def font(ctx, weight, size):
    ctx.select_font_face(f"Montserrat {weight}", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


class _E:
    def __init__(self, t):
        self.x_bearing, self.y_bearing, self.width, self.height = t[:4]


def ext(ctx, s):
    return _E(ctx.text_extents(s))


def text_c(ctx, s, cx, y, color, weight="Black", size=60, maxw=None):
    font(ctx, weight, size)
    e = ext(ctx, s)
    while maxw and e.width > maxw and size > 20:
        size *= 0.95
        font(ctx, weight, size)
        e = ext(ctx, s)
    ctx.move_to(cx - e.width / 2 - e.x_bearing, y)
    ctx.set_source_rgb(*rgb(color))
    ctx.show_text(s)
    return e


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def background(ctx, seed=7):
    ctx.set_source_rgb(*rgb(BG))
    ctx.paint()
    rnd = random.Random(seed)
    ctx.set_source_rgb(*rgb(WAVE))
    ctx.set_line_width(7)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    n = 34
    for i in range(n):
        x = 40 + i * (W - 80) / (n - 1)
        env = 0.35 + 0.65 * abs(math.sin(i * 0.33 + 0.6))
        h = (180 + rnd.random() * 520) * env
        ctx.move_to(x, H * 0.47 - h / 2)
        ctx.line_to(x, H * 0.47 + h / 2)
        ctx.stroke()


def logo(ctx, cx, cy, size=120, angle=-6):
    """Kutudaki logo: altın yazı, arkasında turuncu ve turkuaz ofset katmanlar."""
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(math.radians(angle))
    lines = [("ÇAL", size), ("BAKALIM", size)]
    off = size * 0.055
    y = -size * 0.15
    for word, sz in lines:
        font(ctx, "Black", sz)
        e = ext(ctx, word)
        for col, k in ((CYAN, 2), (ORANGE, 1), (GOLD, 0)):
            ctx.move_to(-e.width / 2 - e.x_bearing + off * k, y + off * k)
            ctx.set_source_rgb(*rgb(col))
            ctx.show_text(word)
        y += sz * 0.95
    ctx.restore()


def make_options(year, seed, pos=None):
    """Doğru yılı istenen konuma (0 sol, 1 orta, 2 sağ; yoksa rastgele) koyup çeldiricileri buna göre üretir."""
    rnd = random.Random(seed)
    below = [y for y in range(year - 8, year - 1)]
    above = [y for y in range(year + 2, min(year + 9, 2027))]
    if len(above) < 2 and year + 1 <= 2026:
        above = [year + 1] + above  # yeni şarkılarda 1 yıl sonrası da çeldirici olabilir
    allowed = [0, 1, 2] if len(above) >= 2 else [1, 2] if above else [2]
    if pos is None:
        pos = rnd.choice(allowed)
    elif pos not in allowed:
        pos = min(allowed, key=lambda a: abs(a - pos))  # istenen konuma en yakın uygun konum
    if pos == 0:
        d = rnd.sample(above, 2)
    elif pos == 1:
        d = [rnd.choice(below), rnd.choice(above)]
    else:
        d = rnd.sample(below, 2)
    return sorted([year] + d)


def decade(year):
    if year < 1980:
        return "70ler"
    if year < 1990:
        return "80ler"
    if year < 2000:
        return "90lar"
    if year < 2010:
        return "2000ler"
    if year < 2020:
        return "2010lar"
    return "2020ler"


def song_panel(ctx, artist, song, y):
    rrect(ctx, 90, y, W - 180, 250, 36)
    ctx.set_source_rgb(*rgb(PANEL))
    ctx.fill()
    text_c(ctx, tr_upper(artist), W / 2, y + 100, GOLD, "Black", 62, maxw=W - 260)
    text_c(ctx, song, W / 2, y + 190, WHITE, "Bold", 70, maxw=W - 260)


def options(ctx, opts, y, correct=None):
    n = len(opts)
    gap = 36
    bw = (W - 180 - gap * (n - 1)) / n
    for i, o in enumerate(opts):
        x = 90 + i * (bw + gap)
        rrect(ctx, x, y, bw, 150, 30)
        if correct is None:
            ctx.set_source_rgb(*rgb(BG))
            ctx.fill_preserve()
            ctx.set_source_rgb(*rgb(GOLD))
            ctx.set_line_width(6)
            ctx.stroke()
            col = GOLD
        elif str(o) == str(correct):
            ctx.set_source_rgb(*rgb(GOLD))
            ctx.fill()
            col = BG
        else:
            ctx.set_source_rgb(*rgb(PANEL))
            ctx.fill()
            col = "#4A5370"
        text_c(ctx, str(o), x + bw / 2, y + 100, col, "Black", 64)


def footer(ctx, line1, line2, line3=None):
    base = H - 230 if line3 else H - 190
    text_c(ctx, line1, W / 2, base, CYAN, "Bold", 40)
    text_c(ctx, line2, W / 2, base + 70, WHITE, "SemiBold", 34)
    if line3:
        text_c(ctx, line3, W / 2, base + 130, CYAN, "SemiBold", 34)


def card_for_year(year, px=600, no=None):
    """O yıla ait gerçek kartı baskı PDF'inden (taşma payı kesilmiş) PNG olarak döndürür.
    Kutuda o yıldan kart yoksa dönemin örnek kartına düşer (yıl farklı görünür, uyarı verilir)."""
    import json
    import subprocess
    import tempfile
    from PIL import Image

    idx = json.loads((ROOT / "brand" / "kartlar" / "kart_yillari.json").read_text())
    hits = [idx[no]["sayfa"]] if no else [v["sayfa"] for v in idx.values() if v["yil"] == year]
    if not hits:
        print(f"UYARI: kutuda {year} yılına ait kart yok; dönem örnek kartı kullanılıyor.")
        return ROOT / "brand" / "kartlar" / f"kart_{decade(year)}.png"
    page = hits[0]
    pdf = ROOT / "brand" / "kartlar" / "kartlar_on_yuz.pdf"
    page_pt, trim_pt = 201.26, 184.26          # 71 mm sayfa, 65 mm kesim
    dpi = px / (trim_pt / 72)
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(["pdftoppm", "-r", f"{dpi:.2f}", "-f", str(page), "-l", str(page), "-png", "-singlefile",
                    str(pdf), str(tmp / "k")], check=True)
    im = Image.open(tmp / "k.png").convert("RGB")
    b = round((page_pt - trim_pt) / 2 / 72 * dpi)
    out = tmp / "kart.png"
    im.crop((b, b, b + px, b + px)).save(out)
    return out


def card_image(ctx, path, cx, cy, size, angle=-5):
    img = cairo.ImageSurface.create_from_png(str(path))
    s = size / img.get_width()
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(math.radians(angle))
    # gölge
    rrect(ctx, -size / 2 + 14, -size / 2 + 22, size, size, size * 0.06)
    ctx.set_source_rgba(0, 0, 0, 0.45)
    ctx.fill()
    rrect(ctx, -size / 2, -size / 2, size, size, size * 0.06)
    ctx.clip()
    ctx.scale(s, s)
    ctx.set_source_surface(img, -img.get_width() / 2, -img.get_height() / 2)
    ctx.get_source().set_filter(cairo.FILTER_BEST)
    ctx.paint()
    ctx.restore()


def serit_ciz(ctx, metin, y=412):
    """Logonun altında altın renkli şerit (seri başlığı / soru sırası)."""
    font(ctx, "Black", 50)
    w = min(ext(ctx, metin).width + 90, W - 80)
    rrect(ctx, (W - w) / 2, y - 48, w, 96, 48)
    ctx.set_source_rgb(*rgb(GOLD))
    ctx.fill()
    text_c(ctx, metin, W / 2, y + 18, BG, "Black", 50, maxw=W - 140)


def soru_frame(artist, song, opts, n, path, serit=None):
    """Soru ekranı; n = geri sayım halkasındaki sayı, halka kalan süreye göre dolu.
    serit: logonun altındaki şerit metni (ör. "4 ŞARKI · 4 YIL · Kaçını bilirsin?")."""
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s)
    background(c)
    logo(c, W / 2, 230, 92)
    if serit:
        serit_ciz(c, serit)
    text_c(c, "BU ŞARKI", W / 2, 560, WHITE, "Black", 96)
    text_c(c, "HANGİ YIL ÇIKTI?", W / 2, 670, WHITE, "Black", 96)
    song_panel(c, artist, song, 780)
    options(c, opts, 1110)
    c.new_path()
    c.set_line_width(12)
    c.set_source_rgb(*rgb(PANEL))
    c.arc(W / 2, 1450, 80, 0, 2 * math.pi)
    c.stroke()
    c.new_path()
    c.set_source_rgb(*rgb(CYAN if n > 2 else ORANGE))
    c.arc(W / 2, 1450, 80, -math.pi / 2, -math.pi / 2 + 2 * math.pi * n / 5)
    c.stroke()
    text_c(c, str(n), W / 2, 1482, CYAN if n > 2 else ORANGE, "Black", 90)
    footer(c, "Cevabını yorumlara yaz!", "Şarkıyı Dinle, Yılını Bil, Ritimle Yarış!")
    s.write_to_png(str(path))


def build(artist, song, year, opts, out, no=None, serit=None):
    out.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", song.lower().translate(str.maketrans("çğıöşü", "cgiosu"))).strip("_")

    # SORU
    p1 = out / f"{year}_{slug}_soru.png"
    soru_frame(artist, song, opts, 5, p1, serit=serit)

    # CEVAP
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s)
    background(c)
    logo(c, W / 2, 230, 92)
    text_c(c, f"{tr_upper(artist)} · {song}", W / 2, 520, WHITE, "Bold", 54, maxw=W - 100)
    card_image(c, card_for_year(year, no=no), W / 2, 900, 560)
    options(c, opts, 1280, correct=year)
    text_c(c, "Bildin mi?", W / 2, 1560, GOLD, "Black", 72)
    footer(c, "Çal Bakalım çok yakında!", "WhatsApp kanalına katıl: ilk 100 kişiye %50 indirim!", "calbakalim.com")
    p2 = out / f"{year}_{slug}_cevap.png"
    s.write_to_png(str(p2))
    return p1, p2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sezon", type=int, help="1 = Efsane Klasikler, 2 = Türkçe Rock")
    ap.add_argument("--kart", help="kart numarası, ör. 016 (şarkı, sanatçı ve yıl listeden gelir)")
    ap.add_argument("--sanatci")
    ap.add_argument("--sarki")
    ap.add_argument("--yil", type=int)
    ap.add_argument("--secenekler", help="virgülle: 1994,1997,2001 (boşsa otomatik)")
    ap.add_argument("--out", default=str(ROOT / "out" / "shorts"))
    a = ap.parse_args()
    no = None
    if a.kart:
        import json
        db = json.loads((ROOT / "brand" / "sarki_listesi.json").read_text())
        no = f"{int(a.kart):03d}"
        row = next(r for r in db[str(a.sezon or 1)]["sarkilar"] if r["no"] == no)
        a.sanatci, a.sarki, a.yil = row["sanatci"], row["sarki"], row["yil"]
    if not (a.sanatci and a.sarki and a.yil):
        ap.error("--kart (ve --sezon) ya da --sanatci/--sarki/--yil verin")
    if a.secenekler:
        opts = [int(x) for x in a.secenekler.split(",")]
    else:
        opts = make_options(a.yil, f"{a.sarki}{a.yil}")
    for p in build(a.sanatci, a.sarki, a.yil, opts, Path(a.out), no=no):
        print(p)


if __name__ == "__main__":
    main()
