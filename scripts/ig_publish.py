"""Instagram yayın sırası: zamanı gelen videoları üretir ve Reels olarak yayınlar.

Sıra: data/instagram/yayin_sirasi.json
[
  {"ad": "kapisma_90_1", "tur": "kapisma", "sezon": 1, "turlar": "001:228@1997,...",
   "zaman": "2026-12-17T19:00+03:00", "aciklama": "…tam açıklama + etiketler…", "durum": "bekliyor"},
  {"ad": "video03", "tur": "bulmaca", "sezon": 1, "kartlar": "299,002,073,227", "zaman": "...", "aciklama": "...", "durum": "bekliyor"}
]
Sadece kendi sesi olan videolar (bulmaca, kapışma) buraya girer; kütüphane müziği gereken videolar API'yle yayınlanamaz.
Yayınlanınca durum "yayinlandi" olur, media_id/permalink/yayin eklenir. Hata olursa durum "hata" ve "hata" alanı.
Aynı çalıştırmada en fazla 1 video yayınlanır (aynı saate yığılmasın).
"""
import datetime as dt
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import ig  # noqa: E402
from agent.common import DATA, ROOT, read_json, write_json  # noqa: E402

Q = DATA / "instagram" / "yayin_sirasi.json"


def rozetle(path, ad):
    """Reels'e baştan sona "TAKİP ET ve destekle!" rozeti (22 Ara kullanıcı kararı; tools/rozet.py).
    Depodaki hazır MP4 değişmez, rozetli kopya out/ig_rozet/ altına yazılır. Rozet eklenemezse rozetsiz yayınlanır."""
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import rozet
        hedef = ROOT / "out" / "ig_rozet" / f"{ad}.mp4"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        return rozet.ekle(path, hedef, "sosyal")
    except Exception as e:  # noqa: BLE001
        print(f"UYARI {ad}: rozet eklenemedi, rozetsiz yayınlanıyor: {e}")
        return path


ROZETSIZ_TUR = {"emoji", "masa"}  # sol üst köşeleri dolu (başlık/masa üst bilgisi); rozet bu araçların kendi düzenine eklenecek


def render(item):
    """Videoyu bulur/üretir; rozetli kopyasını döndürür (emoji/masa türleri ya da "rozet": false hariç)."""
    path = _render(item)
    if item.get("rozet") is False or item.get("tur") in ROZETSIZ_TUR:
        return path
    return rozetle(path, item["ad"])


def _render(item):
    ad = item["ad"]
    hazir = DATA / "instagram" / "videolar" / f"{ad}.mp4"   # önceden üretilip depoya konmuş video
    if hazir.exists():
        return hazir
    if item["tur"] == "kapisma":
        cmd = ["python3", "tools/shorts_kapisma.py", "--ad", ad, "--sezon", str(item.get("sezon", 1)), "--turlar", item["turlar"]]
    else:
        cmd = ["python3", "tools/shorts_seri.py", "--ad", ad, "--sezon", str(item.get("sezon", 1)), "--kartlar", item["kartlar"]]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"Video üretilemedi: {(r.stderr or r.stdout)[-800:]}")
    return ROOT / "out" / ad / f"{ad}.mp4"


def dene():
    """Sıradaki ilk videoyu yayınlamadan üretir (sıra her değiştiğinde Actions'ta kontrol)."""
    q = [x for x in read_json(Q, []) if x.get("durum") == "bekliyor"]
    if not q:
        return
    item = sorted(q, key=lambda x: x["zaman"])[0]
    path = render(item)
    import json
    dur = "?"
    write_json(DATA / "instagram" / "deneme.json", {"ad": item["ad"], "boyut_kb": path.stat().st_size // 1024, "sure_sn": dur,
                                                    "hesap": ig.me().get("username")})
    print(json.dumps({"ad": item["ad"], "sure": dur}))


def main():
    q = read_json(Q, [])
    now = dt.datetime.now(dt.timezone.utc)
    due = [x for x in q if x.get("durum") == "bekliyor" and dt.datetime.fromisoformat(x["zaman"]) <= now]
    if not due:
        print("Zamanı gelen Instagram videosu yok.")
        return
    item = sorted(due, key=lambda x: x["zaman"])[0]
    try:
        acct = ig.me()
        path = render(item)
        mid = ig.upload_reel(acct.get("user_id") or acct["id"], str(path), item["aciklama"])
        info = ig.get(mid, fields="permalink,timestamp")
        item.update(durum="yayinlandi", media_id=mid, permalink=info.get("permalink"), yayin=info.get("timestamp"))
        print(f"Yayınlandı: {item['ad']} → {info.get('permalink')}")
    except Exception as e:
        item.update(durum="hata", hata=str(e)[:300])
        print(f"HATA {item['ad']}: {e}")
    write_json(Q, q)


if __name__ == "__main__":
    if sys.argv[1:] == ["dene"]:
        try:
            dene()
        except BaseException as e:
            import traceback
            write_json(DATA / "instagram" / "deneme.json", {"hata": str(e)[:300], "iz": traceback.format_exc()[-1500:]})
            raise
    else:
        main()
