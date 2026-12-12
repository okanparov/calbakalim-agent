"""Kutu oyunu tanıtımı yapan Türkçe YouTube kanallarını bulur (influencer aday listesi için).

Son ~18 ayda Türkçe kutu oyunu videosu yükleyen kanalları arar; her kanal için
abone sayısı, video sayısı, son yükleme tarihi, eşleşen video sayısı ve kanal
açıklamasında herkese açık paylaşılan iş e-postasını yazar.

Çıktı: data/kanal_ara/latest.json ve latest.md
Kota: arama başına 100 birim (~10 arama = ~1.000 birim; günlük sınır 10.000).
"""
import datetime as dt
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, my_channel, services, today, write_json, write_text  # noqa: E402

SORGULAR = [
    "kutu oyunu inceleme",
    "kutu oyunu nasıl oynanır",
    "kutu oyunu kutu açılımı",
    "parti oyunu kutu oyunu",
    "masa oyunu inceleme",
    "kutu oyunu önerileri",
    "kart oyunu inceleme türkçe",
    "board game türkçe inceleme",
    "kutu oyunu oynuyoruz",
    "aile kutu oyunu",
]
AY = 18
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def main():
    yt, _ = services()
    benim = my_channel(yt)["id"]
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30 * AY)).strftime("%Y-%m-%dT00:00:00Z")

    eslesen = defaultdict(list)  # kanal -> [(başlık, video id, tarih)]
    for q in SORGULAR:
        token = None
        for _ in range(2):  # sorgu başına en çok 100 video
            res = yt.search().list(part="snippet", q=q, type="video", regionCode="TR", relevanceLanguage="tr",
                                   publishedAfter=after, maxResults=50, pageToken=token).execute()
            for it in res.get("items", []):
                ch = it["snippet"]["channelId"]
                vid = it["id"].get("videoId")
                if ch == benim or not vid or any(v[1] == vid for v in eslesen[ch]):
                    continue
                eslesen[ch].append((it["snippet"]["title"], vid, it["snippet"]["publishedAt"][:10]))
            token = res.get("nextPageToken")
            if not token:
                break

    kanallar = []
    ids = list(eslesen)
    for i in range(0, len(ids), 50):
        res = yt.channels().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()
        for c in res.get("items", []):
            s, sn = c.get("statistics", {}), c["snippet"]
            son = None
            try:
                pl = c["contentDetails"]["relatedPlaylists"]["uploads"]
                r = yt.playlistItems().list(part="contentDetails", playlistId=pl, maxResults=1).execute()
                if r.get("items"):
                    son = r["items"][0]["contentDetails"].get("videoPublishedAt", "")[:10]
            except Exception:
                pass
            kanallar.append({
                "kanal": sn["title"],
                "id": c["id"],
                "link": f"https://www.youtube.com/{sn.get('customUrl') or 'channel/' + c['id']}",
                "ulke": sn.get("country"),
                "abone": None if s.get("hiddenSubscriberCount") else int(s.get("subscriberCount", 0)),
                "video_sayisi": int(s.get("videoCount", 0)),
                "toplam_izlenme": int(s.get("viewCount", 0)),
                "son_yukleme": son,
                "eslesen_video": len(eslesen[c["id"]]),
                "ornekler": [{"baslik": t, "link": f"https://youtu.be/{v}", "tarih": d}
                             for t, v, d in sorted(eslesen[c["id"]], key=lambda x: x[2], reverse=True)[:3]],
                "eposta": sorted(set(EMAIL.findall(sn.get("description", "")))),
            })

    kanallar.sort(key=lambda k: (-(k["eslesen_video"] >= 2), -(k["abone"] or 0)))
    out = {"tarih": today(), "sorgular": SORGULAR, "ay": AY, "kanallar": kanallar}
    write_json(DATA / "kanal_ara" / "latest.json", out)

    md = [f"# Kutu oyunu kanalları – {out['tarih']}", "",
          f"Son {AY} ayda bu aramalarda çıkan kanallar: {', '.join(SORGULAR)}", "",
          "| Kanal | Abone | Eşleşen video | Son yükleme | Ülke | E-posta | Örnek |",
          "|---|---|---|---|---|---|---|"]
    for k in kanallar:
        ab = "gizli" if k["abone"] is None else f"{k['abone']:,}".replace(",", ".")
        ornek = k["ornekler"][0]["baslik"].replace("|", "/") if k["ornekler"] else ""
        md.append(f"| [{k['kanal']}]({k['link']}) | {ab} | {k['eslesen_video']} | {k['son_yukleme'] or '?'} | "
                  f"{k['ulke'] or '?'} | {', '.join(k['eposta']) or '-'} | {ornek} |")
    write_text(DATA / "kanal_ara" / "latest.md", "\n".join(md) + "\n")
    print(f"{len(kanallar)} kanal yazıldı: data/kanal_ara/latest.md")


if __name__ == "__main__":
    main()
