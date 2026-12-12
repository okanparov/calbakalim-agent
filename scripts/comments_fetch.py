"""Kanaldaki cevap bekleyen yorumları toplar.

Bir yorum dizisi (ana yorum + altındaki yanıtlar), dizideki SON mesaj kanaldan değilse cevap bekliyor sayılır.
Böylece kanalın cevabından sonra gelen yanıtlar da yakalanır.

Çıktı: data/comments/pending.json
  comment_id   : ana yorumun kimliği (YouTube'da cevap bu diziye yazılır)
  reply_to_id  : cevap beklenen son mesajın kimliği (tekrar listelememek için)
  text         : son mesaj;  context: dizideki önceki mesajlar (varsa)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, config, my_channel, read_json, services, today, write_json  # noqa: E402

C = DATA / "comments"


def msg(c):
    sn = c["snippet"]
    return {"id": c["id"], "author": sn.get("authorDisplayName"),
            "author_id": sn.get("authorChannelId", {}).get("value"), "text": sn.get("textDisplay"),
            "likes": sn.get("likeCount", 0), "published": sn.get("publishedAt")}


def main():
    limit = config()["comments"]["fetch_limit"]
    yt, _ = services()
    cid = my_channel(yt)["id"]

    handled = set(read_json(C / "handled.json", []))
    for f in ("drafts.json", "approved.json"):
        for d in read_json(C / f, []):
            handled.add(d.get("reply_to_id") or d["comment_id"])

    pending, token, seen = [], None, 0
    while seen < limit:
        res = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=cid, order="time",
                                       textFormat="plainText", maxResults=min(100, limit - seen),
                                       pageToken=token).execute()
        for th in res.get("items", []):
            seen += 1
            top = th["snippet"]["topLevelComment"]
            msgs = [msg(top)]
            n_replies = th["snippet"].get("totalReplyCount", 0)
            if n_replies:
                if n_replies > len(th.get("replies", {}).get("comments", [])):
                    reps = yt.comments().list(part="snippet", parentId=top["id"], maxResults=100,
                                              textFormat="plainText").execute().get("items", [])
                else:
                    reps = th.get("replies", {}).get("comments", [])
                msgs += [msg(r) for r in reps]
            msgs.sort(key=lambda m: m["published"] or "")
            last = msgs[-1]
            if last["author_id"] == cid:
                for m in msgs:
                    handled.add(m["id"])  # son söz bizde
                continue
            if last["id"] in handled:
                continue
            pending.append({"comment_id": top["id"], "reply_to_id": last["id"],
                            "video_id": th["snippet"].get("videoId"), "author": last["author"],
                            "text": last["text"], "likes": last["likes"], "published": last["published"],
                            "context": [{"author": m["author"], "kanal": m["author_id"] == cid, "text": m["text"]}
                                        for m in msgs[:-1]]})
        token = res.get("nextPageToken")
        if not token:
            break

    write_json(C / "pending.json", {"fetched": today(), "channel_id": cid, "items": pending})
    write_json(C / "handled.json", sorted(handled))
    print(f"{len(pending)} cevap bekleyen yorum -> data/comments/pending.json")


if __name__ == "__main__":
    main()
