"""Onaylanmış cevapları YouTube'a gönderir.

Girdi: data/comments/approved.json  -> [{"comment_id": "...", "reply": "..."}]
Gönderilenler data/comments/sent.json dosyasına taşınır, approved.json boşaltılır.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, read_json, services, today, write_json  # noqa: E402

C = DATA / "comments"


def main():
    approved = read_json(C / "approved.json", [])
    if not approved:
        print("Onaylı cevap yok.")
        return
    yt, _ = services()
    sent = read_json(C / "sent.json", [])
    handled = set(read_json(C / "handled.json", []))
    failed = []
    for a in approved:
        a = {k: v for k, v in a.items() if k != "error"}
        text = (a.get("reply") or "").strip()
        if not text:
            continue
        try:
            res = yt.comments().insert(part="snippet", body={"snippet": {"parentId": a["comment_id"], "textOriginal": text}}).execute()
            sent.append({**a, "reply_id": res.get("id"), "sent": today()})
            handled.add(a.get("reply_to_id") or a["comment_id"])
            if res.get("id"):
                handled.add(res["id"])
            print(f"Gönderildi: {a['comment_id']}")
        except Exception as e:
            print(f"HATA {a['comment_id']}: {e}")
            failed.append({**a, "error": str(e)[:300]})
    write_json(C / "sent.json", sent)
    write_json(C / "handled.json", sorted(handled))
    write_json(C / "approved.json", failed)  # başarısızlar sırada kalır
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
