"""Instagram API (Instagram girişiyle) yardımcıları. Token: IG_ACCESS_TOKEN (GitHub Secrets).

Uç nokta: graph.instagram.com. Token asla yazdırılmaz/kaydedilmez.
"""
import os
import time

import requests

VER = "v23.0"


def token():
    t = (os.environ.get("IG_ACCESS_TOKEN") or "").strip()
    if not t:
        raise SystemExit("IG_ACCESS_TOKEN eksik (GitHub > Settings > Secrets > Actions).")
    return t


class IGError(RuntimeError):
    pass


def facebook_token():
    """Sistem kullanıcısı / Facebook girişi token'ı (EAA…) graph.facebook.com'da çalışır; Instagram girişi token'ı graph.instagram.com'da."""
    return token().startswith("EAA")


def base():
    return f"https://graph.{'facebook' if facebook_token() else 'instagram'}.com/{VER}"


def user_id():
    """Instagram hesap kimliği. Facebook token'ında me/ ucu Instagram hesabını vermez: config.yaml > instagram.user_id."""
    if not facebook_token():
        j = get("me", fields="user_id")
        return j.get("user_id") or j["id"]
    import yaml
    from pathlib import Path
    cfg = yaml.safe_load(open(Path(__file__).resolve().parent.parent / "config.yaml", encoding="utf-8"))
    uid = str((cfg.get("instagram") or {}).get("user_id") or os.environ.get("IG_USER_ID") or "").strip()
    if not uid:
        raise SystemExit("config.yaml > instagram.user_id eksik (Instagram hesap kimliği).")
    return uid


def call(method, path, **params):
    url = path if path.startswith("http") else f"{base()}/{path.lstrip('/')}"
    params["access_token"] = token()
    for attempt in range(3):
        r = requests.request(method, url, params=params if method == "GET" else None,
                             data=params if method != "GET" else None, timeout=60)
        if r.status_code < 500:
            break
        time.sleep(3 * (attempt + 1))
    try:
        j = r.json()
    except ValueError:
        raise IGError(f"{method} {path}: HTTP {r.status_code}")
    if "error" in j:
        e = j["error"]
        raise IGError(f"{method} {path}: {e.get('type')} {e.get('code')} – {e.get('message')}")
    return j


def get(path, **p):
    return call("GET", path, **p)


def post(path, **p):
    return call("POST", path, **p)


def me():
    """{'user_id': ..., 'username': ..., 'followers_count': ..., 'media_count': ...}"""
    uid = user_id()
    j = get(uid if facebook_token() else "me", fields="username,name,followers_count,follows_count,media_count")
    j["user_id"] = uid
    return j


def recent_media(limit=15):
    return get(f"{user_id() if facebook_token() else 'me'}/media", limit=limit,
               fields="id,caption,media_type,media_product_type,permalink,timestamp,like_count,comments_count").get("data", [])


def upload_reel(ig_id, video_path, caption, cover_offset_ms=0, share_to_feed=True):
    """Reels'i kesintisiz (resumable) yükleme ile yayınlar; yayın id'sini döndürür."""
    size = os.path.getsize(video_path)
    # rupload bazen geçici "ProcessingFailedError" (HTTP 400) döndürüyor (15 Ara video03).
    # Yayın yalnızca başarılı yüklemeden sonra yapıldığı için yeni kapsayıcıyla tekrar denemek güvenli.
    for deneme in range(3):
        c = post(f"{ig_id}/media", media_type="REELS", upload_type="resumable", caption=caption,
                 share_to_feed=str(share_to_feed).lower(), thumb_offset=cover_offset_ms)
        cid = c["id"]
        with open(video_path, "rb") as f:
            r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{VER}/{cid}",
                              headers={"Authorization": f"OAuth {token()}", "offset": "0", "file_size": str(size)},
                              data=f, timeout=600)
        if r.status_code == 200:
            break
        print(f"Video yükleme denemesi {deneme + 1} başarısız: HTTP {r.status_code} {r.text[:200]}")
        time.sleep(30)
    else:
        raise IGError(f"Video yükleme HTTP {r.status_code}: {r.text[:300]}")
    for _ in range(60):  # en fazla ~10 dk
        st = get(cid, fields="status_code,status")
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise IGError(f"Instagram videoyu işleyemedi: {st.get('status')}")
        time.sleep(10)
    else:
        raise IGError("Instagram video işleme zaman aşımı")
    return post(f"{ig_id}/media_publish", creation_id=cid)["id"]
