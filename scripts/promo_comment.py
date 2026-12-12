"""Herkese açık videolara (bir kez) WhatsApp linkli tanıtım yorumu yazar.

config.yaml > promo_comment.enabled true değilse hiçbir şey yapmaz.
Yazılanlar data/promo_comments.json'a kaydedilir (aynı videoya ikinci kez yazılmaz).
YouTube API yorum sabitlemeyi desteklemez: kullanıcı yorumu telefondan sabitler.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, config, my_channel, read_json, services, today, write_json  # noqa: E402

P = DATA / "promo_comments.json"


def main():
    cfg = config().get("promo_comment", {})
    if not cfg.get("enabled"):
        print("Tanıtım yorumu kapalı (config.yaml > promo_comment.enabled).")
        return
    yt, _ = services()
    ch = my_channel(yt)
    done = read_json(P, [])
    done_ids = {d["video_id"] for d in done}
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in
           yt.playlistItems().list(part="contentDetails", playlistId=pl, maxResults=25).execute().get("items", [])]
    ids = [i for i in ids if i not in done_ids]
    if not ids:
        print("Yeni video yok.")
        return
    vids = yt.videos().list(part="status,snippet", id=",".join(ids)).execute().get("items", [])
    for v in vids:
        if v.get("status", {}).get("privacyStatus") != "public":
            continue  # planlı/özel videolara yazma
        res = yt.commentThreads().insert(part="snippet", body={"snippet": {
            "videoId": v["id"], "topLevelComment": {"snippet": {"textOriginal": cfg["text"]}}}}).execute()
        done.append({"video_id": v["id"], "title": v["snippet"]["title"], "comment_id": res.get("id"), "date": today()})
        print(f"Yorum yazıldı: {v['snippet']['title']} -> sabitlemeyi unutma")
    write_json(P, done)


if __name__ == "__main__":
    main()
