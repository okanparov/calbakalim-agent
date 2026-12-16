"""İş birliği yapılan kanalların herkese açık istatistikleri: abone sayısı ve son videoların izlenmeleri.

İzlenecek kanallar: data/kanal_izle/kanallar.json  (["@kaanpekel", "@tolgasenelyt"])
Çıktı: data/kanal_izle/latest.md|json
Kota: kanal başına ~3 birim (channels.list + playlistItems.list + videos.list).
"""
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, read_json, services, today, write_json, write_text  # noqa: E402

D = DATA / "kanal_izle"


def sure(iso):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return (int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)) if m else 0


def main():
    yt, _ = services()
    out, md = [], [f"# İş birliği kanalları – {today()}", ""]
    for h in read_json(D / "kanallar.json", []):
        ch = yt.channels().list(part="snippet,statistics,contentDetails", forHandle=h.lstrip("@")).execute().get("items", [])
        if not ch:
            md.append(f"## {h}\n- bulunamadı\n"); continue
        c = ch[0]; st = c["statistics"]
        up = c["contentDetails"]["relatedPlaylists"]["uploads"]
        ids = [i["contentDetails"]["videoId"] for i in
               yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=20).execute().get("items", [])]
        vids = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute().get("items", []) if ids else []
        rows = [{"id": v["id"], "baslik": v["snippet"]["title"], "tarih": v["snippet"]["publishedAt"][:10],
                 "sure_sn": sure(v["contentDetails"]["duration"]), "izlenme": int(v["statistics"].get("viewCount", 0)),
                 "begeni": int(v["statistics"].get("likeCount", 0)), "yorum": int(v["statistics"].get("commentCount", 0))} for v in vids]
        kisa = [r["izlenme"] for r in rows if r["sure_sn"] <= 180]
        uzun = [r["izlenme"] for r in rows if r["sure_sn"] > 180]
        out.append({"handle": h, "ad": c["snippet"]["title"], "abone": int(st.get("subscriberCount", 0)),
                    "video_sayisi": int(st.get("videoCount", 0)), "toplam_izlenme": int(st.get("viewCount", 0)), "son_videolar": rows})
        md += [f"## {c['snippet']['title']} ({h})",
               f"- {int(st.get('subscriberCount', 0)):,} abone · {int(st.get('videoCount', 0))} video · toplam {int(st.get('viewCount', 0)):,} izlenme".replace(",", "."),
               f"- Son {len(rows)} video: Shorts medyan {int(statistics.median(kisa)) if kisa else '-'} izlenme ({len(kisa)} video) · uzun video medyan {int(statistics.median(uzun)) if uzun else '-'} ({len(uzun)} video)",
               "", "| Tarih | Video | Süre | İzlenme | Beğeni | Yorum |", "| --- | --- | --- | --- | --- | --- |"]
        md += [f"| {r['tarih']} | [{r['baslik'][:60]}](https://youtu.be/{r['id']}) | {r['sure_sn']} sn | {r['izlenme']:,} | {r['begeni']} | {r['yorum']} |".replace(",", ".") for r in rows]
        md.append("")
    write_json(D / "latest.json", {"tarih": today(), "kanallar": out})
    write_text(D / "latest.md", "\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
