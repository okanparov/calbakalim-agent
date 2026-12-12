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
    K.text_c(c, "WhatsApp kanalına katılan", K.W / 2, 1430, K.WHITE, "SemiBold", 44)
    K.text_c(c, "ilk 100 kişiye %50 indirim!", K.W / 2, 1495, K.GOLD, "Black", 50)
    K.text_c(c, "Link profilde ve sabit yorumda", K.W / 2, 1600, K.CYAN, "Bold", 44)
    K.text_c(c, "calbakalim.com", K.W / 2, 1760, K.CYAN, "SemiBold", 38)
    s.write_to_png(str(path))


def sounds(d):
    """Telifsiz, burada üretilen efektler: tik (her saniye) ve ding (cevap)."""
    import subprocess
    run = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)  # noqa: E731
    run("-f", "lavfi", "-i", "sine=frequency=1800:duration=0.05", "-af", "afade=t=out:st=0.01:d=0.04,volume=0.6",
        "-ar", "44100", "-ac", "2", str(d / "tik.wav"))
    run("-f", "lavfi", "-i", "sine=frequency=1320:duration=0.7", "-f", "lavfi", "-i", "sine=frequency=1980:duration=0.7",
        "-filter_complex", "[0][1]amix=inputs=2,afade=t=out:st=0.05:d=0.65,volume=1.4", "-ar", "44100", "-ac", "2",
        str(d / "ding.wav"))


def video(out, nq):
    """Kareleri sürelerine göre birleştirip sesli MP4 üretir (H.264, 1080×1920, 30 fps)."""
    import subprocess
    d = out / "_v"
    d.mkdir()
    sounds(d)
    seq = []  # (resim, süre, ses)
    files = sorted(p for p in out.glob("*.png"))
    seq.append((files[0], 2.0, None))
    for q in range(1, nq + 1):
        for n in range(5, 0, -1):
            seq.append((out / "geri_sayim" / f"soru{q}_{n}.png", 1.0, "tik"))
        seq.append((next(out.glob(f"*_cevap{q}.png")), 2.5, "ding"))
    seq.append((files[-1], 3.0, None))
    lst = d / "liste.txt"
    lst.write_text("".join(f"file '{p}'\nduration {t}\n" for p, t, _ in seq) + f"file '{seq[-1][0]}'\n")
    # ses: her olay için gecikmeli efekt
    inputs, filters, t = [], [], 0.0
    for k, (_, dur, snd) in enumerate(seq):
        if snd:
            inputs += ["-i", str(d / f"{snd}.wav")]
            ms = int(t * 1000)
            filters.append(f"[{len(inputs)//2}]adelay={ms}|{ms}[a{k}]")
        t += dur
    labels = "".join(f[f.rindex("["):] for f in filters)
    fc = ";".join(filters) + f";{labels}amix=inputs={len(filters)}:normalize=0,apad,atrim=0:{t},volume=4[aout]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), *inputs,
                    "-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-r", "30", "-c:v", "libx264",
                    "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(out / f"{out.name}.mp4")], check=True)
    shutil.rmtree(d)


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
    prnd = random.Random(a.ad + a.kartlar)
    positions = []
    while len(positions) < len(nos):
        blk = [0, 1, 2]
        prnd.shuffle(blk)
        positions += blk
    # yeni şarkılar (sol konum mümkün değil) önce sağ/orta alsın, sol konum eski şarkılara kalsın
    rows_all = [next(x for x in db if x["no"] == n) for n in nos]
    young = [i for i, r in enumerate(rows_all) if r["yil"] >= 2025]
    if young:
        free = list(positions)
        assigned = [None] * len(nos)
        for i in young:
            p = 1 if 1 in free else 2
            if p in free:
                free.remove(p)
            assigned[i] = p
        for i in range(len(nos)):
            if assigned[i] is None:
                assigned[i] = free.pop(0) if free else prnd.choice([0, 1, 2])
        positions = assigned
    for q, no in enumerate(nos, 1):
        r = next(x for x in db if x["no"] == no)
        opts = K.make_options(r["yil"], f"{r['sarki']}{r['yil']}", pos=positions[q - 1])
        p_soru, p_cevap = K.build(r["sanatci"], r["sarki"], r["yil"], opts, tmp, no=no)
        i += 1
        shutil.move(p_soru, out / f"{i:02d}_soru{q}.png")
        sayim = out / "geri_sayim"
        sayim.mkdir(exist_ok=True)
        for n in range(5, 0, -1):
            K.soru_frame(r["sanatci"], r["sarki"], opts, n, sayim / f"soru{q}_{n}.png")
        i += 1
        shutil.move(p_cevap, out / f"{i:02d}_cevap{q}.png")
        used.append(f"S{a.sezon}-{no} {r['sanatci']} – {r['sarki']} ({r['yil']}), seçenekler {opts}, doğru: {'sol orta sağ'.split()[opts.index(r['yil'])]}")
    i += 1
    outro(out / f"{i:02d}_kapanis.png")
    shutil.rmtree(tmp)
    video(out, len(nos))
    print("\n".join(used))
    print(out)


if __name__ == "__main__":
    main()
