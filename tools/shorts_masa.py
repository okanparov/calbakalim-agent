#!/usr/bin/env python3
"""Masa formatı (17 Aralık, kullanıcının fikri): üstten görünen bir oyun masasında 4 oyuncu, kurallara birebir uygun
(brand/KURALLAR.md). Hem bulmaca hem "nasıl oynanır" anlatımı.

Akış (her tur): desteden kart çek → QR'ı uygulamadan okut → 5 sn sayım, telefon ters → şarkı 30 sn çalar
(ekranda telifsiz ezgi + geri sayım; şarkı adı izleyiciye yazıyla) → kart QR yüzü üstte tünele → kart çevrilir + Cevabı Gör →
doğruysa kalır, yanlışsa kutuya döner. Her oyuncunun 2 Ritim Jetonu var (avatarın yanında).

Kullanım:
  python3 tools/shorts_masa.py --ad masa01 --mod nasil --baslangic 078,053,250,106 \
      --turlar "0:179;1:151:t;2:285:x;3:135"
  python3 tools/shorts_masa.py --ad jeton01 --mod jeton --baslangic 069,207,258,045 \
      --turlar "0:097:g;1:254:i;2:238:c3=2008/2003"
Tur: "oyuncu:kart[:bayrak]" (oyuncu 0–3). Bayraklar ("+" ile birleşir):
  x  yanlış tarafa koyar (kart kutuya döner)       t  Tam İsabet: yılı da söyler, doğruysa +1 jeton
  g  Geri Sar (1 jeton)   i  İpucu (1 jeton)       cJ=Y1/Y2  J. oyuncu "Çal Bakalım!" der (2 jeton);
     Y1 sıradaki oyuncunun, Y2 çalanın yıl tahmini. Yıla yakın olan kartı alır (eşitlikte sıradaki oyuncuda kalır).
--mod nasil: ilk turda adım adım anlatım; --mod jeton: jeton anlatımı ve sonda jeton özeti.
Çıktı: out/<ad>/<ad>.mp4 (+ kareler/)
"""
import argparse
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cairocffi as cairo  # noqa: E402
import shorts_anim as A  # noqa: E402
import shorts_kare as K  # noqa: E402
import shorts_seri as S  # noqa: E402

FPS = A.FPS
ROW_Y = (480, 770, 1330, 1620)          # oyuncu sıraları (zaman tünelleri)
ORTA_Y = 1050                           # deste, kasa, çekilen kart, sayaç, telefon
DESTE_X, KASA_X, KART_ORTA_X, SAYAC_X, TEL_X = 165, 345, 545, 705, 870
KART = 200
ARALIK = 228
CX = 640                                # sıra kartlarının ortası
JETON_X = 205                           # oyuncunun jetonları (dikey)
RENKLER = ("#FCCC12", "#F14624", "#40C0D8", "#F24DAE")
YESIL, KIRMIZI, GRI = "#3DD68C", "#FF3B4E", "#9AA3B5"


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def yazi(c, s, cx, y, renk, w="Black", size=40, maxw=None):
    K.text_c(c, s, cx, y, renk, w, size, maxw=maxw)


# ---------------------------------------------------------------- arka plan (bir kez çizilir)
def ahsap():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, K.W, K.H)
    c = cairo.Context(s)
    c.set_source_rgb(*K.rgb("#3A2416"))
    c.paint()
    rnd = random.Random(11)
    for _ in range(170):
        y0 = rnd.uniform(-50, K.H + 50)
        amp, faz, f = rnd.uniform(4, 22), rnd.uniform(0, 6.3), rnd.uniform(0.002, 0.006)
        ton = rnd.choice(("#2C1A0F", "#4A2F1D", "#523522", "#311E12"))
        c.set_source_rgba(*K.rgb(ton), rnd.uniform(0.35, 0.8))
        c.set_line_width(rnd.uniform(1, 5))
        c.move_to(0, y0)
        for x in range(0, K.W + 40, 40):
            c.line_to(x, y0 + amp * math.sin(x * f + faz))
        c.stroke()
    for x in (360, 720):
        c.set_source_rgba(0, 0, 0, 0.35)
        c.set_line_width(3)
        c.move_to(x, 0)
        c.line_to(x, K.H)
        c.stroke()
    g = cairo.RadialGradient(K.W / 2, K.H / 2, 300, K.W / 2, K.H / 2, 1250)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.6)
    c.set_source(g)
    c.paint()
    K.rrect(c, 30, 300, K.W - 60, 1460, 40)
    c.set_source_rgba(*K.rgb(K.BG), 0.72)
    c.fill()
    return s


# ---------------------------------------------------------------- parçalar
def kart(c, img, x, y, size=KART, angle=0.0, sx=1.0, alpha=1.0):
    if alpha >= 0.999:
        A.kart_ciz(c, img, x, y, size, angle=angle, sx=sx)
        return
    c.push_group()
    A.kart_ciz(c, img, x, y, size, angle=angle, sx=sx)
    c.pop_group_to_source()
    c.paint_with_alpha(max(0.0, alpha))


def jeton(c, x, y, r=15):
    """Ritim Jetonu (jeton_onizleme B): koyu zemin, altın halka, altın ses çubukları."""
    c.new_path()
    c.arc(x + 2, y + 3, r, 0, 2 * math.pi)
    c.set_source_rgba(0, 0, 0, 0.5)
    c.fill()
    c.new_path()
    c.arc(x, y, r, 0, 2 * math.pi)
    c.set_source_rgb(*K.rgb("#14141E"))
    c.fill()
    c.new_path()
    c.arc(x, y, r * 0.86, 0, 2 * math.pi)
    c.set_source_rgb(*K.rgb(K.GOLD))
    c.set_line_width(max(1.5, r * 0.09))
    c.stroke()
    for k, h in enumerate((0.35, 0.6, 0.85, 0.6, 0.35)):
        bx = x + (k - 2) * r * 0.24
        K.rrect(c, bx - r * 0.07, y - h * r * 0.5, r * 0.14, h * r, r * 0.07)
        c.set_source_rgb(*K.rgb(K.GOLD))
        c.fill()


def jeton_yeri(i, k):
    """i. oyuncunun k. jetonunun konumu (avatarın sağında dikey)."""
    return JETON_X, ROW_Y[i] - 70 + k * 40


def avatar(c, i, ad, y, aktif, skor, jetonlar):
    renk = RENKLER[i]
    if aktif:
        c.new_path()
        c.arc(95, y - 10, 70, 0, 2 * math.pi)
        c.set_source_rgba(*K.rgb(renk), 0.3)
        c.fill()
    c.new_path()
    c.arc(95, y - 10, 54, 0, 2 * math.pi)
    c.set_source_rgb(*K.rgb(renk))
    c.fill()
    yazi(c, K.tr_upper(ad[0]), 95, y + 12, K.BG, "Black", 58)
    yazi(c, K.tr_upper(ad), 95, y + 85, K.WHITE if aktif else GRI, "Black", 28, maxw=160)
    yazi(c, f"{skor} kart", 95, y + 118, renk, "Bold", 24)
    for k in range(jetonlar):
        jeton(c, *jeton_yeri(i, k), 18)


def sira_cizgisi(c, y, aktif, renk):
    c.set_source_rgba(*K.rgb(renk if aktif else "#3A4560"), 1 if aktif else 0.8)
    c.set_line_width(6 if aktif else 3)
    c.move_to(235, y)
    c.line_to(1035, y)
    c.stroke()
    if aktif:
        yazi(c, "◀ ESKİ", 285, y + 132, K.CYAN, "Black", 24)
        yazi(c, "YENİ ▶", 990, y + 132, K.CYAN, "Black", 24)


def pozisyonlar(n):
    return [CX + (k - (n - 1) / 2) * ARALIK for k in range(n)]


def deste(c, arka):
    for k in range(3, -1, -1):
        A.kart_ciz(c, arka, DESTE_X + k * 5, ORTA_Y - 20 + k * 5, 160, angle=-4 + k)
    yazi(c, "DESTE", DESTE_X, ORTA_Y + 100, GRI, "Black", 22)


def kasa(c):
    for k, (dx, dy) in enumerate(((-22, 12), (20, 14), (0, -8), (-10, -30), (16, -24))):
        jeton(c, KASA_X + dx, ORTA_Y - 20 + dy, 24)
    yazi(c, "KASA", KASA_X, ORTA_Y + 50, GRI, "Black", 22)


def sayac(c, kalan):
    if kalan is None:
        return
    r = 46
    c.new_path()
    c.set_line_width(9)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.arc(SAYAC_X, ORTA_Y - 20, r, 0, 2 * math.pi)
    c.stroke()
    renk = K.CYAN if kalan > 8 else KIRMIZI
    c.new_path()
    c.set_source_rgb(*K.rgb(renk))
    c.arc(SAYAC_X, ORTA_Y - 20, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * max(kalan, 0.01) / 30)
    c.stroke()
    yazi(c, str(max(0, math.ceil(kalan))), SAYAC_X, ORTA_Y + 2, renk, "Black", 46)
    yazi(c, "sn", SAYAC_X, ORTA_Y + 60, GRI, "Bold", 22)


def _govde(c, x, y, w, h, sx):
    c.translate(x, y)
    c.scale(max(sx, 0.02), 1)
    K.rrect(c, -w / 2 + 10, -h / 2 + 14, w, h, 30)
    c.set_source_rgba(0, 0, 0, 0.5)
    c.fill()
    K.rrect(c, -w / 2, -h / 2, w, h, 30)
    c.set_source_rgb(*K.rgb("#0B0B10"))
    c.fill()


def telefon(c, mod, p=None, t=0.0):
    """mod: bos | tara(p=u) | sayim(p=n) | ters | cevap(p=satır) | cevir(p=(önceki, sonraki), t=u)."""
    if mod == "cevir":
        once, sonra = p
        u = t
        sx = abs(math.cos(u * math.pi))
        m, q = once if u < 0.5 else sonra
        return _telefon(c, m, q, 0.0, sx)
    return _telefon(c, mod, p, t, 1.0)


def _telefon(c, mod, p, t, sx):
    x, y, w, h = TEL_X, ORTA_Y - 20, 165, 300
    c.save()
    _govde(c, x, y, w, h, sx)
    if mod == "ters":
        K.rrect(c, -w / 2 + 16, -h / 2 + 16, 58, 70, 16)  # kamera adası
        c.set_source_rgb(*K.rgb("#22222E"))
        c.fill()
        for dy in (34, 66):
            c.new_path()
            c.arc(-w / 2 + 45, -h / 2 + dy - 2, 11, 0, 2 * math.pi)
            c.set_source_rgb(*K.rgb("#05050A"))
            c.fill()
        K.logo(c, 0, 40, 24, angle=-6)
        c.restore()
        # ses dalgaları (telefon ters, şarkı çalıyor)
        for k in range(3):
            fz = (t * 1.6 + k / 3) % 1
            c.set_source_rgba(*K.rgb(K.CYAN), 0.9 * (1 - fz))
            c.set_line_width(5)
            rr = 100 + fz * 70
            for a0 in (-0.5, math.pi - 0.5):
                c.new_path()
                c.arc(x, y, rr, a0, a0 + 1.0)
                c.stroke()
        return
    K.rrect(c, -w / 2 + 10, -h / 2 + 12, w - 20, h - 24, 22)
    c.set_source_rgb(*K.rgb(K.BG))
    c.fill()
    if mod == "bos":
        K.logo(c, 0, -20, 26, angle=-6)
        yazi(c, "QR okut", 0, 60, K.CYAN, "Bold", 22)
    elif mod == "tara":
        c.set_source_rgb(1, 1, 1)
        c.set_line_width(5)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            bx, by = dx * 52, -10 + dy * 52
            c.move_to(bx, by - dy * 20)
            c.line_to(bx, by)
            c.line_to(bx - dx * 20, by)
            c.stroke()
        ly = -62 + 104 * p
        c.set_source_rgb(*K.rgb(YESIL))
        c.set_line_width(4)
        c.move_to(-55, ly)
        c.line_to(55, ly)
        c.stroke()
        yazi(c, "uygulamada", 0, 95, GRI, "Medium", 18)
        yazi(c, "okutuluyor", 0, 118, K.WHITE, "Bold", 20)
    elif mod == "sayim":
        yazi(c, str(p), 0, 30, K.GOLD, "Black", 120)
        yazi(c, "telefonu", 0, 85, K.WHITE, "Bold", 20)
        yazi(c, "ters çevir!", 0, 110, K.ORANGE, "Black", 22)
    elif mod == "cevap":
        yazi(c, "CEVAP", 0, -95, K.CYAN, "Black", 22)
        yazi(c, str(p["yil"]), 0, -20, K.GOLD, "Black", 54)
        yazi(c, K.tr_upper(p["sanatci"]), 0, 30, K.WHITE, "Black", 18, maxw=w - 30)
        yazi(c, p["sarki"], 0, 58, K.WHITE, "Medium", 18, maxw=w - 30)
    c.restore()


def balon(c, i, metin, renk=K.ORANGE, u=1.0, buyuk=False):
    if u <= 0:
        return
    y = ROW_Y[i]
    w, h = (470, 84) if buyuk else (400, 72)
    x0, y0 = 165, y - 178
    c.save()
    sc = 0.6 + 0.4 * ease(u)
    c.translate(x0, y0 + h)
    c.scale(sc, sc)
    c.translate(-x0, -(y0 + h))
    K.rrect(c, x0, y0, w, h, 26)
    c.set_source_rgb(*K.rgb(K.GOLD if buyuk else K.WHITE))
    c.fill()
    c.move_to(x0 + 30, y0 + h - 2)
    c.line_to(x0 - 10, y0 + h + 40)
    c.line_to(x0 + 80, y0 + h - 2)
    c.close_path()
    c.fill()
    yazi(c, metin, x0 + w / 2, y0 + (58 if buyuk else 49), K.BG if buyuk else renk, "Black", 42 if buyuk else 34,
         maxw=w - 30)
    c.restore()


def isaret(c, x, y, dogru, u):
    r = 52 * (0.4 + 0.6 * ease(u))
    c.new_path()
    c.arc(x, y, r, 0, 2 * math.pi)
    c.set_source_rgb(*K.rgb(YESIL if dogru else KIRMIZI))
    c.fill()
    c.set_source_rgb(1, 1, 1)
    c.set_line_width(r * 0.22)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    if dogru:
        c.move_to(x - r * 0.45, y + r * 0.02)
        c.line_to(x - r * 0.1, y + r * 0.38)
        c.line_to(x + r * 0.48, y - r * 0.35)
    else:
        c.move_to(x - r * 0.38, y - r * 0.38)
        c.line_to(x + r * 0.38, y + r * 0.38)
        c.move_to(x + r * 0.38, y - r * 0.38)
        c.line_to(x - r * 0.38, y + r * 0.38)
    c.stroke()
    c.set_line_cap(cairo.LINE_CAP_BUTT)


def ipucu_panel(c, r, u):
    a = ease(min(1, u * 4))
    K.rrect(c, 300, ORTA_Y - 150, 640, 230, 30)
    c.set_source_rgba(*K.rgb(K.PANEL), 0.97 * a)
    c.fill_preserve()
    c.set_source_rgba(*K.rgb(K.GOLD), a)
    c.set_line_width(5)
    c.stroke()
    if a < 0.5:
        return
    kelime = len(r["sarki"].split())
    yazi(c, "İPUCU (uygulamada)", 620, ORTA_Y - 95, K.CYAN, "Black", 28)
    yazi(c, f"Sanatçı: {K.tr_upper(r['sanatci'][0])}…", 620, ORTA_Y - 25, K.WHITE, "Black", 46)
    yazi(c, f"Şarkı adı {kelime} kelime", 620, ORTA_Y + 40, K.GOLD, "Black", 40)


def baslik(c, adim, alt=None):
    K.logo(c, K.W / 2, 95, 52)
    K.serit_ciz(c, adim, y=205)
    if alt:
        yazi(c, alt, K.W / 2, 272, K.WHITE, "Bold", 30, maxw=K.W - 80)


def calan_panel(c, r):
    K.rrect(c, 60, 1775, K.W - 120, 120, 28)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.fill()
    yazi(c, "ÇALAN ŞARKI · sen de tahmin et", K.W / 2, 1818, K.CYAN, "Bold", 26)
    yazi(c, f"{K.tr_upper(r['sanatci'])} · {r['sarki']}", K.W / 2, 1870, K.GOLD, "Black", 40, maxw=K.W - 160)


def alt_bilgi(c):
    yazi(c, "Çal Bakalım çok yakında! · calbakalim.com", K.W / 2, 1850, K.CYAN, "Bold", 34)


# ---------------------------------------------------------------- sahne
class Masa:
    def __init__(self, oyuncular, bg, arka):
        self.ad = oyuncular
        self.bg = bg
        self.arka = arka
        self.siralar = [[] for _ in oyuncular]   # [(yil, on_yuz)]
        self.jeton = [0 for _ in oyuncular]

    def ciz(self, path, adim, alt=None, aktif=(), ekstra=None, tel=("bos",), kalan=None, panel=None, sira_x=None):
        """sira_x: {oyuncu: [x, ...]} o sıradaki kartların (geçici) konumları."""
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, K.W, K.H)
        c = cairo.Context(s)
        c.set_source_surface(self.bg, 0, 0)
        c.paint()
        baslik(c, adim, alt)
        for i, y in enumerate(ROW_Y):
            ak = i in aktif
            if ak:
                K.rrect(c, 45, y - 150, K.W - 90, 300, 30)
                c.set_source_rgba(*K.rgb(RENKLER[i]), 0.12)
                c.fill_preserve()
                c.set_source_rgba(*K.rgb(RENKLER[i]), 0.9)
                c.set_line_width(4)
                c.stroke()
            sira_cizgisi(c, y, ak and i == aktif[0], RENKLER[i])
            avatar(c, i, self.ad[i], y, ak, len(self.siralar[i]), self.jeton[i])
            xs = (sira_x or {}).get(i) or pozisyonlar(len(self.siralar[i]))
            for (yil, img), x in zip(self.siralar[i], xs):
                kart(c, img, x, y)
        deste(c, self.arka)
        kasa(c)
        sayac(c, kalan)
        telefon(c, *tel)
        if ekstra:
            ekstra(c)
        if panel:
            calan_panel(c, panel)
        else:
            alt_bilgi(c)
        s.write_to_png(str(path))


def yer_bul(sira, yil):
    """Yeni kartın doğru indeksi (aynı yıl doğru sayılır)."""
    return sum(1 for y, _ in sira if y <= yil)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sezon", type=int, default=1)
    ap.add_argument("--mod", choices=("nasil", "jeton"), default="nasil")
    ap.add_argument("--oyuncular", default="Ayşe,Mert,Zeynep,Can")
    ap.add_argument("--baslangic", required=True, help="4 başlangıç kartı, oyuncu sırasıyla: 078,053,250,106")
    ap.add_argument("--turlar", required=True)
    a_ = ap.parse_args()
    ad = [x.strip() for x in a_.oyuncular.split(",")]
    bas_no = [f"{int(k):03d}" for k in a_.baslangic.split(",")]
    if len(ad) != 4 or len(bas_no) != 4:
        raise SystemExit("4 oyuncu ve 4 başlangıç kartı gerekli.")
    turlar = []
    for parca in a_.turlar.split(";"):
        alan = parca.split(":")
        bay = {}
        for b in (alan[2].split("+") if len(alan) > 2 and alan[2] else []):
            if b.startswith("c"):
                j, yy = b[1:].split("=")
                y1, y2 = yy.split("/")
                bay["c"] = (int(j), int(y1), int(y2))
            else:
                bay[b] = True
        turlar.append((int(alan[0]), f"{int(alan[1]):03d}", bay))

    out = K.ROOT / "out" / a_.ad
    kr = out / "kareler"
    kr.mkdir(parents=True, exist_ok=True)
    for f in kr.glob("*.png"):
        f.unlink()

    bas = [(A.satir(a_.sezon, no), A.kart_yuzleri(no, A.satir(a_.sezon, no)["yil"])) for no in bas_no]
    yeni = [(A.satir(a_.sezon, no), A.kart_yuzleri(no, A.satir(a_.sezon, no)["yil"])) for _, no, _ in turlar]
    masa = Masa(ad, ahsap(), yeni[0][1][1])
    seq, olay = [], []
    t = [0.0]
    say = [0]

    def kare(sure, **kw):
        p = kr / f"k{say[0]:05d}.png"
        say[0] += 1
        masa.ciz(p, **kw)
        seq.append((p, sure))
        t[0] += sure

    def anim(sn, fn):
        n = max(2, round(sn * FPS))
        for f in range(n):
            fn(f / (n - 1), 1 / FPS)

    def ses(s_, gecikme=0.0):
        olay.append((s_, t[0] + gecikme))

    def jeton_uc(i_, k_, kasaya, u):
        """i. oyuncunun k. jeton yeri ile kasa arasında uçan jeton konumu."""
        jx, jy = jeton_yeri(i_, k_)
        a, b = ((jx, jy), (KASA_X, ORTA_Y - 20)) if kasaya else ((KASA_X, ORTA_Y - 20), (jx, jy))
        e = ease(u)
        return lerp(a[0], b[0], e), lerp(a[1], b[1], e) - 120 * math.sin(math.pi * e)

    # --- giriş: başlangıç kartları ve jetonlar
    if a_.mod == "nasil":
        g_adim, g_alt = "4 KİŞİ · 1 MASA · NASIL OYNANIR?", "Herkese 1 başlangıç kartı (yılı açık) + 2 Ritim Jetonu"
    else:
        g_adim, g_alt = "RİTİM JETONLARI NE İŞE YARAR?", "Herkesin 2 jetonu var. Hadi harcayalım!"
    kare(0.6, adim=g_adim, alt=g_alt)
    for i, (rb, (on, _)) in enumerate(bas):
        ses("whoosh")

        def dagit(u, dt, i=i, on=on):
            def ek(c):
                kart(c, on, lerp(DESTE_X, CX, ease(u)), lerp(ORTA_Y, ROW_Y[i], ease(u)),
                     lerp(160, KART, ease(u)), angle=lerp(-4, 0, ease(u)))
                for k in range(2):
                    jeton(c, *jeton_uc(i, k, False, min(1, u * 1.2 - k * 0.15)), 15)
            kare(dt, adim=g_adim, alt=g_alt, ekstra=ek)
        anim(0.4, dagit)
        masa.siralar[i].append((rb["yil"], on))
        masa.jeton[i] = 2
    kare(0.9, adim=g_adim, alt="En son konsere giden başlar!")

    # --- turlar
    for n_tur, ((i, _no, bay), (ry, (on, arka))) in enumerate(zip(turlar, yeni)):
        detay = a_.mod == "nasil" and n_tur == 0
        sira = masa.siralar[i]
        sira_adim = f"SIRA: {K.tr_upper(ad[i])}"
        pnl = ry

        def A_(s1):
            return s1 if detay else sira_adim

        # 1) kart çek
        ses("whoosh")
        anim(0.6, lambda u, dt: kare(dt, adim=A_("1 · KART ÇEK, YILINA BAKMA!"),
                                     alt="QR'ı uygulamanın içinden okut, çal'a bas" if detay else None, aktif=(i,),
                                     ekstra=lambda c: kart(c, arka, lerp(DESTE_X, KART_ORTA_X, ease(u)), ORTA_Y - 20,
                                                           lerp(160, 150, ease(u)), angle=lerp(-4, 3, ease(u)))))

        def masa_kart(c):
            kart(c, arka, KART_ORTA_X, ORTA_Y - 20, 150, angle=3)

        ses("bip", 0.55)
        anim(0.7, lambda u, dt: kare(dt, adim=A_("1 · KART ÇEK, YILINA BAKMA!"),
                                     alt="QR'ı uygulamanın içinden okut, çal'a bas" if detay else None, aktif=(i,),
                                     ekstra=masa_kart, tel=("tara", u)))
        # 2) 5 sn sayım, telefon ters
        s_adim = A_("2 · 5 SN SAYIM: TELEFONU TERS ÇEVİR")
        s_alt = "Ekranda şarkının adı yazar, kimse görmesin!" if detay else None
        for n in range(5, 0, -1):
            ses("tik")
            kare(0.3 if detay else 0.18, adim=s_adim, alt=s_alt, aktif=(i,), ekstra=masa_kart, tel=("sayim", n))
        ses("whoosh")
        anim(0.4, lambda u, dt: kare(dt, adim=s_adim, alt=s_alt, aktif=(i,), ekstra=masa_kart,
                                     tel=("cevir", (("sayim", 1), ("ters", None)), u)))
        # 3) şarkı 30 sn çalar
        kalan = [30.0]
        zt = [0.0]

        def calis(sn, hiz, adim_, alt_, ek_=None, ses_="muzik_kisa"):
            ses(ses_)

            def f(u, dt):
                kalan[0] -= dt * hiz
                zt[0] += dt

                def ek(c):
                    masa_kart(c)
                    if ek_:
                        ek_(c, u)
                kare(dt, adim=adim_, alt=alt_, aktif=(i,), ekstra=ek, tel=("ters", None, zt[0]), kalan=kalan[0],
                     panel=pnl)
            anim(sn, f)

        if detay:
            calis(2.4, 5.0, "3 · ŞARKI 30 SN ÇALAR", "Şarkı bitmeden kartı tünelde doğru boşluğa koy", ses_="muzik")
        elif "g" in bay:
            calis(2.2, 11.0, sira_adim, "Şarkı bitiyor ve hâlâ emin değil…", ses_="muzik")
            # Geri Sar: 1 jeton kasaya, şarkı baştan
            k = masa.jeton[i] - 1
            masa.jeton[i] -= 1
            ses("whoosh")

            def geri(u, dt):
                zt[0] += dt

                def ek(c):
                    masa_kart(c)
                    balon(c, i, "GERİ SAR!", u=min(1, u * 3), buyuk=True)
                    jeton(c, *jeton_uc(i, k, True, u), 18)
                kare(dt, adim="GERİ SAR · 1 JETON", alt="Şarkı baştan, 30 saniye daha çalar (sadece kendi sıranda)",
                     aktif=(i,), ekstra=ek, tel=("ters", None, zt[0]), kalan=lerp(kalan[0], 30, ease(u)), panel=pnl)
            anim(1.2, geri)
            kalan[0] = 30.0
            calis(1.4, 5.0, "GERİ SAR · 1 JETON", "Şarkı baştan, 30 saniye daha çalar (sadece kendi sıranda)")
        elif "i" in bay:
            calis(1.2, 5.0, sira_adim, None)
            k = masa.jeton[i] - 1
            masa.jeton[i] -= 1
            ses("whoosh")
            ses("ding", 0.5)
            calis(2.3, 5.0, "İPUCU · 1 JETON", "Uygulama sanatçının baş harfini ve kelime sayısını gösterir",
                  ek_=lambda c, u: (balon(c, i, "İPUCU!", u=min(1, u * 4), buyuk=True),
                                    jeton(c, *jeton_uc(i, k, True, min(1, u * 2.5)), 18) if u < 0.4 else None,
                                    ipucu_panel(c, ry, max(0, u - 0.25) / 0.75) if u > 0.25 else None))
        else:
            calis(1.6, 5.0, sira_adim, None)

        # 4) tahmin + yerleştirme
        dogru_idx = yer_bul(sira, ry["yil"])
        n = len(sira)
        yanlis = "x" in bay
        if yanlis:  # yanlış boşluk: doğru indeksin bir yanı
            idx = dogru_idx - 1 if dogru_idx > 0 else dogru_idx + 1
        else:
            idx = dogru_idx
        tam = "t" in bay
        if tam:
            metin = f"Bu {ry['yil']}!"
        elif "c" in bay:
            metin = "Buraya koyuyorum!"
        else:
            metin = "Bence daha ESKİ!" if idx == 0 else "Bence daha YENİ!" if idx == n else "Bence tam arası!"
        y_adim = "3 · KARTI TÜNELE KOY (QR YÜZÜ ÜSTTE)" if detay else ("TAM İSABET DENEMESİ" if tam else sira_adim)
        y_alt = (f"Başlangıç kartı {sira[0][0]}: önce mi çıktı, sonra mı?" if detay else
                 "Koyarken yılı da söylerse: TAM İSABET" if tam else None)
        ses("tik")
        calis(1.3, 4.0, y_adim, y_alt, ek_=lambda c, u: balon(c, i, metin, u=min(1, u * 3)))
        eski = pozisyonlar(n)
        yp = pozisyonlar(n + 1)
        kayan = yp[:idx] + yp[idx + 1:]
        hx = yp[idx]
        ses("whoosh")

        def yerlestir(u, dt):
            zt[0] += dt
            kalan[0] -= dt * 4

            def ek(c):
                balon(c, i, metin)
                kart(c, arka, lerp(KART_ORTA_X, hx, ease(u)), lerp(ORTA_Y - 20, ROW_Y[i], ease(u)),
                     lerp(150, KART, ease(u)), angle=lerp(3, 0, ease(u)))
            kare(dt, adim=y_adim, alt=y_alt, aktif=(i,), ekstra=ek, tel=("ters", None, zt[0]), kalan=kalan[0],
                 panel=pnl, sira_x={i: [lerp(a, b, ease(u)) for a, b in zip(eski, kayan)]})
        anim(0.7, yerlestir)

        sahip = i          # kartı kim alıyor
        dogru = not yanlis
        if "c" in bay:
            j, y1, y2 = bay["c"]
            # rakip "Çal Bakalım!" der: 2 jeton kasaya
            ses("buzz")
            kj = masa.jeton[j]
            masa.jeton[j] -= 2

            def cal_bak(u, dt):
                zt[0] += dt

                def ek(c):
                    kart(c, arka, hx, ROW_Y[i])
                    balon(c, j, "ÇAL BAKALIM!", u=min(1, u * 3), buyuk=True)
                    for k in (kj - 1, kj - 2):
                        jeton(c, *jeton_uc(j, k, True, min(1, u * 1.6 - (kj - 1 - k) * 0.2)), 18)
                kare(dt, adim="ÇAL BAKALIM! · 2 JETON", alt="Kart çevrilmeden araya gir: ikiniz de bir yıl söyleyin",
                     aktif=(j, i), ekstra=ek, tel=("ters", None, zt[0]), panel=pnl, sira_x={i: kayan})
            anim(1.4, cal_bak)
            ses("tik")
            ses("tik", 0.5)

            def yillar(u, dt):
                def ek(c):
                    kart(c, arka, hx, ROW_Y[i])
                    balon(c, i, f"Bence {y1}!", u=min(1, u * 3))
                    balon(c, j, f"Bence {y2}!", u=min(1, max(0, u - 0.3) * 3))
                kare(dt, adim="ÇAL BAKALIM! · 2 JETON", alt="Gerçek yıla daha yakın olan kartı alır",
                     aktif=(j, i), ekstra=ek, tel=("ters", None, 0), panel=pnl, sira_x={i: kayan})
            anim(1.5, yillar)
            d1, d2 = abs(y1 - ry["yil"]), abs(y2 - ry["yil"])
            if d2 < d1:
                sahip = j

        # 5) kartı çevir + Cevabı Gör
        c_adim = "4 · KARTI ÇEVİR, CEVABI GÖR" if detay else ("ÇAL BAKALIM! · 2 JETON" if "c" in bay else sira_adim)
        ses("whoosh")
        aktif_ = (i,) if "c" not in bay else (bay["c"][0], i)

        def cevir(u, dt):
            def ek(c):
                kk = abs(math.cos(u * math.pi))
                kart(c, arka if u < 0.5 else on, hx, ROW_Y[i], KART * (1 + 0.1 * math.sin(u * math.pi)), sx=kk)
            kare(dt, adim=c_adim, aktif=aktif_, ekstra=ek, tel=("cevir", (("ters", None), ("cevap", ry)), u),
                 panel=pnl, sira_x={i: kayan})
        anim(0.7, cevir)

        if "c" in bay:
            j, y1, y2 = bay["c"]
            if sahip == j:
                sonuc = f"{ry['yil']}! {ad[j]} daha yakın: kart onun"
            else:
                sonuc = f"{ry['yil']}! {ad[i]} daha yakın: kart kalır"
            ses("ding", 0.2)
            kare(1.3, adim=sonuc, alt=f"{ad[i]} {y1} dedi · {ad[j]} {y2} dedi", aktif=aktif_, ekstra=lambda c: (
                kart(c, on, hx, ROW_Y[i]), balon(c, j, f"Bence {y2}!"), balon(c, i, f"Bence {y1}!")),
                tel=("cevap", ry), panel=pnl, sira_x={i: kayan})
            if sahip == j:
                hedef = masa.siralar[j]
                jidx = yer_bul(hedef, ry["yil"])
                je = pozisyonlar(len(hedef))
                jy = pozisyonlar(len(hedef) + 1)
                jkay = jy[:jidx] + jy[jidx + 1:]
                ses("whoosh")

                def tasi(u, dt):
                    def ek(c):
                        kart(c, on, lerp(hx, jy[jidx], ease(u)), lerp(ROW_Y[i], ROW_Y[j], ease(u)), KART,
                             angle=8 * math.sin(math.pi * u))
                    kare(dt, adim="KARTI ALAN DOĞRU YERE KOYMALI",
                         aktif=aktif_, ekstra=ek, tel=("cevap", ry), panel=pnl,
                         sira_x={i: [lerp(a, b, ease(u)) for a, b in zip(kayan, eski)],
                                 j: [lerp(a, b, ease(u)) for a, b in zip(je, jkay)]})
                anim(0.9, tasi)
                ses("ding")

                def onay(u, dt):
                    def ek(c):
                        kart(c, on, jy[jidx], ROW_Y[j])
                        isaret(c, jy[jidx] + 80, ROW_Y[j] - 80, True, min(1, u * 3))
                    kare(dt, adim=f"{K.tr_upper(ad[j])} ÇALDI! KART ONUN", aktif=(j,), ekstra=ek,
                         tel=("cevap", ry), panel=pnl, sira_x={j: jkay})
                anim(1.2, onay)
                hedef.append((ry["yil"], on))
                hedef.sort(key=lambda z: z[0])
                continue
            dogru = idx == dogru_idx

        # 6) sonuç
        if dogru and tam:
            sonuc, s_alt = "TAM İSABET! +1 RİTİM JETONU", "Yeri de yılı da doğru bildi"
        elif dogru:
            sonuc, s_alt = f"DOĞRU! {ry['yil']} · kart sende kalır", None
        else:
            sonuc, s_alt = f"YANLIŞ! {ry['yil']} · kart kutuya döner", None
        if detay and dogru:
            s_alt = "Önündeki kartla aynı yıl da doğru sayılır"
        ses("ding" if dogru else "buzz", 0.05)
        kj = masa.jeton[i]

        def goster(u, dt):
            def ek(c):
                kart(c, on, hx, ROW_Y[i])
                isaret(c, hx + 80, ROW_Y[i] - 80, dogru, min(1, u * 3))
                if dogru and tam:
                    jeton(c, *jeton_uc(i, kj, False, min(1, max(0, u - 0.2) * 2)), 18)
            kare(dt, adim=sonuc, alt=s_alt, aktif=(i,), ekstra=ek, tel=("cevap", ry), panel=pnl, sira_x={i: kayan})
        anim(1.3 if tam else 1.1, goster)
        if dogru:
            sira.append((ry["yil"], on))
            sira.sort(key=lambda z: z[0])
            if tam:
                masa.jeton[i] = min(5, masa.jeton[i] + 1)
        else:
            ses("whoosh")

            def kaldir(u, dt):
                def ek(c):
                    kart(c, on, lerp(hx, -150, ease(u)), lerp(ROW_Y[i], ORTA_Y, ease(u)), KART,
                         angle=lerp(0, -25, ease(u)), alpha=1 - 0.6 * ease(u))
                kare(dt, adim=sonuc, aktif=(i,), ekstra=ek, tel=("cevap", ry), panel=pnl,
                     sira_x={i: [lerp(a, b, ease(u)) for a, b in zip(kayan, eski)]})
            anim(0.6, kaldir)

    # --- son
    skor = " · ".join(f"{a} {len(s_)}" for a, s_ in zip(ad, masa.siralar))
    if a_.mod == "nasil":
        kare(2.0, adim="AMAÇ: 8 DOĞRU KART", alt="En az 4 farklı dönemden kartla tüneli ilk kuran kazanır!")
        kare(1.8, adim="SEN OLSAN KAÇ TANESİNİ BİLİRDİN?", alt=skor)
    else:
        def ozet(c):
            K.rrect(c, 90, 560, K.W - 180, 760, 36)
            c.set_source_rgba(*K.rgb(K.PANEL), 0.97)
            c.fill_preserve()
            c.set_source_rgb(*K.rgb(K.GOLD))
            c.set_line_width(5)
            c.stroke()
            jeton(c, K.W / 2, 650, 44)
            yazi(c, "JETON KAZAN", K.W / 2, 770, K.CYAN, "Black", 40)
            yazi(c, "Tam İsabet: yeri + yılı bil", K.W / 2, 830, K.WHITE, "Bold", 36)
            yazi(c, "Dönem Serisi: aynı dönemden 3. kart", K.W / 2, 880, K.WHITE, "Bold", 36, maxw=K.W - 240)
            yazi(c, "JETON HARCA", K.W / 2, 980, K.CYAN, "Black", 40)
            yazi(c, "Geri Sar · 1 jeton", K.W / 2, 1040, K.WHITE, "Bold", 36)
            yazi(c, "İpucu · 1 jeton", K.W / 2, 1090, K.WHITE, "Bold", 36)
            yazi(c, "Çal Bakalım! · 2 jeton", K.W / 2, 1140, K.GOLD, "Black", 40)
            yazi(c, "Elinde en fazla 5 jeton olabilir", K.W / 2, 1230, GRI, "SemiBold", 30)
        kare(3.2, adim="RİTİM JETONLARI", alt="Sen hangisini kullanırdın? Yorumlara yaz!", ekstra=ozet)
    p = kr / "kapanis.png"
    S.outro(p)
    seq.append((p, 3.0))
    print(A.mp4(seq, olay, out / f"{a_.ad}.mp4"))


if __name__ == "__main__":
    main()
