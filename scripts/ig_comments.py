"""Instagram yorumları: bekleyenleri topla (fetch) ya da onaylı cevapları gönder (reply).

  python scripts/ig_comments.py fetch   → data/comments/ig_pending.json
  python scripts/ig_comments.py reply   → data/comments/ig_approved.json içindekileri gönderir, ig_sent.json'a taşır

Biçim YouTube ile aynı: drafts/approved kayıtlarında "comment_id" ve "reply".
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import ig  # noqa: E402
from agent.common import DATA, read_json, today, write_json  # noqa: E402

C = DATA / "comments"


def fetch():
    me = ig.me()["username"]
    handled = set(read_json(C / "ig_handled.json", []))
    pending = []
    for m in ig.recent_media(15):
        if not m.get("comments_count"):
            continue
        d = ig.get(f"{m['id']}/comments", fields="id,text,username,timestamp,replies{id,text,username,timestamp}", limit=50)
        for c in d.get("data", []):
            replies = (c.get("replies") or {}).get("data", [])
            thread = [c] + sorted(replies, key=lambda x: x["timestamp"])
            last = thread[-1]
            if last.get("username") == me or last["id"] in handled or c["id"] in handled:
                continue
            pending.append({"platform": "instagram", "comment_id": c["id"], "reply_to_id": last["id"],
                            "media_id": m["id"], "permalink": m.get("permalink"),
                            "post": (m.get("caption") or "").split("\n")[0][:80],
                            "author": last.get("username"), "text": last.get("text"), "time": last["timestamp"],
                            "context": [{"author": x.get("username"), "text": x.get("text")} for x in thread[:-1]]})
    write_json(C / "ig_pending.json", pending)
    print(f"Instagram'da cevap bekleyen yorum: {len(pending)}")


def reply():
    approved = read_json(C / "ig_approved.json", [])
    if not approved:
        print("Onaylı Instagram cevabı yok.")
        return
    sent = read_json(C / "ig_sent.json", [])
    handled = set(read_json(C / "ig_handled.json", []))
    failed = []
    for a in approved:
        text = (a.get("reply") or "").strip()
        if not text:
            continue
        try:
            res = ig.post(f"{a['comment_id']}/replies", message=text)
            sent.append({**{k: v for k, v in a.items() if k != "error"}, "reply_id": res.get("id"), "sent": today()})
            handled |= {a["comment_id"], a.get("reply_to_id") or a["comment_id"]}
            print(f"Gönderildi: {a['comment_id']}")
        except Exception as e:
            print(f"HATA {a['comment_id']}: {e}")
            failed.append({**a, "error": str(e)[:300]})
    write_json(C / "ig_sent.json", sent)
    write_json(C / "ig_handled.json", sorted(handled))
    write_json(C / "ig_approved.json", failed)


if __name__ == "__main__":
    {"fetch": fetch, "reply": reply}[sys.argv[1]]()
