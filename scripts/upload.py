"""Sıradaki videoları YouTube'a yükler.

Girdi: data/uploads/queue.json ->
[{"file": "https://... veya repo içi yol", "title": "...", "description": "...", "tags": ["..."],
  "privacy": "public|unlisted|private", "publish_at": "2026-12-20T17:00:00Z" (isteğe bağlı),
  "made_for_kids": false, "synthetic": false, "thumbnail": "https://... (isteğe bağlı)"}]

ÖNEMLİ: API projesi YouTube denetiminden geçmeden yüklenen videoları YouTube kalıcı olarak "özel" kilitler.
config.yaml > upload.audited false iken video her zaman "private" yüklenir.
"""
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, ROOT, config, read_json, services, today, write_json  # noqa: E402

U = DATA / "uploads"


def local_file(src, tmp):
    if src.startswith("http://") or src.startswith("https://"):
        dest = Path(tmp) / (Path(src.split("?")[0]).name or "video.mp4")
        urllib.request.urlretrieve(src, dest)
        return dest
    p = (ROOT / src) if not Path(src).is_absolute() else Path(src)
    if not p.exists():
        raise FileNotFoundError(src)
    return p


def main():
    queue = read_json(U / "queue.json", [])
    if not queue:
        print("Yükleme sırası boş.")
        return
    cfg = config()["upload"]
    yt, _ = services()
    done = read_json(U / "uploaded.json", [])
    left = []
    for item in queue:
        item = {k: v for k, v in item.items() if k != "error"}
        privacy = item.get("privacy", cfg["default_privacy"])
        if not cfg["audited"] and privacy != "private":
            print("UYARI: Proje denetimden geçmediği için video 'private' yükleniyor.")
            privacy = "private"
        status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": bool(item.get("made_for_kids", False)),
                  "containsSyntheticMedia": bool(item.get("synthetic", False))}
        if item.get("publish_at") and cfg["audited"]:
            status.update(privacyStatus="private", publishAt=item["publish_at"])
        body = {"snippet": {"title": item["title"][:100], "description": item.get("description", "")[:5000],
                            "tags": item.get("tags", []), "categoryId": item.get("category_id", cfg["category_id"]),
                            "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
                "status": status}
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = local_file(item["file"], tmp)
                if hasattr(yt, "_fake"):
                    media = None
                else:
                    from googleapiclient.http import MediaFileUpload
                    media = MediaFileUpload(str(path), chunksize=8 * 1024 * 1024, resumable=True)
                req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
                res = None
                while res is None:
                    prog, res = req.next_chunk()
                    if prog:
                        print(f"  %{int(prog.progress() * 100)}")
                vid = res["id"]
                if item.get("thumbnail"):
                    from googleapiclient.http import MediaFileUpload
                    thumb = local_file(item["thumbnail"], tmp)
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb))).execute()
            done.append({**item, "video_id": vid, "uploaded": today(), "privacy_used": status["privacyStatus"]})
            print(f"Yüklendi: {item['title']} -> https://youtu.be/{vid}")
        except Exception as e:
            print(f"HATA ({item.get('title')}): {e}")
            left.append({**item, "error": str(e)[:300]})
    write_json(U / "uploaded.json", done)
    write_json(U / "queue.json", left)
    if left:
        sys.exit(1)


if __name__ == "__main__":
    main()
