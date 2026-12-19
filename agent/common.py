"""Ortak yardımcılar: ayarlar, YouTube bağlantısı, dosya okuma/yazma."""
import datetime as dt
import json
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.upload",
]


def config():
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def today():
    return dt.date.today().isoformat()


def credentials():
    from google.oauth2.credentials import Credentials

    missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not os.environ.get(k)]
    if missing:
        raise SystemExit(f"Eksik ortam değişkenleri: {', '.join(missing)} (GitHub > Settings > Secrets)")
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request

    # Kapsam belirtmeden yeniliyoruz: Google token'a verilmiş tüm izinleri döndürür.
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"].strip(),
        client_id=os.environ["YT_CLIENT_ID"].strip(),
        client_secret=os.environ["YT_CLIENT_SECRET"].strip(),
        token_uri="https://oauth2.googleapis.com/token",
    )
    try:
        creds.refresh(Request())
    except RefreshError as e:
        raise SystemExit(
            f"Google yetkilendirmesi başarısız: {e}\n"
            "Olası nedenler: refresh token başka bir Client ID ile alınmış, secret yanlış/silinmiş "
            "veya token iptal edilmiş. Üç sırrın aynı client'a ait olduğunu kontrol edin."
        )
    granted = set(creds.granted_scopes or [])
    missing = [s.rsplit("/", 1)[-1] for s in SCOPES if s not in granted] if granted else []
    if missing:
        print(f"UYARI: Token'da eksik izin(ler) var: {', '.join(missing)}. "
              "OAuth Playground'da izin ekranında tüm kutuları işaretleyip yeni refresh token alın.")
    return creds


def services():
    """(youtube, analytics) servislerini döndürür. YT_FAKE=1 ise sahte veriyle çalışır."""
    if os.environ.get("YT_FAKE") == "1":
        from agent.fake import FakeService

        return FakeService(), FakeService()
    from googleapiclient.discovery import build

    creds = credentials()
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ya = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    kanal_kontrol(my_channel(yt))
    return yt, ya


def kanal_kontrol(ch):
    """Token yanlış kanala aitse durur: başka kanala yorum/video gitmesin, rapora başka kanalın verisi karışmasın."""
    beklenen = config()["channel"]["id"]
    if ch["id"] != beklenen:
        raise SystemExit(
            f"YANLIŞ KANAL: token '{ch['snippet']['title']}' ({ch['id']}) kanalına ait, beklenen {beklenen}. "
            "OAuth Playground'da izin verirken @CalBakalimOyun kanalını seçip YT_REFRESH_TOKEN'ı yenileyin.")


def my_channel(yt):
    res = yt.channels().list(part="id,snippet,statistics,contentDetails", mine=True).execute()
    items = res.get("items", [])
    if not items:
        raise SystemExit("Bu Google hesabına bağlı bir YouTube kanalı bulunamadı. Yetki verirken kanal hesabıyla giriş yapın.")
    return items[0]


def read_json(path, default):
    p = Path(path)
    if p.exists():
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def write_text(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
