"""Trend takibi: Türkiye'de kategori bazlı popüler videolar + anahtar kelime aramaları.

Çıktı: data/trends/<tarih>.json ve .md (+ latest.*)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, config, services, today, write_json, write_text  # noqa: E402

CAT_NAMES = {10: "Müzik", 24: "Eğlence", 20: "Oyun", 22: "İnsanlar ve Bloglar", 23: "Komedi"}


def slim(v):
    s = v.get("statistics", {})
    return {"video": v["id"], "title": v["snippet"]["title"], "channel": v["snippet"]["channelTitle"],
            "published": v["snippet"]["publishedAt"][:10], "views": int(s.get("viewCount", 0)),
            "likes": int(s.get("likeCount", 0)), "tags": v["snippet"].get("tags", [])[:10]}


def main():
    cfg = config()
    t = cfg["trends"]
    region = cfg["channel"]["region"]
    yt, _ = services()
    result = {"date": today(), "region": region, "popular": {}, "searches": {}}

    for cat in t["categories"]:
        try:
            res = yt.videos().list(part="snippet,statistics", chart="mostPopular", regionCode=region,
                                   videoCategoryId=str(cat), maxResults=t["per_category"]).execute()
            result["popular"][str(cat)] = [slim(v) for v in res.get("items", [])]
        except Exception as e:  # bazı kategoriler bazı bölgelerde kapalı
            result["popular"][str(cat)] = [{"note": f"alınamadı: {e.__class__.__name__}"}]

    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=t["search_days"])).strftime("%Y-%m-%dT00:00:00Z")
    for kw in t["keywords"]:
        res = yt.search().list(part="id", q=kw, type="video", order="viewCount", regionCode=region,
                               relevanceLanguage=cfg["channel"]["language"], publishedAfter=after,
                               maxResults=t["search_results"]).execute()
        ids = [i["id"]["videoId"] for i in res.get("items", []) if i["id"].get("videoId")]
        vids = yt.videos().list(part="snippet,statistics", id=",".join(ids)).execute().get("items", []) if ids else []
        result["searches"][kw] = sorted((slim(v) for v in vids), key=lambda x: -x["views"])

    md = [f"# Trendler – {result['date']} ({region})", ""]
    for cat, vids in result["popular"].items():
        md.append(f"## Popüler: {CAT_NAMES.get(int(cat), cat)}")
        md += [f"- {v['title']} — {v['channel']} ({v['views']:,} izlenme)".replace(",", ".") for v in vids[:15] if "title" in v]
        md.append("")
    md.append(f"## Anahtar kelime aramaları (son {t['search_days']} gün)")
    for kw, vids in result["searches"].items():
        md.append(f"### \"{kw}\"")
        md += [f"- {v['title']} — {v['channel']} ({v['views']:,} izlenme)".replace(",", ".") for v in vids[:5]] or ["- (sonuç yok)"]
    out = DATA / "trends"
    write_json(out / f"{result['date']}.json", result)
    write_text(out / f"{result['date']}.md", "\n".join(md) + "\n")
    write_json(out / "latest.json", result)
    write_text(out / "latest.md", "\n".join(md) + "\n")
    print(f"Trendler yazıldı: data/trends/{result['date']}.md")


if __name__ == "__main__":
    main()
