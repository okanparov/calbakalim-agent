"""Token teşhisi: hangi API'ye ait olduğunu bulur. Token'ın kendisini yazmaz (sadece ilk 4 harf ve uzunluk)."""
import os, sys, requests
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, today, write_json  # noqa: E402

t = (os.environ.get("IG_ACCESS_TOKEN") or "").strip()
out = {"tarih": today(), "uzunluk": len(t), "bas": t[:4], "bosluk_var": any(c.isspace() for c in t),
       "tirnak_var": t[:1] in "\"'" or t[-1:] in "\"'"}
for name, url, fields in [("instagram", "https://graph.instagram.com/v23.0/me", "user_id,username"),
                          ("facebook", "https://graph.facebook.com/v23.0/me", "id,name"),
                          ("facebook_ig_hesaplari", "https://graph.facebook.com/v23.0/me/accounts", "name,instagram_business_account{id,username}")]:
    try:
        j = requests.get(url, params={"fields": fields, "access_token": t}, timeout=30).json()
        out[name] = j.get("error", {}).get("message") if "error" in j else j
    except Exception as e:
        out[name] = str(e)[:200]
G = "https://graph.facebook.com/v23.0/"
def g(path, **p):
    try:
        j = requests.get(G + path, params={**p, "access_token": t}, timeout=30).json()
        return j.get("error", {}).get("message") if "error" in j else j
    except Exception as e:
        return str(e)[:200]
out["izinler"] = g("me/permissions")
b = g("me/businesses", fields="id,name")
out["isletmeler"] = b
for biz in (b.get("data", []) if isinstance(b, dict) else []):
    for ep in ("instagram_business_accounts", "owned_instagram_accounts", "instagram_accounts"):
        out[f"{biz['name']}:{ep}"] = g(f"{biz['id']}/{ep}", fields="id,username")
write_json(DATA / "instagram" / "tani.json", out)
print(out)
