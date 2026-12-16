#!/usr/bin/env python3
"""Masa formatı (17 Aralık, kullanıcının fikri): üstten çekim gibi görünen bir oyun masası, 4 oyuncu.
Hem bulmaca hem "nasıl oynanır" anlatımı: herkesin önünde yılı açık bir başlangıç kartı var. Sırayla her oyuncu
desteden kart çeker, QR'ı telefona okutur, şarkı çalar (ekranda yalnızca ekolayzer + telifsiz efekt; şarkı adı ve
sanatçı izleyiciye yazıyla verilir), oyuncu "daha eski / daha yeni" der, kartı zaman tünelinde o tarafa koyar,
kart çevrilir: doğruysa kalır, yanlışsa masadan kalkar.

Kullanım:
  python3 tools/shorts_masa.py --ad masa01 --sezon 1 --oyuncular "Ayşe,Mert,Zeynep,Can" \
      --turlar "078:179,053:151,250:285x,106:135"
Her tur "başlangıç:yeni" (oyuncu sırasıyla); sonuna "x" konursa o oyuncu YANLIŞ tarafa koyar.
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
ORTA_Y = 1050                           # deste + telefon
DESTE_X, KART_ORTA_X, TEL_X = 200, 560, 850
KART = 200
ARALIK = 228
CX = 625                                # sıra kartlarının ortası
RENKLER = ("#FCCC12", "#F14624", "#40C0D8", "#F24DAE")
YESIL, KIRMIZI = "#3DD68C", "#FF3B4E"


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


# ---------------------------------------------------------------- arka plan (bir kez çizilir)
def ahsap():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, K.W, K.H)
    c = cairo.Context(s)
    c.set_source_rgb(*K.rgb("#3A2416"))
    c.paint()
    rnd = random.Random(11)
    for _ in range(170):  # damar çizgileri
        y0 = rnd.uniform(-50, K.H + 50)
        amp, faz, f = rnd.uniform(4, 22), rnd.uniform(0, 6.3), rnd.uniform(0.002, 0.006)
        ton = rnd.choice(("#2C1A0F", "#4A2F1D", "#523522", "#311E12"))
        c.set_source_rgba(*K.rgb(ton), rnd.uniform(0.35, 0.8))
        c.set_line_width(rnd.uniform(1, 5))
        c.move_to(0, y0)
        for x in range(0, K.W + 40, 40):
            c.line_to(x, y0 + amp * math.sin(x * f + faz))
        c.stroke()
    for x in (360, 720):  # tahta birleşim yerleri (üstten masa)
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
    # oyun matı
    K.rrect(c, 30, 300, K.W - 60, 1460, 40)
    c.set_source_rgba(*K.rgb(K.BG), 0.72)
    c.fill()
    return s


# ---------------------------------------------------------------- parçalar
def yazi_ortali(c, s, cx, y, renk, w="Black", size=40, maxw=None):
    K.text_c(c, s, cx, y, renk, w, size, maxw=maxw)


def kart(c, img, x, y, size=KART, angle=0.0, sx=1.0, alpha=1.0):
    if alpha >= 0.999:
        A.kart_ciz(c, img, x, y, size, angle=angle, sx=sx)
        return
    c.push_group()
    A.kart_ciz(c, img, x, y, size, angle=angle, sx=sx)
    c.pop_group_to_source()
    c.paint_with_alpha(alpha)


def avatar(c, i, ad, y, aktif, skor):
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
    yazi_ortali(c, K.tr_upper(ad[0]), 95, y + 12, K.BG, "Black", 58)
    yazi_ortali(c, K.tr_upper(ad), 95, y + 85, K.WHITE if aktif else "#9AA3B5", "Black", 28, maxw=170)
    yazi_ortali(c, f"{skor} kart", 95, y + 118, renk, "Bold", 24)


def sira_cizgisi(c, y, aktif, renk):
    c.set_source_rgba(*K.rgb(renk if aktif else "#3A4560"), 1 if aktif else 0.8)
    c.set_line_width(6 if aktif else 3)
    c.move_to(205, y)
    c.line_to(1035, y)
    c.stroke()
    if aktif:
        yazi_ortali(c, "◀ ESKİ", 255, y + 132, K.CYAN, "Black", 24)
        yazi_ortali(c, "YENİ ▶", 990, y + 132, K.CYAN, "Black", 24)


def pozisyonlar(n):
    return [CX + (k - (n - 1) / 2) * ARALIK for k in range(n)]


def deste(c):
    for k in range(3, -1, -1):
        A.kart_ciz(c, ARKA_DESTE, DESTE_X + k * 5, ORTA_Y + k * 5, 170, angle=-4 + k)
    yazi_ortali(c, "DESTE", DESTE_X, ORTA_Y + 135, "#9AA3B5", "Black", 24)


def telefon(c, mod, t, x=TEL_X, y=ORTA_Y):
    w, h = 175, 310
    K.rrect(c, x - w / 2 + 10, y - h / 2 + 14, w, h, 30)
    c.set_source_rgba(0, 0, 0, 0.5)
    c.fill()
    K.rrect(c, x - w / 2, y - h / 2, w, h, 30)
    c.set_source_rgb(*K.rgb("#0B0B10"))
    c.fill()
    sx0, sy0, sw, sh = x - w / 2 + 10, y - h / 2 + 12, w - 20, h - 24
    K.rrect(c, sx0, sy0, sw, sh, 22)
    c.set_source_rgb(*K.rgb(K.BG))
    c.fill()
    if mod == "bos":
        K.logo(c, x, y - 10, 26, angle=-6)
        yazi_ortali(c, "QR okut", x, y + 70, K.CYAN, "Bold", 22)
    elif mod == "tara":
        c.set_source_rgb(*K.rgb(K.WHITE))
        c.set_line_width(5)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):  # vizör köşeleri
            bx, by = x + dx * 55, y - 10 + dy * 55
            c.move_to(bx, by - dy * 22)
            c.line_to(bx, by)
            c.line_to(bx - dx * 22, by)
            c.stroke()
        ly = y - 65 + 110 * t
        c.set_source_rgb(*K.rgb(YESIL))
        c.set_line_width(4)
        c.move_to(x - 58, ly)
        c.line_to(x + 58, ly)
        c.stroke()
        yazi_ortali(c, "taranıyor…", x, y + 105, K.WHITE, "Bold", 20)
    else:  # cal
        yazi_ortali(c, "ÇALIYOR", x, y - 95, K.GOLD, "Black", 22)
        for k in range(7):
            hh = 18 + 70 * abs(math.sin(t * 7.5 + k * 1.3) * math.sin(t * 3.1 + k * 0.7))
            bx = x - 66 + k * 22
            K.rrect(c, bx - 7, y + 10 - hh / 2, 14, hh, 6)
            c.set_source_rgb(*K.rgb(K.CYAN if k % 2 else K.GOLD))
            c.fill()
        yazi_ortali(c, "? ? ?", x, y + 95, K.WHITE, "Black", 30)
        yazi_ortali(c, "şarkı adı gizli", x, y + 125, "#9AA3B5", "Medium", 17)


def balon(c, y, metin, renk, u=1.0):
    if u <= 0:
        return
    w, h = 400, 72
    x0, y0 = 165, y - 178
    c.save()
    c.translate(x0, y0 + h)
    c.scale(0.6 + 0.4 * ease(u), 0.6 + 0.4 * ease(u))
    c.translate(-x0, -(y0 + h))
    K.rrect(c, x0, y0, w, h, 26)
    c.set_source_rgb(*K.rgb(K.WHITE))
    c.fill()
    c.move_to(x0 + 30, y0 + h - 2)
    c.line_to(x0 - 10, y0 + h + 40)
    c.line_to(x0 + 80, y0 + h - 2)
    c.close_path()
    c.fill()
    yazi_ortali(c, metin, x0 + w / 2, y0 + 49, renk, "Black", 34, maxw=w - 30)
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


def baslik(c, adim, alt=None):
    K.logo(c, K.W / 2, 95, 52)
    K.serit_ciz(c, adim, y=205)
    if alt:
        yazi_ortali(c, alt, K.W / 2, 272, K.WHITE, "Bold", 30, maxw=K.W - 80)


def calan_panel(c, r):
    K.rrect(c, 60, 1775, K.W - 120, 120, 28)
    c.set_source_rgb(*K.rgb(K.PANEL))
    c.fill()
    yazi_ortali(c, "ÇALAN ŞARKI · sen de tahmin et", K.W / 2, 1818, K.CYAN, "Bold", 26)
    yazi_ortali(c, f"{K.tr_upper(r['sanatci'])} · {r['sarki']}", K.W / 2, 1870, K.GOLD, "Black", 40, maxw=K.W - 160)


def alt_bilgi(c):
    yazi_ortali(c, "Çal Bakalım çok yakında! · calbakalim.com", K.W / 2, 1850, K.CYAN, "Bold", 34)


# ---------------------------------------------------------------- sahne
class Masa:
    def __init__(self, oyuncular, bg):
        self.ad = oyuncular
        self.bg = bg
        self.siralar = [[] for _ in oyuncular]  # her sırada [(yil, on_yuz)]

    def ciz(self, path, adim, alt=None, aktif=None, gizle_sira=None, ekstra=None, telefon_mod=("bos", 0),
            panel=None, kayma=None):
        """kayma: (oyuncu, eski_pozlar, yeni_pozlar, u) sıradaki kartların yer değiştirmesi."""
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, K.W, K.H)
        c = cairo.Context(s)
        c.set_source_surface(self.bg, 0, 0)
        c.paint()
        baslik(c, adim, alt)
        for i, y in enumerate(ROW_Y):
            ak = aktif == i
            if ak:
                K.rrect(c, 45, y - 150, K.W - 90, 300, 30)
                c.set_source_rgba(*K.rgb(RENKLER[i]), 0.12)
                c.fill_preserve()
                c.set_source_rgba(*K.rgb(RENKLER[i]), 0.9)
                c.set_line_width(4)
                c.stroke()
            sira_cizgisi(c, y, ak, RENKLER[i])
            avatar(c, i, self.ad[i], y, ak, len(self.siralar[i]))
            kartlar = self.siralar[i]
            if gizle_sira == i:
                continue
            if kayma and kayma[0] == i:
                _, eski, yeni, u = kayma
                xs = [lerp(a, b, ease(u)) for a, b in zip(eski, yeni)]
            else:
                xs = pozisyonlar(len(kartlar))
            for (yil, img), x in zip(kartlar, xs):
                kart(c, img, x, y, KART, angle=0)
        deste(c)
        telefon(c, *telefon_mod)
        if ekstra:
            ekstra(c)
        if panel:
            calan_panel(c, panel)
        else:
            alt_bilgi(c)
        s.write_to_png(str(path))


def main():
    global ARKA_DESTE
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sezon", type=int, default=1)
    ap.add_argument("--oyuncular", default="Ayşe,Mert,Zeynep,Can")
    ap.add_argument("--turlar", required=True, help='"başlangıç:yeni[x],..." oyuncu sırasıyla; x = yanlış koyar')
    a_ = ap.parse_args()
    ad = [x.strip() for x in a_.oyuncular.split(",")]
    turlar = []
    for parca in a_.turlar.split(","):
        yanlis = parca.endswith("x")
        b, y = parca.rstrip("x").split(":")
        turlar.append((f"{int(b):03d}", f"{int(y):03d}", yanlis))
    if len(turlar) != len(ad) or len(ad) != 4:
        raise SystemExit("4 oyuncu ve 4 tur gerekli (her oyuncuya bir tur).")
    out = K.ROOT / "out" / a_.ad
    kr = out / "kareler"
    kr.mkdir(parents=True, exist_ok=True)
    for f in kr.glob("*.png"):
        f.unlink()

    bas, yeni = [], []
    for i, (bno, yno, yanlis) in enumerate(turlar):
        rb, ry = A.satir(a_.sezon, bno), A.satir(a_.sezon, yno)
        if rb["yil"] == ry["yil"]:
            raise SystemExit(f"Tur {i + 1}: iki şarkı aynı yılda ({rb['yil']}); farklı yıl seç.")
        bas.append((rb, A.kart_yuzleri(bno, rb["yil"])))
        yeni.append((ry, A.kart_yuzleri(yno, ry["yil"]), yanlis))
    ARKA_DESTE = yeni[0][1][1]

    masa = Masa(ad, ahsap())
    seq, olay = [], []
    t = [0.0]
    sayac = [0]

    def kare(sure, **kw):
        p = kr / f"k{sayac[0]:05d}.png"
        sayac[0] += 1
        masa.ciz(p, **kw)
        seq.append((p, sure))
        t[0] += sure

    def anim(sn, fn):
        n = max(2, round(sn * FPS))
        for f in range(n):
            fn(f / (n - 1), 1 / FPS)

    def ses(ad_, gecikme=0.0):
        olay.append((ad_, t[0] + gecikme))

    # --- giriş: başlangıç kartları dağıtılır
    giris_adim, giris_alt = "4 KİŞİ · 1 MASA · NASIL OYNANIR?", "Herkesin önüne yılı açık 1 başlangıç kartı"
    kare(0.6, adim=giris_adim, alt=giris_alt)
    for i, (rb, (on, _arka)) in enumerate(bas):
        ses("whoosh")

        def dagit(u, dt, i=i, on=on):
            def ek(c):
                x = lerp(DESTE_X, CX, ease(u))
                y = lerp(ORTA_Y, ROW_Y[i], ease(u))
                kart(c, on, x, y, lerp(170, KART, ease(u)), angle=lerp(-4, 0, ease(u)))
            kare(dt, adim=giris_adim, alt=giris_alt, ekstra=ek)
        anim(0.4, dagit)
        masa.siralar[i].append((rb["yil"], on))
    kare(0.9, adim=giris_adim, alt="Sıra sende: kart çek, dinle, yılını tahmin et!")

    # --- turlar
    for i, ((ry, (on, arka), yanlis), (rb, _)) in enumerate(zip(yeni, bas)):
        ilk = i == 0
        adim1 = "1 · KARTI ÇEK, QR'I OKUT" if ilk else f"SIRA: {K.tr_upper(ad[i])}"
        alt1 = None
        hedef_yeni = ry["yil"] > rb["yil"]
        tahmin_yeni = hedef_yeni != yanlis
        sira = masa.siralar[i]
        # kart desteden telefonun yanına
        ses("whoosh")

        def cek(u, dt):
            def ek(c):
                kart(c, arka, lerp(DESTE_X, KART_ORTA_X, ease(u)), ORTA_Y, 170, angle=lerp(-4, 3, ease(u)))
            kare(dt, adim=adim1, alt=alt1, aktif=i, ekstra=ek)
        anim(0.6, cek)

        def masa_kart(c):
            kart(c, arka, KART_ORTA_X, ORTA_Y, 170, angle=3)

        ses("bip", 0.55)
        anim(0.7, lambda u, dt: kare(dt, adim=adim1, alt=alt1, aktif=i, ekstra=masa_kart, telefon_mod=("tara", u)))
        # şarkı çalıyor
        cal_sn = 2.4 if ilk else 1.6
        adim2 = "2 · ŞARKIYI DİNLE" if ilk else f"SIRA: {K.tr_upper(ad[i])}"
        ses("muzik" if ilk else "muzik_kisa")
        t0 = [0.0]

        def cal(u, dt):
            t0[0] += dt
            kare(dt, adim=adim2, alt="Şarkının adı gizli: yılını tahmin et" if ilk else None, aktif=i,
                 ekstra=masa_kart, telefon_mod=("cal", t0[0]), panel=ry)
        anim(cal_sn, cal)
        # oyuncu tahmini
        adim3 = "3 · ZAMAN TÜNELİNE YERLEŞTİR" if ilk else f"SIRA: {K.tr_upper(ad[i])}"
        metin = "Bence daha YENİ! ▶" if tahmin_yeni else "◀ Bence daha ESKİ!"
        alt3 = f"Başlangıç kartı {rb['yil']}: önce mi çıktı, sonra mı?" if ilk else None
        ses("tik")

        def tahmin(u, dt):
            def ek(c):
                masa_kart(c)
                balon(c, ROW_Y[i], metin, K.ORANGE, min(1, u * 3))
            kare(dt, adim=adim3, alt=alt3, aktif=i, ekstra=ek, telefon_mod=("cal", t0[0] + u), panel=ry)
        anim(1.3, tahmin)
        # kart sıraya uçar, eski kartlar yer açar
        n = len(sira)
        eski = pozisyonlar(n)
        yeni_poz = pozisyonlar(n + 1)
        # bu turda sırada tek (başlangıç) kart var: tahmin yeniyse sağa, eskiyse sola
        if tahmin_yeni:
            kayan, hedef_x = yeni_poz[:n], yeni_poz[n]
        else:
            kayan, hedef_x = yeni_poz[1:], yeni_poz[0]
        ses("whoosh")

        def yerlestir(u, dt):
            def ek(c):
                balon(c, ROW_Y[i], metin, K.ORANGE, 1)
                kart(c, arka, lerp(KART_ORTA_X, hedef_x, ease(u)), lerp(ORTA_Y, ROW_Y[i], ease(u)),
                     lerp(170, KART, ease(u)), angle=lerp(3, 0, ease(u)))
            kare(dt, adim=adim3, aktif=i, ekstra=ek, kayma=(i, eski, kayan, u), panel=ry)
        anim(0.7, yerlestir)
        # kart çevrilir
        adim4 = "4 · KARTI ÇEVİR!" if ilk else f"SIRA: {K.tr_upper(ad[i])}"
        dogru = not yanlis
        ses("whoosh")
        ses("ding" if dogru else "buzz", 0.7)

        def cevir(u, dt):
            def ek(c):
                k = abs(math.cos(u * math.pi))
                kart(c, arka if u < 0.5 else on, hedef_x, ROW_Y[i], KART * (1 + 0.1 * math.sin(u * math.pi)), sx=k)
            kare(dt, adim=adim4, aktif=i, ekstra=ek, kayma=(i, eski, kayan, 1), panel=ry)
        anim(0.7, cevir)
        sonuc = f"DOĞRU! {ry['yil']} · kart kalır" if dogru else f"YANLIŞ! {ry['yil']} · kart masadan kalkar"

        def goster(u, dt):
            def ek(c):
                kart(c, on, hedef_x, ROW_Y[i], KART)
                isaret(c, hedef_x + 80, ROW_Y[i] - 80, dogru, min(1, u * 3))
            kare(dt, adim=sonuc, aktif=i, ekstra=ek, kayma=(i, eski, kayan, 1), panel=ry)
        anim(1.1, goster)
        if dogru:
            sira.append((ry["yil"], on))
            sira.sort(key=lambda z: z[0])
        else:
            ses("whoosh")

            def kaldir(u, dt):
                def ek(c):
                    kart(c, on, lerp(hedef_x, hedef_x + (500 if tahmin_yeni else -500), ease(u)),
                         ROW_Y[i] - 40 * ease(u), KART, angle=lerp(0, 20, ease(u)), alpha=1 - ease(u))
                kare(dt, adim=sonuc, aktif=i, ekstra=ek, kayma=(i, kayan, eski, u), panel=ry)
            anim(0.6, kaldir)

    # --- son durum
    skor = " · ".join(f"{a} {len(s_)}" for a, s_ in zip(ad, masa.siralar))
    kare(2.2, adim="SEN OLSAN KAÇ TANESİNİ BİLİRDİN?", alt=skor)
    p = kr / "kapanis.png"
    S.outro(p)
    seq.append((p, 3.0))
    print(A.mp4(seq, olay, out / f"{a_.ad}.mp4"))


ARKA_DESTE = None

if __name__ == "__main__":
    main()
