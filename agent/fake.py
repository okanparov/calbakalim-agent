"""Test için sahte YouTube servisi (YT_FAKE=1). Gerçek API'ye bağlanmadan script'lerin uçtan uca çalıştığını doğrular."""

CID = "UC_fake_channel"


class _Req:
    def __init__(self, data):
        self._data = data

    def execute(self):
        return self._data

    def next_chunk(self):
        return None, self._data


def _video(i, title, views):
    return {"id": f"vid{i}", "snippet": {"title": title, "channelTitle": "Kanal", "publishedAt": "2026-12-01T10:00:00Z",
                                         "tags": ["oyun"]},
            "statistics": {"viewCount": str(views), "likeCount": "10", "commentCount": "2"},
            "contentDetails": {"duration": "PT45S"}}


def _call(name, kw):
    if name == "channels.list":
        return {"items": [{"id": CID, "snippet": {"title": "Çal Bakalım"},
                           "statistics": {"subscriberCount": "120", "viewCount": "5400", "videoCount": "8"},
                           "contentDetails": {"relatedPlaylists": {"uploads": "UU_fake"}}}]}
    if name == "reports.query":
        d = kw.get("dimensions")
        if d == "day":
            return {"columnHeaders": [{"name": n} for n in ["day", "views", "estimatedMinutesWatched", "averageViewDuration",
                                                             "subscribersGained", "subscribersLost", "likes", "comments", "shares"]],
                    "rows": [["2026-12-01", 100, 40, 30, 3, 1, 8, 2, 1], ["2026-12-02", 150, 60, 33, 2, 0, 9, 1, 0]]}
        if d == "video":
            return {"columnHeaders": [{"name": n} for n in ["video", "views", "estimatedMinutesWatched", "averageViewPercentage",
                                                             "likes", "comments", "subscribersGained"]],
                    "rows": [["vid1", 200, 80, 72.5, 12, 3, 4]]}
        if d == "insightTrafficSourceType":
            return {"columnHeaders": [{"name": "insightTrafficSourceType"}, {"name": "views"}, {"name": "estimatedMinutesWatched"}],
                    "rows": [["SHORTS", 180, 50], ["YT_SEARCH", 40, 20]]}
        return {"columnHeaders": [{"name": "insightTrafficSourceDetail"}, {"name": "views"}], "rows": [["şarkı tahmin oyunu", 12]]}
    if name == "videos.list":
        if kw.get("chart") == "mostPopular":
            return {"items": [_video(i, f"Popüler video {i}", 100000 - i) for i in range(3)]}
        ids = kw.get("id", "").split(",")
        return {"items": [_video(i, f"Video {v}", 500) | {"id": v} for i, v in enumerate(ids) if v]}
    if name == "playlistItems.list":
        return {"items": [{"contentDetails": {"videoId": "vid1"}}, {"contentDetails": {"videoId": "vid2"}}]}
    if name == "search.list":
        return {"items": [{"id": {"videoId": "s1"}}, {"id": {"videoId": "s2"}}]}
    if name == "commentThreads.list":
        def th(i, mine_reply=False, text="Harika oyun!"):
            t = {"snippet": {"videoId": "vid1", "topLevelComment": {"id": f"c{i}", "snippet": {
                "authorDisplayName": f"izleyici{i}", "authorChannelId": {"value": f"UCx{i}"}, "textDisplay": text,
                "likeCount": 1, "publishedAt": "2026-12-05T12:00:00Z"}}}}
            if mine_reply:
                t["replies"] = {"comments": [{"snippet": {"authorChannelId": {"value": CID}}}]}
            return t
        return {"items": [th(1, text="Nereden alabilirim?"), th(2, mine_reply=True), th(3, text="Çok eğlendik 😂")]}
    if name == "comments.insert":
        return {"id": "reply_" + kw["body"]["snippet"]["parentId"]}
    if name == "videos.insert":
        return {"id": "newvid1"}
    return {}


class FakeService:
    _fake = True

    def __init__(self, resource=None):
        self._resource = resource

    def __getattr__(self, name):
        if self._resource is None:
            return lambda: FakeService(name)
        return lambda **kw: _Req(_call(f"{self._resource}.{name}", kw))
