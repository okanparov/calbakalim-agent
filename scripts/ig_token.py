"""Instagram token'ının süresini uzatır (60 gün) ve kalan süreyi kaydeder. Token yazdırılmaz.

Meta'nın yenileme ucu aynı token'ın geçerliliğini uzatır; dönen token farklıysa GitHub secret'ı
güncellenmelidir — bu durumda dosyaya "yeni_token_gerekli": true yazılır ve iş başarısız sayılır.
"""
import datetime as dt
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import ig  # noqa: E402
from agent.common import DATA, today, write_json  # noqa: E402


def main():
    if ig.facebook_token():  # sistem kullanıcısı token'ı: süresiz, yenileme gerekmez
        write_json(DATA / "instagram" / "token.json", {"kontrol": today(), "bitis": "süresiz (sistem kullanıcısı)", "yeni_token_gerekli": False})
        print("Sistem kullanıcısı token'ı: süresiz.")
        return
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": ig.token()}, timeout=60).json()
    if "error" in r:
        write_json(DATA / "instagram" / "token.json", {"kontrol": today(), "hata": r["error"].get("message")})
        raise SystemExit(f"Token yenilenemedi: {r['error'].get('message')}")
    bitis = (dt.date.today() + dt.timedelta(seconds=int(r.get("expires_in", 0)))).isoformat()
    changed = r.get("access_token") != ig.token()
    write_json(DATA / "instagram" / "token.json", {"kontrol": today(), "bitis": bitis, "yeni_token_gerekli": changed})
    print(f"Token geçerlilik sonu: {bitis}" + (" — DİKKAT: yeni token döndü, secret güncellenmeli" if changed else ""))
    if changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
