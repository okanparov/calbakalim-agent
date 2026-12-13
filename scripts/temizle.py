"""Gizlilik politikası gereği yorum verilerini 30 günden fazla saklamaz (YouTube API politikası da bunu ister).

data/comments/ içindeki listelerden 30 günden eski kayıtların kişisel alanlarını (yazar, metin, bağlam) siler;
sadece tekrar işlenmesin diye kimlikler (handled listeleri) kalır.
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, read_json, write_json  # noqa: E402

C = DATA / "comments"
SINIR = dt.date.today() - dt.timedelta(days=30)
KISISEL = ("author", "text", "context", "reply", "post", "note")


def tarih(x):
    for k in ("sent", "time", "published", "date", "tarih"):
        v = x.get(k)
        if v:
            try:
                return dt.date.fromisoformat(str(v)[:10])
            except ValueError:
                pass
    return None


def main():
    n = 0
    for f in C.glob("*.json"):
        if "handled" in f.name:
            continue
        data = read_json(f, [])
        if not isinstance(data, list):
            continue
        out = []
        for x in data:
            d = tarih(x) if isinstance(x, dict) else None
            if d and d < SINIR:
                n += 1
                continue  # 30 günü geçen kaydı tümden sil
            out.append(x)
        if len(out) != len(data):
            write_json(f, out)
    print(f"30 günden eski {n} yorum kaydı silindi.")


if __name__ == "__main__":
    main()
