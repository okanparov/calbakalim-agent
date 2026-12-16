#!/usr/bin/env python3
"""Hareketli Shorts için ortak parçalar: kart çevirme animasyonu ve kare dizisinden sesli MP4.

- kart_yuzleri(no): kartın ön (yıl) ve arka (QR) yüzü, baskı PDF'lerinden.
- kart_ciz(ctx, img, ...): gölgeli, döndürülmüş, yatayda ölçeklenebilir kart (çevirme için).
- cevir(ctx, on, arka, t, cx, cy, size): t=0..1 kart QR yüzüyle gelir, döner, yıl yüzü görünür.
- mp4(seq, olaylar, cikti): seq = [(png, süre_sn)], olaylar = [(ses, zaman_sn)] → H.264 1080×1920 30 fps.
  Sesler burada üretilir (telifsiz): tik, ding, whoosh.
"""
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cairocffi as cairo  # noqa: E402
import shorts_kare as K  # noqa: E402

ROOT = K.ROOT
FPS = 30


def _pdf_sayfa(pdf, page, px=600):
    from PIL import Image
    tmp = Path(tempfile.mkdtemp())
    page_pt, trim_pt = 201.26, 184.26
    dpi = px / (trim_pt / 72)
    subprocess.run(["pdftoppm", "-r", f"{dpi:.2f}", "-f", str(page), "-l", str(page), "-png", "-singlefile",
                    str(pdf), str(tmp / "k")], check=True)
    im = Image.open(tmp / "k.png").convert("RGB")
    b = round((page_pt - trim_pt) / 2 / 72 * dpi)
    im.crop((b, b, b + px, b + px)).save(tmp / "kart.png")
    return tmp / "kart.png"


def kart_yuzleri(no, yil):
    """(ön, arka) cairo yüzeyleri. Arka yüz o kartın kendi QR'ı."""
    import json
    idx = json.loads((ROOT / "brand" / "kartlar" / "kart_yillari.json").read_text())
    on = K.card_for_year(yil, no=no)
    arka = _pdf_sayfa(ROOT / "brand" / "kartlar" / "kartlar_arka_yuz.pdf", idx[no]["sayfa"])
    return cairo.ImageSurface.create_from_png(str(on)), cairo.ImageSurface.create_from_png(str(arka))


def kart_ciz(c, img, cx, cy, size, angle=-5, sx=1.0):
    s = size / img.get_width()
    c.save()
    c.translate(cx, cy)
    c.rotate(math.radians(angle))
    c.scale(max(sx, 0.002), 1.0)
    K.rrect(c, -size / 2 + 14, -size / 2 + 22, size, size, size * 0.06)
    c.set_source_rgba(0, 0, 0, 0.45)
    c.fill()
    K.rrect(c, -size / 2, -size / 2, size, size, size * 0.06)
    c.clip()
    c.scale(s, s)
    c.set_source_surface(img, -img.get_width() / 2, -img.get_height() / 2)
    c.get_source().set_filter(cairo.FILTER_BEST)
    c.paint()
    c.restore()


def cevir(c, on, arka, t, cx, cy, size):
    """0–0.35 QR yüzü aşağıdan gelir, 0.35–0.75 döner, sonra yıl yüzü hafif zıplar. Dönüş tamam mı döndürür."""
    if t < 0.35:
        u = t / 0.35
        e = 1 - (1 - u) ** 3
        kart_ciz(c, arka, cx, cy + 260 * (1 - e), size * (0.75 + 0.25 * e), -12 + 7 * e)
        return False
    if t < 0.75:
        u = (t - 0.35) / 0.4
        pop = 1 + 0.08 * math.sin(u * math.pi)
        kart_ciz(c, arka if u < 0.5 else on, cx, cy, size * pop, -5, abs(math.cos(u * math.pi)))
        return u >= 0.5
    u = min((t - 0.75) / 0.25, 1)
    kart_ciz(c, on, cx, cy, size * (1 + 0.04 * math.sin(u * math.pi)), -5)
    return True


def yeni_kare():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, K.W, K.H)
    c = cairo.Context(s)
    K.background(c)
    return s, c


def sesler(d):
    run = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)  # noqa: E731
    run("-f", "lavfi", "-i", "sine=frequency=1800:duration=0.05", "-af", "afade=t=out:st=0.01:d=0.04,volume=0.6",
        "-ar", "44100", "-ac", "2", str(d / "tik.wav"))
    run("-f", "lavfi", "-i", "sine=frequency=1320:duration=0.7", "-f", "lavfi", "-i", "sine=frequency=1980:duration=0.7",
        "-filter_complex", "[0][1]amix=inputs=2,afade=t=out:st=0.05:d=0.65,volume=1.4", "-ar", "44100", "-ac", "2",
        str(d / "ding.wav"))
    run("-f", "lavfi", "-i", "anoisesrc=d=0.35:c=pink:a=0.25", "-af",
        "highpass=f=900,afade=t=in:d=0.05,afade=t=out:st=0.1:d=0.25", "-ar", "44100", "-ac", "2", str(d / "whoosh.wav"))
    # masa formatı: QR bip, yanlış uyarısı ve telefondan çalıyormuş gibi telifsiz kısa ezgi (burada üretilir)
    run("-f", "lavfi", "-i", "sine=frequency=2400:duration=0.12", "-af", "afade=t=out:st=0.06:d=0.06,volume=0.7",
        "-ar", "44100", "-ac", "2", str(d / "bip.wav"))
    run("-f", "lavfi", "-i", "aevalsrc='0.5*(2*mod(150*t,1)-1)*(1-t/0.45)':d=0.45", "-af",
        "lowpass=f=1200,volume=0.8", "-ar", "44100", "-ac", "2", str(d / "buzz.wav"))
    nota = "(261.63*(1+0.26*eq(mod(floor(t*4),8),1)+0.5*eq(mod(floor(t*4),8),2)+0.68*eq(mod(floor(t*4),8),3)" \
           "+0.5*eq(mod(floor(t*4),8),4)+0.12*eq(mod(floor(t*4),8),5)+0.26*eq(mod(floor(t*4),8),6)))"
    ifade = (f"0.32*sin(2*PI*{nota}*mod(t,0.25))*exp(-5*mod(t,0.25))"
             "+0.45*sin(2*PI*55*mod(t,0.5))*exp(-14*mod(t,0.5))"
             "+0.06*sin(2*PI*130.8*t)")
    for ad, sure in (("muzik", 2.4), ("muzik_kisa", 1.6)):
        run("-f", "lavfi", "-i", f"aevalsrc='{ifade}':d={sure}", "-af",
            f"lowpass=f=2200,highpass=f=120,afade=t=in:d=0.08,afade=t=out:st={sure - 0.25}:d=0.25,volume=0.9",
            "-ar", "44100", "-ac", "2", str(d / f"{ad}.wav"))


def mp4(seq, olaylar, cikti):
    cikti = Path(cikti)
    d = Path(tempfile.mkdtemp())
    sesler(d)
    lst = d / "liste.txt"
    lst.write_text("".join(f"file '{p}'\nduration {t:.5f}\n" for p, t in seq) + f"file '{seq[-1][0]}'\n")
    toplam = sum(t for _, t in seq)
    ins, fl = [], []
    for k, (ses, t) in enumerate(olaylar):
        ins += ["-i", str(d / f"{ses}.wav")]
        ms = int(t * 1000)
        fl.append(f"[{k + 1}]adelay={ms}|{ms}[a{k}]")
    fc = ";".join(fl) + ";" + "".join(f"[a{k}]" for k in range(len(olaylar))) + \
        f"amix=inputs={len(olaylar)}:normalize=0,apad,atrim=0:{toplam:.3f},volume=4[aout]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), *ins,
                    "-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-r", str(FPS), "-c:v", "libx264",
                    "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(cikti)], check=True)
    shutil.rmtree(d)
    return cikti


def satir(sezon, no):
    import json
    db = json.loads((ROOT / "brand" / "sarki_listesi.json").read_text(encoding="utf-8"))
    return next(r for r in db[str(sezon)]["sarkilar"] if r["no"] == f"{int(no):03d}")
