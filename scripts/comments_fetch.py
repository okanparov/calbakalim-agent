"""Kanaldaki cevaplanmamış yorumları toplar.

Çıktı: data/comments/pending.json  (Claude bunu okuyup data/comments/drafts.json içine cevap taslakları yazar)
Cevaplanmış, onaylanmış veya atlanmış yorumlar tekrar listelenmez.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, config, my_channel, read_json, services, today, write_json  # noqa: E402

C = DATA / "comments"


def main():
    limit = config()["comments"]["fetch_limit"]
    yt, _ = services()
    ch = my_channel(yt)
    cid = ch["id"]

    handled = set(read_json(C / "handled.json", []))
    handled |= {d["comment_id"] for d in read_json(C / "drafts.json", [])}
    handled |= {d["comment_id"] for d in read_json(C / "approved.json", [])}

    pending, token, seen = [], None, 0
    while seen < limit:
        res = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=cid, order="time",
                                       textFormat="plainText", maxResults=min(100, limit - seen),
                                       pageToken=token).execute()
        for th in res.get("items", []):
            seen += 1
            top = th["snippet"]["topLevelComment"]
            sn = top["snippet"]
            if sn.get("authorChannelId", {}).get("value") == cid:
                continue  # kendi yorumumuz
            replies = th.get("replies", {}).get("comments", [])
            if any(r["snippet"].get("authorChannelId", {}).get("value") == cid for r in replies):
                handled.add(top["id"])
                continue  # zaten cevaplamışız
            if top["id"] in handled:
                continue
            pending.append({"comment_id": top["id"], "video_id": th["snippet"].get("videoId"),
                            "author": sn.get("authorDisplayName"), "text": sn.get("textDisplay"),
                            "likes": sn.get("likeCount", 0), "published": sn.get("publishedAt")})
        token = res.get("nextPageToken")
        if not token:
            break

    write_json(C / "pending.json", {"fetched": today(), "channel_id": cid, "items": pending})
    write_json(C / "handled.json", sorted(handled))
    print(f"{len(pending)} cevaplanmamış yorum -> data/comments/pending.json")


if __name__ == "__main__":
    main()
