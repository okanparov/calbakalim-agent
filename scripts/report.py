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

    def safe(fn, note):
        try:
            return fn()
        except Exception as e:  # küçük kanallarda / desteklenmeyen metrikte rapor bozulmasın
            return [{"note": f"{note} alınamadı: {e.__class__.__name__}"}]

    # Ülke dağılımı (Türkiye oranı)
    countries = safe(lambda: rows(ya.reports().query(
        **base, dimensions="country", sort="-views", maxResults=10, metrics="views,estimatedMinutesWatched",
    ).execute()), "ülke")

    # Yaş / cinsiyet (izlenme yüzdesi)
    demographics = safe(lambda: rows(ya.reports().query(
        **base, dimensions="ageGroup,gender", metrics="viewerPercentage",
    ).execute()), "demografi")

    # Shorts: akışta görülen vs. izlemeye devam eden (engagedViews); API desteklemezse not düşer
    engaged = safe(lambda: rows(ya.reports().query(
        **base, dimensions="video", sort="-views", maxResults=cfg["top_videos"], metrics="views,engagedViews",
    ).execute()), "aktif izlenme")

    # Video bazında izleyiciyi elde tutma: videonun %0–%100'ünde izleyicinin kaçta kaçı hâlâ izliyor
    def retention(vid):
        r = rows(ya.reports().query(
            **base, dimensions="elapsedVideoTimeRatio", filters=f"video=={vid}",
            metrics="audienceWatchRatio,relativeRetentionPerformance",
        ).execute())
        pts = {round(float(x["elapsedVideoTimeRatio"]), 2): round(float(x["audienceWatchRatio"]), 3) for x in r}
        pick = lambda t: pts[min(pts, key=lambda k: abs(k - t))] if pts else None  # noqa: E731
        secs = iso_secs(durations.get(vid))
        at_s = lambda sec: pick(sec / secs) if secs else None  # noqa: E731
        return {"video": vid, "points": len(pts), "seconds": secs, "at_1s": at_s(1), "at_2s": at_s(2), "at_05": pick(0.05), "at_10": pick(0.10), "at_25": pick(0.25),
                "at_50": pick(0.50), "at_75": pick(0.75), "at_100": pick(1.0)}

    import re
    def iso_secs(d):
        m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
        return (int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)) if m else None
    vids5 = [r["video"] for r in top[:5] if "video" in r]
    durations = {}
    if vids5:
        durations = {v["id"]: v["contentDetails"]["duration"] for v in
                     yt.videos().list(part="contentDetails", id=",".join(vids5)).execute().get("items", [])}

    retention_rows = []
    for r in top[:5]:
        if "video" in r:
            retention_rows += safe(lambda: [retention(r["video"])], f"elde tutma {r['video']}")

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
        "countries": countries, "demographics": demographics, "engaged_views": engaged, "retention": retention_rows,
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
    tv = sum(int(r.get("views", 0)) for r in countries if "country" in r)
    md += ["", "## Ülkeler"] + ([f"- {r['country']}: {r['views']} (%{round(100 * int(r['views']) / tv, 1)})"
                                 for r in countries if "country" in r] if tv else
                                [f"- {r.get('note', '(henüz veri yok)')}" for r in countries] or ["- (henüz veri yok)"])
    ages = {}
    for r in demographics:
        if "ageGroup" in r:
            ages[r["ageGroup"]] = ages.get(r["ageGroup"], 0) + float(r["viewerPercentage"])
    md += ["", "## Yaş (izlenme %)"] + ([f"- {k.replace('age', '')}: %{round(v, 1)}" for k, v in sorted(ages.items())]
                                       or ["- (henüz veri yok)"])
    titles_by_id = {r["video"]: r["title"] for r in recent}
    md += ["", "## Shorts: izlemeye devam edenler (engagedViews / views)"]
    eng = [r for r in engaged if "engagedViews" in r]
    md += [f"- {titles_by_id.get(r['video'], r['video'])}: {r['engagedViews']} / {r['views']} "
           f"(%{round(100 * int(r['engagedViews']) / max(int(r['views']), 1), 1)})" for r in eng] or \
          [f"- {r.get('note', '(henüz veri yok)')}" for r in engaged] or ["- (henüz veri yok)"]
    md += ["", "## İzleyiciyi elde tutma (1. sn / 2. sn / videonun %25 / %50 / %100 noktasında hâlâ izleyen oranı)",
           "Not: Shorts'ta 1.–2. saniyedeki düşüş giriş (kanca) kararının ölçüsü."]
    md += [f"- {titles_by_id.get(r['video'], r['video'])}: {r['at_1s']} / {r['at_2s']} / {r['at_25']} / {r['at_50']} / {r['at_100']}"
           for r in retention_rows if "video" in r] or [f"- {r.get('note')}" for r in retention_rows] or ["- (henüz veri yok)"]
    md += ["", "## Son yüklemeler"] + [f"- {r['published']} · {r['title']} — {r['views']} izlenme, {r['comments']} yorum" for r in recent]

    out = DATA / "reports"
    write_json(out / f"{report['date']}.json", report)
    write_text(out / f"{report['date']}.md", "\n".join(md) + "\n")
    write_json(out / "latest.json", report)
    write_text(out / "latest.md", "\n".join(md) + "\n")
    print(f"Rapor yazıldı: data/reports/{report['date']}.md")


if __name__ == "__main__":
    main()
