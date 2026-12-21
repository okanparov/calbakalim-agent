#!/usr/bin/env python3
"""Videoya baştan sona köşede "ABONE OL ve destekle!" rozeti ekler (22 Aralık, kullanıcı kararı).

Abone çağrısı videonun sonunu beklemesin: izleyici ilk saniyeden görsün. Rozet sol üstte, logonun solunda,
YouTube Shorts arayüzünün (sağdaki butonlar, alttaki başlık, üstteki arama) dışında kalan boşlukta durur.

Kullanım:
  python3 tools/rozet.py out/video09/video09.mp4                      # YouTube: ABONE OL (yerinde değiştirir)
  python3 tools/rozet.py in.mp4 --cikti out.mp4 --platform sosyal     # Instagram/TikTok: TAKİP ET
  python3 tools/rozet.py --onizleme out/rozet.png                     # yalnızca rozet görseli
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cairocffi as cairo  # noqa: E402
import shorts_kare as K  # noqa: E402

METIN = {"youtube": "ABONE OL", "sosyal": "TAKİP ET"}
X, Y = 34, 128          # rozetin sol üst köşesi (1080×1920 karede); kapışma şeridine değmesin diye 128
RW, RH = 262, 150       # rozet alanı (gölge payı dahil)


def rozet_png(path, platform="youtube"):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, RW, RH)
    c = cairo.Context(s)
    # hap: turuncu zemin, altın kenar
    K.rrect(c, 6, 10, RW - 12, 78, 39)
    c.set_source_rgba(0, 0, 0, 0.35)
    c.fill()
    K.rrect(c, 2, 4, RW - 12, 78, 39)
    c.set_source_rgb(*K.rgb(K.ORANGE))
    c.fill_preserve()
    c.set_line_width(4)
    c.set_source_rgb(*K.rgb(K.GOLD))
    c.stroke()
    # zil simgesi (çizim; emoji fontuna bağlı değil)
    bx, by = 44, 43
    c.set_source_rgb(*K.rgb(K.WHITE))
    c.move_to(bx - 16, by + 12)
    c.curve_to(bx - 12, by + 6, bx - 14, by - 16, bx, by - 17)
    c.curve_to(bx + 14, by - 16, bx + 12, by + 6, bx + 16, by + 12)
    c.close_path()
    c.fill()
    c.arc(bx, by + 16, 5, 0, 6.3)
    c.fill()
    # yazılar
    K.text_c(c, METIN[platform], 150, 56, K.WHITE, "Black", 38, maxw=170)
    K.text_c(c, "ve destekle!", (RW - 4) / 2, 128, K.GOLD, "Black", 34)
    s.write_to_png(str(path))
    return path


def ekle(mp4, cikti=None, platform="youtube"):
    mp4 = Path(mp4)
    cikti = Path(cikti) if cikti else mp4
    with tempfile.TemporaryDirectory() as d:
        png = rozet_png(Path(d) / "rozet.png", platform)
        tmp = Path(d) / "v.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-i", str(png),
                        "-filter_complex", f"[0:v][1:v]overlay={X}:{Y}", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(tmp)],
                       check=True)
        shutil.move(tmp, cikti)
    return cikti


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4", nargs="?")
    ap.add_argument("--cikti")
    ap.add_argument("--platform", choices=list(METIN), default="youtube")
    ap.add_argument("--onizleme")
    a = ap.parse_args()
    if a.onizleme:
        print(rozet_png(a.onizleme, a.platform))
    elif a.mp4:
        print(ekle(a.mp4, a.cikti, a.platform))
    else:
        ap.error("mp4 ya da --onizleme ver")


if __name__ == "__main__":
    main()
