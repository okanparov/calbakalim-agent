"""Kanal analiz raporu: genel durum, günlük trafik, en iyi videolar, trafik kaynakları, arama terimleri.

Çıktı: data/reports/<tarih>.json ve data/reports/<tarih>.md (+ latest.*)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, config, my_channel, services, today, write_json, write_text  # noqa: E402


def rows(res):
    cols = [h["name"] for h in res.get("columnHeaders", [])]
    return [dict(zip(cols, r)) for r in res.get("rows", []) or []]


def main():
    cfg = config()["report"]
    yt, ya = services()
    ch = my_channel(yt)
    cid = ch["id"]
    end = dt.date.today() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=cfg["days"] - 1)
    base = dict(ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat())

    daily = rows(ya.reports().query(
        **base, dimensions="day", sort="day",
        metrics="views,estimatedMinutesWatched,averageViewDuration,subscribersGained,subscribersLost,likes,comments,shares",
    ).execute())

    top = rows(ya.reports().query(
        **base, dimensions="video", sort="-views", maxResults=cfg["top_videos"],
        metrics="views,estimatedMinutesWatched,averageViewPercentage,likes,comments,subscribersGained",
    ).execute())

    traffic = rows(ya.reports().query(
        **base, dimensions="insightTrafficSourceType", sort="-views", metrics="views,estimatedMinutesWatched",
    ).execute())

    try:
        search_terms = rows(ya.reports().query(
            **base, dimensions="insightTrafficSourceDetail", filters="insightTrafficSourceType==YT_SEARCH",
            sort="-views", maxResults=25, metrics="views",
        ).execute())
    except Exception as e:  # küçük kanallarda veri olmayabilir
        search_terms = [{"note": f"alınamadı: {e.__class__.__name__}"}]

    # Video başlıklarını ekle
    ids = [r["video"] for r in top if "video" in r]
    titles = {}
    if ids:
        for v in yt.videos().list(part="snippet,contentDetails", id=",".join(ids)).execute().get("items", []):
            titles[v["id"]] = {"title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"][:10],
                               "duration": v["contentDetails"]["duration"]}
    for r in top:
        r.update(titles.get(r.get("video"), {}))

    # Son yüklenen videolar (analiz gecikmesine takılmadan anlık sayılar)
    uploads_pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    recent_ids = [i["contentDetails"]["videoId"] for i in yt.playlistItems().list(
        part="contentDetails", playlistId=uploads_pl, maxResults=10).execute().get("items", [])]
    recent = []
    if recent_ids:
        for v in yt.videos().list(part="snippet,statistics", id=",".join(recent_ids)).execute().get("items", []):
            s = v["statistics"]
            recent.append({"video": v["id"], "title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"][:10],
                           "views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                           "comments": int(s.get("commentCount", 0))})

    tot = lambda k: sum(int(d.get(k, 0)) for d in daily)  # noqa: E731
    summary = {
        "views": tot("views"), "watch_minutes": tot("estimatedMinutesWatched"),
        "subs_net": tot("subscribersGained") - tot("subscribersLost"),
        "likes": tot("likes"), "comments": tot("comments"), "shares": tot("shares"),
    }
    stats = ch["statistics"]
    report = {
        "date": today(), "period": [start.isoformat(), end.isoformat()],
        "channel": {"id": cid, "title": ch["snippet"]["title"], "subscribers": int(stats.get("subscriberCount", 0)),
                    "total_views": int(stats.get("viewCount", 0)), "videos": int(stats.get("videoCount", 0))},
        "summary": summary, "daily": daily, "top_videos": top, "traffic_sources": traffic,
        "search_terms": search_terms, "recent_uploads": recent,
    }

    md = [f"# Kanal raporu – {report['date']}", "",
          f"**{report['channel']['title']}** · {report['channel']['subscribers']} abone · "
          f"{report['channel']['videos']} video · toplam {report['channel']['total_views']} izlenme", "",
          f"## Son {cfg['days']} gün ({start} → {end})",
          f"- İzlenme: **{summary['views']}**",
          f"- İzlenme süresi: **{summary['watch_minutes']} dk**",
          f"- Net abone: **{summary['subs_net']:+d}**",
          f"- Beğeni / yorum / paylaşım: {summary['likes']} / {summary['comments']} / {summary['shares']}", "",
          "## En çok izlenen videolar"]
    for r in top:
        md.append(f"- {r.get('title', r.get('video'))} — {r.get('views')} izlenme, "
                  f"ort. %{round(float(r.get('averageViewPercentage', 0)))} izlenme oranı")
    md += ["", "## Trafik kaynakları"] + [f"- {r['insightTrafficSourceType']}: {r['views']}" for r in traffic]
    md += ["", "## Kanalınızı bulduran aramalar"] + [
        f"- {r['insightTrafficSourceDetail']}: {r['views']}" for r in search_terms if "insightTrafficSourceDetail" in r] or ["- (henüz veri yok)"]
    md += ["", "## Son yüklemeler"] + [f"- {r['published']} · {r['title']} — {r['views']} izlenme, {r['comments']} yorum" for r in recent]

    out = DATA / "reports"
    write_json(out / f"{report['date']}.json", report)
    write_text(out / f"{report['date']}.md", "\n".join(md) + "\n")
    write_json(out / "latest.json", report)
    write_text(out / "latest.md", "\n".join(md) + "\n")
    print(f"Rapor yazıldı: data/reports/{report['date']}.md")


if __name__ == "__main__":
    main()
